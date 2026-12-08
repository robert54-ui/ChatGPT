"""Share a reviewed test report from the cloned private workspace."""
import argparse
import hashlib
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent / "AI-Agent-Workspace"
REMOTE = "https://github.com/robert54-ui/AI-Agent-Workspace.git"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("report")
    args = parser.parse_args()
    if not re.fullmatch(r"project-[A-Za-z0-9_-]+", args.project):
        parser.error("Invalid project name")
    if not re.fullmatch(r"TEST-REPORT-[A-Za-z0-9_-]+\.txt", args.report):
        parser.error("Invalid report name")
    project = DEST / args.project
    report = project / args.report
    if report.resolve() != report or not report.is_file() or report.stat().st_size > 100000:
        parser.error("Missing, redirected or oversized report")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(DEST), *args], text=True).strip()
    if git("remote", "get-url", "origin") != REMOTE:
        parser.error("Unexpected repository")
    data = report.read_bytes()
    content = data.decode("utf-8")
    for name in ("main.py", "test_main.py"):
        path = project / name
        if path.resolve() != path or not path.is_file():
            parser.error("Invalid source file")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if name + " SHA256: " + digest not in content.splitlines():
            parser.error("Report does not match current source files")
    print(content)
    if input("Review for private information. Share report? Type YES: ") != "YES":
        return
    if report.read_bytes() != data:
        parser.error("Report changed after review")
    relative = args.project + "/" + args.report
    git("add", "--", relative)
    if git("diff", "--cached", "--name-only", "--", relative):
        git("commit", "-m", "Share reviewed test report", "--", relative)
    git("push", "origin", "HEAD")
    print("Report shared.")

if __name__ == "__main__":
    main()
