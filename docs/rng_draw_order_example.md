# Concrete RNG Call-Order Example (2 vs 3 Loaders)

Purpose: show how the same seed can yield different per-container samples when resource capacity changes.

Where this happens in code:
- Seeding: `src/sim/model.py` -> `set_seed(seed)`
- Dwell draw: `_sample_banded_dwell(...)` inside `sample_import_dwell_minutes(...)`
- Yard move draw: `sample_yard_move_time(...)`
- Loading draw: `sample_loading_time(...)` after `with loaders.request()`

Fixed RNG sequence for the run (same seed):
`r1, r2, r3, r4, r5, r6, r7, r8, ...`

Assumption for the illustration:
- Two import containers, A and B, finish dwell and yard move close in time.
- Import containers go through scan first, then are picked up by trucks later.
- The loader draw for import containers happens in `truck_process(...)` after pickup.
- The only change is `num_loaders`: 2 loaders vs 3 loaders.
- All draws come from Python's global `random` stream.

Important note about the RNG sequence:
- The r1..r6 list below is tracking only dwell, yard move, and loading draws for clarity.
- In the real sim, other draws (arrivals, gate_in/out times, extra yard moves) also consume RNG in between.

## How to read the diagrams
- Flowcharts show the draw stream left-to-right; sequence diagrams flow top-to-bottom.
- r1..r6 are successive draws from the fixed RNG stream.
- Dwell/yard/loading labels show which method consumes each draw.
- These are conceptual illustrations; real runs include additional draws.

Teaching note: the diagram below is conceptual and omits other draws for readability.

```mermaid
flowchart LR
  r1((r1)) --> r2((r2)) --> r3((r3)) --> r4((r4)) --> r5((r5)) --> r6((r6))
  subgraph A["A draw points"]
    A_dwell["A dwell"]
    A_yard["A yard move"]
    A_load["A loading"]
  end
  subgraph B["B draw points"]
    B_dwell["B dwell"]
    B_yard["B yard move"]
    B_load["B loading"]
  end
  r1 --> A_dwell
  r2 --> B_dwell
  r3 --> A_yard
  r4 --> B_yard
  r5 --> A_load
  r6 --> B_load
```

Caption: This is a conceptual mapping of draw points; real simulations also consume RNG between these calls.

Scenario A: 2 loaders (baseline)
1) r1 = A dwell band draw (`_sample_banded_dwell` inside `sample_import_dwell_minutes(A)`)
2) r2 = B dwell band draw (`_sample_banded_dwell` inside `sample_import_dwell_minutes(B)`)
3) r3 = A yard move time (`sample_yard_move_time(A)`)
4) r4 = B yard move time (`sample_yard_move_time(B)`)
5) r5 = A loading time (`sample_loading_time(A)` consumes r5)
6) r6 = B loading time (`sample_loading_time(B)` consumes r6)  <-- B waits for a loader

Teaching note: the timeline below highlights loader queue ordering for Scenario A.

```mermaid
sequenceDiagram
  participant A
  participant B
  participant LQ as loaders queue
  Note over A,B: A reaches loader before B (2 loaders)
  A->>LQ: enter loading_queue
  LQ-->>A: loader granted (r5 -> sample_loading_time(A))
  B->>LQ: enter loading_queue
  Note right of B: waits for loader
  LQ-->>B: loader granted (r6 -> sample_loading_time(B))
```

Caption: B waits in the loaders queue; A consumes r5 first.

Scenario A: example times + queue entries (illustrative)
- A arrival_time = 0
- r1 -> sample_import_dwell_minutes(A) = 52 min
  - Example: band draw = 42 min (from 30-60) + offset_after_discharge_mins 10 = 52
- t=52: A enters yard_to_scan_queue (`yard_equipment` queue), waits 3 min
- t=55: A yard_to_scan_start, r3 -> sample_yard_move_time(A) = 4 min
- t=59: A yard_to_scan_end, enters scan_queue (`scanners` queue), waits 2 min
- t=61: A scan_start, scan_time_mins = 5 (fixed), scan_end = 66
- t=66: A enters ready_store (ready for truck pickup)
- t=110: A's truck enters gate_in_queue (`gate_in` queue), waits 1 min
- t=113: A enters yard_to_truck_queue (`yard_equipment` queue), waits 2 min
- t=118: A enters loading_queue (`loaders` queue), waits 6 min
- t=124: A loading_start, r5 -> sample_loading_time(A) = 11 min, loading_end = 135

- B arrival_time = 5
- r2 -> sample_import_dwell_minutes(B) = 80 min
  - Example: band draw = 70 min (from 60-120) + offset_after_discharge_mins 10 = 80
- t=85: B enters yard_to_scan_queue (`yard_equipment` queue), waits 1 min
- t=86: B yard_to_scan_start, r4 -> sample_yard_move_time(B) = 5 min
- t=91: B yard_to_scan_end, enters scan_queue (`scanners` queue), waits 3 min
- t=94: B scan_start, scan_time_mins = 5 (fixed), scan_end = 99
- t=99: B enters ready_store
- t=120: B's truck enters gate_in_queue (`gate_in` queue), waits 2 min
- t=123: B enters yard_to_truck_queue (`yard_equipment` queue), waits 3 min
- t=126: B enters loading_queue (`loaders` queue), waits 9 min (A is still loading)
- t=135: B loading_start, r6 -> sample_loading_time(B) = 9 min, loading_end = 144

