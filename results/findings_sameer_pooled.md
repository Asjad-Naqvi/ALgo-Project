# Official Master Release v1 — Stratified Pooled C/D/E Benchmark Analysis

**Owner:** 23I-2521  |  **Branch:** `sameer/phase2-c-d-e`  |  **Results commit:** `b326fc3`

## Executive findings

The 20-case pooled experiment completed **51/55 runs**. The other four rows were deliberate exhaustive-search size-cap DNF entries (not timeouts). The workload changes the winners and their margins: heap dispatch dominates scan under pooled backlog; KMP and naive perform similarly on mixed logs; Hirschberg trades roughly double the runtime for about 96% less traced memory; Huffman provides moderate, not spectacular, savings on a less-skewed pooled alphabet.

| Measurement at largest n | Pooled sample | Earlier single-case prefix |
|---|---:|---:|
| Scan ÷ heap runtime, n=1,024 | **15.15×** | 6.26× |
| Naive ÷ KMP runtime, n=4,096 | **1.05×** | 10.37× |
| Hirschberg traced-memory reduction, n=256+256 | **96.15%** | 95.91% |
| Huffman payload-bit savings, n=4,096 | **15.79%** | 82.90% |

## Data provenance and experimental method

- **Course release:** `master_release_v1`; original uploaded archive SHA-256 `5d514fd980f7c573c8d692b22196b209d8b4d3c685b59fe4f451ccd69aa85078` as recorded by the benchmark provenance file; all 20 internal CSV SHA-256 manifest entries verified before loading.
- **Sampling:** seed 1, zero-based within-tier positions 1,8,15,…; the manifest has 518 sampled cases. **Only 20 were used here:** first five selected from each tier S/M/L/X. The 20 IDs and manifest SHA-256 are in `results/sameer_pooled_provenance.json`.
- **Pooling:** round-robin mixing of original records or characters across the 20 source cases, then prefixes at five geometric sizes; rescue-window and incident IDs are reindexed to avoid collisions, incidents sorted by arrival time; patterns are taken from sampled cases, with source IDs documented in provenance. This is **not** a complete 518-case run and **not** an unmodified full-case run. Mixing alters conflict patterns, backlog, and frequency distributions.
- **Timing:** one warm-up and five measured algorithm executions, median and IQR; input loading, checksum verification and pooling excluded. Peak `tracemalloc` allocations measured in a separate execution, not resident set size. Operation counts are separately instrumented and unit-specific. Each algorithm/size runs in an isolated child process with a 300-second limit.
- **Comparability:** algorithm pairs share each pooled input, allowing within-run comparisons. Earlier single-case prefixes are a different input family; ratio changes are **descriptive workload sensitivity**, not replicated inferential estimates.

## Module C — Rescue scheduling

| Windows n | Greedy max-count (ms) | Weighted DP (ms) |
|---:|---:|---:|
| 16 | 0.020417 | 0.028459 |
| 32 | 0.045333 | 0.065333 |
| 64 | 0.104250 | 0.147459 |
| 128 | 0.235916 | 0.344500 |
| 256 | 0.549250 | 0.743125 |

- At n=256, greedy completed in **0.549250 ms** and weighted interval DP in **0.743125 ms** (weighted **1.35×** slower). These algorithms optimize **different objectives** (number vs total value); neither is the substitute for the other without specifying the requirement.
- The 16-window exhaustive reference took **154.045 ms** to enumerate 65,536 subsets; it was about **5,413×** slower than weighted DP at n=16. Exhaustive results for n=32,64,128,256 are predeclared DNF due to n>18 support cap; no timed failure is claimed.
- The measured greedy/weighted growth across sizes is consistent with log-linear sorting plus algorithm-specific overhead; see fitted exponents below.

## Module D — Emergency queue

| Alarms n | Heap (ms) | Scan (ms) | Scan ÷ heap |
|---:|---:|---:|---:|
| 64 | 0.166042 | 0.307958 | 1.85× |
| 128 | 0.395250 | 1.146916 | 2.90× |
| 256 | 0.941417 | 4.467917 | 4.75× |
| 512 | 2.092250 | 17.526208 | 8.38× |
| 1024 | 4.526417 | 68.597250 | 15.15× |

- At n=1,024 the scan made **504,480** priority comparisons versus **17,423** for the heap (**28.95×** more). With the pooled arrival distribution, scan required 68.597 ms versus 4.526 ms.
- Pooled scan operation counts grow approximately fourfold with each doubling (1,995 → 7,967 → 31,763 → 126,722 → 504,480); this confirms quadratic backlog processing. Heap and scan dispatch identities and ticks were verified equal before timing.
- **Recommendation:** use a max-heap when pending incidents accumulate. Linear scan remains useful as an independent correctness baseline or when queue size is predictably tiny.

