import base64
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frame_cache as c

# Generate a valid one-pixel RGB PNG with standard-library CRCs.
import struct
import zlib
def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
PNG = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND", b""))

class CacheTest(unittest.TestCase):
    def test_ranges_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            raw = d / "raw"
            c.prepare(raw, d / "key", "one")
            (raw / "0001.png").write_bytes(PNG)
            (raw / "0002.png").write_bytes(PNG[:-5])
            (raw / "0004.png").write_bytes(PNG)
            self.assertEqual(list(c.missing_ranges(raw, 5, (1,1))), [(2,3),(5,5)])
            self.assertFalse(c.valid_png(raw / "0001.png", (2,1)))
            c.prepare(raw, d / "key", "two")
            self.assertFalse((raw / "0001.png").exists())
            self.assertEqual(len(list(d.glob("raw-old-*"))), 1)

    def test_completed_skips_blender(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "0001.png").write_bytes(PNG)
            c.render_ranges(["nonexistent-executable"], d, 1, (1,1), d / "log")

if __name__ == "__main__":
    unittest.main()