Why B can reach the loader queue before A (even with the same seed)
- Primary reason: the sim is event-driven, so whoever finishes the earlier chain of steps first reaches the loader queue first.
- Secondary reason: waiting times are random (dwell, yard moves, gate times), and shared resources (yard equipment/scanners/gates) can add queue delays that reorder who reaches loading.

Mini-example (short, illustrative):
- A arrives at t=0, dwell 50 -> yard_to_scan wait 6 -> scan wait 5 -> scan 5 -> ready_store t=66.
- B arrives at t=5, dwell 15 -> yard_to_scan wait 1 -> scan wait 1 -> scan 5 -> ready_store t=27.
- A truck pickup t=80 (2 min), yard_to_truck wait 2 -> loading_queue t=84.
- B truck pickup t=55 (1 min), yard_to_truck wait 1 -> loading_queue t=57.
- Therefore B reaches loaders.request() at t=57 and can consume r5.
- A reaches loaders.request() at t=84 and consumes r6.

Teaching note: the diagram below shows how the earlier chain of waits lets B reach loaders first.

```mermaid
gantt
  title Loader queue reordering (illustrative)
  dateFormat  X
  axisFormat %L
  section A
  dwell :a1, 0, 50
  yard_to_scan wait :a2, 50, 6
  scan wait :a3, 56, 5
  scan :a4, 61, 5
  ready_store :a5, 66, 14
  truck pickup :a6, 80, 2
  yard_to_truck wait :a7, 82, 2
  loaders.request() @ t=84 (r6) :a8, 84, 1
  section B
  dwell :b1, 5, 15
  yard_to_scan wait :b2, 20, 1
  scan wait :b3, 21, 1
  scan :b4, 22, 5
  ready_store :b5, 27, 28
  truck pickup :b6, 55, 1
  yard_to_truck wait :b7, 56, 1
  loaders.request() @ t=57 (r5) :b8, 57, 1
```

Caption: B reaches loaders.request() first because its dwell and queue waits finish earlier.

Because the first process to reach `sample_loading_time()` consumes the next RNG value, the label-to-r5 mapping can flip.

Scenario B1: 3 loaders (override, order flips)
1) r1 = A dwell band draw (`_sample_banded_dwell` inside `sample_import_dwell_minutes(A)`)
2) r2 = B dwell band draw (`_sample_banded_dwell` inside `sample_import_dwell_minutes(B)`)
3) r3 = A yard move time (`sample_yard_move_time(A)`)
4) r4 = B yard move time (`sample_yard_move_time(B)`)
5) r5 = B loading time (`sample_loading_time(B)` consumes r5)  <-- B gets a loader immediately
6) r6 = A loading time (`sample_loading_time(A)` consumes r6)

Teaching note: the timeline below shows the order flip at the loaders queue.

```mermaid
sequenceDiagram
  participant A
  participant B
  participant LQ as loaders queue
  Note over A,B: Order flips (3 loaders)
  B->>LQ: enter loading_queue
  LQ-->>B: loader granted (r5 -> sample_loading_time(B))
  A->>LQ: enter loading_queue
  LQ-->>A: loader granted (r6 -> sample_loading_time(A))
```

Caption: With more loaders, B can reach loading first and consume r5.

Scenario B2: 3 loaders (override, order does NOT flip)
1) r1 = A dwell band draw (`_sample_banded_dwell` inside `sample_import_dwell_minutes(A)`)
2) r2 = B dwell band draw (`_sample_banded_dwell` inside `sample_import_dwell_minutes(B)`)
3) r3 = A yard move time (`sample_yard_move_time(A)`)
4) r4 = B yard move time (`sample_yard_move_time(B)`)
5) r5 = A loading time (`sample_loading_time(A)` consumes r5)  <-- A still reaches loader first
6) r6 = B loading time (`sample_loading_time(B)` consumes r6)  <-- B waits less, but still gets r6

Teaching note: the timeline below shows no order flip, just less waiting.

```mermaid
sequenceDiagram
  participant A
  participant B
  participant LQ as loaders queue
  Note over A,B: Order does not flip (3 loaders)
  A->>LQ: enter loading_queue
  LQ-->>A: loader granted (r5 -> sample_loading_time(A))
  B->>LQ: enter loading_queue
  Note right of B: shorter wait than Scenario A
  LQ-->>B: loader granted (r6 -> sample_loading_time(B))
```

Caption: A still consumes r5; B consumes r6, just earlier in sim time.

Key takeaway:
- Same seed, same RNG sequence. The only thing that can change is call order.
- If the order flips (Scenario B1), the per-container draw assignments can change (B gets r5).
- If the order does NOT flip (Scenario B2), the assignments stay the same (A gets r5, B gets r6) and
  B simply reaches its draw earlier in simulation time.
- Result: per-container draws can differ across configs, even though aggregate results remain reproducible
  for each config and seed.

Teaching note: this diagram connects capacity changes to RNG call order.

```mermaid
flowchart LR
  seed["same seed"] --> stream["same RNG stream"]
  more_loaders["more loaders"] --> less_wait["less waiting in loaders queue"]
  less_wait --> schedule["different event scheduling order"]
  schedule --> order["different RNG draw order"]
  stream --> order
```

Caption: same seed -> same RNG stream, but consumption order can change.

How to trace in the code:
- Loader gate (queueing point): `src/sim/model.py` -> `with loaders.request()` in:
  - `container_process(...)`
  - `export_container_process(...)`
  - `truck_process(...)`
- RNG draw itself: `sample_loading_time(...)` (right after the loader request succeeds).