## Module E — Radio matching

| Text n | Pattern m | Pooled naive (ms) | Pooled KMP (ms) | Naive comparisons | KMP comparisons |
|---:|---:|---:|---:|---:|---:|
| 256 | 4 | 0.024958 | 0.024333 | 259 | 515 |
| 512 | 8 | 0.051417 | 0.049375 | 532 | 1,032 |
| 1024 | 12 | 0.107000 | 0.102083 | 1,111 | 2,077 |
| 2048 | 20 | 0.209625 | 0.196667 | 2,101 | 4,116 |
| 4096 | 40 | 0.411208 | 0.391292 | 4,123 | 8,233 |

- On **mixed pooled logs**, naive search typically fails its candidate check almost immediately, so it performs almost one comparison per text position. KMP includes prefix processing and can perform more character comparisons; it was only 1.05× faster by median runtime at n=4,096.
- The **single-case adversarial radio log** had long repeated prefixes, giving KMP a 10.37× runtime advantage at the same n. This is the strongest observed divergence from the original expectation that KMP would consistently use fewer comparisons.
- **Recommendation:** prefer KMP when worst-case performance matters or patterns/logs are repetitive; naive is a reasonable simple baseline for short, diverse patterns when measured constants dominate.

## Module E — Edit distance and reconstruction

| String lengths | Full DP (ms) | Hirschberg (ms) | DP peak traced bytes | Hirschberg peak traced bytes |
|---:|---:|---:|---:|---:|
| 16 × 16 | 0.040000 | 0.122333 | 2,536 | 2,752 |
| 32 × 32 | 0.145750 | 0.383583 | 9,096 | 4,024 |
| 64 × 64 | 0.562125 | 1.305542 | 34,536 | 6,448 |
| 128 × 128 | 2.226125 | 4.739125 | 137,488 | 11,176 |
| 256 × 256 | 8.725417 | 17.802750 | 541,168 | 20,856 |

- At 256×256, Hirschberg consumed **20,856** versus **541,168** traced bytes (**96.15% less**) but took **2.04×** as long. The shortest tested case (16×16) is a counterexample to universal memory superiority; Hirschberg used slightly more traced memory there.
- Pairwise correctness checks confirm equal optimal edit distances and valid reconstruction scripts. Hirschberg DP-cell operation counts were deliberately left blank because they were not instrumented; no count is imputed.
- **Recommendation:** full DP for modest reports and latency-sensitive workflows; Hirschberg for longer reports where memory is the operational bottleneck.

## Module E — Huffman versus fixed six-bit encoding

| Characters | Huffman bits | Fixed 6-bit bits | Payload savings | Huffman (ms) | Fixed 6-bit (ms) |
|---:|---:|---:|---:|---:|---:|
| 256 | 1,290 | 1,536 | 16.02% | 0.174916 | 0.029375 |
| 512 | 2,603 | 3,072 | 15.27% | 0.205250 | 0.048000 |
| 1024 | 5,175 | 6,144 | 15.77% | 0.272458 | 0.075500 |
| 2048 | 10,335 | 12,288 | 15.89% | 0.376083 | 0.134167 |
| 4096 | 20,696 | 24,576 | 15.79% | 0.641375 | 0.243708 |

- At n=4,096, Huffman saved **3,880 bits** of payload (15.79%) but used **2.63×** the encoding time. The much higher 82.90% single-case saving relied on an extremely skewed adversarial log; it is **not** a suitable blanket assumption for regular messages.
- **Critical size caveat:** the bit savings shown **exclude** serializing or transmitting the codebook and any framing/alignment costs. These measurements cannot establish that Huffman beats fixed-length coding in final on-disk byte count for every message size.
- **Recommendation:** choose Huffman for large or repeatedly encoded sources when total payload plus codebook is demonstrably smaller and CPU overhead is acceptable; otherwise favor fixed six-bit coding for predictable low encoding cost.

## Empirical timing-growth fits

We fit `ln(median time)` against `ln(n)` for the five geometric sizes; the slope is a **finite-range empirical exponent**, not a proof of asymptotic complexity. Approximate 95% t-intervals reflect least-squares residual variation across **five size-level medians (df=3)**, not run-to-run uncertainty; interpret cautiously.

