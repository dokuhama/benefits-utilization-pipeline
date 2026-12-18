"""Run against a clean copy: verify outputs, reruns, and the failed-build gate."""
import csv
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import duckdb


class PipelineTest(unittest.TestCase):
    def test_fixture_and_failed_publish(self):
        root = Path(__file__).resolve().parent
        with TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            shutil.copytree(root, project, ignore=shutil.ignore_patterns(
                "outputs", "logs", "target", "__pycache__", ".venv*", ".git", ".user.yml"
            ))
            cmd = [sys.executable, "pipeline.py"]
            subprocess.run(cmd, cwd=project, check=True, capture_output=True)
            output = project / "outputs"
            with (output / "monthly_utilization.csv").open() as report:
                rows = list(csv.DictReader(report))
            self.assertEqual(len(rows), 6)
            self.assertEqual(sum(int(r["eligible_members"]) for r in rows), 300)
            self.assertEqual(sum(int(r["members_with_paid_claim"]) for r in rows), 172)
            self.assertEqual(sum(int(r["paid_claims"]) for r in rows), 174)
            self.assertEqual(sum(int(r["paid_cents"]) for r in rows), 344450)
            self.assertEqual([r["utilization_pct"] for r in rows], [
                "48.33", "50.0", "60.0", "55.0", "66.67", "62.5"
            ])
            before = {p.name: p.read_bytes() for p in output.glob("*.csv")}
            subprocess.run(cmd, cwd=project, check=True, capture_output=True)
            self.assertEqual({p.name: p.read_bytes() for p in output.glob("*.csv")}, before)
            with duckdb.connect(str(output / "benefits.duckdb")) as db:
                db.execute("""
                    insert into raw_claim_events values
                    (1, 1, date '2026-01-11', 999, 'paid', 1)
                """)
            result = subprocess.run(cmd + ["build"], cwd=project, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("FAIL 1 claim_version_conflicts", result.stdout)
            self.assertEqual({p.name: p.read_bytes() for p in output.glob("*.csv")}, before)


if __name__ == "__main__":
    unittest.main()
