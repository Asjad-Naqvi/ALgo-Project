import random
import unittest

from src.hard_planning import (
    brute_cover, brute_rations, brute_safety, covers, dpll, satisfies, subset_sum,
    vertex_cover, walksat,
)
from src.site_tours import brute_tour, held_karp, nearest_tour, plan_tour, two_opt_tour


class HardPlanningTests(unittest.TestCase):
    def test_safety_witness_and_contradiction(self):
        clauses = ((1, 2, -3), (-1,), (3,))
        for solver in (dpll, brute_safety, walksat):
            assignment = solver(3, clauses)
            self.assertIsNotNone(assignment)
            self.assertTrue(satisfies(clauses, assignment))
        self.assertIsNone(dpll(1, ((-1,), (1,))))
        self.assertIsNone(dpll(0, ((),)))
        self.assertEqual(dpll(0, ()), ())

    def test_rations_do_not_reuse_items(self):
        self.assertEqual(subset_sum((2, 6, 3), 5), (0, 2))
        self.assertIsNone(subset_sum((2, 6), 4))
        self.assertEqual(subset_sum((), 0), ())

    def test_tour_uses_manhattan_and_closes(self):
        sites = ((9, 0, 0), (4, 2, 2), (5, 2, 0), (1, 0, 2))
        tour = held_karp(sites)
        self.assertEqual(tour.length, 8)
        self.assertEqual(tour.route[0], tour.route[-1])
        self.assertEqual(set(tour.route[:-1]), {1, 4, 5, 9})
        self.assertEqual(tour.length, brute_tour(sites).length)
        self.assertLessEqual(two_opt_tour(sites).length, nearest_tour(sites).length)
        self.assertFalse(plan_tour([(i, i, i) for i in range(17)])[1])
        self.assertEqual(held_karp(()), (0, ()))

    def test_sensor_cover_budget_and_self_loop(self):
        edges = ((0, 1), (0, 2), (0, 3), (4, 4))
        self.assertEqual(vertex_cover(5, edges, 2), (0, 4))
        self.assertIsNone(vertex_cover(5, edges, 1))
        self.assertEqual(vertex_cover(0, (), 0), ())

    def test_seeded_inputs_match_exact_references(self):
        rng = random.Random(1)
        for _ in range(30):
            n = rng.randrange(3, 8)
            clauses = [tuple(lit * rng.choice((-1, 1))
                             for lit in rng.sample(range(1, n + 1), 3))
                       for _ in range(4 * n)]
            assignment = dpll(n, clauses)
            self.assertEqual(assignment is None, brute_safety(n, clauses) is None)
            if assignment is not None:
                self.assertTrue(satisfies(clauses, assignment))

            quantities = [rng.randrange(1, 20) for _ in range(n)]
            target = rng.randrange(40)
            items = subset_sum(quantities, target)
            self.assertEqual(items is None, brute_rations(quantities, target) is None)
            if items is not None:
                self.assertEqual(sum(quantities[i] for i in items), target)

            edges = [(a, b) for a in range(n) for b in range(a + 1, n) if rng.getrandbits(1)]
            k = rng.randrange(n)
            chosen = vertex_cover(n, edges, k)
            self.assertEqual(chosen is None, brute_cover(n, edges, k) is None)
            if chosen is not None:
                self.assertLessEqual(len(chosen), k)
                self.assertTrue(covers(edges, chosen))

            sites = [(i, rng.randrange(20), rng.randrange(20)) for i in range(n)]
            self.assertEqual(held_karp(sites).length, brute_tour(sites).length)
            self.assertLessEqual(two_opt_tour(sites).length, nearest_tour(sites).length)

    def test_malformed_inputs(self):
        with self.assertRaises(ValueError):
            dpll(3, ((4,),))
        with self.assertRaises(ValueError):
            subset_sum((0,), 1)
        with self.assertRaises(ValueError):
            vertex_cover(2, ((0, 2),), 1)
