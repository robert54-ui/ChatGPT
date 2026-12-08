"""Run reviewed tests and propose bounded revisions using actual test reports."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("--rounds", type=int, choices=range(1, 4), default=2)
    parser.add_argument("--file", choices=("main.py", "test_main.py"), default="test_main.py")
    args = parser.parse_args()
    project = args.project
    workspace = ROOT / "workspace"
    for attempt in range(args.rounds + 1):
        if not re.fullmatch(r"project-[A-Za-z0-9_-]+", project):
            parser.error("Invalid project name.")
        folder = workspace / project
        if workspace.resolve() != workspace or folder.resolve() != folder:
            parser.error("Redirected directory.")
        for name in ("main.py", "test_main.py"):
            path = folder / name
            if path.resolve() != path or not path.is_file() or path.stat().st_size > 100000:
                parser.error("Invalid source file.")
            print("\n--- " + name + " ---\n" + path.read_text(encoding="utf-8"))
        print("WARNING: Tests execute with your account permissions, not in a sandbox.")
        if input("Type YES only after reviewing both files: ") != "YES":
            return 2
        result = subprocess.run([sys.executable, str(ROOT / "scripts/test_project.py"),
                                 project, "--reviewed"], cwd=ROOT)
        if result.returncode == 0:
            print("Test runner returned success. Inspect its report; coverage is not guaranteed.")
            return 0
        if attempt == args.rounds:
            break
        reports = sorted(folder.glob("TEST-REPORT-*.txt"), key=lambda p: p.stat().st_mtime_ns)
        if not reports:
            print("No test report found; stopping.")
            return 1
        print("Latest report:", reports[-1].name)
        issue = ("Use the actual test report to diagnose the failure. Revise only " + args.file +
                 ". Preserve existing valid tests and their execution. Do not remove assertions merely to pass. "
                 "If fixing tests, check expected behavior against main.py.")
        result = subprocess.run([sys.executable, str(ROOT / "scripts/debug_project.py"),
                                 project, "--file", args.file, issue], cwd=ROOT,
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(result.stdout)
        print(result.stderr)
        match = re.search(r"^Revision: (.+)$", result.stdout, re.MULTILINE)
        if result.returncode or not match:
            print("No successful revision; stopping.")
            return 1
        revision = Path(match.group(1).strip())
        if revision.parent.resolve() != workspace or revision.name == project:
            print("Unexpected revision path; stopping.")
            return 1
        project = revision.name
    print("Repair limit reached. Manual diagnosis required.")
    return 1

if __name__ == "__main__":
    sys.exit(main())
