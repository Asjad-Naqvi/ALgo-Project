# LIFELINE: Algorithmic Relief-Command Engine

An algorithm design and analysis project for modelling relief operations after
natural disasters. **LIFELINE** generates reproducible, synthetic relief
scenarios and validates the resulting Excel workbooks against structural,
semantic, and cross-case constraints.

The project is designed to support the complete workflow:

1. Generate the group's deterministic Iteration 1 workbook from a group seed.
2. Verify the dataset with an independent validator.
3. Study the computational problems represented by each scenario.
4. Select, implement, and compare algorithms using evidence from the data.
5. Keep the results reproducible through source code, tests, and validation
   reports.

## Project snapshot

- **Dataset:** 50 generated cases in `cases.xlsx`
- **Case studies:** six relief-planning scenarios
- **Data format:** one Excel workbook containing 20 related sheets
- **Case tiers:** small (`S`), medium (`M`), large (`L`), and adversarial (`X`)
- **Randomness:** fully determined by the group seed and case number
- **Validation:** structural checks, per-case claims, scenario signatures,
  variety rules, and adversarial trap cases
- **Language:** Python 3
- **Workbook library:** `openpyxl`

## Relief problem modules

The generated cases combine the following algorithmic problems:

| Module | Problem | Planned algorithmic focus |
| --- | --- | --- |
| A. Relief inventory | Select crates under a capacity limit | 0/1 knapsack dynamic programming, with greedy and exhaustive baselines |
| B. Route planning | Find affordable and reachable routes through closures | Dijkstra with a binary heap, BFS, and Bellman–Ford comparison |
| C. Rescue scheduling | Select compatible rescue windows | Earliest-finish greedy scheduling and weighted interval dynamic programming |
| D. Emergency queue | Release the most urgent alarm at each tick | Priority queue ordered by priority, arrival tick, and alarm ID |
| E. Radio logs | Search, compare, and encode radio data | KMP, edit-distance dynamic programming, and Huffman coding |
| F. Network planning | Connect reachable locations at minimum cable cost | Kruskal’s minimum spanning tree with union-find |
| G. Chains and cuts | Optimize matrix multiplication and drum cuts | Bottom-up dynamic programming |
| H. Hard planning questions | Solve SAT, subset-sum, tour, and cover decisions | DPLL, subset-sum DP, Held–Karp/heuristics, and bounded search |
| I. Nearest sites and checksums | Find closest sites and multiply large checksums | Divide-and-conquer closest pair and Karatsuba multiplication |

The algorithm choices are based on the generated data characteristics, such
as integer capacities, sparse graphs, non-negative route costs, bounded
priority values, and the size of each case tier. See
[`proposal.pdf`](./proposal.pdf) and [`approach_note.pdf`](./approach_note.pdf)
for the project’s algorithm-selection rationale.

## Repository layout

```text
.
├── cases.xlsx                 # Generated Iteration 1 workbook
├── generator/
│   └── generator.py           # Deterministic workbook generator
├── validator/
│   ├── validate.py            # Independent workbook validator
│   └── tests/                 # Valid and intentionally broken workbooks
├── validate.py                # Convenient validator entry point
├── validation_report.txt      # Recorded validation results
├── members.txt                # Team information
├── proposal.pdf               # Algorithm-selection proposal
├── approach_note.pdf          # Data and design rationale
└── repository.txt             # Project repository reference
```

## Requirements

- Python 3.8 or newer (`python3` on Linux/macOS)
- `openpyxl`

Install the only external Python dependency with:

```bash
python3 -m pip install openpyxl
```

## Quick start

### Run the Iteration 2 campaign

Use Python 3.8 or newer from the repository root. Extract the course release `master_release_v1` into `archive/` with `cases.csv` directly inside it. The campaign uses Python's standard library. Install `openpyxl` for the workbook generator, validator and workbook-backed tests.

```bash
python -m src archive 1-00 --mode both
python -m unittest discover -s tests
```

The CLI prints one JSON entry per day for each requested mode. The [master data guide](data/MASTER_DATA.md) records the release checksum, dataset format and module interfaces. A day starts from HQ, applies that day's changes, and sends the open-road reachability set to cable planning. Truck loading runs when the target is reachable and loading is allowed. The campaign also schedules rescue windows and dispatches alarms.

### Inventory, routing and cable recommendations

These recommendations use the [master-release timings](results/results_abf_master.csv) on five matched sizes per module. The [synthetic development pilot](results/results_ali_development.csv) remains available for comparison.

| Module | Recommended algorithm | Evidence and when to reconsider |
| --- | --- | --- |
| **A · Inventory** | Exact capacity-indexed knapsack while its time and memory fit the dispatch budget. | At 256 crates and capacity 412, exact took 12.53 ms with 165,672 bytes peak Python allocation. Greedy took 0.61 ms. On master trap 1-47, the Day 5 medicine bonus made the exact load worth 300 versus 40 for greedy. Track crate count × capacity, peak allocation, and dispatch latency. |
| **B · Routing** | Dijkstra for minimum cost and BFS for fewest roads and reachability. | At 512 locations and 717 roads, Dijkstra took 2.12 ms versus 2.47 ms for Bellman–Ford. Dijkstra attempted 1,434 directed relaxations versus 7,170 for Bellman–Ford. Check for negative travel costs and track graph preparation, relaxation passes, and latency on operational graphs. |
| **F · Cable planning** | Kruskal on the open roads in the HQ component. | At 512 locations, Kruskal took 1.13 ms and peaked at 119,584 bytes, versus 1.31 ms and 184,480 bytes for Prim. Track open-edge density, sorting time, and heap size. Verify equal total cost on the same component. |

