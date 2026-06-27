"""Command-line interface for the Gmail agent."""

from __future__ import annotations

import argparse
import logging
import sys

from .config import load_settings
from .factory import build_agent


def _configure_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def _cmd_run(args: argparse.Namespace) -> int:
    settings = load_settings()
    if args.mock:
        settings.mode = "mock"
    if args.max is not None:
        settings.max_results = args.max
    agent = build_agent(settings, dry_run=args.dry_run)
    if args.once:
        agent.run_once(max_results=settings.max_results)
    else:
        agent.run_forever(max_results=settings.max_results, interval=settings.poll_interval)
    return 0


def _cmd_auth(args: argparse.Namespace) -> int:
    settings = load_settings()
    settings.mode = "real"
    from .gmail.real import RealGmailClient

    RealGmailClient(settings.credentials_file, settings.token_file)
    print(f"Authenticated. Token stored at {settings.token_file}.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gmail-agent",
        description="Autonomous Gmail agent: reviews email, acts, and notifies you.",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="enable debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="review the inbox and take actions")
    run.add_argument("--once", action="store_true", help="run a single pass and exit")
    run.add_argument("--dry-run", action="store_true", help="decide actions but do not apply them")
    run.add_argument("--mock", action="store_true", help="force offline mock mode")
    run.add_argument("--max", type=int, default=None, help="max emails to process")
    run.set_defaults(func=_cmd_run)

    auth = sub.add_parser("auth", help="run the one-time Gmail OAuth flow")
    auth.set_defaults(func=_cmd_auth)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _configure_logging(args.verbose)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