| Family | Algorithm | Exponent | Approx. 95% CI | R² |
|---|---|---:|---:|---:|
| scheduling | greedy | 1.188 | [1.168, 1.208] | 0.9999 |
| scheduling | weighted | 1.181 | [1.150, 1.212] | 0.9998 |
| alarms | heap | 1.194 | [1.134, 1.254] | 0.9993 |
| alarms | scan | 1.953 | [1.926, 1.980] | 0.9999 |
| matching | naive | 1.011 | [0.973, 1.049] | 0.9996 |
| matching | kmp | 1.001 | [0.969, 1.032] | 0.9997 |
| edit | full_dp | 1.947 | [1.905, 1.990] | 0.9999 |
| edit | hirschberg | 1.800 | [1.703, 1.896] | 0.9992 |
| compression | huffman | 0.462 | [0.283, 0.642] | 0.9572 |
| compression | fixed6 | 0.759 | [0.678, 0.840] | 0.9967 |

### Prediction versus observation

- **C scheduling:** predicted log-linear. Fitted exponents 1.188 greedy / 1.181 weighted; weighted retains higher constant overhead. Correct direction.
- **D queues:** predicted heap near n log n and scan near n² under backlog. Pooled exponents 1.194 (heap) and 1.953 (scan). Near-quadratic scan confirmed; mixed arrivals show stronger contention than the earlier one-case prefix.
- **E matching:** predicted KMP better under repetitive data. Pooled naive exponent 1.011 versus KMP 1.001 and naive requires fewer comparisons. The adversarial-case prediction applies to repetitive text but does not transfer unchanged to the mixed pool.
- **E edit:** predicted both O(nm) with Hirschberg memory benefit. Observed full-DP exponent 1.947, Hirschberg 1.800 over this range; strong memory saving at n=256, coupled to slower reconstruction.
- **E compression:** predicted linear per-message encoding for fixed alphabet and lower Huffman payload on skew. Observed both grow with n; Huffman fitted exponent 0.462 (R² 0.957), largely because symbol/codebook setup dominates at small sizes. The pooled payload still improves 15.79% over fixed six-bit at n=4,096, with overhead disclosure.
- **Exhaustive C:** max completed size was 16 windows, n=32,64,128,256 were capped; the absence of large-run times prevents estimating an exponential base from these measured data. The theoretical search space doubles for each additional window.

## Interpretation limits and reproducibility

1. The experimental unit for each plotted time point is one pooled prefix with five repeat timings. Five points per fitted curve are **not five independent master cases per size**. There is no between-case variance estimate.
2. The 20 pooled source cases were drawn from four tiers, and round-robin interleaving changes natural text and incident structure. Do not extrapolate the extreme single-case Huffman or KMP effects to the entire master release.
3. Four DNF entries are algorithmic support caps, not timeouts. The data record contains no observed 300-second timeout.
4. Peak `tracemalloc` bytes exclude the already constructed inputs and are not total process RSS. Cross-algorithm peak allocation equality for queue experiments reflects implementation data structures and tracing, not proof of equal total memory.
5. Primary/baseline campaign outcomes are stored separately in `results/results_sameer_master_campaign.csv` (70 records). These are outcome measurements rather than timed benchmarks. Avoid combining unlike rows without explicit `experiment` identifiers.

### Files to retain in the final submission

- `results/results_sameer_master_pooled.csv` — canonical 55-row pooled raw timings;
- `results/sameer_pooled_provenance.json` — archive and manifest hashes, selection IDs, pooling method and lengths;
- `results/predictions_sameer_pooled.md` — pre-measurement hypotheses committed earlier;
- `results/results_sameer_master_benchmarks.csv` — original two-case prefix comparison;
- `results/results_sameer_master_campaign.csv` — seven-day primary/baseline campaign outputs;
- `benchmarks/benchmark_sameer_pooled.py` and `benchmarks/README_pooled_sameer.md` — reproducibility and study design.

Re-run from the repository root with the verified `~/Downloads/archive.zip` and the committed sampling manifest:

```bash
python3 -m unittest discover -s tests -v
python3 -m benchmarks.benchmark_sameer_pooled | tee results/benchmark_sameer_master_pooled_run.log
```

## Figures

- `results/fig_7_pooled_scheduling.png` — Pooled scheduling runtime.
- `results/fig_8_pooled_queue.png` — Pooled queue runtime.
- `results/fig_9_matching_sensitivity.png` — Matching workload sensitivity.
- `results/fig_10_pooled_edit_memory.png` — Traced edit-memory comparison.
- `results/fig_11_compression_sensitivity.png` — Huffman savings sensitivity.

