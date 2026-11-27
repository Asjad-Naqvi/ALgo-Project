"""Isolated, single-thread benchmark measurements and the course CSV format."""

import csv
import multiprocessing
import statistics
import time
import traceback
import tracemalloc

FIELDS = (
    "module", "experiment", "algorithm", "instance", "size", "size2",
    "time_s", "time_iqr_s", "ops", "mem_bytes", "status", "note",
)


def _measure(worker, solver, args):
    try:
        solver(*args)
        samples = []
        for _ in range(5):
            started = time.perf_counter_ns()
            result = solver(*args)
            samples.append((time.perf_counter_ns() - started) / 1e9)
            del result
        q1, _, q3 = statistics.quantiles(samples, method="inclusive")

        tracemalloc.start()
        solver(*args)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        counts = {}
        solver_result = solver(*args, count=counts)
        worker.send(dict(time_s=statistics.median(samples), time_iqr_s=q3 - q1,
                         mem_bytes=peak, ops=sum(counts.values()), status="OK", witness=solver_result))
    except Exception:
        worker.send(dict(status="FAIL", note=traceback.format_exc().strip()))
    finally:
        worker.close()


def measure(solver, args, timeout=300):
    """Time prepared inputs; use distinct passes for memory and counters."""
    context = multiprocessing.get_context("spawn")
    reader, writer = context.Pipe(duplex=False)
    with reader, writer:
        process = context.Process(target=_measure, args=(writer, solver, args))
        process.start()
        writer.close()
        try:
            if reader.poll(timeout):
                try:
                    return reader.recv()
                except EOFError:
                    return dict(status="FAIL", note="Worker exited without a measurement.")
            return dict(status="DNF", note=f"Worker exceeded {timeout:g} seconds.")
        finally:
            process.join(timeout=0.1)
            if process.is_alive():
                process.kill()
                process.join()
            process.close()


def write_results(path, rows, *, fields=FIELDS):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
            stream.flush()
