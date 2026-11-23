"""Matrix-chain ordering and exact-length drum cutting."""

from fractions import Fraction
from typing import NamedTuple


class ChainPlan(NamedTuple):
    cost: int
    order: object


class DrumPlan(NamedTuple):
    value: int
    cuts: tuple


def _dimensions(dimensions):
    dimensions = tuple(dimensions)
    if len(dimensions) < 2 or any(type(d) is not int or d <= 0 for d in dimensions):
        raise ValueError("Provide at least two positive integer dimensions")
    return dimensions


def matrix_chain(dimensions, *, count=None):
    """Return cost and a nested tuple of one-based matrix IDs."""
    dims = _dimensions(dimensions)
    n = len(dims) - 1
    costs = [[0] * n for _ in range(n)]
    splits = [[None] * n for _ in range(n)]
    operations = 0
    for width in range(2, n + 1):
        for left in range(n - width + 1):
            right = left + width - 1
            best = None
            for cut in range(left, right):
                cost = costs[left][cut] + costs[cut + 1][right] + dims[left] * dims[cut + 1] * dims[right + 1]
                operations += 1
                if best is None or cost < best:
                    best, splits[left][right] = cost, cut
            costs[left][right] = best

    def order(left, right):
        if left == right:
            return left + 1
        cut = splits[left][right]
        return order(left, cut), order(cut + 1, right)

    if count is not None:
        count["splits"] = operations
    return ChainPlan(costs[0][-1], order(0, n - 1))


def exhaustive_chain(dimensions, *, count=None):
    dims = _dimensions(dimensions)
    operations = 0

    def plans(left, right):
        nonlocal operations
        if left == right:
            yield ChainPlan(0, left + 1)
            return
        for cut in range(left, right):
            for a in plans(left, cut):
                for b in plans(cut + 1, right):
                    operations += 1
                    yield ChainPlan(a.cost + b.cost + dims[left] * dims[cut + 1] * dims[right + 1],
                                    (a.order, b.order))

    result = min(plans(0, len(dims) - 2), key=lambda plan: plan.cost)
    if count is not None:
        count["splits"] = operations
    return result


def _drum(prices, length):
    prices = tuple(prices)
    length = len(prices) if length is None else length
    if type(length) is not int or length < 0 or (length and not prices):
        raise ValueError("Drum length must be nonnegative and positive lengths need prices")
    if any(type(price) is not int or price < 0 for price in prices):
        raise ValueError("Prices must be nonnegative integers in length order")
    return prices, length


def drum_cut(prices, length=None, *, count=None):
    prices, length = _drum(prices, length)
    values, first = [0] * (length + 1), [0] * (length + 1)
    operations = 0
    for remaining in range(1, length + 1):
        best = -1
        for cut in range(1, min(remaining, len(prices)) + 1):
            candidate = prices[cut - 1] + values[remaining - cut]
            operations += 1
            if candidate > best:
                best, first[remaining] = candidate, cut
        values[remaining] = best
    cuts = []
    remaining = length
    while remaining:
        cuts.append(first[remaining])
        remaining -= first[remaining]
    if count is not None:
        count["cut_candidates"] = operations
    return DrumPlan(values[length], tuple(cuts))


def exhaustive_drum(prices, length=None, *, count=None):
    prices, length = _drum(prices, length)
    operations = 0

    def search(remaining):
        nonlocal operations
        if not remaining:
            return DrumPlan(0, ())
        best = DrumPlan(-1, ())
        for cut in range(1, min(remaining, len(prices)) + 1):
            operations += 1
            rest = search(remaining - cut)
            if prices[cut - 1] + rest.value > best.value:
                best = DrumPlan(prices[cut - 1] + rest.value, (cut,) + rest.cuts)
        return best

    result = search(length)
    if count is not None:
        count["cut_candidates"] = operations
    return result


def greedy_drum(prices, length=None, *, count=None):
    prices, remaining = _drum(prices, length)
    ranked = sorted(range(1, len(prices) + 1),
                    key=lambda cut: (-Fraction(prices[cut - 1], cut), cut))
    value, cuts, operations = 0, [], 0
    for cut in ranked:
        if not remaining:
            break
        operations += 1
        quantity, remaining = divmod(remaining, cut)
        value += quantity * prices[cut - 1]
        cuts.extend([cut] * quantity)
    if count is not None:
        count["cut_candidates"] = operations
    return DrumPlan(value, tuple(cuts))
