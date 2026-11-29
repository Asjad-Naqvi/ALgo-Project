"""Run matched G/H/I algorithms on prepared master-release inputs."""

import argparse
import platform
import sys
import time
from pathlib import Path

from benchmarks.saad_inputs import RELEASE, SEED, ordered, prepare_input, verified_cases
from benchmarks.timing import measure, write_results
from src.chains_cuts import drum_cut, exhaustive_chain, exhaustive_drum, greedy_drum, matrix_chain
from src.checksums import karatsuba, schoolbook
from src.hard_planning import (
    brute_cover, brute_rations, brute_safety, covers, dpll, satisfies, subset_sum,
    vertex_cover, walksat,
)
from src.nearest_sites import brute_closest, closest_pair
from src.site_tours import brute_tour, held_karp, nearest_tour, two_opt_tour

SERIES = (
    ("G", "chain_exact", (2, 3, 5, 8, 12), (matrix_chain, exhaustive_chain)),
    ("G", "chain_scaling", (8, 16, 32, 64, 128), (matrix_chain,)),
    ("G", "drum_exact", (3, 5, 7, 11, 16), (drum_cut, exhaustive_drum, greedy_drum)),
    ("G", "drum_scaling", (16, 32, 64, 128, 256), (drum_cut, greedy_drum)),
    ("H", "safety_exact", (4, 6, 9, 13, 19), (dpll, brute_safety, walksat)),
    ("H", "safety_scaling", (6, 10, 16, 26, 42), (dpll, walksat)),
    ("H", "rations", (4, 6, 9, 13, 19), (subset_sum, brute_rations)),
    ("H", "tour_exact", (2, 3, 5, 7, 10), (held_karp, brute_tour)),
    ("H", "tour_heuristic", (8, 16, 32, 64, 128), (two_opt_tour, nearest_tour)),
    ("H", "sensor_cover", (4, 6, 9, 13, 19), (vertex_cover, brute_cover)),
    ("I", "closest_pair", (32, 64, 128, 256, 512, 1024), (closest_pair, brute_closest)),
    ("I", "multiplication", (32, 64, 128, 256, 512, 1024, 2048), (karatsuba, schoolbook)),
)


def verify_claims(cases):
    for case in cases:
        claim, = case.tables["claims"]
        prices = tuple(row["price"] for row in ordered(case, "drum_prices", "length"))
        sites = tuple((row["site_no"], row["x"], row["y"]) for row in case.tables["sites"])
        edges = tuple((row["u"], row["v"]) for row in case.tables["sensor_edges"])
        n, k = case.metadata["sensor_nodes"], claim["cover_min"]
        if drum_cut(prices).value != claim["drum_opt"] or held_karp(sites).length != claim["tour_opt"]:
            raise ValueError(f"Objective disagrees with master claim in case {case.case_id}")
        witness = vertex_cover(n, edges, k)
        if witness is None or len(witness) > k or not covers(edges, witness):
            raise ValueError(f"Cover disagrees with master claim in case {case.case_id}")
        if k and vertex_cover(n, edges, k - 1) is not None:
            raise ValueError(f"Found a cover below the master claim in case {case.case_id}")


def check_witness(experiment, args, result, solver):
    """Check feasibility independently of the measured methods and summarize outcome."""
    if experiment.startswith("chain"):
        dimensions, = args

        def score(order):
            if type(order) is int:
                return order, order, 0
            left, middle, base = score(order[0])
            following, right, extra = score(order[1])
            if following != middle + 1:
                raise ValueError("Matrix bracketing changes matrix order")
            return left, right, base + extra + dimensions[left - 1] * dimensions[middle] * dimensions[right]

        if score(result.order) != (1, len(dimensions) - 1, result.cost):
            raise ValueError("Matrix witness does not reproduce the recorded cost")
        return result.cost
    if experiment.startswith("drum"):
        prices, = args
        if (sum(result.cuts) != len(prices) or any(not 1 <= c <= len(prices) for c in result.cuts)
                or sum(prices[c - 1] for c in result.cuts) != result.value):
            raise ValueError("Drum cuts do not reproduce the length and recorded value")
        return result.value
    if experiment.startswith("safety"):
        n, clauses = args
        if result is None and solver is walksat:
            return "budget_exhausted"
        if result is None or len(result) != n or not satisfies(clauses, result):
            raise ValueError("Expected a valid witness for the planted safety input")
        return "satisfied"
    if experiment == "rations":
        values, target = args
        if (result is None or len(set(result)) != len(result)
                or any(not 0 <= i < len(values) for i in result)
                or sum(values[i] for i in result) != target):
            raise ValueError("Ration witness does not match the planted target")
        return target
    if experiment.startswith("tour"):
        coordinates = {i: (x, y) for i, x, y in args[0]}
        route = result.route
        if len(route) != len(coordinates) + 1 or route[0] != route[-1] or set(route[:-1]) != set(coordinates):
            raise ValueError("Tour does not visit all sites exactly once and close")
        length = sum(sum(abs(x - y) for x, y in zip(coordinates[a], coordinates[b]))
                     for a, b in zip(route, route[1:]))
        if length != result.length:
            raise ValueError("Tour witness does not reproduce the Manhattan length")
        return length
    if experiment == "sensor_cover":
        n, edges, k = args
        if (result is None or len(result) > k or len(set(result)) != len(result)
                or any(not 0 <= i < n for i in result) or not covers(edges, result)):
            raise ValueError("Expected a valid cover within the planted budget")
        return len(result)
    if experiment == "closest_pair":
        coordinates = {i: (x, y) for i, x, y in args[0]}
        if result.first >= result.second or result.distance2 != sum(
            (x - y) ** 2 for x, y in zip(coordinates[result.first], coordinates[result.second])
        ):
            raise ValueError("Closest-pair witness does not reproduce the squared distance")
        return result
    if experiment == "multiplication":
        if result != str(int(args[0]) * int(args[1])):
            raise ValueError("Product disagrees with Python's independent integer oracle")
        return len(result)
    raise ValueError(f"Unknown experiment {experiment}")


