"""Plot recorded benchmark rows and fit descriptive growth models."""

import argparse
import csv
from collections import defaultdict
from math import comb, exp, factorial, log2, sqrt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
import numpy as np
from scipy.stats import t

from benchmarks.timing import write_results

ROOT = Path("results/analysis")
PANELS = (
    ("networks", 3, ("inventory", "Truck loading", "Crates"),
     ("routing", "Route planning", "Locations"), ("cable", "Cable layout", "Locations")),
    ("operations", 3, ("scheduling", "Rescue scheduling", "Windows"),
     ("alarms", "Alarm dispatch", "Alarms"), ("matching", "Radio search", "Characters"),
     ("edit", "Edit-script runtime", "Characters per report"),
     ("edit_memory", "Edit-script memory", "Characters per report"),
     ("compression", "Radio encoding", "Characters")),
    ("chains", 2, ("chain_exact", "Chain ordering: exact comparison", "Matrices"),
     ("chain_scaling", "Chain DP: larger inputs", "Matrices"),
     ("drum_exact", "Drum cutting: exact comparison", "Drum length"),
     ("drum_scaling", "Drum cutting: larger inputs", "Drum length")),
    ("planning", 3, ("safety_exact", "Switch safety: exact comparison", "Switches"),
     ("safety_scaling", "Switch safety: larger inputs", "Switches"),
     ("rations", "Ration selection", "Items"),
     ("tour_exact", "Exact Manhattan tour", "Sites"),
     ("tour_heuristic", "Approximate Manhattan tour", "Sites"),
     ("sensor_cover", "Sensor placement", "Nodes")),
    ("checksums", 2, ("closest_pair", "Closest pair", "Sites"),
     ("multiplication", "Decimal multiplication", "Digits per operand")),
)
LABELS = {
    "knapsack": "Knapsack DP", "ratio_greedy": "Ratio greedy", "dijkstra": "Dijkstra",
    "bellman_ford": "Bellman-Ford", "kruskal": "Kruskal", "prim": "Prim",
    "greedy": "Earliest finish", "weighted": "Weighted DP", "exhaustive": "Exhaustive",
    "heap": "Heap", "scan": "Pending scan", "naive": "Naive search", "kmp": "KMP",
    "full_dp": "Full DP", "hirschberg": "Hirschberg", "huffman": "Huffman",
    "fixed6": "Fixed 6-bit", "matrix_chain": "Chain DP", "exhaustive_chain": "Exhaustive chain",
    "drum_cut": "Cut DP", "exhaustive_drum": "Exhaustive cuts", "greedy_drum": "Ratio greedy",
    "dpll": "DPLL", "brute_safety": "Enumerate assignments", "walksat": "WalkSAT",
    "subset_sum": "Subset DP", "brute_rations": "Enumerate subsets", "held_karp": "Held-Karp",
    "brute_tour": "Enumerate tours", "two_opt_tour": "Nearest + 2-opt", "nearest_tour": "Nearest",
    "vertex_cover": "Bounded search", "brute_cover": "Enumerate covers",
    "closest_pair": "Divide and conquer", "brute_closest": "All pairs",
    "karatsuba": "Karatsuba", "schoolbook": "Schoolbook",
}
EXPONENTIAL = {
    "exhaustive", "exhaustive_chain", "exhaustive_drum", "dpll", "brute_safety",
    "brute_rations", "held_karp", "brute_tour", "vertex_cover", "brute_cover",
}
FIELDS = ("module", "experiment", "algorithm", "points_ok", "size_min", "size_max",
          "fit", "estimate", "ci_low", "ci_high", "r_squared_log", "theory_proxy",
          "observed_growth", "predicted_growth", "endpoint_error_pct", "status")
TIME_COLORS = ("#12645C", "#B24E2B", "#47378B")
INK = "#142C43"


