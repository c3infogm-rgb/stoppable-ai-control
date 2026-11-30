"""Generate an offline work-scenario view from the existing public synthetic model."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "examples" / "synthetic_gate"
sys.path.insert(0, str(HERE))
from participate import CASES, PREDICTIONS, build_record, encode

TEMPLATE = ROOT / "examples" / "work_challenge" / "template.html"
OUTPUT = ROOT / "work-challenge.html"
SLOT = "__FIXED_CASE_RECORDS__"


def render():
    # Generate every selectable record via the existing program, never an HTML-side gate.
    records = {
        case: {prediction: encode(build_record(case, prediction)).decode("ascii")
               for prediction in PREDICTIONS}
        for case in CASES
    }
    embedded = json.dumps(records, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    embedded = embedded.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count(SLOT) != 1:
        raise ValueError("Expected exactly one record slot")
    return template.replace(SLOT, embedded).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="Regenerate the fixed local HTML.")
    group.add_argument("--check", action="store_true", help="Check existing HTML bytes.")
    args = parser.parse_args()
    data = render()
    if args.write:
        OUTPUT.write_bytes(data)
        print("Generated " + OUTPUT.name)
    elif OUTPUT.read_bytes() != data:
        print("HOLD: generated HTML does not match the existing source", file=sys.stderr)
        return 1
    else:
        print("MATCH: generated HTML")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
