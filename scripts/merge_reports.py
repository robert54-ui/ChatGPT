#!/usr/bin/env python3
"""Combine specialist reports into one coordinator handoff report."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = Path("agent-output")
ORDER = ("researcher", "planner", "builder", "reviewer")


def main() -> int:
    sections = [
        "# AI Agent Team — Combined Report",
        "",
        "The reports below were produced by independent specialist jobs running in parallel.",
        "Review the findings before acting on recommendations or generated code.",
        "",
    ]
    missing = []
    for role in ORDER:
        report = REPORTS / f"{role}.md"
        if report.exists():
            sections.extend([report.read_text(encoding="utf-8").strip(), ""])
        else:
            missing.append(role)

    if missing:
        sections.extend([
            "## Missing reports",
            "",
            "No report was available for: " + ", ".join(missing),
            "",
        ])

    REPORTS.mkdir(parents=True, exist_ok=True)
    destination = REPORTS / "TEAM-REPORT.md"
    destination.write_text("\n".join(sections).rstrip() + "\n", encoding="utf-8")
    print(f"Combined report written to {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
