# Experiment predictions

## A, B and F development pilot

Recorded 2026-11-25 at 18:56 PKT before timing. The official course release is absent, so this round uses seed 1 synthetic inputs. Inventory uses capacity twice the number of crates. Routes and cable use connected graphs with a spanning tree plus random roads, shuffled before benchmarking.

Predictions for the largest input of each series use median runtime ratios:

- A, 256 crates. Greedy will be faster. Predict knapsack takes 20× as long, with a tolerance of 15×, because the DP visits a capacity range for every crate.
- B, 512 locations. Dijkstra will be faster. Predict Bellman–Ford takes 3× as long, with a tolerance of 2×, because relaxation makes repeated passes over the graph.
- F, 512 locations. Kruskal will be faster. Predict Prim takes 1.5× as long, with a tolerance of 0.5×, because its heap can hold multiple candidate edges per location.

### Observed results

| Module | Predicted slower-to-faster ratio | Observed ratio |
|---|---:|---:|
| A | 20× ± 15× | 17.59× |
| B | 3× ± 2× | 1.37× |
| F | 1.5× ± 0.5× | 1.19× |

All three winners and tolerance bands held. The gaps for B and F were smaller than their point predictions. The measured calls include shared input validation and graph preparation, which may narrow their end-to-end timing gaps. Bellman–Ford also exits when it completes a pass without a change. The pilot did not time individual phases.

Run `python -m benchmarks.benchmark_ali` to regenerate the [30 pilot rows](results/results_ali_development.csv). The run used Python 3.14.0 on Windows 11 build 26300 (Intel64 family 6 model 142). Each combination used one warm-up, five timed calls, median and IQR, and a separate peak-allocation pass with tracemalloc. Data generation was outside the timed region. Official measurements and operation counts are pending.

### Fault injection

The three checks in `tests.test_ali_invariants` passed. A temporary mock stripped destination penalties before routing. The route test failed with `AssertionError: 2 != 6`, catching the missing penalty. Removing the mock restored the correct behavior and all three checks passed again.

## G, H and I official master round

Recorded 2026-11-29 at 11:31 PKT before starting the official timing run. The round uses the verified `master_release_v1`, group seed 1 and the matched inputs in `benchmarks/benchmark_saad.py`. Predictions use the median of five timed calls.

| Experiment | Predicted winner and numerical target | Reason |
|---|---|---|
| Matrix chain, 12 matrices | DP. Exhaustive divided by DP runtime will be 2,000× ± 1,500×. | There are 58,786 bracketings, and DP checks only 286 splits. |
| Drum, length 256 | Greedy for speed and DP for revenue. DP divided by greedy runtime will be 6× ± 4×. | DP evaluates 32,896 cuts. Greedy sorts once and walks the sorted prices. |
| Safety, 19 switches | DPLL over enumeration. Brute force divided by DPLL runtime will be 150× ± 145×. | Each unit constraint can eliminate many candidate assignments at once. |
| Rations, 19 items | DP. Enumeration divided by DP runtime will be 5× ± 4×. | Brute force checks combinations in cardinality order, and DP can terminate when the target first becomes reachable. |
| Tour, 10 sites | Held–Karp. Brute force divided by Held–Karp runtime will be 110× ± 80×. | Reusing partial tours avoids evaluating all 9! closed orders. |
| Tour, 128 sites | Nearest-neighbour for speed. The 2-opt tour will be 10% ± 8 percentage points shorter. | Strictly improving edge swaps recover some of the cost of early greedy decisions. |
| Sensor cover, 19 nodes | Bounded search. Brute force divided by bounded-search runtime will be 16× ± 12×. | High-degree nodes can be forced and a disjoint matching can rule out branches. |
| Closest pair, 1,024 sites | Divide and conquer. Brute force divided by divide-and-conquer runtime will be 45× ± 35×. | Presorted halves avoid nearly all of the 523,776 exhaustive distance checks. |
| Multiplication, 2,048 digits per operand | Karatsuba. Schoolbook divided by Karatsuba runtime will be 4× ± 2×. | The recursive routine replaces four half products with three, with overhead for additions and slicing. |

Predeclared comparison ranges keep enumeration feasible. Exact and approximate tour costs will be reported with their respective quality guarantees. I expect WalkSAT to return a valid assignment for at least four of five scaling inputs under its fixed budget.

