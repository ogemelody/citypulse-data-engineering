"""Canonical job contract shared by all source adapters."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

CONTRACT_VERSION = "1.0"
WORKPLACE_TYPES = {"remote", "hybrid", "onsite"}


class ContractError(ValueError):
    """Raised when a source record cannot satisfy the canonical contract."""


def _required(value: object, field_name: str) -> str:
    normalized = str(value).strip() if value is not None else ""
    if not normalized:
        raise ContractError(f"{field_name} is required")
    return normalized


def _http_url(value: object, field_name: str) -> str:
    normalized = _required(value, field_name)
    parsed = urlparse(normalized)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ContractError(f"{field_name} must be an HTTP(S) URL")
    return normalized


@dataclass(frozen=True)
class CanonicalJob:
    """One validated, provider-independent job record."""

    contract_version: str
    job_key: str
    source: str
    source_job_id: str
    company_id: str
    company_name: str
    title: str
    location: str
    job_url: str
    description_text: str
    ingested_at: str
    country_code: str | None = None
    workplace_type: str | None = None
    employment_type: str | None = None
    department: str | None = None
    team: str | None = None
    apply_url: str | None = None
    description_html: str | None = None
    posted_at: str | None = None
    updated_at: str | None = None
    categories: tuple[str, ...] = field(default_factory=tuple)
    raw_payload: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        *,
        source: object,
        source_job_id: object,
        company_id: object,
        company_name: object,
        title: object,
        location: object,
        job_url: object,
        description_text: object = "",
        ingested_at: str | None = None,
        **optional: Any,
    ) -> "CanonicalJob":
        source_value = _required(source, "source").lower()
        source_job_id_value = _required(source_job_id, "source_job_id")
        company_id_value = _required(company_id, "company_id").lower()
        if not all(char.isalnum() or char in "_-" for char in company_id_value):
            raise ContractError("company_id may contain only letters, numbers, _ and -")

        workplace_type = optional.get("workplace_type")
        if workplace_type is not None:
            workplace_type = str(workplace_type).strip().lower() or None
        if workplace_type not in WORKPLACE_TYPES | {None}:
            raise ContractError("workplace_type must be remote, hybrid, onsite or null")

        country_code = optional.get("country_code")
        if country_code is not None:
            country_code = str(country_code).strip().upper() or None
        if country_code is not None and (len(country_code) != 2 or not country_code.isalpha()):
            raise ContractError("country_code must be a two-letter code")

        apply_url = optional.get("apply_url")
        if apply_url:
            apply_url = _http_url(apply_url, "apply_url")

        timestamp = ingested_at or datetime.now(timezone.utc).isoformat()
        job_key = f"{source_value}:{company_id_value}:{source_job_id_value}"

        return cls(
            contract_version=CONTRACT_VERSION,
            job_key=job_key,
            source=source_value,
            source_job_id=source_job_id_value,
            company_id=company_id_value,
            company_name=_required(company_name, "company_name"),
            title=_required(title, "title"),
            location=_required(location or "Not specified", "location"),
            job_url=_http_url(job_url, "job_url"),
            description_text=str(description_text or "").strip(),
            ingested_at=_required(timestamp, "ingested_at"),
            country_code=country_code,
            workplace_type=workplace_type,
            employment_type=optional.get("employment_type"),
            department=optional.get("department"),
            team=optional.get("team"),
            apply_url=apply_url,
            description_html=optional.get("description_html"),
            posted_at=optional.get("posted_at"),
            updated_at=optional.get("updated_at"),
            categories=tuple(sorted(set(optional.get("categories") or ()))),
            raw_payload=dict(optional.get("raw_payload") or {}),
        )

    def to_dict(self) -> dict[str, Any]:
        record = asdict(self)
        record["categories"] = list(self.categories)
        return record

