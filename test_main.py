import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from main import receipt

ROOT = Path(__file__).parent
DEMO = json.loads((ROOT / "demo.json").read_text())


class Tests(unittest.TestCase):
    def sample(self):
        return {"expected":[copy.deepcopy(DEMO["expected"][0])],
                "runs":[copy.deepcopy(DEMO["runs"][0])]}

    def test_demo_equal_totals(self):
        out = receipt(DEMO)
        self.assertEqual(out["total_occurrences"], 4)
        self.assertEqual(out["unique_run_records"], 4)
        self.assertEqual(out["ready_occurrences"], 1)
        self.assertEqual(out["status"], "HOLD")
        self.assertEqual([r["problems"] for r in out["occurrences"]],
                         [[], ["DUPLICATE_CURRENT_RUN"],
                          ["STALE_REVISION", "MISSING_CURRENT_RUN"],
                          ["MISSING_CURRENT_RUN"]])

    def test_ready(self):
        self.assertEqual(receipt(self.sample())["status"], "READY")

    def test_duplicate_observation(self):
        a = self.sample()
        a["runs"] *= 2
        out = receipt(a)
        self.assertEqual(out["status"], "READY")
        self.assertEqual(out["duplicate_observations"], 1)

    def test_conflicting_observations(self):
        a = self.sample()
        a["runs"].append(dict(a["runs"][0], status="pending"))
        with self.assertRaises(ValueError):
            receipt(a)

    def test_unexpected_cross_automation(self):
        a = self.sample()
        a["runs"].append(dict(a["runs"][0], automation_id="other", run_id="other"))
        out = receipt(a)
        self.assertEqual(out["ready_occurrences"], 1)
        self.assertEqual(out["unexpected_runs"], ["other"])
        self.assertEqual(out["status"], "HOLD")

    def test_stale_with_current(self):
        a = self.sample()
        a["runs"].append(dict(a["runs"][0], trigger_revision="r1", run_id="stale"))
        out = receipt(a)
        self.assertEqual(out["occurrences"][0]["problems"], ["STALE_REVISION"])

    def test_incomplete(self):
        for status in ("failed", "pending"):
            a = self.sample()
            a["runs"][0]["status"] = status
            self.assertEqual(receipt(a)["occurrences"][0]["problems"],
                             ["INCOMPLETE_CURRENT_RUN"])

    def test_missing_all_runs(self):
        a = self.sample()
        a["runs"] = []
        self.assertEqual(receipt(a)["occurrences"][0]["problems"],
                         ["MISSING_CURRENT_RUN"])

    def test_duplicate_expected(self):
        a = self.sample()
        a["expected"] *= 2
        with self.assertRaises(ValueError):
            receipt(a)

    def test_bad_values(self):
        for val in (None, True, [], " "):
            a = self.sample()
            a["runs"][0]["trigger_revision"] = val
            with self.assertRaises(ValueError):
                receipt(a)

    def cli(self, raw):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "fixture.json"
            p.write_text(raw)
            return subprocess.run([sys.executable, str(ROOT / "main.py"), str(p)],
                                  capture_output=True, text=True)

    def test_cli_valid(self):
        self.assertEqual(self.cli(json.dumps(self.sample())).returncode, 0)
        self.assertEqual(self.cli(json.dumps(DEMO)).returncode, 1)

    def test_cli_invalid(self):
        for raw in ("{", '{"a": 1, "a": 2}', "[" * 2500 + "]" * 2500):
            out = self.cli(raw)
            self.assertEqual(out.returncode, 2)
            self.assertEqual(out.stdout, "")
            self.assertNotIn("Traceback", out.stderr)


if __name__ == "__main__":
    unittest.main()