### Observed G/H/I results

All 131 [official G/H/I rows](results/results_saad_master.csv) completed and passed their output checks on November 29, 2026. The run used Python 3.12.3 on Linux 6.14 x86-64 with an Intel Core i7-8650U. It verified and loaded the release in 15.734 seconds before constructing inputs and timing solvers.

| Experiment | Observed result | Prediction check |
|---|---|---|
| Matrix chain | DP was 8,021× faster. | Outside tolerance. The exhaustive generator evaluated 476,102 splits across recursive subtrees, while DP evaluated 286. |
| Drum | Greedy was 1.90× faster and matched DP revenue at length 256 and the other measured lengths. | The speedup slightly missed tolerance and the expected revenue advantage did not occur. At length 256 one ratio candidate filled the drum, and preparing its exact ratio ordering still took time. The unit test with prices 1, 5, 8, 9 reproduces a revenue loss for greedy. |
| Safety | DPLL was 6.70× faster than enumeration at 19 switches. WalkSAT found witnesses on all five scaling inputs. | Both targets held. Enumeration stopped after 257 assignments, so the ratio was near the lower end of the band. |
| Rations | Enumeration was 2.81× faster at 19 items. | The winner reversed. The planted subtotal took only 909 subset trials, while DP examined 17,484 transitions. |
| Exact tour | Held–Karp was 259× faster at 10 sites with the same cost. | Outside tolerance. Exhaustive search scored every complete tour and Held–Karp used 9,234 path extensions. |
| Approximate tour | Nearest-neighbour was 3.44× faster. Adding 2-opt shortened the tour by 14.49%, from 13,970 to 11,946. | Both targets held. |
| Sensor cover | Bounded search was 539× faster at 19 nodes. Both returned a cover of size seven. | Outside tolerance. The bounded solver entered eight search nodes while enumeration evaluated 63,504 candidate covers. |
| Closest pair | Divide and conquer was 88.94× faster at 1,024 sites. | Outside tolerance. It evaluated 1,116 distances, compared with 523,776 exhaustive comparisons. |
| Multiplication | Karatsuba was 5.66× faster at 2,048 digits per operand. | Within tolerance. It used 746,496 digit products compared with 4,194,304 schoolbook products. |

[Fault injection evidence](results/fault_injection_saad.md) and the [combined team measurements](results/results.csv) accompany the raw run log.

## A, B and F master-release round

Recorded November 29, 2026 before the first timing of the master-release A/B/F series. This round uses the first seed-1 sampled Tier L case, `1-41`. The crate prefixes scale capacity with crate count. The graph prefixes retain the induced subgraph of the first V vertices visited by ascending-neighbor BFS from HQ. Competing solvers receive the same inputs.

| Matched comparison | Predicted faster solver | Predicted median runtime ratio, slower/faster | Reason |
|---|---|---|---|
| A, 256 crates | Ratio greedy | 12× ± 10× | The exact table grows with both crate count and capacity. |
| B, 512 locations | Dijkstra | 1.5× ± 0.7× | Bellman-Ford may need several passes over reachable edges. Both solvers pay for the same graph setup. |
| F, 512 locations | Kruskal | 1.2× ± 0.5× | Both process a sparse graph. Kruskal's sorted edge scan may cost less than the heap operations in Prim. |

### Observed master A/B/F results

All 30 rows completed and passed output checks. At the largest sizes, the measured slower-to-faster runtime ratios were 20.71× for inventory, 1.16× for routing, and 1.16× for cable layout. The three predictions held. Bellman–Ford attempted five times as many directed relaxations as Dijkstra at 512 locations. Graph preparation in both calls reduced the end-to-end timing gap. The exact and greedy loads differed by five value units in the 256-crate prefix. The complete campaign trap had a larger difference.

The run used Python 3.12.3 on Linux 6.14 x86-64 with an Intel Core i7-8650U. Use [the recorded measurements](results/results_abf_master.csv) and [run log](results/benchmark_abf_master_run.log) for the underlying times and counts. Peak Python allocation and operation counts were collected in separate passes. A counts DP cells or examined crates. B counts actual directed relaxation attempts. F counts sorted edge visits or heap pops. Data checks and input construction are outside the timed region.
