# Free Local AI Agent Team v2

A free, local multi-agent workflow powered by Ollama. A Manager creates assignments, then five specialist agents work independently (with configurable concurrency), and a coordinator combines their reports.

## Six roles
- Manager — delegates work, sets acceptance criteria, and identifies dependencies.
- Researcher — separates evidence from assumptions; does not invent sources.
- Planner — creates a prioritized plan.
- Builder — proposes practical code/configuration and safe steps.
- Tester — creates test cases and checks.
- Reviewer — independently audits correctness, security, and unsupported claims.
- Coordinator — synthesizes all reports (the coordinator is the final synthesis step, not an additional agent).

## Requirements
1. Install Ollama: https://ollama.com/download
2. Download a model once, for example: `ollama pull qwen2.5:3b`
3. Install Python 3.10 or newer.
4. Keep Ollama running.
No paid API key or extra Python package is required. Model download needs internet and disk space; inference uses your PC and electricity.

## Run on Windows

Open PowerShell in the repository folder:

```powershell
python scripts/run_team.py "Plan a small website for my project"
```

For a real, read-only hardware snapshot on Windows:

```powershell
python scripts/run_team.py --pc-diagnostics "Analysiere meinen PC und gib Verbesserungsvorschläge"
```

The optional diagnostics collect only Windows version/build, CPU model/core counts, total RAM, GPU names/adapter memory, and physical disk model/size/interface. They do not collect serial numbers, usernames, installed-app lists, files, passwords, or network identifiers. Review `agent-output/PC-DIAGNOSTICS.json` before sharing the report.

Reports are saved in `agent-output/`, with the combined result at `agent-output/TEAM-REPORT.md`.

## Performance controls
The five specialists run concurrently with a default limit of three requests at once. If your PC slows down, reduce concurrency:

```powershell
python scripts/run_team.py --max-workers 1 "Your task"
```

Use another installed model:

```powershell
ollama list
$env:OLLAMA_MODEL="your-model-name"
python scripts/run_team.py "Your task"
```

Set `OLLAMA_URL` if your local server uses a different address (default `http://localhost:11434`).

## Limitations and safety
- Local models can make mistakes. The Reviewer and Tester reduce risk but do not guarantee correctness.
- The local Researcher has no automatic web access and must not invent citations.
- Hardware diagnostics are an inventory snapshot, not a benchmark or full health/security audit.
- Agents produce reports and proposed code only. They do not automatically change Windows settings, edit arbitrary projects, push commits, deploy, or access external accounts.
- Review recommendations before applying them. Never put passwords, API keys, or sensitive personal information in prompts.