The highest-priority operational risks, in order, are stale closures that send a truck onto an unavailable road, resource exhaustion that delays a load decision, and incorrect costs or IDs that produce plausible but invalid output. Protect against these by checking selected roads against the current closure set, measuring memory and runtime, and checking selected totals against the input rows.

### Scheduling, radio and planning recommendations

The [final report](report.pdf) and [growth fits](results/analysis/growth_fits.csv) use the combined timing record. The [campaign results](results/analysis/campaign.csv) cover five full master cases, starting each day at HQ.

| Module | Default | Evidence and signal to monitor |
| --- | --- | --- |
| C | Earliest finish for window count. Weighted DP for total value. | Weighted DP took 0.7405 ms at 256 windows. Revisit the choice if the objective or overlap rule changes. Track the realized count and value. |
| D | Binary heap for dispatch. | The heap was 6.26× faster at 1,024 alarms. A short pending list can favor scanning. Track queue depth and high-priority release latency. |
| E | KMP for search. Full DP for edit scripts that fit memory, Hirschberg for larger reports. Use Huffman when message skew pays for its metadata. | KMP was 10.37× faster on the largest prefix. Hirschberg used 22,136 bytes versus 541,072 at length 256 per report. Track both report lengths, peak memory and full encoded size including the codebook. |
| G | Exact matrix-chain and drum-cut DP. | Chain DP tested 286 splits versus 476,102 for exhaustive search at 12 matrices. Drum greedy matched these measured prices, while a unit counterexample showed a revenue loss. Track matrix count and drum length. |
| H | DPLL for exact safety, subset DP for moderate targets, bounded sensor cover, and Held-Karp through 16 sites. Use nearest-neighbor plus 2-opt for larger tours. | Ration enumeration was faster on one planted target. The 128-site 2-opt tour was 14.49% shorter than nearest-neighbor. Track clause density, ration target, cover budget, and tour quality against solvable exact cases. |
| I | Divide and conquer for closest sites. Karatsuba for long balanced operands. | The 1,024-site run took 1,116 distance checks versus 523,776 for all pairs. Karatsuba was 5.66× faster at 2,048 digits per operand. Track operand length and the multiplication crossover. |

See [reporting setup](reporting/README.md) to rebuild the charts and report, and [submission checks](SUBMISSION.md) for the handoff.

Run all commands from the project directory.

### Generate a complete workbook

The project seed is `1`, matching the group number recorded in the project
materials:

```bash
python3 generator/generator.py --seed 1 --out cases.xlsx
```

This creates all 50 cases (`00` through `49`) and writes the workbook’s 20
sheets in the required order.

To generate selected cases for focused development or testing:

```bash
python3 generator/generator.py --seed 1 --out sample.xlsx --only 0 1 25
```

### Validate a workbook

Validate the complete dataset:

```bash
python3 validator/validate.py cases.xlsx
```

The validator prints the result for every case, followed by global validation
and an overall `RESULT: PASS` or `RESULT: FAIL`. It exits with status `0` on
success and a non-zero status when any rule fails.

For a reduced workbook used during development, skip the full 50-case and
cross-case checks:

```bash
python3 validator/validate.py sample.xlsx --partial
```

The root-level `validate.py` provides the same validator entry point.

### Run the validator test corpus

The `validator/tests/` directory contains valid examples and workbooks with
deliberate faults, including malformed headers, duplicate serials,
disconnected networks, invalid formulas, incorrect claims, and violations of
scenario-specific rules. Each broken workbook should be rejected:

```bash
for workbook in validator/tests/*.xlsx; do
    python3 validator/validate.py "$workbook" --partial
done
```

The expected aggregate results are recorded in
[`validation_report.txt`](./validation_report.txt).

## Validation guarantees

The validator recomputes values from raw workbook cells instead of trusting
claimed results. It checks, among other requirements:

- exact sheet names, ordering, headers, data types, and row ordering;
- valid case IDs, tiers, scenarios, and group seed;
- connected base networks and valid closure waves;
- distinct serials and valid crate, route, alarm, and sensor data;
- pattern counts, optimization claims, planted assignments, tours, and covers;
- scenario signatures and required variety across the dataset;
- all four adversarial trap cases (`46`–`49`);
- rejection of malformed and intentionally corrupted workbook copies.

## Reproducibility

Generation is deterministic: the same seed and case selection produce the same
workbook contents. A reproducible run can therefore be performed with:

```bash
python3 generator/generator.py --seed 1 --out cases.xlsx
python3 validator/validate.py cases.xlsx
```

The generated workbook must remain synthetic and must be produced by the
project’s generator rather than manually edited.

## Contributors

| Contributor | Roll number | Section |
| --- | --- | --- |
| Ali Asjad | 23I-2648 | B |
| Sameer Khan | 23I-2521 | B |
| Saad bin Saed | 23I-6050 | B |

**Group number:** 1

## Academic and implementation notes

This is an academic project for Design and Analysis of Algorithms at the
National University of Computer and Emerging Sciences. Core algorithms should
be implemented and analysed by the project team; standard libraries may be
used for data handling and verification, but should not silently replace the
algorithm under evaluation. Experimental claims, plots, and conclusions should
be reproducible from the committed source and dataset.