def verify_agreement(experiment, outcomes):
    comparisons = {
        "chain_exact": ((matrix_chain, exhaustive_chain, "equal"),),
        "drum_exact": ((drum_cut, exhaustive_drum, "equal"), (greedy_drum, drum_cut, "at_most")),
        "drum_scaling": ((greedy_drum, drum_cut, "at_most"),),
        "tour_exact": ((held_karp, brute_tour, "equal"),),
        "tour_heuristic": ((two_opt_tour, nearest_tour, "at_most"),),
        "closest_pair": ((closest_pair, brute_closest, "equal"),),
    }
    for first, second, relation in comparisons.get(experiment, ()):
        if first in outcomes and second in outcomes:
            a, b = outcomes[first], outcomes[second]
            agrees = a == b if relation == "equal" else a <= b
            if not agrees:
                raise ValueError(f"{first.__name__} and {second.__name__} disagree: {a}, {b}")


def benchmark(cases, pool, timeout):
    for module, experiment, sizes, algorithms in SERIES:
        for size in sizes:
            start = time.perf_counter()
            data = prepare_input(experiment, size, cases, pool)
            prep = time.perf_counter() - start
            outcomes, rows = {}, []
            for solver in algorithms:
                result = measure(solver, data.args, timeout)
                note = result.pop("note", "")
                if result["status"] == "OK":
                    try:
                        value = check_witness(experiment, data.args, result.pop("witness"), solver)
                        outcomes[solver] = value
                        note = f"checked_result={value}"
                        if value == "budget_exhausted":
                            result["status"] = "DNF"
                    except (ValueError, TypeError, KeyError, IndexError) as error:
                        result.update(status="FAIL")
                        note = str(error)
                rows.append(dict(module=module, experiment=experiment, algorithm=solver.__name__,
                                 instance="+".join(data.source_ids), size=size, size2=data.size2,
                                 note=f"{RELEASE}; seed={SEED}; input_prep_s={prep:.8f}; {note}", **result))
            try:
                verify_agreement(experiment, outcomes)
            except ValueError as error:
                for row in rows:
                    if row["status"] == "OK":
                        row.update(status="FAIL", note=f"{row['note']}; {error}")
            for row in rows:
                print(f"{experiment:15} {size:4} {row['algorithm']:17} {row['status']}", flush=True)
                yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path, help="extracted course CSV directory")
    parser.add_argument("--output", type=Path, default=Path("results/results_saad_master.csv"))
    parser.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    print(f"Python {platform.python_version()} | {platform.platform()} | {platform.processor()}", flush=True)
    start = time.perf_counter()
    samples, cases, pool = verified_cases(args.master)
    print(f"{RELEASE} checksums verified and inputs loaded in {time.perf_counter() - start:.3f}s")
    print(f"Seed {SEED} sampled cases: {samples}")
    print("Consecutive pool:", ", ".join(case.case_id for case in pool))
    verify_claims([case for case in cases if case.metadata["tier"] == "S"])
    print("Tier S drum, tour, and minimum cover claims verified", flush=True)
    failures = []

    def rows():
        for row in benchmark(cases, pool, args.timeout):
            if row["status"] == "FAIL":
                failures.append(row)
            yield row

    write_results(args.output, rows())
    if failures:
        sys.exit(f"{len(failures)} measurement or verification failures. See {args.output}.")


if __name__ == "__main__":
    main()
