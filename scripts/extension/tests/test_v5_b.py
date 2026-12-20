"""Offline checks. No Kaggle account, clean reference or private music needed."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
import soundfile as sf
import torch

from scripts.extension import v5_b as b


class TestB(unittest.TestCase):
    def test_wide(self):
        levels = torch.ones(1, 1, 11)
        levels[..., 5] = 0
        with patch.object(b, "_gate", return_value=levels):
            mask = b.wide_mask(torch.zeros(1, 2, 11))
        self.assertEqual(mask.flatten().tolist(), [1, 1] + [0] * 7 + [1, 1])

    def test_pair_and_confirm(self):
        rng = np.random.default_rng(59)
        n = b.FRAMES
        x = rng.normal(0, 0.08, (n, 2)).astype("float32")
        s = 0.55 * x
        s[3*b.SR:4*b.SR] = 0
        s = np.roll(s, 25, axis=0)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            paths = {"input": "audio/input/test.flac", "A0": "audio/A0/test.flac"}
            hashes = {}
            with ZipFile(root / "audio-0.zip", "w") as archive:
                for (name, member), signal in zip(paths.items(), (x, s)):
                    buf = io.BytesIO()
                    sf.write(buf, signal, b.SR, format="FLAC", subtype="PCM_24")
                    data = buf.getvalue()
                    hashes[name] = hashlib.sha256(data).hexdigest()
                    archive.writestr(member, data)
            rows = [dict(sample_id=f"{j:03d}_deg{i}", source_id=f"{j:03d}", frames=n,
                         paths=paths, sha256=hashes) for j in range(280) for i in range(1, 8)]
            manifest = root / "kaggle_manifest.json"
            manifest.write_text(json.dumps(rows))
            digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
            net = b.load("cpu")
            with self.assertRaisesRegex(ValueError, "original Confirm"):
                b.confirm(net, manifest, root, 0, 1)
            with patch.object(b, "CONFIRM_SHA256", digest):
                b.confirm(net, manifest, root, 0, 1)
            out = root / "000_deg1.flac"
            self.assertEqual(sf.info(out).subtype, "PCM_24")
            y = b.read_audio(out, n)
            self.assertEqual(y.shape, (n, 2))
            self.assertTrue(np.isfinite(y).all())
            self.assertGreater(np.std(y), 0.01)
            self.assertGreater(np.std(y - np.roll(s, -25, axis=0)), 1e-4)
            np.testing.assert_array_equal(y[3*b.SR+4096:4*b.SR-4096], 0)
            with self.assertRaises(FileExistsError):
                b.save(out, y)
            with self.assertRaises(ValueError):
                b.render(net, x[:-1], s)


if __name__ == "__main__":
    unittest.main()
