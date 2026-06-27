"""A Gmail client backed by the real Gmail API.

Requires OAuth credentials. See README for the one-time setup flow.
The heavy Google imports are done lazily so that the rest of the package
(and the mock client) work without those dependencies present at import time.
"""

from __future__ import annotations

import base64
import binascii
import logging
import os
from email.mime.text import MIMEText
from pathlib import Path

from ..models import Email

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


def _materialize(env_var: str, dest: str) -> None:
    """Write a credentials/token file from an env var for headless cloud deploys.

    The value may be raw JSON or base64-encoded JSON. Existing files are not overwritten.
    """
    value = os.getenv(env_var)
    if not value or Path(dest).exists():
        return
    text = value
    try:
        decoded = base64.b64decode(value, validate=True).decode("utf-8")
        if decoded.lstrip().startswith("{"):
            text = decoded
    except (binascii.Error, UnicodeDecodeError, ValueError):
        pass
    Path(dest).write_text(text, encoding="utf-8")
    logger.info("materialized %s from %s", dest, env_var)


def _build_service(credentials_file: str, token_file: str):
    # Allow secret-based deployment: inject credentials/token via env vars.
    _materialize("GMAIL_CREDENTIALS_JSON", credentials_file)
    _materialize("GMAIL_TOKEN_JSON", token_file)

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if Path(token_file).exists():
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_file, SCOPES)
            creds = flow.run_local_server(port=0)
        Path(token_file).write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds)


def _header(headers: list[dict], name: str) -> str:
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def _decode_body(payload: dict) -> str:
    if payload.get("body", {}).get("data"):
        data = payload["body"]["data"]
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
    for part in payload.get("parts", []) or []:
        if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode(
                "utf-8", errors="replace"
            )
    return ""


class RealGmailClient:
    def __init__(self, credentials_file: str, token_file: str) -> None:
        self._service = _build_service(credentials_file, token_file)
        self._label_cache: dict[str, str] = {}

    def fetch_unread(self, max_results: int = 10) -> list[Email]:
        resp = (
            self._service.users()
            .messages()
            .list(userId="me", q="is:unread in:inbox", maxResults=max_results)
            .execute()
        )
        emails: list[Email] = []
        for msg in resp.get("messages", []):
            full = (
                self._service.users()
                .messages()
                .get(userId="me", id=msg["id"], format="full")
                .execute()
            )
            payload = full.get("payload", {})
            headers = payload.get("headers", [])
            emails.append(
                Email(
                    id=full["id"],
                    thread_id=full.get("threadId", full["id"]),
                    sender=_header(headers, "From"),
                    to=_header(headers, "To"),
                    subject=_header(headers, "Subject"),
                    snippet=full.get("snippet", ""),
                    body=_decode_body(payload),
                    date=_header(headers, "Date"),
                    labels=full.get("labelIds", []),
                )
            )
        return emails

    def _label_id(self, label_name: str) -> str:
        if not self._label_cache:
            existing = self._service.users().labels().list(userId="me").execute()
            for lbl in existing.get("labels", []):
                self._label_cache[lbl["name"]] = lbl["id"]
        if label_name not in self._label_cache:
            created = (
                self._service.users()
                .labels()
                .create(userId="me", body={"name": label_name})
                .execute()
            )
            self._label_cache[label_name] = created["id"]
        return self._label_cache[label_name]

    def _modify(self, email_id: str, add: list[str] | None = None,
                remove: list[str] | None = None) -> None:
        self._service.users().messages().modify(
            userId="me",
            id=email_id,
            body={"addLabelIds": add or [], "removeLabelIds": remove or []},
        ).execute()

    def add_label(self, email_id: str, label_name: str) -> None:
        self._modify(email_id, add=[self._label_id(label_name)])
        logger.info("labelled %s as %s", email_id, label_name)

    def archive(self, email_id: str) -> None:
        self._modify(email_id, remove=["INBOX"])
        logger.info("archived %s", email_id)

    def mark_read(self, email_id: str) -> None:
        self._modify(email_id, remove=["UNREAD"])
        logger.info("marked %s read", email_id)

    def star(self, email_id: str) -> None:
        self._modify(email_id, add=["STARRED"])
        logger.info("starred %s", email_id)

    def create_draft(self, email: Email, body: str) -> None:
        message = MIMEText(body)
        message["To"] = email.sender
        message["Subject"] = f"Re: {email.subject}"
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        self._service.users().drafts().create(
            userId="me",
            body={"message": {"raw": raw, "threadId": email.thread_id}},
        ).execute()
        logger.info("drafted reply to %s", email.id)
