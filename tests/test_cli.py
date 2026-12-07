"""Check installed binary frame reading across short and malformed inputs."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipapp

ROOT = Path(__file__).resolve().parents[1]


class PrinterTest(unittest.TestCase):
    """Run malformed and complete captures through the executable."""

    def capture(self, data, limit=4):
        """Install the zipapp outside the checkout and process a binary file."""
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            app, source = home / "frames", home / "capture.bin"
            zipapp.create_archive(ROOT / "src", app, interpreter=sys.executable)
            source.write_bytes(data)
            return subprocess.run([app, source, "--max-frame", str(limit), "--chunk-size", "1"],
                                  cwd=home, capture_output=True, text=True, timeout=5)

    def test_complete_prefix_and_truncated_body(self):
        """Preserve both complete records before reporting the truncated third frame."""
        data = bytes.fromhex("000361626300026465")
        complete = self.capture(data)
        self.assertEqual(complete.returncode, 0)
        self.assertEqual([json.loads(line)["payload_hex"] for line in complete.stdout.splitlines()],
                         ["616263", "6465"])
        truncated = self.capture(data + bytes.fromhex("000478"))
        self.assertEqual((truncated.returncode, truncated.stdout), (1, complete.stdout))
        self.assertIn("frame 3 at byte 9: incomplete body", truncated.stderr)

    def test_short_header_and_oversized_length(self):
        """Diagnose incomplete headers and reject oversized lengths before inspecting a body."""
        self.assertIn("incomplete header", self.capture(b"\x00").stderr)
        huge = self.capture(bytes.fromhex("ffff"))
        self.assertEqual((huge.returncode, huge.stdout), (1, ""))
        self.assertIn("length 65535 exceeds limit 4", huge.stderr)
