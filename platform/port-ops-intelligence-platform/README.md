# Port Ops Intelligence Platform (Phase 1)

This platform ingests operational port events (AIS, TOS, gate, berth, yard) and produces trusted KPI tables for analytics and downstream consumers. The simulation stack remains a downstream consumer (Phase 3) and should only read curated Gold outputs.

## Data layers (Bronze / Silver / Gold)
- Bronze: Raw, append-only event landing zone. Minimal parsing, source-native fields, immutable storage.
- Silver: Cleaned and standardized events. Deduped, normalized timestamps, reconciled keys.
- Gold: Curated KPI tables and aggregates ready for reporting, ML features, and simulation inputs.

## Event time vs ingest time
- event_time: When the event actually happened in the source system.
- ingest_time: When the event was received and persisted by the platform.

We keep both fields on every record to support late data, corrections, and replays.

## Late data and corrections
- Late-arriving events are accepted into Bronze/Silver and backfilled into Gold.
- Corrections are modeled as new records with explicit linkage (for example, correction_of or is_correction).
- Auditability is preserved by keeping immutable raw records and tracking validity windows in Silver/Gold.

## Stability delay (3 hours)
Gold KPIs are published only after the watermark has passed event_time + 3 hours. This reduces churn from late data and provides consistent metrics for consumers.

## Layout
- docs/: Architecture notes and system diagrams.
- infra/: Compose and environment templates.
- src/ingestion/: Streaming + batch ingestion components.
- src/warehouse/: dbt and warehouse modeling (placeholder).
- src/contracts/: Event schema documentation.
- data/: Sample events, raw reports, processed outputs.
- notebooks/: Analysis notebooks (placeholder).
- tests/: Platform tests (placeholder).
