# SPDX-License-Identifier: CC-BY-4.0
"""Run integration assertions against a real TShark, not a mocked parser."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from generate_pcap import generate

class DissectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tshark = os.environ.get("TSHARK", "tshark")
        if not shutil.which(cls.tshark):
            raise RuntimeError("TShark is required for integration testing")
        cls.temp = tempfile.TemporaryDirectory(prefix="ogdp-test-", dir="/tmp")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.path = Path(cls.temp.name)
        shutil.copy2(ROOT/"ogdp.lua", cls.path/"ogdp.lua")
        generate(cls.path)

    def run_tshark(self, capture, *args):
        cmd = [self.tshark, "-n", "-X", f"lua_script:{self.path/'ogdp.lua'}",
               "-r", str(self.path/capture), *args]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("lua error", res.stderr.lower())
        self.assertNotIn("error during loading", res.stderr.lower())
        return res.stdout.strip()

    def numbers(self, capture, display, *opts):
        return self.run_tshark(capture, *opts, "-Y", display,
                               "-T", "fields", "-e", "frame.number").splitlines()

    def test_udp(self):
        capture = "ogdp_udp.pcap"
        checks = {
            "ogdp": list(range(1,37)),
            "ogdp.boot_id == 0x12345678": [1,31],
            "ogdp.capability_count == 2": [2,22],
            "ogdp.type == 3 && ogdp.capability == 0x0012": [3],
            "ogdp.type == 4 && ogdp.capability == 0x0010": [4,36],
            "ogdp.type == 5 && ogdp.correlation == 7": [5,19,20,21],
            "ogdp.type == 6 && ogdp.correlation == 7": [6],
            "ogdp.ack_sequence == 42": [7],
            "ogdp.error.code == 4": [8],
            "frame.number == 9 && ogdp.length == 0": [9],
            "ogdp.rate == 50": [11],
            "ogdp.transfer.phase == 0": [13],
            "ogdp.transfer.phase == 1": [14],
            "ogdp.transfer.crc32 == 0xcbf43926": [15],
            "ogdp.transfer.phase == 3": [16],
            "ogdp.error.missing_offset == 4": [17],
            "ogdp.extended_type == 1": [18],
            "ogdp.reannounce_delay == 100": [19],
            "ogdp.assign.mid == 0xff03 && ogdp.assign.tid == 4": [20],
            "ogdp.malformed": [22,23,24,25,26,32,33],
            "ogdp.invalid": [27,28,29,30,31,35],
            "ogdp.unknown": [18,34],
        }
        for display, expected in checks.items():
            with self.subTest(display=display):
                self.assertEqual(self.numbers(capture,display), list(map(str,expected)))
        self.assert_no_lua_errors(capture)

    def assert_no_lua_errors(self,capture,*opts):
        errors = self.run_tshark(capture,*opts,"-T","fields","-e","_ws.expert.message")
        self.assertNotIn("lua error",errors.lower())

    def assert_tcp_fields(self,capture,*opts):
        output=self.run_tshark(capture,*opts,"-Y","ogdp.type","-T","fields",
                               "-E","occurrence=a","-E","aggregator=,","-e","ogdp.type")
        observed=[int(value,0) for line in output.splitlines() for value in line.split(",")]
        self.assertEqual(observed,[1,5,9,9,6],output)
        self.assertTrue(self.numbers(capture,"ogdp.boot_id == 0x12345678",*opts))
        self.assertTrue(self.numbers(capture,"ogdp.type == 6 && ogdp.correlation == 7",*opts))
        self.assertFalse(self.numbers(capture,"ogdp.malformed",*opts))
        self.assert_no_lua_errors(capture,*opts)

    def test_tcp_decode_as(self):
        self.assert_tcp_fields("ogdp_tcp_split.pcap","-d","tcp.port==51001,ogdp_tcp")

    def test_tcp_heuristic(self):
        self.assert_tcp_fields("ogdp_tcp.pcap")

    def test_websocket(self):
        capture="ogdp_ws.pcap"
        self.assertTrue(self.numbers(capture,"ogdp.type == 9 && ogdp.length == 0"))
        self.assertFalse(self.numbers(capture,"ogdp.malformed"))
        self.assert_no_lua_errors(capture)

if __name__ == "__main__":
    unittest.main(verbosity=2)
