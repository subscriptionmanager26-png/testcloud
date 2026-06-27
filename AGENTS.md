# AGENTS.md

## Project overview

`gmail-agent` is an autonomous Gmail agent (Python package under `src/gmail_agent/`). For
each unread email it **reviews** (categorize + prioritize + summarize), **acts** (label,
star, archive, mark read, draft reply), and **notifies** (console table, `digest.md`,
optional Slack). Entry point: the `gmail-agent` console script (`gmail_agent.cli:main`).

Key seams (all swappable via `factory.py` based on `config.Settings`):
- Gmail: `gmail/mock.py` (offline fixtures) vs `gmail/real.py` (Gmail API).
- Reasoning: `reasoning/rules.py` (deterministic, default) vs `reasoning/llm.py` (OpenAI-compatible).

## Cursor Cloud specific instructions

- The dev environment uses a virtualenv at `.venv`. Activate it before running anything:
  `source .venv/bin/activate`. The update script (re)creates `.venv` and installs the
  package editable with dev extras.
- The app runs **fully offline by default** — no Gmail/LLM/Slack credentials are needed.
  Use `gmail-agent run --once --mock` for a self-contained end-to-end run against
  `fixtures/sample_emails.json`. This is the fastest way to verify the pipeline works.
- Lint/test/run commands are documented in `README.md` (`ruff check .`, `pytest`,
  `gmail-agent run ...`). The `--dry-run` flag decides actions without mutating the inbox.
- Secrets are read from the environment / `.env` (see `.env.example`); none are committed.
  `GMAIL_AGENT_MODE=real` requires a `credentials.json` (Google OAuth *Desktop app* client)
  and a one-time `gmail-agent auth` browser flow, which cannot complete headlessly in CI.
- Reasoning is provider-agnostic via `GMAIL_AGENT_LLM_PROVIDER` (`auto`/`openai`/`ollama`/
  `none`); see `config.py` `_PROVIDER_DEFAULTS`. `ollama` points at a local model
  (`http://localhost:11434/v1`) and needs **no API key**. Any failure (no key, network,
  bad JSON) degrades to the rule-based reasoner, so a missing/declined LLM is never a
  hard failure. To test the LLM path without a real provider, point `LLM_BASE_URL` at a
  local OpenAI-compatible stub (see `tests/test_llm.py`).
- Heavy Google imports in `gmail/real.py` are intentionally lazy so the package, mock mode,
  and tests work without invoking the OAuth stack.
- **Continuous operation is idempotent.** `gmail-agent run` (no `--once`) loops every
  `GMAIL_AGENT_POLL_INTERVAL`s. A `StateStore` (`state.py`, persisted to
  `GMAIL_AGENT_STATE_FILE`) records handled message IDs so the agent never re-acts on the
  same email across cycles or restarts. `--dry-run` deliberately does NOT persist state.
- Sample fixtures ship as **package data** (`src/gmail_agent/fixtures/`, declared in
  `pyproject.toml` `[tool.setuptools.package-data]`). Do not move them back to a top-level
  `fixtures/` dir — that breaks `MockGmailClient` in installed (non-editable) environments
  such as the Docker image. Override the fixture inbox with `GMAIL_AGENT_FIXTURE_FILE`.
- Deployment for always-on use lives in `Dockerfile`, `docker-compose.yml`, and `deploy/`
  (systemd unit, cloud-init, scheduled GitHub Actions); see `deploy/README.md`. For headless
  hosts, inject Gmail creds via `GMAIL_CREDENTIALS_JSON` / `GMAIL_TOKEN_JSON` env vars (raw
  or base64 JSON); the one-time `gmail-agent auth` browser flow must be done elsewhere first.
- To exercise the container path in this VM, Docker must be installed and `dockerd` started
  manually (it is not part of the dependency update script). Docker 29 here requires
  `/etc/docker/daemon.json` with `storage-driver: fuse-overlayfs` and
  `features.containerd-snapshotter: false`, plus `iptables-legacy`.
