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
