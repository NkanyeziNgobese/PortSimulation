# AIS Event (placeholder)

Fields (minimum):
- source_event_id (string)
- vessel_id (string)
- mmsi (string)
- lat (float)
- lon (float)
- speed_knots (float)
- heading_deg (float)
- event_time (string, ISO-8601 UTC)
- ingest_time (string, ISO-8601 UTC)

Notes:
- event_time is derived from the AIS message timestamp.
- ingest_time is assigned on arrival to the platform.
