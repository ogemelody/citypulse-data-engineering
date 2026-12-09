"""Shared orchestration for raw landing, normalization and quarantine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from careersignal.contracts import ContractError
from careersignal.sources.base import JobSource


@dataclass(frozen=True)
class IngestionSummary:
    source: str
    received: int
    accepted: int
    quarantined: int
    raw_path: Path
    canonical_path: Path


def _append_ndjson(path: Path, records: list[dict[str, Any]]) -> None:
    if not records:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def _upsert_jobs(path: Path, records: list[dict[str, Any]]) -> None:
    """Write one latest record per stable job key, making replay idempotent."""
    existing: dict[str, dict[str, Any]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                existing[record["job_key"]] = record
    for record in records:
        existing[record["job_key"]] = record

    if not existing:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for job_key in sorted(existing):
            file.write(json.dumps(existing[job_key], ensure_ascii=False, sort_keys=True) + "\n")


def run_ingestion(source: JobSource, output_root: Path = Path("data")) -> IngestionSummary:
    started_at = datetime.now(timezone.utc)
    run_id = started_at.strftime("%Y%m%dT%H%M%S%fZ")
    payload = source.fetch()

    raw_path = output_root / "raw" / source.source_name / f"{run_id}.json"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    jobs = payload.get("jobs", [])
    accepted: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []

    # Normalize per row so one malformed job does not discard the whole API batch.
    for position, raw_job in enumerate(jobs):
        try:
            record = source.normalize({"jobs": [raw_job]})[0]
            accepted.append(record.to_dict())
        except (ContractError, KeyError, TypeError, IndexError, ValueError) as error:
            quarantined.append(
                {
                    "source": source.source_name,
                    "run_id": run_id,
                    "position": position,
                    "error": str(error),
                    "raw_payload": raw_job,
                }
            )

    canonical_path = output_root / "canonical" / "jobs.ndjson"
    _upsert_jobs(canonical_path, accepted)
    _append_ndjson(output_root / "quarantine" / "jobs.ndjson", quarantined)

    return IngestionSummary(
        source=source.source_name,
        received=len(jobs),
        accepted=len(accepted),
        quarantined=len(quarantined),
        raw_path=raw_path,
        canonical_path=canonical_path,
    )

