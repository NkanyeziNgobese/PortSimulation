# Architecture (Phase 1)

## Data flow: Bronze -> Silver -> Gold

+-------------------+     +----------------------+     +-------------------+     +------------------+
| Source Systems    | --> | Bronze (raw landing) | --> | Silver (cleaned)  | --> | Gold (KPIs)      |
| AIS, TOS, Gate    |     | Append-only, schema  |     | Deduped, aligned  |     | Curated tables   |
| Berth, Yard       |     | light, immutable     |     | event_time clean  |     | for consumers    |
+-------------------+     +----------------------+     +-------------------+     +------------------+

Consumers: analytics, dashboards, ML features, simulation (Phase 3).

## Ingestion paths: Stream + Batch

                 +-----------------------+
                 |   Streaming (Kafka)   |
                 |  topics: ais, tos     |
                 +-----------+-----------+
                             |
                             v
+-------------------+     +----------------------+     +-------------------+
| Batch (files/PDF) | --> | Bronze (raw landing) | --> | Silver (cleaned)  |
| reports, extracts |     +----------------------+     +-------------------+
+-------------------+                |
                                     v
                              +---------------+
                              | Gold (KPIs)   |
                              +---------------+

## Stability policy
Gold outputs are published only after event_time + 3 hours to absorb late data and corrections.
