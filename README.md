# Open Requirements Verification

Open Requirements Verification is an open-source implementation of an ARC-V style workflow for regulated software teams. It combines:

- ESRA-style requirement quality analysis.
- AC2-style requirement-to-code coverage verification.
- PA-style adoption, defect, and trend metrics.
- Canadian banking policy checks for OSFI, privacy, consumer-protection, AML, and payment-risk expectations.
- Audit-friendly JSON reports with hashes, evidence, risk findings, and deterministic scoring.

The project is local-first and dependency-free by default. Optional LLM support is provider-neutral and disabled unless explicitly configured.

## Quick Start

```powershell
$env:PYTHONPATH="src"
python -m unittest discover -s tests
python -m requirements_verification.cli analyze --requirements examples/requirements.json --source examples/sample_app.py --format summary
python -m requirements_verification.cli analyze --requirements examples/requirements.json --source examples/sample_app.py --output report.json
python -m requirements_verification.cli eval evals/canada_bank_mvp.json
```

After installation:

```powershell
pip install -e .
reqverify analyze --requirements examples/requirements.json --source examples/sample_app.py --format summary
reqverify eval evals/canada_bank_mvp.json
reqverify serve --host 127.0.0.1 --port 8765
```

Trend metrics compare two reports:

```powershell
reqverify analyze --requirements examples/requirements.json --source examples/sample_app.py --previous-report previous-report.json --output current-report.json
reqverify metrics current-report.json
```

## Input Format

Canonical JSON:

```json
{
  "requirements": [
    {
      "id": "REQ-001",
      "title": "Require MFA for high-risk payments",
      "description": "Customers must complete multi-factor authentication before sending an Interac e-Transfer above the configured risk threshold.",
      "acceptance_criteria": [
        "Challenge is required when payment risk score is high.",
        "Authentication decisions are logged with correlation ID."
      ],
      "priority": "high",
      "metadata": {
        "system": "payments",
        "regulatory_domain": ["osfi_b13", "privacy"]
      }
    }
  ]
}
```

CSV and Markdown are also supported for ingestion. JSON is recommended for audit use.

Jira issue exports are supported when the JSON contains an `issues` array with Jira-style `key` and `fields.summary` / `fields.description` values.

## Canadian Banking Baseline

The built-in `canada_bank` policy pack is a practical engineering baseline. It is not legal advice. It covers implementation evidence commonly needed around:

- OSFI B-13 technology and cyber risk management.
- OSFI B-10 third-party risk management.
- PIPEDA privacy principles.
- FCAC complaint-handling expectations for banks.
- FINTRAC AML/KYC considerations.
- PCI DSS-style payment card handling controls.
- Operational resilience and auditability.

Teams should map the findings to their own control library, risk appetite, and legal/compliance review process before production use.

## Optional LLM Use

LLM calls are never required for the deterministic checks. If enabled, configure an OpenAI-compatible endpoint with environment variables:

```powershell
$env:REQV_LLM_ENDPOINT="https://your-private-endpoint.example/v1/chat/completions"
$env:REQV_LLM_API_KEY="..."
$env:REQV_LLM_MODEL="your-model"
```

Prompts are redacted before sending. For Canadian banks, use private networking, data-residency controls, logging controls, and vendor risk approval before enabling external inference.

## API Server

```powershell
reqverify serve --host 127.0.0.1 --port 8765
```

Endpoints:

- `GET /health`
- `POST /analyze`

Example request:

```json
{
  "requirements": [
    {
      "id": "REQ-001",
      "title": "Complaint acknowledgement",
      "description": "The bank must acknowledge customer complaints within 14 calendar days.",
      "acceptance_criteria": ["Acknowledgement timestamp is stored in the complaint case history."]
    }
  ],
  "sources": [
    {"path": "complaints.py", "content": "# REQ-001\nstore_acknowledgement_timestamp()"}
  ]
}
```

## Report Contract

Reports include:

- `metadata`: run ID, UTC timestamp, analyzer version, policy pack, and source hashes.
- `summary`: requirement count, finding counts, quality score, coverage score, and pass/fail.
- `requirements`: per-requirement quality, coverage, evidence, and findings.
- `policy_findings`: pack-level findings such as missing required control coverage.
- `performance_assessment`: PA-style adoption rates, open finding counts, high-risk requirements, and optional trend deltas against a previous report.

## Evals

Eval suites live under `evals/` and encode expected pass/fail behavior for the open-source MVP. They cover happy-path Canadian banking requirements, missing MFA evidence, privacy leakage, missing source coverage, and policy-pack gates.

## Design Notes

This version intentionally keeps the core deterministic, inspectable, and portable. LLMs can improve phrasing critique and semantic matching, but the baseline output should remain reproducible for audit review.
