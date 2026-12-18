import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class CandidateTests(unittest.TestCase):
    def command(self, *args, good=True):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/grid.py"), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if good else 2, result.stderr)
        return json.loads(result.stdout) if good else result.stderr

    def test_validate(self):
        self.assertEqual(self.command("validate")["coverage"]["claims"], 12)

    def test_project_and_alias(self):
        self.assertEqual(self.command("query", "--project", "Nebius Mantsala"),
                         self.command("query", "--project", "Nebius Mäntsälä"))

    def test_unknown(self):
        self.assertEqual(self.command("query", "--project", "Baelor")["status"], "no_match")

    def test_country(self):
        self.assertEqual(len(self.command("query", "--country", "FI")["claims"]), 10)

    def test_units(self):
        self.assertEqual(self.command("compare", "fi-neb-grid-75", "ie-goo-campus-130")["status"], "incomparable")

    def test_sources(self):
        self.assertTrue(all(x["locator"] for x in self.command("sources", "ie-goo-campus-130")["primary_and_supporting"]))

    def test_citation(self):
        citation = self.command("cite", "fi-neb-grid-75")["dataset_citation"]
        self.assertIsNone(citation["version_url"])
        self.assertEqual(citation["version"], "0.1.0")

    def test_tamper(self):
        with tempfile.TemporaryDirectory() as work:
            snapshot = Path(work) / "data"
            shutil.copytree(ROOT / "data", snapshot)
            with (snapshot / "claims.json").open("ab") as stream:
                stream.write(b"\n")
            self.assertIn("integrity mismatch", self.command("--snapshot", str(snapshot), "validate", good=False))

if __name__ == "__main__":
    unittest.main()
