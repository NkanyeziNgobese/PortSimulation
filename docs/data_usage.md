# Data Usage and Provenance Notes

This repo includes processed datasets and benchmark notes. Raw source reports live under `platform/port-ops-intelligence-platform/data/_backup/` in this workspace and are not part of the repo.

## Included data

- `platform/port-ops-intelligence-platform/data/processed/unit_volume/*` (processed unit volume outputs + ingestion logs).
- `platform/port-ops-intelligence-platform/data/processed/port_terminals_kpis/*` (extracted KPI tables + ingestion logs).
- `platform/port-ops-intelligence-platform/data/benchmarks/port_efficiency_benchmarks.md` (benchmark ranges).

## Expected raw inputs (not committed)

| Ingestion config | Expected path | Actual path in this workspace |
| --- | --- | --- |
| `platform/port-ops-intelligence-platform/src/ingestion/batch/config_unit_volume.yml` | `platform/port-ops-intelligence-platform/data/reports/unit_volume_reports/` | `platform/port-ops-intelligence-platform/data/_backup/data_reports/unit_volume_reports/` |
| `platform/port-ops-intelligence-platform/src/ingestion/batch/ingest_port_terminals_kpis.py` | `platform/port-ops-intelligence-platform/data/reports/annual_results/<year>/annual/` | `platform/port-ops-intelligence-platform/data/_backup/data_reports/annual_results/<year>/annual/` |

## Licensing and provenance caution

- The raw reports under `platform/port-ops-intelligence-platform/data/_backup/` may have licensing restrictions. Do not redistribute them unless you have explicit permission.
- If you move or copy raw reports into `platform/port-ops-intelligence-platform/data/reports/`, update the ingestion configs and document the source.
