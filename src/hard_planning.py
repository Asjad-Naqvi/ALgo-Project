"""Safety, ration, and sensor solvers with witnesses and small references."""

from collections import Counter
from itertools import combinations, product
from random import Random


def _rules(n, clauses):
    clauses = tuple(tuple(clause) for clause in clauses)
    if type(n) is not int or n < 0:
        raise ValueError("The switch count must be a nonnegative integer")
    for clause in clauses:
        if len(clause) > 3 or any(type(lit) is not int or not 1 <= abs(lit) <= n for lit in clause):
            raise ValueError("Each clause needs up to three valid signed switch IDs")
    return tuple(tuple(dict.fromkeys(clause)) for clause in clauses)


def satisfies(clauses, assignment):
    """Check a witness indexed by switch ID minus one."""
    return all(any(assignment[abs(lit) - 1] == (lit > 0) for lit in clause)
               for clause in clauses)


def dpll(n, clauses, *, count=None):
    clauses = _rules(n, clauses)
    nodes = 0

    def search(pending, assignment):
        nonlocal nodes
        nodes += 1
        while pending:
            if any(not clause for clause in pending):
                return None
            unit = next((clause[0] for clause in pending if len(clause) == 1), None)
            if unit is None:
                break
            assignment[abs(unit)] = unit > 0
            pending = restrict(pending, unit)
        if not pending:
            return tuple(assignment.get(switch, False) for switch in range(1, n + 1))
        frequency = Counter(lit for clause in pending for lit in clause)
        chosen = max(frequency, key=lambda lit: (frequency[lit], -abs(lit), lit))
        for lit in (chosen, -chosen):
            trial = search(restrict(pending, lit), {**assignment, abs(lit): lit > 0})
            if trial is not None:
                return trial
        return None

    def restrict(pending, lit):
        return tuple(tuple(value for value in clause if value != -lit)
                     for clause in pending if lit not in clause)

    result = search(clauses, {})
    if count is not None:
        count["nodes"] = nodes
    return result


def brute_safety(n, clauses, *, count=None):
    clauses = _rules(n, clauses)
    result = None
    trials = 0
    for assignment in product((False, True), repeat=n):
        trials += 1
        if satisfies(clauses, assignment):
            result = assignment
            break
    if count is not None:
        count["assignments"] = trials
    return result


def walksat(n, clauses, *, seed=1, restarts=4, flips=None, count=None):
    """Return a witness or None when the deterministic search budget runs out."""
    clauses = _rules(n, clauses)
    if count is not None:
        count["steps"] = 0
    if any(not clause for clause in clauses):
        return None
    rng = Random(seed)
    budget = 10 * n if flips is None else flips
    steps = 0
    for _ in range(restarts):
        assignment = [bool(rng.getrandbits(1)) for _ in range(n)]
        for step in range(budget + 1):
            steps += 1
            unsatisfied = [clause for clause in clauses if not any(
                assignment[abs(lit) - 1] == (lit > 0) for lit in clause
            )]
            if not unsatisfied:
                if count is not None:
                    count["steps"] = steps
                return tuple(assignment)
            if step == budget:
                break
            variables = sorted({abs(lit) - 1 for lit in rng.choice(unsatisfied)})
            if rng.random() < 0.5:
                chosen = rng.choice(variables)
            else:
                def broken(variable):
                    assignment[variable] = not assignment[variable]
                    failures = sum(not any(assignment[abs(lit) - 1] == (lit > 0)
                                           for lit in clause) for clause in clauses)
                    assignment[variable] = not assignment[variable]
                    return failures

                chosen = min(variables, key=broken)
            assignment[chosen] = not assignment[chosen]
    if count is not None:
        count["steps"] = steps
    return None


def _ration_inputs(values, target):
    values = tuple(values)
    if type(target) is not int or target < 0 or any(type(v) is not int or v <= 0 for v in values):
        raise ValueError("Ration quantities must be positive integers and target nonnegative")
    return values


def subset_sum(values, target, *, count=None):
    """Return selected zero-based item indices, each used once."""
    values = _ration_inputs(values, target)
    transitions = 0
    if count is not None:
        count["transitions"] = 0
    if not target:
        return ()
    if sum(values) < target:
        return None
    parent = [-1] * (target + 1)
    parent[0] = -2
    upper = 0
    for item, value in enumerate(values):
        for subtotal in range(min(upper, target - value), -1, -1):
            transitions += 1
            if parent[subtotal] != -1 and parent[subtotal + value] == -1:
                parent[subtotal + value] = item
        upper = min(target, upper + value)
        if parent[target] != -1:
            break
    if count is not None:
        count["transitions"] = transitions
    if parent[target] == -1:
        return None
    result = []
    while target:
        item = parent[target]
        result.append(item)
        target -= values[item]
    return tuple(reversed(result))


def brute_rations(values, target, *, count=None):
    values = _ration_inputs(values, target)
    trials = 0
    for size in range(len(values) + 1):
        for items in combinations(range(len(values)), size):
            trials += 1
            if sum(values[i] for i in items) == target:
                if count is not None:
                    count["subsets"] = trials
                return items
    if count is not None:
        count["subsets"] = trials
    return None


def _graph(n, edges, k):
    if type(n) is not int or type(k) is not int or n < 0 or k < 0:
        raise ValueError("The node count and budget must be nonnegative integers")
    pairs = set()
    for u, v in edges:
        if type(u) is not int or type(v) is not int or not (0 <= u < n and 0 <= v < n):
            raise ValueError("Sensor endpoints must be valid zero-based node IDs")
        pairs.add((min(u, v), max(u, v)))
    return tuple(sorted(pairs))


def covers(edges, nodes):
    nodes = set(nodes)
    return all(u in nodes or v in nodes for u, v in edges)


def vertex_cover(n, edges, k, *, count=None):
    edges = _graph(n, edges, k)
    nodes = 0

    def search(pending, budget):
        nonlocal nodes
        nodes += 1
        forced = []
        while pending and budget > 0:
            degrees = Counter(node for edge in pending for node in set(edge))
            loop = next((u for u, v in pending if u == v), None)
            largest = max(degrees, key=lambda node: (degrees[node], -node))
            selected = loop if loop is not None else largest
            # Without this node each of its distinct neighbours would need a sensor.
            if loop is None and degrees[largest] <= budget:
                break
            forced.append(selected)
            pending = tuple(edge for edge in pending if selected not in edge)
            budget -= 1
        if not pending:
            return tuple(forced)
        if budget <= 0:
            return None
        matched = set()
        for u, v in pending:
            if u not in matched and v not in matched:
                matched.update((u, v))
                if len(matched) > 2 * budget:
                    return None
        a, b = max(pending, key=lambda edge: (degrees[edge[0]] + degrees[edge[1]],
                                              -edge[0], -edge[1]))
        for node in sorted((a, b), key=lambda node: (-degrees[node], node)):
            rest = search(tuple(edge for edge in pending if node not in edge), budget - 1)
            if rest is not None:
                return (*forced, node, *rest)
        return None

    result = search(edges, min(n, k))
    if count is not None:
        count["nodes"] = nodes
    return None if result is None else tuple(sorted(result))


def brute_cover(n, edges, k, *, count=None):
    edges = _graph(n, edges, k)
    trials = 0
    for size in range(min(n, k) + 1):
        for chosen in combinations(range(n), size):
            trials += 1
            if covers(edges, chosen):
                if count is not None:
                    count["covers"] = trials
                return chosen
    if count is not None:
        count["covers"] = trials
    return None
