"""Exercise the worker unpacker with the actual hash-locked validation roster."""

import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import package_job


class PackageTest(unittest.TestCase):
    def test_official_val_manifest_round_trip(self):
        val = package_job.ROOT / "artifacts/v36/val"
        original = (val / "val_manifest.csv").read_bytes()
        expected = json.loads((val / "clean_splits_audit.json").read_text())[
            "manifest_sha256"
        ]
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "val_manifest.csv").write_bytes(original)
            (root / "probe.py").write_text("pass\n")
            with patch.object(package_job, "ROOT", root):
                package_job.build(
                    "local", "test", "test", "probe.py", ["val_manifest.csv"], []
                )
            worker = root / ".git/v36-packages/local/test/kernel.py"
            destination = root / "unpacked"
            code = worker.read_text().replace(
                'Path("/kaggle/temp/sc203_v36")', f"Path({str(destination)!r})", 1
            )
            subprocess.run(
                [sys.executable, "-"], input=code, text=True, cwd=root, check=True
            )
            restored = (destination / "val_manifest.csv").read_bytes()
            self.assertEqual(hashlib.sha256(restored).hexdigest(), expected)
            self.assertEqual(restored, original)


if __name__ == "__main__":
    unittest.main()
