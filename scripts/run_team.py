#!/usr/bin/env python3
"""Run a manager first, then five local specialist agents in parallel."""
from __future__ import annotations

import argparse
import concurrent.futures
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
ROLES = ("researcher", "planner", "builder", "tester", "reviewer")
ALL_ROLES = ("manager",) + ROLES


def run_agent(role: str, task: str, context: str = "") -> tuple[str, int, str]:
    env = os.environ.copy()
    env["AGENT_TASK"] = task
    env["AGENT_CONTEXT"] = context
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_agent.py"), role],
        cwd=ROOT, env=env, text=True, capture_output=True,
    )
    return role, result.returncode, (result.stdout + result.stderr).strip()


def collect_pc_diagnostics() -> tuple[str, str]:
    """Collect a small, read-only Windows hardware snapshot; never collect serials or usernames."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "collect_pc_info.py")],
        cwd=ROOT, text=True, capture_output=True, timeout=45,
    )
    if result.returncode != 0:
        return "", result.stderr.strip() or "PC diagnostics could not be collected."
    return result.stdout.strip(), ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Free local six-agent team powered by Ollama.")
    parser.add_argument("--pc-diagnostics", action="store_true",
                        help="Read basic Windows OS/CPU/RAM/GPU/disk details and share them with agents.")
    parser.add_argument("--max-workers", type=int, default=3,
                        help="Maximum specialist requests at once (default: 3; lower it if your PC is slow).")
    parser.add_argument("task", nargs="+", help="Describe the task for the team.")
    args = parser.parse_args()
    if not 1 <= args.max_workers <= len(ROLES):
        parser.error("--max-workers must be between 1 and 5")

    task = " ".join(args.task).strip()
    out = ROOT / "agent-output"
    out.mkdir(exist_ok=True)
    for role in ALL_ROLES:
        (out / f"{role}.md").unlink(missing_ok=True)
    (out / "TEAM-REPORT.md").unlink(missing_ok=True)
    (out / "TASK.txt").write_text(task + "\n", encoding="utf-8")

    context_parts = []
    if args.pc_diagnostics:
        print("Collecting read-only PC diagnostics...")
        diagnostics, error = collect_pc_diagnostics()
        if diagnostics:
            (out / "PC-DIAGNOSTICS.json").write_text(diagnostics + "\n", encoding="utf-8")
            context_parts.append("VERIFIED LOCAL PC DIAGNOSTICS (read-only snapshot):\n" + diagnostics)
            print("PC diagnostics saved to agent-output/PC-DIAGNOSTICS.json")
        else:
            context_parts.append("PC diagnostics unavailable: " + error)
            print("PC diagnostics unavailable: " + error, file=sys.stderr)
    base_context = "\n\n".join(context_parts)

    print("Starting Manager Agent...")
    role, code, output = run_agent("manager", task, base_context)
    print(f"\n--- MANAGER ({'OK' if code == 0 else 'FAILED'}) ---")
    if output:
        print(output)
    manager_context = base_context
    manager_report = out / "manager.md"
    if manager_report.is_file():
        manager_context += "\n\nMANAGER PLAN FOR SPECIALISTS (treat as planning context, not verified facts):\n"
        manager_context += manager_report.read_text(encoding="utf-8")

    print(f"\nStarting five specialist agents (max {args.max_workers} concurrent requests)...")
    failures = ["manager"] if code else []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.max_workers) as pool:
        futures = [pool.submit(run_agent, specialist, task, manager_context) for specialist in ROLES]
        for future in concurrent.futures.as_completed(futures):
            role, code, output = future.result()
            print(f"\n--- {role.upper()} ({'OK' if code == 0 else 'FAILED'}) ---")
            if output:
                print(output)
            if code:
                failures.append(role)

    merge = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "merge_reports.py")],
        cwd=ROOT, text=True, capture_output=True,
    )
    if merge.stdout:
        print(merge.stdout.strip())
    if merge.stderr:
        print(merge.stderr.strip(), file=sys.stderr)
    if merge.returncode:
        print("Could not create the final report.", file=sys.stderr)
        return merge.returncode
    if failures:
        print("Some agents failed: " + ", ".join(failures), file=sys.stderr)
        return 1
    print("\nDone. Open agent-output/TEAM-REPORT.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
