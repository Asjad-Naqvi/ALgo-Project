"""Closed tours over site IDs using Manhattan distances."""

from itertools import permutations
from typing import NamedTuple

from src.nearest_sites import site_points

EXACT_TOUR_LIMIT = 16


class Tour(NamedTuple):
    length: int
    route: tuple


def _distances(sites):
    points = sorted(site_points(sites))
    distances = [[abs(x - u) + abs(y - v) for _, u, v in points] for _, x, y in points]
    return tuple(point[0] for point in points), distances


def _length(route, distances):
    return sum(distances[a][b] for a, b in zip(route, route[1:]))


def held_karp(sites, *, count=None):
    ids, distances = _distances(sites)
    n = len(ids)
    if count is not None:
        count["extensions"] = 0
    if n < 2:
        return Tour(0, ids * 2)
    if n > EXACT_TOUR_LIMIT:
        raise ValueError(f"Exact tours support up to {EXACT_TOUR_LIMIT} sites")
    end_mask = (1 << (n - 1)) - 1
    states = [{} for _ in range(end_mask + 1)]
    extensions = 0
    for mask in range(1, end_mask + 1):
        remaining = mask
        while remaining:
            bit = remaining & -remaining
            last = bit.bit_length()
            remaining ^= bit
            previous = mask ^ bit
            if previous == 0:
                states[mask][last] = (distances[0][last], 0)
                extensions += 1
            else:
                best = None
                for parent, (cost, _) in states[previous].items():
                    candidate = (cost + distances[parent][last], parent)
                    if best is None or candidate < best:
                        best = candidate
                    extensions += 1
                states[mask][last] = best
    total, last = min((cost + distances[last][0], last)
                      for last, (cost, _) in states[end_mask].items())
    extensions += n - 1
    mask, reversed_path = end_mask, []
    while last:
        reversed_path.append(ids[last])
        parent = states[mask][last][1]
        mask ^= 1 << (last - 1)
        last = parent
    if count is not None:
        count["extensions"] = extensions
    return Tour(total, (ids[0], *reversed(reversed_path), ids[0]))


def brute_tour(sites, *, count=None):
    ids, distances = _distances(sites)
    if count is not None:
        count["tours"] = 0
    if not ids:
        return Tour(0, ())
    best = None
    trials = 0
    for order in permutations(range(1, len(ids))):
        route = (0, *order, 0)
        candidate = (_length(route, distances), route)
        if best is None or candidate < best:
            best = candidate
        trials += 1
    if count is not None:
        count["tours"] = trials
    return Tour(best[0], tuple(ids[index] for index in best[1]))


def _nearest(sites, improve, count):
    ids, distances = _distances(sites)
    if count is not None:
        count["moves"] = 0
    if not ids:
        return Tour(0, ())
    route, unused = [0], set(range(1, len(ids)))
    moves = 0
    while unused:
        moves += len(unused)
        following = min(unused, key=lambda node: (distances[route[-1]][node], node))
        route.append(following)
        unused.remove(following)
    route.append(0)

    for _ in range(60 if improve else 0):
        changed = False
        for i in range(1, len(ids) - 1):
            for j in range(i + 1, len(ids)):
                a, b, c, d = route[i - 1], route[i], route[j], route[j + 1]
                moves += 1
                if distances[a][c] + distances[b][d] < distances[a][b] + distances[c][d]:
                    route[i:j + 1] = reversed(route[i:j + 1])
                    changed = True
        if not changed:
            break
    if count is not None:
        count["moves"] = moves
    return Tour(_length(route, distances), tuple(ids[index] for index in route))


def nearest_tour(sites, *, count=None):
    return _nearest(sites, False, count)


def two_opt_tour(sites, *, count=None):
    return _nearest(sites, True, count)


def plan_tour(sites):
    """Return (tour, is_exact) with a tractable solver for the input size."""
    sites = tuple(sites)
    if len(sites) <= EXACT_TOUR_LIMIT:
        return held_karp(sites), True
    return two_opt_tour(sites), False