def theory(algorithm, n, m):
    if algorithm == "knapsack" or algorithm == "subset_sum":
        return n * m, "n × secondary size"
    if algorithm in {"dijkstra", "prim"}:
        return m * log2(n), "edges × log2(nodes)"
    if algorithm == "kruskal":
        return m * log2(m), "edges × log2(edges)"
    if algorithm == "bellman_ford":
        return m * n, "nodes × edges"
    if algorithm in {"greedy", "weighted", "heap", "matrix_chain", "greedy_drum", "ratio_greedy"}:
        if algorithm == "matrix_chain":
            return comb(n + 1, 3), "C(n+1,3) splits"
        return n * log2(n), "n log2(n)"
    if algorithm in {"full_dp", "hirschberg", "naive"}:
        return n * m, "n × m"
    if algorithm == "kmp":
        return n + m, "n + m"
    if algorithm in {"huffman", "fixed6"}:
        return n, "n (fixed alphabet)"
    if algorithm == "two_opt_tour":
        return n * n, "n² (one scan pass)"
    if algorithm in {"scan", "schoolbook", "nearest_tour"}:
        return n * n, "n²"
    if algorithm == "drum_cut":
        return n * (n + 1) // 2, "n(n+1)/2 cuts"
    if algorithm == "closest_pair":
        return n * log2(n), "n log2(n)"
    if algorithm == "brute_closest":
        return comb(n, 2), "C(n,2) pairs"
    if algorithm == "karatsuba":
        return n ** log2(3), "n^log2(3)"
    if algorithm == "exhaustive_chain":
        return comb(2 * (n - 1), n - 1) // n, "Catalan(n-1)"
    if algorithm in {"exhaustive_drum", "brute_rations", "exhaustive"}:
        return 2 ** n, "2^n candidates"
    if algorithm in {"brute_safety", "dpll"}:
        return m * 2 ** n, "clauses × 2^n worst-case proxy"
    if algorithm == "walksat":
        return n * m, "switches × clauses (fixed restarts)"
    if algorithm == "held_karp":
        return n * n * 2 ** (n - 1), "n² × 2^(n-1)"
    if algorithm == "brute_tour":
        return n * factorial(n - 1), "n × (n-1)!"
    if algorithm == "vertex_cover":
        return 2 ** m, "2^k (edge count unavailable)"
    if algorithm == "brute_cover":
        return sum(comb(n, i) for i in range(m + 1)), "Σ C(n,i), i ≤ k"
    raise ValueError(f"No theory proxy for {algorithm}")


def load_groups(path):
    groups = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            groups[(row["module"], row["experiment"], row["algorithm"])].append(row)
    return {key: sorted(rows, key=lambda row: int(row["size"])) for key, rows in groups.items()}


def fit_growth(groups):
    for (module, experiment, algorithm), series in groups.items():
        completed = [row for row in series if row["status"] == "OK" and float(row["time_s"]) > 0]
        row = dict(module=module, experiment=experiment, algorithm=algorithm,
                   points_ok=len(completed), status="fewer_than_five")
        if completed:
            row.update(size_min=completed[0]["size"], size_max=completed[-1]["size"])
        if len({int(item["size"]) for item in completed}) < 5:
            yield row
            continue
        sizes = np.array([int(item["size"]) for item in completed])
        times = np.array([float(item["time_s"]) for item in completed])
        n = len(times)
        is_exponential = algorithm in EXPONENTIAL
        x = sizes if is_exponential else np.log(sizes)
        y = np.log(times)
        centered = x - x.mean()
        slope = float(centered @ (y - y.mean()) / (centered @ centered))
        intercept = float(y.mean() - slope * x.mean())
        residual = y - (intercept + slope * x)
        error_square = float(residual @ residual)
        total_square = float((y - y.mean()) @ (y - y.mean()))
        half = float(t.ppf(0.975, n - 2)) * sqrt(error_square / (n - 2) / (centered @ centered))
        transform = exp if is_exponential else float
        first, last = completed[0], completed[-1]
        cost_first, _ = theory(algorithm, int(first["size"]), int(first["size2"] or 0))
        cost_last, formula = theory(algorithm, int(last["size"]), int(last["size2"] or 0))
        observed, predicted = float(times[-1] / times[0]), cost_last / cost_first
        row.update(fit="base_per_input" if is_exponential else "power_exponent",
                   estimate=transform(slope), ci_low=transform(slope - half),
                   ci_high=transform(slope + half), r_squared_log=1 - error_square / total_square,
                   theory_proxy=formula, observed_growth=observed, predicted_growth=predicted,
                   endpoint_error_pct=100 * (observed / predicted - 1), status="OK")
        yield row


