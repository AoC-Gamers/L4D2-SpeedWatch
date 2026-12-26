"""Exercise Linux cache hits and invalid archives offline."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "deps"))
import smx_cache as cache


@unittest.skipUnless(sys.platform == "linux", "Linux cache")
class PinnedCache(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.local = Path(tmp.name) / "sdk.tar.gz"
        self.sha = hashlib.sha256(b"package").hexdigest()
        env = patch.dict(os.environ, SMX_CACHE_DIR=tmp.name, CI="", GITHUB_ACTIONS="")
        env.start()
        self.addCleanup(env.stop)

    def test_private_copy_is_independent(self):
        blob = cache.resolve(self.local, self.sha, lambda p: p.write_bytes(b"package"))
        self.assertFalse(self.local.exists())
        cache.resolve(self.local, self.sha, self.fail, private=True)
        self.assertEqual(self.local.read_bytes(), b"package")
        self.assertFalse(blob.samefile(self.local))

    def test_invalid_download_never_replaces_verified_data(self):
        self.local.write_bytes(b"package")
        blob = cache.resolve(self.local, self.sha, self.fail)
        self.local.unlink()
        blob.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            cache.resolve(self.local, self.sha, lambda p: p.write_bytes(b"wrong"))
        self.assertFalse(self.local.exists())
        cache.resolve(self.local, self.sha, lambda p: p.write_bytes(b"package"))
        self.assertTrue(cache.verified(blob, self.sha))

    def test_opt_out(self):
        self.assertTrue(cache.enabled())
        for setting in ({"CI": "true"}, {"GITHUB_ACTIONS": "true"}, {"SMX_CACHE_DIR": "off"}):
            with patch.dict(os.environ, setting):
                self.assertFalse(cache.enabled())


if __name__ == "__main__":
    unittest.main()
