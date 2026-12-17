# CareerSignal

CareerSignal collects jobs from public applicant-tracking-system APIs and
normalizes every provider response into one shared contract. Downstream dbt
models and analytics should depend on the canonical records, not on a
provider's raw response shape.

## The contributor workflow

Each API ingestion contribution must do the following:

1. Fetch the provider response without embedding credentials in code.
2. Save the unmodified response under `data/raw/<provider>/` for replay and
   debugging.
3. Map each valid job to the canonical contract in
   `contracts/job.v1.schema.json`.
4. Validate before writing to `data/canonical/jobs.ndjson`.
5. Add fixture-based tests for the mapping and required fields.

The included Greenhouse adapter is the reference implementation. A new source
should implement the same `JobSource` protocol and return `CanonicalJob`
objects.

## Canonical job contract (v1)

The minimum required fields are:

| Field | Meaning |
|---|---|
| `contract_version` | Version of this shared schema (`1.0`) |
| `job_key` | Stable cross-run key in the form `provider:company:source_job_id` |
| `source` | API/provider name, such as `greenhouse` or `lever` |
| `source_job_id` | Job identifier supplied by the source |
| `company_id` | Stable, lowercase company identifier used in the API URL |
| `company_name` | Human-readable company name |
| `title` | Job title |
| `location` | Display location, or `Not specified` |
| `job_url` | Public job detail/application URL |
| `description_text` | Plain-text job description |
| `ingested_at` | UTC timestamp when CareerSignal fetched the record |

Optional fields remain present as `null` or empty lists so that every source
produces the same shape. See the JSON Schema for types and constraints.

## Run the reference ingestion

Greenhouse exposes public board data using a board token (normally the
lowercase company slug in its job-board URL):

```bash
python3 -m careersignal.cli greenhouse \
  --company-id examplecompany \
  --company-name "Example Company"
```

By default this writes the raw response to `data/raw/greenhouse/` and valid
canonical records to `data/canonical/jobs.ndjson`. Invalid records are written
to `data/quarantine/jobs.ndjson` with an error reason instead of stopping the
entire batch.

Run the tests with:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Adding another provider

Create an adapter in `src/careersignal/sources/`, keep provider-specific field
names inside that adapter, and use `CanonicalJob.create(...)` to construct the
shared output. Do not add provider-specific columns to the contract without a
contract review and version change.

