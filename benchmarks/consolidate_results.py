"""Combine the team's selected benchmark CSVs with row-level provenance."""

import argparse
import csv
from pathlib import Path

from benchmarks.timing import FIELDS, write_results


def combined_rows(sources):
    rows = []
    seen = set()
    for contributor, scope, path in sources:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if tuple(reader.fieldnames or ()) != FIELDS:
                raise ValueError(f"{path}: benchmark columns do not match the course schema")
            for row in reader:
                if None in row or None in row.values() or row["status"] not in {"OK", "DNF", "FAIL"}:
                    raise ValueError(f"{path}:{reader.line_num}: invalid benchmark row")
                key = tuple(row[field] for field in FIELDS[:6])
                if key in seen:
                    raise ValueError(f"{path}:{reader.line_num}: duplicate measurement {key}")
                seen.add(key)
                row["note"] = f"contributor={contributor}; scope={scope}; {row['note']}"
                rows.append(row)
    return sorted(rows, key=lambda row: (row["module"], row["experiment"], int(row["size"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--abf", type=Path, default=Path("results/results_abf_master.csv"))
    parser.add_argument("--sameer", type=Path,
                        default=Path("results/results_sameer_master_benchmarks.csv"))
    parser.add_argument("--saad", type=Path, default=Path("results/results_saad_master.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/results.csv"))
    args = parser.parse_args()
    sources = (
        ("Saad", "master_release_v1", args.abf),
        ("Sameer", "master_release_v1", args.sameer),
        ("Saad", "master_release_v1", args.saad),
    )
    rows = combined_rows(sources)
    write_results(args.output, rows)
    print(f"Combined {len(rows)} rows in {args.output}")


if __name__ == "__main__":
    main()
