"""Generate reviewable Python project drafts locally, without executing them."""
import argparse
import ast
import json
import os
import pathlib
import tempfile
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]

def review_files(files):
    main = ast.parse(files["main.py"])
    tests = ast.parse(files["test_main.py"])
    functions = {n.name for n in main.body if isinstance(n, ast.FunctionDef)}
    if not functions:
        raise ValueError("main.py must define importable functions")
    for node in main.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue
        if isinstance(node, ast.If) and ast.unparse(node.test) == "__name__ == '__main__'" and not node.orelse:
            continue
        raise ValueError("Keep executable statements inside functions or the __main__ guard")
    imported = set()
    for node in ast.walk(tests):
        if isinstance(node, ast.ImportFrom) and node.module == "main" and node.level == 0:
            for alias in node.names:
                if alias.name not in functions:
                    raise ValueError("Test imports missing or unsupported function: " + alias.name)
                imported.add(alias.asname or alias.name)
    if not imported:
        raise ValueError("Tests must explicitly import functions from main")
    called = {n.func.id for n in ast.walk(tests)
              if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    if not imported <= called:
        raise ValueError("Tests must call every imported project function")
    if not any(isinstance(n, ast.Assert) for n in ast.walk(tests)):
        raise ValueError("Tests must include assertions")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="+")
    args = parser.parse_args()
    task = " ".join(args.task)
    prompt = ("Generate a small Python project for the task. Return only JSON with a files object "
              "mapping simple filenames to text. Include main.py, test_main.py and README.md. "
              "No shell commands, installation, network access or destructive operations. "
              "Use standard library only. Define importable functions in main.py. "
              "Put interactive code inside a function called under the __main__ guard. "
              "At module level allow only imports, function definitions, docstrings and the main guard. "
              "Tests must explicitly import existing functions from main, call each and include assertions. "
              "Never use wildcard imports. Task: " + task)
    payload = {"model": os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b"), "stream": False,
               "format": {"type": "object", "properties": {"files": {"type": "object",
                   "properties": {name: {"type": "string"} for name in ("main.py", "test_main.py", "README.md")},
                   "required": ["main.py", "test_main.py", "README.md"], "additionalProperties": False}},
                   "required": ["files"], "additionalProperties": False},
               "messages": [{"role": "user", "content": prompt}],
               "options": {"temperature": 0.1, "num_ctx": 8192, "num_predict": 4096}}
    allowed = {"main.py", "test_main.py", "README.md"}
    for attempt in range(1, 5):
        print(f"Generating project (attempt {attempt}/4)...", flush=True)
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
            review_files(files)
            print("Static interface review passed.")
            break
        except (SyntaxError, ValueError, KeyError, TypeError) as exc:
            print(f"Validation failed: {exc}")
            if attempt == 4:
                raise SystemExit("No valid project generated after four attempts. No files written.")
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
    print("Python syntax and limited static interface checks passed. No generated code was executed. Review before running.")

if __name__ == "__main__":
    main()
