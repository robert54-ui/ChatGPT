# Automated AI Agent Team

Four specialist agents run as separate GitHub Actions jobs **in parallel**. A coordinator waits for them and combines their reports into one downloadable artifact.

| Agent | Responsibility |
|---|---|
| Researcher | Facts, sources, assumptions, open questions |
| Planner | Work breakdown, dependencies, acceptance criteria |
| Builder | Concrete implementation proposal |
| Reviewer | Independent quality, security, and risk review |
| Coordinator | Combines all specialist reports |

## One-time setup

1. Open **Settings → Secrets and variables → Actions**.
2. Add an Actions secret named `OPENAI_API_KEY` with an API key from an account authorized to use the OpenAI API.
3. Optionally add an Actions variable named `OPENAI_MODEL`. The default is `gpt-4.1-mini`.
4. Keep Actions permissions restricted. This workflow only needs read access to repository contents.

OpenAI API usage may incur charges. The API key and billing account should be managed by an authorized adult/account owner. Never commit API keys or place them in workflow inputs.

## Run the team

1. Open the **Actions** tab.
2. Select **AI Agent Team** and click **Run workflow**.
3. Enter the task and start the workflow.
4. Wait for the four specialist jobs and coordinator job.
5. Download `ai-agent-team-report` under the run's **Artifacts**.

## Safety and limitations

- Manually triggered; it does not run continuously in the background.
- Agents produce reports and proposals only. They do not edit files, push commits, open PRs, deploy, or take external actions.
- Review generated output; AI results may be incomplete or incorrect.
- Do not submit passwords, API keys, personal data, or confidential material.
- Uses GitHub-hosted runners and the OpenAI API; availability and usage limits apply.
