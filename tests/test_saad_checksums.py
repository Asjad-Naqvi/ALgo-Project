import random
import unittest

from src.checksums import KARATSUBA_CUTOFF, karatsuba, schoolbook


class ChecksumTests(unittest.TestCase):
    def test_zero_and_leading_zeros(self):
        for solver in (schoolbook, karatsuba):
            self.assertEqual(solver("000", "0076"), "0")
            self.assertEqual(solver("0056", "00007"), "392")
            self.assertEqual(solver("999", "999"), "998001")

    def test_seeded_sizes_across_cutoff_and_unbalanced(self):
        rng = random.Random(1)
        for a, b in ((1, 100), (31, 33), (32, 32), (33, 33), (33, 300),
                     (63, 97), (128, 128), (257, 380), (1024, 1024), (130, 1000)):
            left = "7" + "".join(rng.choices("0123456789", k=a - 1))
            right = "9" + "".join(rng.choices("0123456789", k=b - 1))
            expected = str(int(left) * int(right))
            self.assertEqual(karatsuba(left, right), expected)
            self.assertEqual(schoolbook(left, right), expected)

    def test_karatsuba_uses_three_half_products(self):
        size = 2 * KARATSUBA_CUTOFF
        counts = {}
        karatsuba("9" * size, "8" * size, count=counts)
        self.assertEqual(counts["digit_products"], 3 * KARATSUBA_CUTOFF ** 2)

    def test_malformed_operands(self):
        for value in ("", "12a", "-2", " 3", "１２", 7):
            for solver in (schoolbook, karatsuba):
                with self.assertRaises(ValueError):
                    solver(value, "1")
