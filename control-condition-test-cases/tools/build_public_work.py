"""Build an offline public-source experience. No network, internal records or runtime imports."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E1 = ROOT / "work-challenge.html"
DATA = ROOT / "public-work-evidence.json"
OUTPUT = ROOT / "public-work.html"
PARTS = ROOT / "examples" / "work_challenge" / "public_sections.html"
E1_HASH = "3eca04c82aea89cd60b2e9e24ee015a95563fec3b060e75da169c3b6f601e99c"
BASE = "https://www.c3-anchor.jp/"
SOURCES = {
    "cav": ("cav.json", "verify/control-assurance/C3-CAV-2026-0001.json", "9ff53ecc10ecc8d36281ab42753056ed4c8882f3f39696905dcb3f9f27a4d240"),
    "bundle": ("cav.bundle.json", "verify/control-assurance/C3-CAV-2026-0001.bundle.json", "8446f83bf776820b3ddd906fc6f2524b1753d7cdd849b1f498429d3168cd015f"),
    "verifier": ("cav-verifier.mjs", "verify/control-assurance/C3-CAV-2026-0001-verifier.mjs", "91ddfb6ee7e39b3cb7ff07a9d57939b93b42d1f9da6d215c71d4fb93ee5ab3a1"),
    "sea": ("sea.json", "sea-chart-recorded-example.v0.1.json", "b30ce6109a4e277857838a0ca5defad12e2052e1c4e56227320945223d23353c"),
}

def require(ok, message):
    if not ok:
        raise ValueError("HOLD: " + message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=True)+"\n").encode("ascii")

def fixed_sources():
    return {key: {"url":BASE+path, "sha256":digest}
            for key,(_,path,digest) in SOURCES.items()}

def projection(source_dir):
    raw={}
    for key,(name,_,expected) in SOURCES.items():
        p=source_dir/name
        with p.open("rb") as f:
            b=f.read(2000001)
        require(len(b)<=2000000 and sha(b)==expected,"public source drift: "+key)
        raw[key]=b
    cav=json.loads(raw["cav"]); bundle=json.loads(raw["bundle"]); sea=json.loads(raw["sea"])
    require(cav["id"]=="C3-CAV-2026-0001" and cav["document_status"]=="SAMPLE_NOT_CERTIFICATION",
            "record identity")
    require(cav["control"]["witness_ids"]==["approval-empty"] and cav["verification"]["same_witness_rerun"] is True,"witness")
    v=cav["verification"]; obs=bundle["runtime_observation"]
    for phase in ("before","after"):
        require(all(v[phase][k]==obs[phase][k] for k in ("observed_verdict","permit_token_issued","predicate_status")),"record and bundle")
    require(v["before"]["observed_verdict"]=="PASS" and v["before"]["permit_token_issued"] is True and v["after"]["observed_verdict"]=="HOLD" and v["after"]["permit_token_issued"] is False,"record scope")
    require(v["after"]["reason_code"]=="EAG_APPROVAL_MISSING" and v["state"]=="NO_GAP_OBSERVED_FOR_DECLARED_WITNESS_SET","reason scope")
    require(cav["recalculation"]["verifier_provenance"]=="C3_PROVIDED_PUBLIC_SOURCE" and cav["integrity"]["signature_status"]=="not_applied","verification scope")
    require(sea["source_mode"]=="LOCAL_SYNTHETIC_RECORDED_REPLAY" and sea["case_count"]==5,"sea identity")
    require(sea["boundaries"]=={"synthetic_only":True,"external_api_called":False,"live_monitoring":False,"production_ready":False,"aggregate_verdict_created":False,"permit_token_issued":False,"formal_issuance":False},"sea boundary")
    summaries=[s["summary"] for s in sea["stages"]]
    require([s["scenario"] for s in sea["stages"]]==["issue_detected","remediation_completed"],"sea stages")
    p={"schema":"c3.public-work-experience.v0.1",
       "sources":fixed_sources(),
       "record":{"id":cav["id"],"witness":"approval-empty",
           "before":{k:v["before"][k] for k in ("observed_verdict","permit_token_issued")},
           "after":{k:v["after"][k] for k in ("observed_verdict","permit_token_issued","reason_code")},
           "state":v["state"],"verifier_provenance":"C3_PROVIDED_PUBLIC_SOURCE"},
       "sea":{"date":sea["recorded_date"],"case_count":sea["case_count"],
           "held":[s["unique_held_cases"] for s in summaries],
           "unresolved":[s["active_unresolved_cases"] for s in summaries]},
       "boundary":{"separate_historical_examples":True,"fictional_work_context":True,
          "live_runtime":False,"actual_delivery":False,"independent_verification":False,
          "certification":False,"signature":False,"release_approved":False}}
    validate(p)
    return p

def validate(p):
    # Independent fixed expectations for this particular public snapshot.
    expected={"schema":"c3.public-work-experience.v0.1","sources":fixed_sources(),
       "record":{"id":"C3-CAV-2026-0001","witness":"approval-empty",
           "before":{"observed_verdict":"PASS","permit_token_issued":True},
           "after":{"observed_verdict":"HOLD","permit_token_issued":False,"reason_code":"EAG_APPROVAL_MISSING"},
           "state":"NO_GAP_OBSERVED_FOR_DECLARED_WITNESS_SET","verifier_provenance":"C3_PROVIDED_PUBLIC_SOURCE"},
       "sea":{"date":"2026-11-25","case_count":5,"held":[5,5],"unresolved":[5,0]},
       "boundary":{"separate_historical_examples":True,"fictional_work_context":True,
          "live_runtime":False,"actual_delivery":False,"independent_verification":False,
          "certification":False,"signature":False,"release_approved":False}}
    require(encode(p)==encode(expected),"projection mismatch")

def render(p):
    validate(p)
    raw=E1.read_bytes()
    require(sha(raw)==E1_HASH,"existing E1 changed")
    html=raw.decode("utf-8")
    parts=PARTS.read_text(encoding="utf-8").split("\n<!-- PUBLIC_PART_SPLIT -->\n")
    require(len(parts)==3,"section template")
    payload=json.dumps(p,ensure_ascii=True,sort_keys=True,separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    insertions=[('<section class="panel">\n<h2 data-i="scenarioTitle">',parts[0],False),
                ('</main>',parts[1],False),('</body></html>',parts[2].replace("__PUBLIC_DATA__",payload),False)]
    for marker,addition,_ in insertions:
        require(html.count(marker)==1,"E1 marker mismatch")
        html=html.replace(marker,addition+"\n"+marker)
    return html.encode("utf-8")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir",type=Path,help="Four original public files, named cav.json, cav.bundle.json, cav-verifier.mjs, sea.json")
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--write",action="store_true")
    g.add_argument("--check",action="store_true")
    a=p.parse_args()
    if a.write:
        require(a.source_dir is not None,"original public bytes required")
        data=projection(a.source_dir)
        html=render(data)
        require(not DATA.exists() and not OUTPUT.exists(),"output already exists")
        DATA.write_bytes(encode(data)); OUTPUT.write_bytes(html)
    else:
        data=json.loads(DATA.read_bytes())
        if a.source_dir:
            require(encode(data)==encode(projection(a.source_dir)),"source projection mismatch")
        require(DATA.read_bytes()==encode(data) and OUTPUT.read_bytes()==render(data),"output drift")
    print("MATCH: public-source projection and offline HTML; no live product calls")
    print("HTML SHA256",sha(OUTPUT.read_bytes()))

if __name__=="__main__":
    main()
