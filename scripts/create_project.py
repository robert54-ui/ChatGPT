"""Generate reviewable Python project drafts locally, without executing them."""
import argparse
import ast
import json
import pathlib
import re
import tempfile
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="+")
    args = parser.parse_args()
    task = " ".join(args.task)
    prompt = ("Generate a small Python project for the task. Return only JSON with a files object "
              "mapping simple filenames to text. Include main.py, test_main.py and README.md. "
              "No shell commands, installation, network access or destructive operations. "
              "Use standard library only. Task: " + task)
    payload = {"model": "qwen2.5-coder:7b", "stream": False, "format": "json",
               "messages": [{"role": "user", "content": prompt}],
               "options": {"temperature": 0.1, "num_predict": 4096}}
    req = urllib.request.Request("http://localhost:11434/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=900) as response:
        result = json.load(response)
    files = json.loads(result["message"]["content"])["files"]
    allowed = {"main.py", "test_main.py", "README.md"}
    if not isinstance(files, dict) or set(files) != allowed:
        raise ValueError("Expected exactly main.py, test_main.py and README.md")
    for name, content in files.items():
        if not isinstance(content, str) or not content.strip() or len(content) > 100000:
            raise ValueError("Invalid file content")
        if name.endswith(".py"):
            ast.parse(content, filename=name)
    workspace = ROOT / "workspace"
    workspace.mkdir(exist_ok=True)
    if workspace.resolve() != workspace or workspace.is_symlink():
        raise ValueError("Workspace must not redirect outside the repository")
    project = pathlib.Path(tempfile.mkdtemp(prefix="project-", dir=workspace))
    for name, content in files.items():
        with (project / name).open("x", encoding="utf-8") as handle:
            handle.write(content)
    print("Draft created:", project)
    print("Python syntax checked. No generated code was executed. Review before running.")

if __name__ == "__main__":
    main()
