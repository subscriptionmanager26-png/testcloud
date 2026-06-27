# Gmail Agent

An autonomous Gmail agent that reviews incoming email, decides what to do with each
message, takes actions on your behalf, and notifies you about the things that matter.

For every unread email in your inbox the agent:

1. **Reviews** it — categorizes it (urgent, finance, meeting, newsletter, personal, …),
   assigns a priority, and writes a one-line summary.
2. **Acts** on it — applies labels, stars/archives/marks-read, or drafts a reply.
3. **Notifies** you — prints a prioritized digest to the console, writes a Markdown
   digest file, and (optionally) posts to Slack.

The agent runs **fully offline out of the box** using bundled fixtures and a
deterministic rule-based reasoner, so you can try it with zero setup. Add Gmail OAuth
credentials to act on a real inbox, and an LLM API key to reason with a model.

## Architecture

```
fetch unread ─▶ reason about each email ─▶ execute actions ─▶ notify
   (Gmail)          (rules or LLM)            (Gmail)        (console/file/Slack)
```

| Component | Mock / default | Real / optional |
|-----------|----------------|-----------------|
| Gmail access | `MockGmailClient` (fixtures) | `RealGmailClient` (Gmail API) |
| Reasoning | `RuleBasedReasoner` | `LLMReasoner` (OpenAI-compatible API) |
| Notifications | console + `digest.md` | + Slack webhook |

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

Run a single offline pass against the sample inbox (no credentials needed):

```bash
gmail-agent run --once --mock
```

Preview decisions without changing anything:

```bash
gmail-agent run --once --mock --dry-run
```

Run continuously, polling every `GMAIL_AGENT_POLL_INTERVAL` seconds (default 60). The loop
is **idempotent** — handled emails are recorded in `GMAIL_AGENT_STATE_FILE` so the agent
never re-acts on the same message across cycles or restarts:

```bash
gmail-agent run
```

## Running it always-on in the cloud

To keep the agent running continuously on a server, use the bundled deployment options:

```bash
docker compose up -d --build      # always-on container (auto-restarts, survives reboots)
docker compose logs -f gmail-agent
```

Other options (systemd service, cloud-init for a fresh VM, scheduled GitHub Actions) and
the full real-Gmail credential flow are documented in [`deploy/README.md`](deploy/README.md).

### Connecting a real Gmail account

1. In the [Google Cloud Console](https://console.cloud.google.com/), create a project,
   enable the **Gmail API**, and create an **OAuth client ID** of type *Desktop app*.
2. Download the client secret JSON as `credentials.json` in the project root.
3. Authenticate once (opens a browser):

   ```bash
   gmail-agent auth
   ```

4. Run against your real inbox:

   ```bash
   GMAIL_AGENT_MODE=real gmail-agent run --once
   ```

### Enabling LLM reasoning

The running agent reasons about each email with whatever model you point it at via
`GMAIL_AGENT_LLM_PROVIDER`. It always falls back to the rule-based reasoner on any error.

**Local model (no API key, no cost, fully private) — recommended:**

```bash
# install Ollama (https://ollama.com), then:
ollama pull llama3.1
GMAIL_AGENT_LLM_PROVIDER=ollama gmail-agent run --once
```

**Hosted model (any OpenAI-compatible API):**

```bash
GMAIL_AGENT_LLM_PROVIDER=openai LLM_API_KEY=sk-... gmail-agent run --once
```

`auto` (the default) uses a hosted model when `LLM_API_KEY`/`OPENAI_API_KEY` is set and
otherwise uses rules. See `.env.example` for all configuration options.

## Development

```bash
pytest        # run tests
ruff check .  # lint
```
