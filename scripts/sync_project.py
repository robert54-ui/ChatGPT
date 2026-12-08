"""Export selected reviewed project files to the shared workspace."""
import argparse
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent / "AI-Agent-Workspace"
REMOTE = "https://github.com/robert54-ui/AI-Agent-Workspace.git"
FILES = ("main.py", "test_main.py", "README.md")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    args = parser.parse_args()
    name = args.project
    if not name.startswith("project-") or not all(c.isascii() and (c.isalnum() or c in "-_") for c in name):
        raise SystemExit("Invalid project name")
    source = ROOT / "workspace" / name
    if source.resolve() != source or DEST.resolve() != DEST:
        raise SystemExit("Redirected directory refused")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(DEST), *args], text=True).strip()
    if git("remote", "get-url", "origin") != REMOTE:
        raise SystemExit("Unexpected destination repository")
    if git("status", "--porcelain"):
        raise SystemExit("Workspace has uncommitted changes")
    for filename in FILES:
        path = source / filename
        if not path.is_file() or path.resolve() != path or path.stat().st_size > 100000:
            raise SystemExit("Invalid source: " + filename)
        print("\n--- " + filename + " ---\n" + path.read_text(encoding="utf-8"))
    print("\nReview all contents for secrets and personal information.")
    if input("Upload these three files to GitHub? Type YES: ") != "YES":
        return
    git("pull", "--ff-only")
    target = DEST / name
    if target.resolve() != target:
        raise SystemExit("Redirected target refused")
    target.mkdir(exist_ok=True)
    paths = []
    for filename in FILES:
        path = target / filename
        if path.resolve() != path:
            raise SystemExit("Redirected file refused")
        shutil.copyfile(source / filename, path)
        paths.append(name + "/" + filename)
    git("add", "--", *paths)
    if git("diff", "--cached", "--name-only"):
        git("commit", "-m", "Export reviewed " + name, "--", *paths)
    git("push", "origin", "HEAD")
    print("Project exported.")

if __name__ == "__main__":
    main()
