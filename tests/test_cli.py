import io
import os
import tempfile
import unittest

from splitpot.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "test.db")

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        code = main(["--db", self.db, *args], out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def test_init(self):
        code, out, _ = self.run_cli("init")
        self.assertEqual(code, 0)
        self.assertIn("schema version 3", out)
        self.assertTrue(os.path.exists(self.db))

    def test_groups_when_empty(self):
        code, out, _ = self.run_cli("groups")
        self.assertEqual(code, 0)
        self.assertIn("No groups yet", out)

    def test_seed_then_list(self):
        code, out, _ = self.run_cli("seed")
        self.assertEqual(code, 0)
        self.assertIn("Loaded 3 demo groups.", out)

        code, out, _ = self.run_cli("groups")
        self.assertIn("Flat 4B (EUR", out)
        self.assertIn("Goa Trip 2026 (INR", out)

    def test_seed_twice_needs_reset(self):
        self.run_cli("seed")
        code, _, err = self.run_cli("seed")
        self.assertEqual(code, 1)
        self.assertIn("--reset", err)
        code, _, _ = self.run_cli("seed", "--reset")
        self.assertEqual(code, 0)

    def test_balances(self):
        self.run_cli("seed")
        code, out, _ = self.run_cli("groups")
        ski_id = next(line.split("]")[0].strip("[") for line in out.splitlines()
                      if "Ski weekend" in line)
        code, out, _ = self.run_cli("balances", ski_id)
        self.assertEqual(code, 0)
        self.assertIn("Sam", out)
        self.assertIn("settled up", out)

    def test_report(self):
        self.run_cli("seed")
        code, out, _ = self.run_cli("report", "1", "--month", "2026-01")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("2026-01: "))
        self.assertIn("rent", out)

    def test_errors_are_reported(self):
        code, _, err = self.run_cli("balances", "99")
        self.assertEqual(code, 1)
        self.assertIn("group 99 does not exist", err)
        code, _, err = self.run_cli("report", "1", "--month", "January")
        self.assertEqual(code, 1)
        self.assertIn("--month", err)


if __name__ == "__main__":
    unittest.main()
