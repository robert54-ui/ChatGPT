#!/usr/bin/env python3
"""Launch four local Ollama agents concurrently, then combine their reports."""
from __future__ import annotations

import concurrent.futures
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ROLES = ("researcher", "planner", "builder", "reviewer")


def run(role: str, task: str) -> tuple[str, int, str]:
    env = os.environ.copy()
    env["AGENT_TASK"] = task
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_agent.py"), role],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
    )
    return role, result.returncode, (result.stdout + result.stderr).strip()


def main() -> int:
    if len(sys.argv) < 2:
        print('Usage: python scripts/run_team.py "Describe your task"', file=sys.stderr)
        return 2

    task = " ".join(sys.argv[1:]).strip()
    if not task:
        print("Please provide a task.", file=sys.stderr)
        return 2

    output_dir = ROOT / "agent-output"
    output_dir.mkdir(exist_ok=True)
    (output_dir / "TASK.txt").write_text(task + "\n", encoding="utf-8")
    print("Starting four specialist agents in parallel using local Ollama...")

    failures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(run, role, task) for role in ROLES]
        for future in concurrent.futures.as_completed(futures):
            role, code, output = future.result()
            print(f"\n--- {role.upper()} ({'OK' if code == 0 else 'FAILED'}) ---")
            if output:
                print(output)
            if code:
                failures.append(role)

    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "merge_reports.py")],
        cwd=ROOT,
        check=False,
    )

    if failures:
        print("Some agents failed: " + ", ".join(failures), file=sys.stderr)
        return 1

    print("\nDone. Open agent-output/TEAM-REPORT.md for the combined report.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
