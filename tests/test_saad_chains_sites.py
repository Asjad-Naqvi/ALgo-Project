import random
import unittest

from src.chains_cuts import drum_cut, exhaustive_chain, exhaustive_drum, greedy_drum, matrix_chain
from src.nearest_sites import brute_closest, closest_pair


class ChainsAndSitesTests(unittest.TestCase):
    def test_chain_scalar_cost_and_bracketing(self):
        plan = matrix_chain((30, 35, 15, 5, 10, 20, 25))
        self.assertEqual(plan.cost, 15125)
        self.assertEqual(plan.order, ((1, (2, 3)), ((4, 5), 6)))
        self.assertEqual(matrix_chain((2, 7)), (0, 1))
        self.assertEqual(matrix_chain((9, 2, 6, 3)), exhaustive_chain((9, 2, 6, 3)))

    def test_drum_greedy_counterexample(self):
        prices = (1, 5, 8, 9)
        self.assertEqual(drum_cut(prices), (10, (2, 2)))
        self.assertEqual(drum_cut(prices), exhaustive_drum(prices))
        self.assertEqual(greedy_drum(prices), (9, (3, 1)))
        self.assertEqual(drum_cut((), 0), (0, ()))

    def test_cross_partition_tie_and_duplicate_coordinates(self):
        self.assertEqual(closest_pair([(8, 0, 0), (3, 4, 0), (2, 5, 0), (1, 9, 0)]), (1, 2, 3))
        self.assertEqual(closest_pair([(8, 0, 0), (3, 0, 0), (2, 1, 0), (1, 1, 0)]), (0, 1, 2))
        self.assertIsNone(closest_pair([(7, 0, 0)]))

    def test_seeded_closest_pairs_match_brute_force(self):
        rng = random.Random(1)
        for n in range(2, 64):
            points = [(i, rng.randrange(15), rng.randrange(15)) for i in range(n)]
            self.assertEqual(closest_pair(points), brute_closest(points))

    def test_malformed_inputs(self):
        with self.assertRaises(ValueError):
            matrix_chain((4, 0, 2))
        with self.assertRaises(ValueError):
            drum_cut((1, -2))
        with self.assertRaises(ValueError):
            closest_pair([(4, 0, 0), (4, 5, 9)])
