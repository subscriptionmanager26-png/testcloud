# Deploying the agent to run continuously in the cloud

The agent is a long-running loop (`gmail-agent run`) that polls your inbox every
`GMAIL_AGENT_POLL_INTERVAL` seconds (default 60) and is **idempotent** — it persists a
record of handled emails (`GMAIL_AGENT_STATE_FILE`) so it never re-acts on the same
message across cycles or restarts. Pick one of the deployment options below.

## Prerequisites (real Gmail)

1. Create Gmail OAuth credentials (Google Cloud → Gmail API → OAuth client, *Desktop app*),
   download as `credentials.json`.
2. Authenticate once on any machine with a browser to mint a refresh token:

   ```bash
   gmail-agent auth     # writes token.json (auto-refreshes thereafter — headless-safe)
   ```

3. Ship `credentials.json` + `token.json` to the deployment (file mount, or as the
   `GMAIL_CREDENTIALS_JSON` / `GMAIL_TOKEN_JSON` env vars — raw or base64 JSON).

## Option A — Always-on VM with Docker Compose (recommended)

Runs forever, restarts on crash, survives reboots.

```bash
# on the VM, in the repo:
mkdir -p secrets && cp /path/to/credentials.json secrets/ && cp /path/to/token.json secrets/
cp .env.example .env   # set GMAIL_AGENT_MODE=real, credentials paths, model provider
docker compose up -d --build
docker compose logs -f gmail-agent
```

Add a local model (no external API) with the bundled profile:

```bash
docker compose --profile local-llm up -d
docker compose exec ollama ollama pull llama3.1   # one-time model download
```

To create the VM from scratch, use `deploy/cloud-init.yaml` as the instance's user-data.

## Option B — systemd service on a VM (no Docker)

Install the repo at `/opt/gmail-agent` with a venv, then:

```bash
sudo cp deploy/systemd/gmail-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now gmail-agent
journalctl -u gmail-agent -f
```

See the header of `deploy/systemd/gmail-agent.service` for details.

## Option C — Scheduled GitHub Actions (zero servers)

`.github/workflows/agent.yml` runs `gmail-agent run --once` every 5 minutes (GitHub's
minimum cron granularity) and caches `state.json` between runs for idempotency. Add repo
secrets `GMAIL_CREDENTIALS_JSON`, `GMAIL_TOKEN_JSON`, and optionally `LLM_API_KEY` /
`SLACK_WEBHOOK_URL`. Best for ~5-minute cadence without managing infrastructure; use
Option A for true 60-second polling.
