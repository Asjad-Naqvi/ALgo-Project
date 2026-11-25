"""Select and prepare reproducible G/H/I inputs from the verified course release."""

import csv
from pathlib import Path
from typing import NamedTuple

from src.master_data import load_master, verify_sha256
from validator.dataset_schema import HEAD

SEED = 1
TIERS = ("S", "M", "L", "X")
RELEASE = "master_release_v1"
MANIFEST_SHA256 = "03a33bc39dad2988e3120f489c800ffc779b0429e75bbd362f506218ab11bc9d"


class Input(NamedTuple):
    args: tuple
    source_ids: tuple
    size2: object = ""


def verified_cases(directory):
    verify_sha256(directory / "CHECKSUMS.txt", MANIFEST_SHA256)
    manifest = (directory / "CHECKSUMS.txt").read_text(encoding="utf-8")
    hashes = {name: digest for digest, name in (line.split() for line in manifest.splitlines())}
    if set(hashes) != {f"{table}.csv" for table in HEAD}:
        raise ValueError("The checksum manifest must cover all 20 release CSVs")
    for name, digest in hashes.items():
        verify_sha256(directory / name, digest)
    with (directory / "cases.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))

    samples = {}
    for tier in TIERS:
        in_tier = [row["case_id"] for row in rows if row["tier"] == tier]
        samples[tier] = in_tier[SEED % 7::7][:4]
    order = [row["case_id"] for row in rows]
    anchor = order.index(samples["L"][0])
    pool_ids = order[anchor:anchor + 8]
    selected = {case_id for tier in TIERS for case_id in samples[tier]} | set(pool_ids)
    cases = load_master(Path(directory), case_ids=selected)
    return samples, [cases[case_id] for tier in TIERS for case_id in samples[tier]], [
        cases[case_id] for case_id in pool_ids
    ]


def ordered(case, table, column):
    return sorted(case.tables[table], key=lambda row: row[column])


def _site_prefix(cases, size):
    sites, ids = [], []
    for block, case in enumerate(cases):
        ids.append(case.case_id)
        for row in ordered(case, "sites", "site_no"):
            sites.append((len(sites) + 1, row["x"] + 1000 * (block % 100),
                          row["y"] + 1000 * (block // 100)))
            if len(sites) == size:
                return Input((tuple(sites),), tuple(ids))
    raise ValueError(f"Site pool too small for {size} sites")


def _serial_prefix(cases, size):
    operands = ["", ""]
    ids, index = [], 0
    for case in cases:
        ids.append(case.case_id)
        for row in ordered(case, "crates", "crate_id"):
            operands[index % 2] += f"{row['serial']:08d}"
            index += 1
            if min(map(len, operands)) >= size:
                return Input(tuple(number[:size] for number in operands), tuple(ids), size)
    raise ValueError(f"Crate pool too small for two {size}-digit operands")


def prepare_input(experiment, size, samples, pool):
    if experiment == "closest_pair":
        return _site_prefix(pool, size)
    if experiment == "tour_exact":
        case = next(case for case in samples if len(case.tables["sites"]) >= size)
        return _site_prefix((case,), size)
    if experiment == "tour_heuristic":
        return _site_prefix(pool, size)
    if experiment == "multiplication":
        return _serial_prefix(pool, size)

    for case in samples:
        tables, metadata = case.tables, case.metadata
        source = (case.case_id,)
        if experiment.startswith("chain") and len(tables["pipeline_dims"]) >= size + 1:
            rows = ordered(case, "pipeline_dims", "idx")[:size + 1]
            return Input((tuple(row["dim"] for row in rows),), source)
        if experiment.startswith("drum") and len(tables["drum_prices"]) >= size:
            rows = ordered(case, "drum_prices", "length")[:size]
            return Input((tuple(row["price"] for row in rows),), source)
        if experiment.startswith("safety") and metadata["safety_vars"] >= size:
            clauses = tuple(tuple(row[f"lit_{i}"] for i in (1, 2, 3))
                            for row in ordered(case, "safety_rules", "rule_no"))
            prefix = tuple(clause for clause in clauses if max(map(abs, clause)) <= size)
            if prefix:
                return Input((size, prefix), source, len(prefix))
        if experiment == "rations" and len(tables["rations"]) >= size:
            rows = ordered(case, "rations", "item")[:size]
            target = sum(row["value"] for row in rows if row["planted"])
            if target:
                return Input((tuple(row["value"] for row in rows), target), source, target)
        if experiment == "sensor_cover" and metadata["sensor_nodes"] >= size:
            edges = tuple((row["u"], row["v"]) for row in tables["sensor_edges"]
                          if max(row["u"], row["v"]) < size)
            if edges:
                k = sum(row["node"] < size for row in tables["sensor_cover"])
                return Input((size, edges, k), source, k)
    raise ValueError(f"No sampled case supports {experiment} at size {size}")
