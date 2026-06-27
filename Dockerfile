FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install the package (sample fixtures ship as package data for offline mock mode).
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install .

# Persisted state (processed-email history, digest) lives here; mount a volume.
ENV GMAIL_AGENT_STATE_FILE=/data/state.json \
    GMAIL_AGENT_DIGEST_FILE=/data/digest.md
RUN mkdir -p /data
VOLUME ["/data"]

# Default to the continuous loop. Override CMD for one-shot runs.
ENTRYPOINT ["gmail-agent"]
CMD ["run"]
