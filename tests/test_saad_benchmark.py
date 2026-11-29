import unittest
from types import SimpleNamespace

from benchmarks.saad_inputs import prepare_input
from benchmarks.timing import measure
from src.chains_cuts import matrix_chain


class BenchmarkTests(unittest.TestCase):
    def test_site_and_serial_pooling_preserves_consecutive_order(self):
        def case(case_id, serials):
            return SimpleNamespace(case_id=case_id, tables={
                "crates": tuple({"crate_id": i, "serial": serial}
                                for i, serial in reversed(list(enumerate(serials)))),
                "sites": ({"site_no": 0, "x": 3, "y": 4},),
            })

        first = case("1-41", (12345678,))
        second = case("1-42", (88776655, 11223344, 55667788))
        pool = (first, second)
        data = prepare_input("closest_pair", 2, (), pool)
        self.assertEqual(data.args, (((1, 3, 4), (2, 1003, 4)),))
        self.assertEqual(data.source_ids, ("1-41", "1-42"))
        data = prepare_input("multiplication", 10, (), pool)
        self.assertEqual(data.args, ("1234567811", "8877665555"))
        self.assertEqual(data.source_ids, ("1-41", "1-42"))

    def test_measure_records_witness_count_timing_and_memory(self):
        result = measure(matrix_chain, ((2, 3, 4),))
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["ops"], 1)
        self.assertEqual(result["witness"].cost, 24)
        self.assertGreater(result["time_s"], 0)
        self.assertGreater(result["mem_bytes"], 0)

    def test_measure_reports_worker_failure_and_timeout(self):
        self.assertEqual(measure(matrix_chain, ((3, 0),))["status"], "FAIL")
        self.assertEqual(measure(matrix_chain, ((3, 4),), timeout=0.001)["status"], "DNF")
