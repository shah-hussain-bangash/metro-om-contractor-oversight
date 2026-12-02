import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.release = json.loads((ROOT / "demo-release.json").read_text(encoding="utf-8"))
        self.observations = (ROOT / "demo-observations.csv").read_bytes()
        self.artifact = (ROOT / "demo-artifact.txt").read_bytes()

    def verify(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "release.json").write_text(json.dumps(self.release), encoding="utf-8")
            (directory / "access.csv").write_bytes(self.observations)
            (directory / "artifact").write_bytes(self.artifact)
            run = subprocess.run(
                [sys.executable, str(ROOT / "verify_release.py"), "--manifest", "release.json",
                 "--artifact", "artifact", "--observations", "access.csv"],
                cwd=directory, capture_output=True, text=True, check=False,
            )
        return run.returncode, json.loads(run.stdout)

    def test_complete_synthetic_release_passes(self):
        code, result = self.verify()
        self.assertEqual(code, 0)
        self.assertEqual(result, {"result": "checks_passed", "required_access_cases": 20, "issues": []})

    def test_environment_binding_reuse_and_misdirected_review_block_release(self):
        inventory = self.release["environments"]
        inventory["test"]["evidence_store_id"] = inventory["production"]["evidence_store_id"].upper()
        inventory["test"]["notification_mode"] = "operational"
        self.release["target_binding_review"]["environment_id"] = inventory["test"]["environment_id"]
        code, result = self.verify()
        self.assertEqual(code, 1)
        self.assertEqual(set(result["issues"]), {
            "Environment binding is shared: evidence_store_id",
            "Notification mode mismatch: test",
            "Binding review names a different target environment.",
        })

    def test_missing_duplicate_and_incorrect_access_observations_block_release(self):
        self.observations = self.observations.replace(b"contractor_other_read,deny", b"contractor_other_read,allow")
        self.observations = self.observations.replace(b"offboarded_user,deny,SYNTHETIC-20\n", b"")
        self.observations += b"reporter_create,allow,\n"
        code, result = self.verify()
        self.assertEqual(code, 1)
        self.assertEqual(set(result["issues"]), {
            "Access outcome mismatch: contractor_other_read",
            "Duplicate access observation: reporter_create",
            "Access evidence missing: reporter_create",
            "Access observation missing: offboarded_user",
            "The access observations differ from the test evidence.",
        })

    def test_rebuilt_or_tampered_artifact_and_unmanaged_package_block_release(self):
        self.artifact += b"package modified"
        self.release["package_type"] = "unmanaged"
        code, result = self.verify()
        self.assertEqual(code, 1)
        self.assertEqual(set(result["issues"]), {
            "Production promotion requires a managed solution.",
            "The package differs from the tested artifact.",
            "The package differs from the approved artifact.",
        })


if __name__ == "__main__":
    unittest.main()
