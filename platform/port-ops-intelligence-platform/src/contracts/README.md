# Event Contracts

This folder documents source event schemas used by ingestion and validation.

Conventions:
- Every event includes event_time and ingest_time (ISO-8601 UTC).
- Use source_event_id for idempotency.
- Corrections should reference correction_of (source_event_id) when applicable.

See:
- ais_event.md
- tos_event.md
