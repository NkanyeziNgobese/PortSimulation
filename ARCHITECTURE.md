# Repository Architecture

This repository hosts multiple phases of a larger port optimization program. The boundaries below are intentional and should remain strict.

## 1) Simulation project (current)
- Purpose: Discrete-event simulation and agentic decision loop for congestion analysis.
- Primary code: src/, scripts/, tests/, simulation/, notebooks/, docs/.
- Data usage: consumes curated KPI outputs only (Gold tables) from the data platform.

## 2) Port Ops Intelligence Platform (Phase 1)
- Location: platform/port-ops-intelligence-platform/
- Purpose: ingest port events and compute trusted KPIs (Bronze/Silver/Gold).
- Ownership: ingestion, contracts, warehouse modeling, data quality, and KPI publishing.

## 3) Industrial Telemetry Platform (Phase 2, planned)
- Planned separate platform for high-frequency telemetry (Ares-1 and industrial sensors).
- Will publish standardized telemetry streams and derived features to the Port Ops platform.

## Boundary rules
- No platform logic inside simulation folders.
- No simulation code inside platform folders.
- Integrations happen via published data contracts and Gold outputs, not direct imports.
