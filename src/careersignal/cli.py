"""Command-line entry point for API ingestion."""

from __future__ import annotations

import argparse
from pathlib import Path

from careersignal.pipeline import run_ingestion
from careersignal.sources.greenhouse import GreenhouseSource


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ingest jobs into the CareerSignal contract")
    subparsers = parser.add_subparsers(dest="provider", required=True)
    greenhouse = subparsers.add_parser("greenhouse", help="Ingest a public Greenhouse job board")
    greenhouse.add_argument("--company-id", required=True, help="Greenhouse board token/company slug")
    greenhouse.add_argument("--company-name", required=True, help="Company display name")
    greenhouse.add_argument("--output-root", type=Path, default=Path("data"))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    source = GreenhouseSource(args.company_id, args.company_name)
    summary = run_ingestion(source, args.output_root)
    print(
        f"source={summary.source} received={summary.received} "
        f"accepted={summary.accepted} quarantined={summary.quarantined}"
    )


if __name__ == "__main__":
    main()