def dnf_rows(groups):
    for (module, experiment, algorithm), series in groups.items():
        complete = [row for row in series if row["status"] == "OK"]
        for row in series:
            if row["status"] != "DNF":
                continue
            last = complete[-1]
            first_size, size = int(last["size"]), int(row["size"])
            original, _ = theory(algorithm, first_size, int(last["size2"] or 0))
            extrapolated, formula = theory(algorithm, size, int(row["size2"] or 0))
            yield dict(module=module, experiment=experiment, algorithm=algorithm, size=size,
                       last_completed_size=first_size, last_completed_s=last["time_s"],
                       projected_s=float(last["time_s"]) * (extrapolated / original),
                       model=formula, note=row["note"])


def draw_panels(groups, out):
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK,
        "axes.edgecolor": "#ADC0CB", "axes.spines.right": False, "axes.spines.top": False,
        "xtick.color": "#456070", "ytick.color": "#456070", "font.size": 8,
        "axes.titlesize": 9, "axes.titleweight": "bold", "axes.labelsize": 8,
        "legend.fontsize": 7,
    })
    for filename, columns, *panels in PANELS:
        count = len(panels)
        fig, axes = plt.subplots(count // columns, columns, squeeze=False,
                                 figsize=(9.1, 2.5 * (count // columns)), layout="constrained")
        for axis, (experiment, title, xlabel) in zip(axes.flat, panels):
            memory = experiment == "edit_memory"
            source = "edit" if memory else experiment
            algorithm_series = [(alg, rows) for (_, series, alg), rows in groups.items() if series == source]
            sizes = sorted({int(row["size"]) for _, rows in algorithm_series for row in rows})
            for color, marker, (alg, rows) in zip(TIME_COLORS, ("o", "s", "^"), algorithm_series):
                checked = [row for row in rows if row["status"] == "OK"]
                x = [int(row["size"]) for row in checked]
                if memory:
                    y = [int(row["mem_bytes"]) / 1024 for row in checked]
                    margins = None
                else:
                    y = [float(row["time_s"]) * 1000 for row in checked]
                    margins = [min(v * 0.9, float(row["time_iqr_s"]) * 500)
                               for v, row in zip(y, checked)]
                axis.errorbar(x, y, margins, label=LABELS[alg], color=color, marker=marker,
                              linewidth=1.45, markersize=3.4, capsize=1.8)
            axis.set(xscale="log", yscale="log", title=title, xlabel=xlabel,
                     ylabel="Peak KiB" if memory else "Median ms")
            axis.xaxis.set_major_locator(FixedLocator(sizes))
            axis.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{int(value):,}"))
            axis.xaxis.set_minor_locator(NullLocator())
            axis.tick_params(axis="x", labelsize=7.1)
            axis.grid(axis="y", color="#DEE7ED", linewidth=0.65)
            axis.legend(loc="best", frameon=True, framealpha=0.94, edgecolor="none")
        fig.savefig(out / (filename + ".png"), dpi=250, facecolor="white")
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("results/results.csv"))
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    groups = load_groups(args.input)
    args.output.mkdir(parents=True, exist_ok=True)
    write_results(args.output / "growth_fits.csv", fit_growth(groups), fields=FIELDS)
    projections = tuple(dnf_rows(groups))
    fields = ("module", "experiment", "algorithm", "size", "last_completed_size",
              "last_completed_s", "projected_s", "model", "note")
    write_results(args.output / "dnf_projections.csv", projections, fields=fields)
    draw_panels(groups, args.output)


if __name__ == "__main__":
    main()
