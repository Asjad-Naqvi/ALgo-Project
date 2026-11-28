"""Export checked campaign evidence for the Day 6 draft."""

import argparse
from collections import deque
from pathlib import Path

from benchmarks.timing import write_results
from src.campaign_engine import prepare_day, run_campaign
from src.master_data import load_master
from tests.reference_scheduling import exhaustive_scheduling

CASE_IDS = ("1-01", "1-08", "1-21", "1-41", "1-47")
EXACT_WINDOW_LIMIT = 18
FIELDS = (
    "case_id", "tier", "day", "mode", "origin", "target", "status", "closed_roads",
    "reachable_sites", "route_cost", "route_hops", "fewest_hops", "cable_cost",
    "capacity", "load_weight", "load_value", "available_windows", "window_count",
    "window_value", "window_reference", "alarm_count", "last_alarm_tick",
)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def connected(start, adjacency):
    queue, seen = deque([start]), {start}
    while queue:
        for neighbor in adjacency.get(queue.popleft(), ()):
            if neighbor not in seen:
                queue.append(neighbor)
                seen.add(neighbor)
    return seen


def checked_day(case, inputs, result, window_reference):
    target, day = inputs["target"], inputs["day"]
    detail = f"{case.case_id} day {day} {result['mode']}"
    require(result["origin"] == 0 and target == result["target"], f"{detail}: wrong origin or target")
    roads = {row["road_no"]: row for row in inputs["open_roads"]}
    require(result["closed_road_nos"] == inputs["closed_road_nos"] and
            set(roads).isdisjoint(result["closed_road_nos"]), f"{detail}: inconsistent closure set")
    steps, adjacency = {}, {}
    for road in roads.values():
        u, v = road["u"], road["v"]
        steps[(u, v)] = steps[(v, u)] = road["minutes"]
        adjacency.setdefault(u, set()).add(v)
        adjacency.setdefault(v, set()).add(u)
    reachable = connected(0, adjacency)
    require(reachable == set(result["reachable_ids"]), f"{detail}: incorrect HQ component")
    require((target in reachable) == (result["status"] == "completed"),
            f"{detail}: inconsistent reachability")
    require(result["end_location"] == (target if target in reachable else 0),
            f"{detail}: wrong ending location")
    path, fewest = result["cheapest_path"], result["fewest_roads_path"]
    if target in reachable:
        penalties = {row["loc_id"]: row["penalty"] for row in inputs["locations"]}
        for route in (path, fewest):
            require(route[0] == 0 and route[-1] == target, f"{detail}: wrong path endpoints")
            require(all((a, b) in steps for a, b in zip(route, route[1:])), f"{detail}: invalid path")
        cost = sum(steps[a, b] + penalties[b] for a, b in zip(path, path[1:]))
        require(cost == result["route_cost"], f"{detail}: wrong directed cost")
    else:
        require(path is None and fewest is None and result["route_cost"] is None,
                f"{detail}: route reported for unreachable destination")

    cable = result["cable_road_ids"]
    adjacency = {}
    for edge_id in cable:
        u, v = roads[edge_id]["u"], roads[edge_id]["v"]
        adjacency.setdefault(u, set()).add(v)
        adjacency.setdefault(v, set()).add(u)
    require(len(cable) == len(reachable) - 1 and connected(0, adjacency) == reachable,
            f"{detail}: cable does not form a spanning tree")
    require(sum(roads[edge]["cable"] for edge in cable) == result["cable_cost"],
            f"{detail}: incorrect cable cost")

    inventory = {row["crate_id"]: row for row in inputs["crates"]}
    selected = result["selected_crates"]
    require(len(selected) == len(set(selected)), f"{detail}: reused crate")
    for field in ("weight", "value"):
        require(sum(inventory[i][field] for i in selected) == result[f"load_{field}"],
                f"{detail}: incorrect load total")
    require(result["load_weight"] <= inputs["capacity"], f"{detail}: exceeded capacity")
    if day == 7 or target not in reachable:
        require(not selected, f"{detail}: loading was forbidden")

    windows = {row["window_id"]: row for row in inputs["windows"]}
    for key in ("count_window_ids", "value_window_ids"):
        selection = sorted((windows[i] for i in result[key]), key=lambda row: row["start"])
        require(len(result[key]) == len(set(result[key])), f"{detail}: repeated window")
        require(all(a["finish"] <= b["start"] for a, b in zip(selection, selection[1:])),
                f"{detail}: incompatible windows")
    require(len(result["count_window_ids"]) == result["window_count"] and
            sum(windows[i]["value"] for i in result["value_window_ids"]) == result["window_value"],
            f"{detail}: incorrect window totals")
    if window_reference is not None:
        require(window_reference == (result["window_count"], result["window_value"]),
                f"{detail}: exhaustive scheduling disagreement")

    events = {row["alarm_id"]: row for row in inputs["incidents"]}
    releases = result["alarm_dispatch"]
    require(sorted(row["alarm_id"] for row in releases) == sorted(events),
            f"{detail}: alarm missing or duplicated")
    ticks = [row["release_tick"] for row in releases]
    require(ticks == sorted(set(ticks)) and
            all(row["release_tick"] >= events[row["alarm_id"]]["tick"] for row in releases),
            f"{detail}: invalid alarm release tick")
    return dict(
        case_id=case.case_id, tier=case.metadata["tier"], day=day, mode=result["mode"], origin=0,
        target=target, status=result["status"], closed_roads=len(result["closed_road_nos"]),
        reachable_sites=len(reachable), route_cost=result["route_cost"],
        route_hops=len(path) - 1 if path else None, fewest_hops=len(fewest) - 1 if fewest else None,
        cable_cost=result["cable_cost"], capacity=inputs["capacity"], load_weight=result["load_weight"],
        load_value=result["load_value"], available_windows=len(windows),
        window_count=result["window_count"], window_value=result["window_value"],
        window_reference="OK" if window_reference is not None else "DNF",
        alarm_count=len(ticks), last_alarm_tick=ticks[-1] if ticks else None,
    )


def campaign_rows(cases):
    for case in cases.values():
        primary, baseline = (run_campaign(case, mode) for mode in ("primary", "baseline"))
        require(len(primary) == len(baseline) == 7, f"{case.case_id}: incomplete campaign")
        for day, (p, b) in enumerate(zip(primary, baseline), 1):
            require(p["day"] == b["day"] == day, f"{case.case_id}: incorrect day order")
            for key in ("status", "route_cost", "cable_cost", "alarm_dispatch"):
                require(p[key] == b[key], f"{case.case_id} day {day}: disagreement on {key}")
            require(p["load_value"] >= b["load_value"], f"{case.case_id}: greedy exceeded optimum")
            inputs = prepare_day(case, day)
            reference = (exhaustive_scheduling(inputs["windows"])
                         if len(inputs["windows"]) <= EXACT_WINDOW_LIMIT else None)
            for result in (p, b):
                yield checked_day(case, inputs, result, reference)
        print(f"{case.case_id} ({case.metadata['tier']}): seven days checked in both modes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/analysis/campaign.csv"))
    args = parser.parse_args()
    cases = load_master(args.master, case_ids=CASE_IDS)
    write_results(args.output, campaign_rows(cases), fields=FIELDS)


if __name__ == "__main__":
    main()
