"""Interface implemented by each job source adapter."""

from __future__ import annotations

from typing import Any, Protocol

from careersignal.contracts import CanonicalJob


class JobSource(Protocol):
    source_name: str

    def fetch(self) -> dict[str, Any]: ...

    def normalize(self, payload: dict[str, Any]) -> list[CanonicalJob]: ...

