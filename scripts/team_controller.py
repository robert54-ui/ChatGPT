"""Coordinate project generation, advisory review and reviewed repair."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="+")
    parser.add_argument("--cloud", action="store_true")
    parser.add_argument("--max-workers", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--rounds", type=int, choices=range(1, 4), default=2)
    parser.add_argument("--repair-file", choices=("main.py", "test_main.py"), default="test_main.py")
    args = parser.parse_args()
    env = os.environ.copy()
    env["OLLAMA_MODEL"] = "qwen2.5-coder:7b"
    env["OLLAMA_BUILD_MODEL"] = "qwen2.5-coder:14b"
    env["OLLAMA_REVIEW_MODEL"] = "qwen2.5-coder:14b"
    workspace = ROOT / "workspace"
    if workspace.resolve() != workspace:
        parser.error("Redirected workspace.")
    before = set(workspace.glob("project-*"))
    def run(script, arguments, settings):
        return subprocess.run([sys.executable, str(ROOT / "scripts" / script), *arguments],
                              cwd=ROOT, env=settings).returncode
    print("Stage 1: Plan and generate", flush=True)
    flags = ["--max-workers", str(args.max_workers)]
    if args.cloud:
        flags.append("--cloud")
    if run("run_project.py", flags + [" ".join(args.task)], env):
        return 1
    created = [p for p in set(workspace.glob("project-*")) - before
               if p.is_dir() and p.resolve() == p]
    if len(created) != 1:
        print("Cannot uniquely identify generated project; stopping.")
        return 1
    project = created[0].name
    print("Stage 2: Advisory review of " + project, flush=True)
    if run("review_project.py", [project], env):
        print("Reviewer failed; stopping.")
        return 1
    print("Stage 3: Reviewed tests and bounded repair", flush=True)
    env["OLLAMA_MODEL"] = "qwen2.5-coder:14b"
    return run("repair_project.py", [project, "--rounds", str(args.rounds),
               "--file", args.repair_file], env)

if __name__ == "__main__":
    sys.exit(main())
