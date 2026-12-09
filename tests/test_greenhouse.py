from __future__ import annotations

import json
from pathlib import Path
import unittest

from careersignal.sources.greenhouse import GreenhouseSource


FIXTURE = Path(__file__).parent / "fixtures" / "greenhouse_jobs.json"


class GreenhouseSourceTests(unittest.TestCase):
    def test_maps_provider_payload_to_canonical_contract(self) -> None:
        payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
        source = GreenhouseSource("example", "Example Company")

        jobs = source.normalize(payload)

        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job.job_key, "greenhouse:example:12345")
        self.assertEqual(job.title, "Data Engineer")
        self.assertEqual(job.department, "Data")
        self.assertEqual(job.categories, ("Berlin",))
        self.assertEqual(job.description_text, "Build reliable\ndata pipelines\n.")
        self.assertEqual(job.raw_payload["id"], 12345)


if __name__ == "__main__":
    unittest.main()

