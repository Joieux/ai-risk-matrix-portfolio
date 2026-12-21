import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = "risk_id,title,likelihood,impact,owner\n"

class MatrixCLI(unittest.TestCase):
    def run_input(self, content):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        workspace = Path(tmp.name)
        source = workspace / "input.csv"
        source.write_text(content)
        out = workspace / "out"
        proc = subprocess.run([sys.executable, str(ROOT/"risk_matrix.py"), str(source), "--out", str(out)], capture_output=True, text=True)
        return proc, out

    def test_output_and_ranking(self):
        proc, out = self.run_input(HEADER+"A,Alpha,2,2,Alice\nC,Charlie,5,5,Bob\nB,Bravo,5,5,Alice\nD,Delta,4,3,Cara\nE,Echo,2,3,Cara\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual((out/"risk_matrix.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        report = json.loads((out/"risk_matrix.json").read_text())
        self.assertEqual([v["risk_id"] for v in report["risks"]], ["B","C","D","E","A"])
        self.assertEqual([v["band"] for v in report["risks"]], ["Critical","Critical","High","Moderate","Low"])
        self.assertEqual(report["matrix"]["5"]["5"], ["B","C"])
        with (out/"prioritized_risks.csv").open(newline="") as f:
            self.assertEqual(next(csv.DictReader(f))["risk_id"], "B")

    def test_wrong_scores_duplicates_and_missing_fields(self):
        for text, snippet in [
            (HEADER+"A,Alpha,0,2,Alice\n","likelihood"),
            (HEADER+"A,Alpha,1,6,Alice\n","impact"),
            (HEADER+"A,Alpha,2,2,Alice\na,Again,2,2,Alice\n","duplicate"),
            (HEADER+"A,Alpha,2,2\n","row 2"),
            (HEADER+"A,Alpha,2,2,Alice,extra\n","row 2"),
            (HEADER+"A,Alpha,2,2,\n","owner"),
            ("risk_id,title,likelihood,impact\n","missing columns"),
            (HEADER,"no risks"),
        ]:
            with self.subTest(text=text):
                proc, out = self.run_input(text)
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertIn(snippet, proc.stderr)
                self.assertFalse(out.exists())

    def test_companion_registry_totals(self):
        proc, out = self.run_input((ROOT/"examples/ai_risks.csv").read_text())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads((out/"risk_matrix.json").read_text())
        self.assertEqual(report["risk_count"], 12)
        self.assertAlmostEqual(report["average_score"], 13.9167, places=4)
        self.assertEqual(report["band_counts"], {"Low": 0, "Moderate": 2, "High": 6, "Critical": 4})

    def test_csv_formula_like_strings_escaped(self):
        proc, out = self.run_input(HEADER+"R1,=1+1,1,1,Alice\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with (out/"prioritized_risks.csv").open(newline="") as f:
            self.assertEqual(next(csv.DictReader(f))["title"], "'=1+1")

if __name__ == "__main__":
    unittest.main()
