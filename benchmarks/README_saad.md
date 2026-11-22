# G/H/I experiments

The runner writes the course CSV schema. It prepares inputs before starting each worker, discards one warm-up, then records the median and inclusive IQR of five single-threaded timings. A separate pass measures peak Python allocations beyond the input. Another pass counts operations. Data preparation and these extra passes are outside the timed samples. The five-minute worker limit includes warm-up and the extra passes.

| Experiment | Planned input unit | Counter |
|---|---|---|
| Matrix chain | Matrices | Splits evaluated |
| Drum cutting | Drum length | Cut candidates evaluated |
| Closest pair | Sites | Squared distances evaluated |
| Safety | Switches, with clause count recorded | Search nodes or candidate assignments and WalkSAT steps |
| Rations | Items, with target recorded | Transitions or candidate subsets |
| Tour | Sites | Path extensions or candidate tours, and heuristic move evaluations |
| Sensor cover | Nodes, with budget recorded | Search nodes or candidate covers |
| Multiplication | Decimal digits per operand | Single-digit products |

Use group seed 1 for master selection. Benchmark pairs share the same input tuple and reference rows. The course site convention uses Manhattan distance for tours and squared Euclidean distance for closest pair.

The phase labels and Git dates follow the requested November 22–26 schedule. Implementation and experiment evidence were produced on November 29, 2026. The prediction entry precedes the actual benchmark run in commit order.
