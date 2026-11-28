"""Measure A/B/F on nested inputs derived from the verified master release."""

import argparse
import platform
import time
from collections import defaultdict, deque
from functools import partial
from pathlib import Path

from benchmarks.saad_inputs import RELEASE, SEED, verified_cases
from benchmarks.timing import measure, write_results
from src.cable import plan_cable
from src.inventory import greedy_load, optimal_load
from src.routing import plan_routes

CRATE_SIZES = (16, 32, 64, 128, 256)
GRAPH_SIZES = (32, 64, 128, 256, 512)
SERIES = (
    ("A", "inventory", CRATE_SIZES, (
        ("knapsack", optimal_load, "capacity_cells"),
        ("ratio_greedy", greedy_load, "items_examined"),
    )),
    ("B", "routing", GRAPH_SIZES, (
        ("dijkstra", plan_routes, "directed_relaxations"),
        ("bellman_ford", partial(plan_routes, baseline=True), "directed_relaxations"),
    )),
    ("F", "cable", GRAPH_SIZES, (
        ("kruskal", plan_cable, "edges_examined"),
        ("prim", partial(plan_cable, baseline=True), "heap_pops"),
    )),
)


def bfs_order(roads, source):
    neighbors = defaultdict(list)
    for road in roads:
        u, v = road["u"], road["v"]
        neighbors[u].append(v)
        neighbors[v].append(u)
    order, pending, seen = [], deque([source]), {source}
    while pending:
        u = pending.popleft()
        order.append(u)
        for v in sorted(neighbors[u]):
            if v not in seen:
                seen.add(v)
                pending.append(v)
    return order


def inputs(case, experiment, size, graph_order):
    if experiment == "inventory":
        crates = sorted(case.tables["crates"], key=lambda row: row["crate_id"])
        capacity = (case.metadata["capacity"] * size + len(crates) - 1) // len(crates)
        return (tuple(dict(crate) for crate in crates[:size]), capacity), capacity, "crate_prefix"

    nodes = graph_order[:size]
    included = set(nodes)
    roads = tuple(dict(road) for road in case.tables["roads"]
                  if road["u"] in included and road["v"] in included)
    if experiment == "cable":
        return (roads, tuple(nodes)), len(roads), "hq_bfs_induced_prefix"
    locations = tuple(dict(location) for location in case.tables["locations"]
                      if location["loc_id"] in included)
    return (locations, roads, 0, nodes[-1]), len(roads), "hq_bfs_induced_prefix"


def verify(module, args, primary, baseline):
    if module == "A":
        crates, capacity = args
        by_id = {row["crate_id"]: row for row in crates}
        for result in (primary, baseline):
            selected = [by_id[i] for i in result.crate_ids]
            if (len(set(result.crate_ids)) != len(selected)
                    or sum(row["weight"] for row in selected) != result.total_weight
                    or sum(row["value"] for row in selected) != result.total_value
                    or result.total_weight > capacity):
                raise ValueError("Invalid load witness")
        if primary.total_value < baseline.total_value:
            raise ValueError("Exact load returned less value than greedy")
        return primary.total_value, baseline.total_value
    if module == "B":
        if primary != baseline or primary.cheapest_cost is None:
            raise ValueError("Route solvers disagreed on the connected input")
        return primary.cheapest_cost, baseline.cheapest_cost
    if primary.total_cost != baseline.total_cost:
        raise ValueError("Cable solvers disagreed on tree cost")
    return primary.total_cost, baseline.total_cost


def run(case, timeout):
    graph_order = bfs_order(case.tables["roads"], 0)
    if len(graph_order) < max(GRAPH_SIZES) or len(case.tables["crates"]) < max(CRATE_SIZES):
        raise ValueError(f"{case.case_id} is too small for the planned input ranges")
    for module, experiment, sizes, algorithms in SERIES:
        for size in sizes:
            started = time.perf_counter()
            args, size2, construction = inputs(case, experiment, size, graph_order)
            prep = time.perf_counter() - started
            measured = [measure(solver, args, timeout) for _, solver, _ in algorithms]
            outcomes = ()
            if all(row["status"] == "OK" for row in measured):
                outcomes = verify(module, args, *(row["witness"] for row in measured))
            for i, ((name, _, unit), row) in enumerate(zip(algorithms, measured)):
                row.pop("witness", None)
                notes = row.pop("note", "")
                if outcomes:
                    notes = f"checked_result={outcomes[i]}"
                print(f"{experiment:<12} n={size:<4} {name:<14} {row['status']}", flush=True)
                yield dict(module=module, experiment=experiment, algorithm=name,
                           instance=f"{RELEASE}:{case.case_id}:{construction}", size=size, size2=size2,
                           note=(f"seed={SEED}; implementation=Ali; ops_unit={unit}; "
                                 f"input_prep_s={prep:.8f}; {notes}"), **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/results_abf_master.csv"))
    parser.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    start = time.perf_counter()
    _, _, pool = verified_cases(args.master)
    print(f"Python {platform.python_version()} | {platform.platform()}", flush=True)
    print(f"{RELEASE} verified and loaded in {time.perf_counter() - start:.3f}s", flush=True)
    print(f"Seed {SEED}: first sampled Tier L case {pool[0].case_id}", flush=True)
    failures = []

    def checked_rows():
        for row in run(pool[0], args.timeout):
            if row["status"] == "FAIL":
                failures.append(row)
            yield row

    write_results(args.output, checked_rows())
    if failures:
        parser.exit(1, f"{len(failures)} failed measurements\n")


if __name__ == "__main__":
    main()
