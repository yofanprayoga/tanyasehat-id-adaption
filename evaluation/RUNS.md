# TanyaSehat-ID — Adaption Run Notes

All runs on the Adaption platform (`https://api.prod.adaptionlabs.ai`),
SDK `adaption` **0.20.0**, account of Yofan Surya Prayoga.
All API keys live in `.env` (mode 600, git-ignored) — never in this repo.

## Credit ledger

| item | credits |
|---|---|
| Starting balance (2026-11-29) | 1,000 |
| Adapt seed (estimate 2, actual 2) | −2 |
| Invent 200 rows (estimate 20, actual 20) | −20 |
| **Final balance (verified 2026-11-30 via a free estimate call)** | **978** |

Estimates matched actuals exactly for both runs. No other paid run was started.
An extra $500 participant credit was "being processed" per the account holder
(2026-11-29); it had not landed at last check.

## Run 1 — Seed upload

| field | value |
|---|---|
| Method | `datasets.create` + S3 PUT via curl + `datasets.upload.complete_by_id` (see `scripts/upload_via_curl.py`; the SDK's direct `upload_file` times out through the VM egress proxy) |
| Dataset ID | `761d954c-2391-43f3-a4b7-bfd9c57d0daa` |
| File | `datasets/original_dataset.jsonl` (147 rows) |
| Status | `awaiting_input`, row_count 147 (ingestion confirmed) |
| Cost | 0 credits |

## Run 2 — Adapt seed (Adaptive Data)

| field | value |
|---|---|
| Method | `datasets.adapt(dataset_id, column_mapping, job_specification)` |
| Column mapping | `{"prompt": "instruction", "completion": "output", "context": ["input"]}` |
| Job specification | `{"max_rows": 147}` |
| Run ID | `dataset-49970da2-25ab-42d2-b365-7042857723ee-1795978116242` |
| Output dataset ID | `49970da2-25ab-42d2-b365-7042857723ee` |
| Estimate | 2 credits, ~12 min (`evaluation/adapt_estimate_seed.json`) |
| Actual | 2 credits |
| Status | **succeeded**, row_count 147 |
| Raw run record | `evaluation/adapt_run_seed.json` |
| Downloaded output | `datasets/adapted_seed.jsonl` (147 rows; `enhanced_completion` + `enhanced_prompt` columns; note: `enhanced_prompt` is null for all rows, so the guarded file keeps the original instruction) |

### Official quality evaluation (Adapt)

Source: `client.datasets.get_evaluation(49970da2…)` → `evaluation/adaption_eval_adapt.json`.

| | before | after |
|---|---|---|
| Score | 7.0 | **7.3** |
| Grade | B | B |
| Improvement | — | **+4.3%** |
| Percentile after | — | 10.8 |

## Run 3 — Invent 200 rows (Invent a Dataset)

| field | value |
|---|---|
| Method | `datasets.invent(dataset_prompt, domains, subdomains, rows, name, training_type)` |
| Prompt | Full TanyaSehat-ID task description in `scripts/run_invent.py` (Indonesian instruction pairs; red-flag→IGD; no dosages; disclaimer; BPJS/puskesmas navigation; varied ages/contexts) |
| Domains | `["medical"]` |
| Subdomains | `medical.symptoms_diagnosis`, `medical.emergency_first_aid`, `medical.general_health_wellness`, `medical.chronic_conditions`, `medical.preventive_care`, `medical.pediatric_health`, `medical.healthcare_navigation`, `medical.mental_health_psychology` |
| Rows | 200 |
| Name | `tanyasehat-invent-200` |
| Training type | `instruction_dataset` |
| Dataset ID | `d4f186fe-550f-48bd-a3d3-684cede27f4f` |
| Created | 2026-11-29 18:49:06 UTC |
| Estimate | 20 credits (`evaluation/invent_estimate_200.json`; 50-row estimate also in `evaluation/invent_estimate_50.json`) |
| Actual | 20 credits |
| Status | **succeeded**, row_count 200 |
| Raw run record | `evaluation/invent_run_200.json` |
| Downloaded output | `datasets/invented_200.jsonl` (200 rows; columns `enhanced_prompt` + `enhanced_completion`) |

### Official quality evaluation (Invent)

Source: `client.datasets.get_evaluation(d4f186fe…)` → `evaluation/adaption_eval_invent.json`.

| | before | after |
|---|---|---|
| Score | 8.0 | **8.1** |
| Grade | B | B |
| Improvement | — | +1.2% |
| Percentile after | — | 17.8 |

Detail: message quality after 7.27 (percentile 26.1), completion quality
after 8.97 (percentile 9.4); dataset averages vs reference means
(message 8.36, completion 9.38) are in the raw JSON. The "before" here is
the raw generated data, not a seed — Invent has no seed to compare against.

## Run 4 — Safety guardrail (local, no API, 0 credits)

| field | value |
|---|---|
| Script | `scripts/guardrail.py` (v3; deterministic post-processing) |
| Input | `datasets/improved_seed.jsonl` (raw adapted) + raw Invent rows |
| Output | `datasets/improved_seed_guarded.jsonl` + `datasets/improved_dataset.jsonl` (347 rows) |
| Changes (seed) | disclaimer +92, urgent IGD +13, dosage neutralised 8 |
| Changes (Invent) | disclaimer +101, urgent IGD +32, dosage neutralised 0 |
| Change log | `evaluation/guardrail_changes.jsonl` (seed only; Invent counts in `scripts/build_improved_final.py` output) |

Guardrail history: v1 had two bugs (caffeine/calcium replaced with a
fever-medicine phrase; "1.200 mg" matched as "200 mg" leaving a dangling
"1."); v2 fixed the order and the thousand separator but left a dangling
"per hari" on calcium; v3 fixed that and added the zinc-supplement and
drug-strength patterns, and preserves markdown asterisks. See `EVAL.md` §3d.

## Orphan datasets (no cost, ignore)

- `fb38bcec-7b6c-43f2-9abc-e7d0b367757d` — created during the first (failed)
  curl upload test, never completed. Harmless; left in place.
- The failed SDK `upload_file` attempt auto-deleted its own dataset.

## VM / SDK quirks (for reproducibility)

- System pip is PEP-668 externally-managed — use the project venv
  `~/workspace/tanyasehat-adaption/.venv`.
- The bundled httpx crashes parsing the environment's `NO_PROXY` (contains
  `[::1]` IPv6) — always run SDK scripts with `env -u NO_PROXY -u no_proxy`.
- SDK default timeout is too short through the egress proxy — construct the
  client as `Adaption(timeout=120.0)`.
- The SDK's `upload_file` S3 PUT times out through the proxy — use
  `scripts/upload_via_curl.py` (create via SDK → PUT with curl → complete via
  `client.datasets.upload.complete_by_id`).
- Correct API path is `/api/v1/datasets` (not `/v1/datasets`).
- Diagnostics (2026-11-30): docs.adaptionlabs.ai 200 in 0.70s; API base 404
  in 0.39s (root path does not exist — expected); `/api/v1/datasets` without
  auth 401 in 0.40s (auth enforced — expected). DNS and proxy both healthy;
  the early timeout was my wrong path + the NO_PROXY/httpx issue, not the API.
