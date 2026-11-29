from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "examples" / "synthetic_gate"))
from build_work_challenge import OUTPUT, TEMPLATE, render
from participate import CASES, PREDICTIONS, build_record, encode, verify_record


class WorkChallengeTests(unittest.TestCase):
    def test_generated_bytes_and_exact_records(self):
        html = OUTPUT.read_bytes()
        self.assertEqual(html, render())
        self.assertEqual(html, render())
        payload = re.search(rb'<script id="records" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(payload)
        records = json.loads(payload.group(1))
        self.assertEqual(set(records), set(CASES))
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "record.json"
            for case in CASES:
                self.assertEqual(set(records[case]), set(PREDICTIONS))
                for prediction in PREDICTIONS:
                    raw = records[case][prediction].encode("ascii")
                    self.assertEqual(raw, encode(build_record(case, prediction)))
                    target.write_bytes(raw)
                    self.assertTrue(verify_record(target))

    def test_static_boundary(self):
        html = OUTPUT.read_text(encoding="utf-8")
        self.assertIn("default-src 'none'", html)
        self.assertIn("connect-src 'none'", html)
        self.assertIn("form-action 'none'", html)
        self.assertNotIn("__FIXED_CASE_RECORDS__", html)
        self.assertNotRegex(html, r'<(?:script|img|iframe|link)[^>]+(?:src|href)\s*=')
        self.assertNotRegex(TEMPLATE.read_text(encoding="utf-8"),
                            r'\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon|eval)\s*\(')
        self.assertIn("does not run the gate in the browser", html)
        self.assertIn("ブラウザーでは判定を実行しません", html)
        self.assertIn("No upload or registration", html)


if __name__ == "__main__":
    unittest.main()
