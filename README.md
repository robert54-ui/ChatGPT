# Free Local AI Agent Team

This repository contains four specialist agents that run **in parallel on your own computer** using Ollama and a local open model. The coordinator combines their reports. No OpenAI API key, paid API, subscription, or cloud AI service is needed.

## Team
- Researcher — gathers facts and separates evidence from assumptions.
- Planner — breaks the task into work packages and acceptance criteria.
- Builder — proposes a concrete implementation.
- Reviewer — independently checks quality, security, and risks.
- Coordinator — combines the four reports.

## One-time setup (Windows)

1. Install Ollama from https://ollama.com/download.
2. Open PowerShell and download a model:
   ```powershell
   ollama pull qwen2.5:3b
   ```
3. Make sure Ollama is running.
4. Install Python 3.10 or newer if it is not already installed.

The default model is `qwen2.5:3b`. You can choose another model already installed in Ollama by setting `OLLAMA_MODEL`. Models use disk space and computer memory. Four simultaneous requests may be slower on modest hardware.

## Start the team

Open PowerShell in this repository folder and run:

```powershell
python scripts/run_team.py "Research and plan a small website for my project"
```

Four independent specialist requests are sent concurrently to the local Ollama server. When they finish, the combined report is saved at `agent-output/TEAM-REPORT.md`.

## Cost and limits

- Ollama and the open model download are free to use; there is no per-request API charge.
- Your computer, electricity, internet connection for the initial download, and disk space are still required.
- Local models can be less capable than larger paid cloud models.
- This is not a background cloud service: the computer must be on and Ollama running.
- The agents generate reports only. They do not automatically commit code, deploy, or modify external services.
- Do not give agents passwords, API keys, or sensitive personal information.

## Troubleshooting

- If the server is unavailable, open Ollama and try again.
- If the model is missing, run `ollama pull qwen2.5:3b`.
- To use a different local model: PowerShell `$env:OLLAMA_MODEL="model-name"`, then run the team command again.
