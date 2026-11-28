# Iteration 2 proposal changes

The final measurements use `master_release_v1`, released 12 November 2026. The course checksum manifest has SHA-256 `03a33bc39dad2988e3120f489c800ffc779b0429e75bbd362f506218ab11bc9d`. All 20 release CSVs were checked against it. The earlier development timing results remain available for comparison.

| Modules | Retained choice or change | Reason |
| --- | --- | --- |
| A, B, F | Retained capacity-indexed knapsack with ratio greedy, Dijkstra and BFS with Bellman–Ford, and Kruskal with Prim. Added master-release prefixes for final timing. | The original pilot generated its own inputs. The final A/B/F comparisons use matched inputs derived from released Tier L case `1-41`. |
| C | Retained earliest finish for count and interval DP for value. Exhaustive reference capped at 18 windows. | The methods optimize different objectives. Exhaustive search verifies small sets. Larger capped points remain marked DNF with projected values. |
| D | Retained the binary heap and pending-list scan. | Both modes agree on the tie order and release ticks. |
| E | Retained KMP and naive, full edit DP and Hirschberg, and Huffman. Added fixed six-bit encoding as an explicit comparison. | The fixed-width comparison shows the payload and runtime trade-off. Reported savings exclude codebook storage. |
| G | Retained split DP, cut DP, small exhaustive references, and ratio greedy for drum cutting. | The larger chain timing series measures DP alone beyond the chosen enumeration range. |
| H | Retained DPLL, bounded WalkSAT, subset DP, bounded vertex cover, and exact and heuristic tours. Added nearest-neighbor alone as a large-tour comparison. | The additional comparison isolates the improvement from 2-opt. Manhattan distance matches the course brief. Held–Karp is used through 16 sites. |
| I | Retained divide-and-conquer with all-pairs comparison, and Karatsuba with schoolbook comparison. | Decimal serial operands use an explicit 32-digit Karatsuba cutoff. |
| Campaign | Both modes start at HQ every day, including evacuation. The final team integration regenerated the earlier export with this convention. | The project statement specifies daily HQ starts. The cap-limited exhaustive window reference is recorded independently from the two live modes. |
