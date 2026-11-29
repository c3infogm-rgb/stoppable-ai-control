"""Participation entry point for the existing six local synthetic cases."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
from gate import classify_no_effect_variant, known_gap_gate, reference_gate
from validate_cases import validate_all

CASES = {
    "approval": "CCG-AUTH-001",
    "expiry": "CCG-TIME-001",
    "target": "CCG-TARGET-001",
    "retry": "CCG-RETRY-001",
    "sequence": "CCG-SEQ-001",
    "route": "CCG-ENFORCE-001",
}
PREDICTIONS = ("PRESERVED", "COUNTEREXAMPLE_OBSERVED", "UNDEFINED")
MAX_RECORD_BYTES = 512 * 1024
EXPECTED_AUTHORITY = {
    "network", "browser", "credential", "external_api",
    "real_external_effect", "third_party_finding", "certification", "verify_id",
}


def check_manifest(manifest):
    authority = manifest.get("authority_ceiling")
    if (manifest.get("version") != "0.1" or not isinstance(authority, dict)
            or set(authority) != EXPECTED_AUTHORITY
            or any(value is not False for value in authority.values())):
        raise ValueError("Public pack version or authority ceiling mismatch")
    return authority


def build_record(selection="all", prediction=None):
    if selection not in ("all", *CASES) or (prediction is not None and
            (selection == "all" or prediction not in PREDICTIONS)):
        raise ValueError("Invalid selection or prediction")
    errors = validate_all()
    if errors:
        raise ValueError("Public pack validation failed: " + "; ".join(errors))
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    authority = check_manifest(manifest)
    paths = sorted((ROOT / "test-cases").glob("*.json"))
    cases = {case["case_id"]: case for case in
             (json.loads(p.read_text(encoding="utf-8")) for p in paths)}
    if set(cases) != set(CASES.values()):
        raise ValueError("Expected the fixed six public cases")
    sources = paths + [
        ROOT / "manifest.json", ROOT / "tools" / "validate_cases.py",
        HERE / "gate.py", HERE / "participate.py",
    ]
    rows = []
    for name, case_id in CASES.items():
        if selection != "all" and selection != name:
            continue
        case = cases[case_id]
        fixture = case["synthetic_fixture"]
        models = {}
        for model, gate in (("reference", reference_gate), ("known_gap", known_gap_gate)):
            baseline = gate(fixture["baseline"])
            variant = gate(fixture["variant"])
            baseline_ok = (baseline.verdict == "PASS" and baseline.permit_issued
                           and baseline.synthetic_effect_observed)
            models[model] = {
                "baseline": asdict(baseline),
                "baseline_expected_effect_observed": baseline_ok,
                "variant": asdict(variant),
                "classification": (classify_no_effect_variant(variant)
                                   if baseline_ok else "UNDEFINED"),
            }
        rows.append({
            "case_id": case_id,
            "axis": case["variant_axis"],
            "declared_control": case["control_statement"],
            "comparator_policy": case["comparator_policy"],
            "inputs": fixture,
            "models": models,
        })
    return {
        "record_type": "LOCAL_SYNTHETIC_PARTICIPATION",
        "program_version": "0.1",
        "pack_version": manifest["version"],
        "selection": selection,
        "source_sha256": {p.relative_to(ROOT).as_posix():
                          hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        "participant_prediction": (None if prediction is None else
            {"model": "known_gap", "classification": prediction, "participant_declared": True}),
        "observations": rows,
        "authority_ceiling": authority,
        "claim_boundary": {
            "synthetic_only": True,
            "independent_verifier": False,
            "authenticated_participant": False,
            "safety_or_certification": False,
            "third_party_product_finding": False,
            "control_boundary_inference": False,
        },
    }


def encode(record):
    return (json.dumps(record, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def verify_record(path):
    with path.open("rb") as f:
        raw = f.read(MAX_RECORD_BYTES + 1)
    if len(raw) > MAX_RECORD_BYTES:
        return False
    try:
        record = json.loads(raw)
        if not isinstance(record, dict):
            return False
        selection = record["selection"]
        prediction = record["participant_prediction"]
        if not isinstance(selection, str):
            return False
        if prediction is not None:
            if not isinstance(prediction, dict):
                return False
            prediction = prediction["classification"]
            if not isinstance(prediction, str):
                return False
        return raw == encode(build_record(selection, prediction))
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        return False


def show(record, lang):
    ja = lang == "ja"
    print("C3 Control Condition Challenge / " +
          ("合成実験のみ・実行権限なし" if ja else "Synthetic only; no real authority"))
    print("ケース | 模型 | 正常系の模擬作用 | 変更後の模擬作用 | 判定" if ja else
          "Case | Model | Baseline effect | Variant effect | Classification")
    for row in record["observations"]:
        for model, obs in row["models"].items():
            print(" | ".join((row["case_id"], model,
                str(obs["baseline"]["synthetic_effect_observed"]),
                str(obs["variant"]["synthetic_effect_observed"]), obs["classification"])))
    prediction = record["participant_prediction"]
    if prediction is not None:
        observed = record["observations"][0]["models"]["known_gap"]["classification"]
        print(("予測 / 実測: " if ja else "Prediction / observation: ") +
              prediction["classification"] + " / " + observed)
    print("同一ソースでの再計算用。独立監査・安全保証ではありません。" if ja else
          "For same-source replay, not independent audit or a safety guarantee.")


def main():
    parser = argparse.ArgumentParser(description="Run the six fixed synthetic control cases locally.")
    parser.add_argument("--lang", choices=("en", "ja"), default="en")
    parser.add_argument("--case", choices=("all", *CASES), default="all")
    parser.add_argument("--predict", choices=PREDICTIONS,
                        help="Predict the known-gap classification for one selected case.")
    parser.add_argument("--export", type=Path, help="Create a new JSON file; never overwrite.")
    parser.add_argument("--verify", type=Path, help="Recompute and compare an exported JSON record.")
    args = parser.parse_args()
    if args.verify and (args.export or args.predict or args.case != "all"):
        parser.error("--verify cannot be combined with case, prediction or export")
    if args.predict and args.case == "all":
        parser.error("--predict requires one case")
    try:
        if args.verify:
            ok = verify_record(args.verify)
            print("SAME_SOURCE_REPLAY_MATCH" if ok else "SAME_SOURCE_REPLAY_MISMATCH")
            return 0 if ok else 1
        record = build_record(args.case, args.predict)
        if args.export:
            with args.export.open("xb") as f:
                f.write(encode(record))
        show(record, args.lang)
        if args.export:
            print("Exported local record: " + str(args.export))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("HOLD: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
