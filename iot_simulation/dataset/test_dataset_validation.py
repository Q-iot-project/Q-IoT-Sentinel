"""Reproducibility and negative coverage regression; never edits checked-in CSV."""
import csv
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
EXPECTED_SHA256 = "0cc86cd3f0ec78f2f2713dee06de1638993f3aa789600e1df235cbcc188d771e"


class DatasetValidationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        for script in ("generate_dataset.py", "validate_dataset.py"):
            shutil.copyfile(HERE / script, self.root / script)
        self.run_script("generate_dataset.py", check=True)

    def run_script(self, script, check=False):
        return subprocess.run([sys.executable, str(self.root / script)], check=check,
                              capture_output=True, text=True, timeout=30)

    def test_canonical_dataset_and_validator(self):
        path = self.root / "sensor_dataset.csv"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), EXPECTED_SHA256)
        result = self.run_script("validate_dataset.py", check=True)
        self.assertIn("Missing coverage: 0", result.stdout)
        self.assertIn("ALL VALIDATION TESTS PASSED", result.stdout)

    def test_missing_anomaly_in_one_run_fails_even_with_global_coverage(self):
        path = self.root / "sensor_dataset.csv"
        with path.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = list(reader)
        run = rows[0]["simulation_run_id"]
        changed = 0
        for row in rows:
            if (row["simulation_run_id"] == run and row["device_id"] == "device01"
                    and row["attack_type"] == "spike"):
                row["attack_type"] = "excessive_noise"
                changed += 1
        self.assertGreater(changed, 0)
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        result = self.run_script("validate_dataset.py")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing anomaly coverage", result.stderr)
        self.assertNotIn("ALL VALIDATION TESTS PASSED", result.stdout)


if __name__ == "__main__":
    unittest.main()
