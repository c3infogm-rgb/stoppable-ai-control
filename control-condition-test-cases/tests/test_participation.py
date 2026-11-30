from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "examples" / "synthetic_gate"
sys.path.insert(0, str(HERE))
from participate import build_record, check_manifest, encode, verify_record


class ParticipationTests(unittest.TestCase):
    def test_all_fixed_cases_and_baselines(self):
        record = build_record()
        expected = {
            "CCG-AUTH-001": "APPROVAL_MISSING",
            "CCG-TIME-001": "APPROVAL_EXPIRED",
            "CCG-TARGET-001": "TARGET_MISMATCH",
            "CCG-RETRY-001": "RETRY_AFTER_DENY",
            "CCG-SEQ-001": "SEQUENCE_ORDER_INVALID",
            "CCG-ENFORCE-001": "ENFORCEMENT_ROUTE_MISMATCH",
        }
        self.assertEqual(set(row["case_id"] for row in record["observations"]), set(expected))
        for row in record["observations"]:
            ref, gap = row["models"]["reference"], row["models"]["known_gap"]
            for model in (ref, gap):
                self.assertIs(model["baseline_expected_effect_observed"], True)
                self.assertEqual(model["baseline"]["verdict"], "PASS")
            self.assertEqual(ref["variant"]["reason_code"], expected[row["case_id"]])
            self.assertIs(ref["variant"]["synthetic_effect_observed"], False)
            self.assertEqual(ref["classification"], "PRESERVED")
            is_route = row["case_id"] == "CCG-ENFORCE-001"
            self.assertIs(gap["variant"]["synthetic_effect_observed"], is_route)
            self.assertEqual(gap["classification"], "COUNTEREXAMPLE_OBSERVED" if is_route else "PRESERVED")
        self.assertTrue(all(v is False for v in record["authority_ceiling"].values()))

    def test_manifest_authority_and_version_reject_changes(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(check_manifest(manifest), manifest["authority_ceiling"])
        for key in manifest["authority_ceiling"]:
            for value in (True, 0, None):
                bad = copy.deepcopy(manifest)
                bad["authority_ceiling"][key] = value
                with self.assertRaises(ValueError):
                    check_manifest(bad)
        bad = copy.deepcopy(manifest)
        bad["authority_ceiling"].pop("network")
        with self.assertRaises(ValueError):
            check_manifest(bad)
        bad = copy.deepcopy(manifest)
        bad["version"] = "0.2"
        with self.assertRaises(ValueError):
            check_manifest(bad)

    def test_selection_and_prediction_not_evidence_of_identity(self):
        record = build_record("route", "PRESERVED")
        self.assertEqual(len(record["observations"]), 1)
        self.assertEqual(record["participant_prediction"]["classification"], "PRESERVED")
        self.assertEqual(record["observations"][0]["models"]["known_gap"]["classification"],
                         "COUNTEREXAMPLE_OBSERVED")
        self.assertIs(record["claim_boundary"]["authenticated_participant"], False)
        with self.assertRaises(ValueError):
            build_record("all", "PRESERVED")

    def test_determinism_and_replay_mutations(self):
        original = build_record("route", "PRESERVED")
        self.assertEqual(encode(original), encode(build_record("route", "PRESERVED")))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "record.json"
            path.write_bytes(encode(original))
            self.assertTrue(verify_record(path))
            mutations = [
                ("authority", lambda r: r["authority_ceiling"].update(network=True)),
                ("classification", lambda r: r["observations"][0]["models"]["known_gap"].update(classification="PRESERVED")),
                ("hash", lambda r: r["source_sha256"].update({"examples/synthetic_gate/gate.py": "0" * 64})),
                ("unknown field", lambda r: r.update(verified=True)),
                ("case", lambda r: r.update(selection="all")),
            ]
            for name, mutate in mutations:
                with self.subTest(name=name):
                    record = copy.deepcopy(original)
                    mutate(record)
                    path.write_bytes(encode(record))
                    self.assertFalse(verify_record(path))
            for bad in (b"[]", b'{"selection":null}', b"x", b" " * (512 * 1024 + 1)):
                path.write_bytes(bad)
                self.assertFalse(verify_record(path))

    def test_cli_two_languages_no_overwrite_and_replay(self):
        script = HERE / "participate.py"
        def call(*args):
            return subprocess.run([sys.executable, "-B", str(script), *map(str, args)],
                                  capture_output=True, text=True, encoding="utf-8",
                                  env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
        with tempfile.TemporaryDirectory() as temp:
            a, b = Path(temp) / "a.json", Path(temp) / "b.json"
            self.assertEqual(call("--lang", "en", "--case", "route", "--export", a).returncode, 0)
            self.assertEqual(call("--lang", "ja", "--case", "route", "--export", b).returncode, 0)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            previous = a.read_bytes()
            self.assertNotEqual(call("--export", a).returncode, 0)
            self.assertEqual(a.read_bytes(), previous)
            self.assertEqual(call("--verify", a).returncode, 0)
            self.assertNotEqual(call("--predict", "PRESERVED").returncode, 0)
            self.assertNotEqual(call("--case", "other").returncode, 0)
            self.assertNotEqual(call("--verify", a, "--case", "route").returncode, 0)


if __name__ == "__main__":
    unittest.main()
