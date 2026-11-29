"""Closest pair over (site ID, x, y) triples using squared Euclidean distance."""

from itertools import combinations
from typing import NamedTuple


class SitePair(NamedTuple):
    distance2: int
    first: int
    second: int


def site_points(sites):
    points = tuple(map(tuple, sites))
    if any(len(point) != 3 or any(type(value) is not int for value in point) for point in points):
        raise ValueError("Each site requires an integer ID and two integer coordinates")
    if len({point[0] for point in points}) != len(points):
        raise ValueError("Site IDs must be unique")
    return points


def _pair(a, b):
    return SitePair((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2, *sorted((a[0], b[0])))


def brute_closest(sites, *, count=None):
    points = site_points(sites)
    if count is not None:
        count["distances"] = len(points) * (len(points) - 1) // 2
    return min((_pair(a, b) for a, b in combinations(points, 2)), default=None)


def closest_pair(sites, *, count=None):
    """Return the closest pair, breaking ties by the two ascending site IDs."""
    points = sorted(site_points(sites), key=lambda p: (p[1], p[2], p[0]))
    if len(points) < 2:
        return None
    operations = 0

    def evaluate(a, b):
        nonlocal operations
        operations += 1
        return _pair(a, b)

    def search(by_x, by_y):
        if len(by_x) <= 3:
            return min(evaluate(a, b) for a, b in combinations(by_x, 2))
        middle = len(by_x) // 2
        dividing_x = by_x[middle][1]
        left_ids = {point[0] for point in by_x[:middle]}
        left_y, right_y = [], []
        for point in by_y:
            (left_y if point[0] in left_ids else right_y).append(point)
        best = min(search(by_x[:middle], left_y), search(by_x[middle:], right_y))
        strip = [p for p in by_y if (p[1] - dividing_x) ** 2 <= best.distance2]
        for i, a in enumerate(strip):
            for j in range(i + 1, len(strip)):
                b = strip[j]
                if (b[2] - a[2]) ** 2 > best.distance2:
                    break
                best = min(best, evaluate(a, b))
        return best

    coincident = (evaluate(a, b) for a, b in zip(points, points[1:]) if a[1:] == b[1:])
    best = min(coincident, default=None)
    if best is None:
        best = search(points, sorted(points, key=lambda p: (p[2], p[1], p[0])))
    if count is not None:
        count["distances"] = operations
    return best
