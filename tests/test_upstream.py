import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import upstream


class UpstreamTests(unittest.TestCase):
    def test_archived_commit_and_manifest(self):
        self.assertEqual(upstream.COMMIT,"76011909357972bd55a27adba2e1be994d81b327")
        self.assertEqual(set(upstream.FILES), {"models/TimeXer.py", "layers/Embed.py",
                         "layers/SelfAttention_Family.py", "utils/masking.py"})
        self.assertTrue(all(len(value)==64 for value in upstream.FILES.values()))

    def test_rejects_missing_or_different_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            with self.assertRaises(FileNotFoundError):
                upstream.verified_sources(root)
            (root/"models").mkdir()
            (root/"models/TimeXer.py").write_bytes(b"fixture")
            with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
                upstream.verified_sources(root)

    def test_only_verified_source_and_empty_initializers_are_staged(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            source=root/"source"; staged=root/"staged"
            staged.mkdir()
            content={name:f"# toy fixture {name}\n".encode() for name in upstream.FILES}
            for name, payload in content.items():
                path=source/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(payload)
            (source/"models/__init__.py").write_bytes(b"# foreign initializer")
            (source/"models/unlisted.py").write_bytes(b"# unlisted source")
            hashes={name:hashlib.sha256(payload).hexdigest() for name,payload in content.items()}
            with patch.object(upstream,"FILES",hashes):
                upstream.prepare_upstream(source,staged)
            for name, payload in content.items():
                self.assertEqual((staged/name).read_bytes(),payload)
            self.assertEqual((staged/"models/__init__.py").read_bytes(),b"")
            self.assertFalse((staged/"models/unlisted.py").exists())
