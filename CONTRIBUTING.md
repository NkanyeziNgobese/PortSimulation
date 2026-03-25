# Contributing

## Repo boundaries
- Simulation code stays in src/, scripts/, tests/, simulation/, notebooks/, and docs/.
- Platform code stays in platform/port-ops-intelligence-platform/.
- Do not place ingestion pipelines, contracts, or warehouse models in simulation folders.

## Data handling
- Raw reports and source extracts belong under platform/port-ops-intelligence-platform/data/.
- Publish curated KPIs to platform Gold outputs and reference them from simulation.

## Changes
- Keep path references relative to repo root when possible.
- Update docs when moving data or pipelines.
