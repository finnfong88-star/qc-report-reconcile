import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from reconcile import compare, load

ROOT = Path(__file__).resolve().parent
LEFT = ROOT / "examples" / "inspection.csv"
RIGHT = ROOT / "examples" / "dashboard.csv"
HEADER = LEFT.read_text(encoding="utf-8").splitlines()[0]


class ReconcileTests(unittest.TestCase):
    def fixture(self, body):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "input.csv"
        path.write_text(HEADER + "\n" + body, encoding="utf-8-sig")
        return path

    def test_equal_totals_can_hide_field_differences(self):
        report = compare(load(LEFT), load(RIGHT))
        self.assertEqual(report["left_totals"], report["right_totals"])
        self.assertEqual(report["field_difference_count"], 3)
        self.assertEqual([r["batch_id"] for r in report["changed_batches"]], ["0001", "0002"])
        self.assertEqual(report["changed_batches"][1]["fields"]["workshop"]["right"], "Workshop-C")
        self.assertEqual(report["changed_batches"][0]["right_line"], 3)

    def test_one_sided_rows_and_leading_zero(self):
        right = self.fixture("1,Workshop-A,50,4,ACC\n")
        report = compare(load(LEFT), load(right))
        self.assertEqual([r["batch_id"] for r in report["only_left"]], ["0001", "0002"])
        self.assertEqual(report["only_right"], [{"batch_id": "1", "line": 2}])

    def test_duplicate_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate batch_id"):
            load(self.fixture("0001,A,5,0,ACC\n0001,B,5,0,ACC\n"))

    def test_blank_quantity_is_not_zero(self):
        with self.assertRaisesRegex(ValueError, "defect_qty"):
            load(self.fixture("0001,A,5,,ACC\n"))

    def test_cli(self):
        for left, right, code in [(LEFT, LEFT, 0), (LEFT, RIGHT, 1),
                                  (LEFT, LEFT.with_name("missing.csv"), 2)]:
            outcome = subprocess.run([sys.executable, str(ROOT / "reconcile.py"), str(left), str(right)],
                                     capture_output=True, text=True)
            self.assertEqual(outcome.returncode, code)
            if code != 2:
                self.assertIn("changed_batches", json.loads(outcome.stdout))
            else:
                self.assertIn("Input error", outcome.stderr)


if __name__ == "__main__":
    unittest.main()
