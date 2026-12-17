"""Greenhouse public Job Board API adapter."""

from __future__ import annotations

from html import unescape
from html.parser import HTMLParser
import json
from typing import Any
from urllib.request import Request, urlopen

from careersignal.contracts import CanonicalJob, ContractError


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if text:
            self.parts.append(text)


def html_to_text(value: str | None) -> str:
    parser = _TextExtractor()
    parser.feed(unescape(value or ""))
    return "\n".join(parser.parts)


class GreenhouseSource:
    source_name = "greenhouse"

    def __init__(self, company_id: str, company_name: str, timeout_seconds: int = 30) -> None:
        self.company_id = company_id.strip().lower()
        self.company_name = company_name.strip()
        self.timeout_seconds = timeout_seconds
        if not self.company_id or not self.company_name:
            raise ValueError("company_id and company_name are required")

    @property
    def endpoint(self) -> str:
        return f"https://boards-api.greenhouse.io/v1/boards/{self.company_id}/jobs?content=true"

    def fetch(self) -> dict[str, Any]:
        request = Request(self.endpoint, headers={"User-Agent": "CareerSignal/0.1"})
        with urlopen(request, timeout=self.timeout_seconds) as response:
            payload = json.load(response)
        if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
            raise ValueError("Greenhouse response must contain a jobs list")
        return payload

    def normalize_one(self, job: dict[str, Any], ingested_at: str | None = None) -> CanonicalJob:
        offices = job.get("offices") or []
        departments = job.get("departments") or []
        location = (job.get("location") or {}).get("name") or "Not specified"
        content = job.get("content") or ""

        return CanonicalJob.create(
            source=self.source_name,
            source_job_id=job.get("id"),
            company_id=self.company_id,
            company_name=self.company_name,
            title=job.get("title"),
            location=location,
            job_url=job.get("absolute_url"),
            apply_url=job.get("absolute_url"),
            description_text=html_to_text(content),
            description_html=content or None,
            updated_at=job.get("updated_at"),
            department=departments[0].get("name") if departments else None,
            categories=[office.get("name") for office in offices if office.get("name")],
            raw_payload=job,
            ingested_at=ingested_at,
        )

    def normalize(self, payload: dict[str, Any]) -> list[CanonicalJob]:
        records: list[CanonicalJob] = []
        for job in payload.get("jobs", []):
            if not isinstance(job, dict):
                raise ContractError("each Greenhouse job must be an object")
            records.append(self.normalize_one(job))
        return records

