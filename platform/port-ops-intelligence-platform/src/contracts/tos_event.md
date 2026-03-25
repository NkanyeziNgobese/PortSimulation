# TOS Event (placeholder)

Fields (minimum):
- source_event_id (string)
- container_id (string)
- terminal_code (string)
- event_type (string)
- event_time (string, ISO-8601 UTC)
- ingest_time (string, ISO-8601 UTC)
- status (string)

Notes:
- event_type examples: GATE_IN, GATE_OUT, YARD_MOVE, LOAD, DISCHARGE.
- Corrections should reference correction_of when replacing a prior event.
