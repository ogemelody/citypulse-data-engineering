from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from careersignal.pipeline import run_ingestion
from careersignal.sources.greenhouse import GreenhouseSource


class StubGreenhouseSource(GreenhouseSource):
    def fetch(self) -> dict:
        return {
            "jobs": [
                {
                    "id": 1,
                    "title": "Analytics Engineer",
                    "location": {"name": "Remote"},
                    "absolute_url": "https://example.com/jobs/1",
                    "content": "<p>Model data.</p>",
                },
                {
                    "id": 2,
                    "title": "",
                    "location": {"name": "Remote"},
                    "absolute_url": "https://example.com/jobs/2",
                },
            ]
        }


class PipelineTests(unittest.TestCase):
    def test_lands_raw_accepts_valid_and_quarantines_invalid_rows(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            summary = run_ingestion(StubGreenhouseSource("example", "Example"), root)

            self.assertEqual(summary.received, 2)
            self.assertEqual(summary.accepted, 1)
            self.assertEqual(summary.quarantined, 1)
            self.assertTrue(summary.raw_path.exists())

            canonical = [
                json.loads(line)
                for line in summary.canonical_path.read_text(encoding="utf-8").splitlines()
            ]
            quarantine_path = root / "quarantine" / "jobs.ndjson"
            quarantined = [
                json.loads(line)
                for line in quarantine_path.read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(canonical[0]["source_job_id"], "1")
            self.assertIn("title is required", quarantined[0]["error"])

            # Replaying the same source record updates by job_key instead of
            # creating a duplicate canonical job.
            run_ingestion(StubGreenhouseSource("example", "Example"), root)
            replayed = summary.canonical_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(replayed), 1)


if __name__ == "__main__":
    unittest.main()
