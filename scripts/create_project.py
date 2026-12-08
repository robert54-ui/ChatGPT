"""Generate reviewable Python project drafts locally, without executing them."""
import argparse
import json
import pathlib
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
    allowed = {"main.py", "test_main.py", "README.md"}
    for attempt in range(1, 4):
        print(f"Generating project (attempt {attempt}/3)...", flush=True)
        req = urllib.request.Request("http://localhost:11434/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=900) as response:
            result = json.load(response)
        try:
            files = json.loads(result["message"]["content"])["files"]
            if not isinstance(files, dict) or set(files) != allowed:
                raise ValueError("Expected exactly main.py, test_main.py and README.md")
            for name, content in files.items():
                if not isinstance(content, str) or not content.strip() or len(content) > 100000:
                    raise ValueError("Invalid file content")
                if name.endswith(".py"):
                    compile(content, name, "exec")
            break
        except (SyntaxError, ValueError, KeyError, TypeError) as exc:
            print(f"Validation failed: {exc}")
            if attempt == 3:
                raise SystemExit("No valid project generated after three attempts. No files written.")
            payload["messages"] = [{"role": "user", "content": prompt +
                "\nPrevious attempt failed validation: " + str(exc)[:500] +
                "\nGenerate all three files again. Use short single-line print statements, "
                "avoid multiline string literals, and encode newlines correctly in JSON."}]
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
