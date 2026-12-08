"""Run manually reviewed project tests; this is NOT a security sandbox."""
import argparse
import pathlib
import subprocess
import sys
import hashlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--reviewed", action="store_true")
    args = parser.parse_args()
    if not args.reviewed:
        parser.error("Review both Python files first; --reviewed explicitly authorizes execution.")
    if not 1 <= args.timeout <= 120:
        parser.error("Timeout must be between 1 and 120 seconds.")
    workspace = ROOT / "workspace"
    project = workspace / args.project
    if pathlib.Path(args.project).name != args.project or not args.project.startswith("project-"):
        parser.error("Supply a project folder name, not a path.")
    if workspace.resolve() != workspace or project.resolve() != project or not project.is_dir():
        parser.error("Invalid or redirected project directory.")
    sources = {}
    for name in ("main.py", "test_main.py"):
        path = project / name
        if path.resolve() != path or not path.is_file():
            parser.error("Missing or redirected source file.")
        sources[name] = path.read_bytes()
        compile(sources[name], name, "exec")
    print("WARNING: This runs reviewed code with your account permissions, not in a sandbox.")
    with tempfile.TemporaryDirectory(prefix="reviewed-tests-") as tmp:
        folder = pathlib.Path(tmp)
        for name, data in sources.items():
            (folder / name).write_bytes(data)
        try:
            result = subprocess.run(
                [sys.executable, "-E", "-s", "-B", "-X", "utf8", "test_main.py"],
                cwd=folder, stdin=subprocess.DEVNULL,
                capture_output=True, encoding="utf-8", errors="replace",
                timeout=args.timeout)
            status = "EXIT 0 (test script completed)" if result.returncode == 0 else f"FAILED (exit {result.returncode})"
            output = result.stdout + "\n" + result.stderr
            code = result.returncode
        except subprocess.TimeoutExpired:
            status, output, code = "TIMEOUT", "Test exceeded the configured time limit.", 1
    report = status + "\n" + "\n".join(
        name + " SHA256: " + hashlib.sha256(data).hexdigest()
        for name, data in sources.items()) + "\n\n" + output
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix="TEST-REPORT-", suffix=".txt", dir=project, delete=False) as handle:
        handle.write(report)
        print("Report:", handle.name)
    print(status)
    print(output)
    return code

if __name__ == "__main__":
    sys.exit(main())
