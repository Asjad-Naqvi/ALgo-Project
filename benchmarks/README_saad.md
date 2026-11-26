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

## Run the official benchmark

From the repository root, with the extracted release in `../dataset`:

```bash
python3 -m benchmarks.benchmark_saad ../dataset
```

The runner verifies the pinned checksum manifest and all 20 release CSVs before loading any cases. It takes the first four seed-1 selections per tier at zero-based positions 1, 8, 15 and 22. Exact experiments take prefixes from the first sampled case that supports the requested size. Safety uses clauses over the selected switch prefix, rations uses the planted subtotal of the item prefix, and sensors uses the induced node prefix and the corresponding planted-cover budget. These transformations preserve feasibility. The full sampled Tier S cases serve as independent checks for optimum drum revenue, exact Manhattan tour length and minimum cover size.

For large site or serial inputs, the consecutive pool starts at the first sampled Tier L case. Site offsets follow the brief and sites get sequential IDs. The checksum operands alternate eight-digit serials in crate ID order, then take equal-length prefixes. Working sizes and participant case IDs are recorded in every row. Safety walk restarts use seed 1, four attempts and up to ten flips per switch per attempt. An exhausted WalkSAT budget is recorded as DNF with its timing and reason. Exact chain, drum, tour, SAT, ration and cover comparison sizes stay within their practical range. The large chain series measures only the DP. For large approximate tours, the baseline is nearest-neighbour alone so the measurements isolate the cost and objective improvement of adding 2-opt.

The runner records whole input verification and loading separately in its log, and input construction in each CSV note. Solver timings include their internal validation and data structure setup. The operation counts for different algorithms represent the units listed above and should be interpreted within each algorithm.

## Consolidate the team results

From the repository root:

```bash
git show 83aa7cd:results/results_sameer_master_benchmarks.csv > /tmp/lifeline-sameer-master.csv
python3 -m benchmarks.consolidate_results --sameer /tmp/lifeline-sameer-master.csv
```

The combined file uses Ali's A/B/F development run from `results_ali_development.csv`, Sameer's C/D/E official prefix measurements from `83aa7cd` on `origin/sameer/phase2-c-d-e`, and this branch's official G/H/I master measurements. Row notes preserve contributor and measurement scope. Ali's official A/B/F timings were unavailable in the team history used for consolidation. Sameer's campaign CSV has a different schema and remains with the campaign evidence on his branch. The combined file is a raw measurement handoff for Day 6.

The Day 5 checks passed all 117 repository tests. The master case `1-01` also passed a seven-day campaign smoke test in both modes, including HQ starts, no Day 7 load and agreement on route and cable costs.
