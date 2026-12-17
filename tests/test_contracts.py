from __future__ import annotations

import unittest

from careersignal.contracts import CanonicalJob, ContractError


class CanonicalJobTests(unittest.TestCase):
    def test_builds_stable_key_and_normalizes_values(self) -> None:
        job = CanonicalJob.create(
            source="Greenhouse",
            source_job_id=123,
            company_id="Example-Co",
            company_name="Example Co",
            title="Data Engineer",
            location="Berlin",
            job_url="https://example.com/jobs/123",
            workplace_type="REMOTE",
            ingested_at="2026-12-09T10:00:00+00:00",
        )

        self.assertEqual(job.job_key, "greenhouse:example-co:123")
        self.assertEqual(job.workplace_type, "remote")
        self.assertEqual(job.contract_version, "1.0")

    def test_rejects_missing_title(self) -> None:
        with self.assertRaisesRegex(ContractError, "title is required"):
            CanonicalJob.create(
                source="greenhouse",
                source_job_id="123",
                company_id="example",
                company_name="Example",
                title="",
                location="Berlin",
                job_url="https://example.com/jobs/123",
            )


if __name__ == "__main__":
    unittest.main()

