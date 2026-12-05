# Free Local AI Agent Team

A five-part AI team that runs entirely on your own computer with Ollama and a local model. Four specialist agents work concurrently; a coordinator then uses the same local model to synthesize their results.

## Agents
- Researcher — gathers facts and separates evidence from assumptions.
- Planner — breaks the task into work packages and acceptance criteria.
- Builder — proposes a concrete implementation.
- Reviewer — independently checks quality, security, and risks.
- Coordinator — combines the four reports into a final answer.

## Requirements (no paid API)
1. Install Ollama: https://ollama.com/download
2. Download a model once, for example:
   ```powershell
   ollama pull qwen2.5:3b
   ```
3. Install Python 3.10 or newer.
4. Keep Ollama running.

No OpenAI API key, paid API, subscription, or extra Python package is required. Downloading a model requires internet and disk space; inference uses your own computer and electricity.

## Run on Windows

Open PowerShell in the folder where you cloned this repository and run:

```powershell
python scripts/run_team.py "Research and plan a small website for my project"
```

All four specialist agents are launched concurrently against your local Ollama server. After they finish, the coordinator creates:

```
agent-output/TEAM-REPORT.md
```

Individual reports are saved in `agent-output/` too.

## Use another installed model

The default model is `qwen2.5:3b`. To see your installed models:

```powershell
ollama list
```

To select another installed model:

```powershell
$env:OLLAMA_MODEL="your-model-name"
python scripts/run_team.py "Your task here"
```

If your Ollama server uses a different local address, set `OLLAMA_URL` (default: `http://localhost:11434`).

## Cost, performance, and safety
- No per-request API charge; the model runs locally.
- Your computer must remain on and Ollama must be running.
- Four concurrent requests can use significant RAM/VRAM. If your PC struggles, use a smaller model.
- Local models can be less capable than larger hosted models.
- The agents produce reports and suggestions; they do not automatically edit files, push commits, deploy, or access external accounts.
- Never put passwords, API keys, or sensitive personal information in task prompts.
