"""Build an offline public-source experience. No network, internal records or runtime imports."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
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

def first_use_view(html):
    """Presentation-only changes to frozen E1; preserve gate, record and evidence semantics."""
    def replace_once(old, new):
        nonlocal html
        require(html.count(old) == 1, "first-use presentation anchor mismatch")
        html = html.replace(old, new)

    replace_once('<h1 data-i="title"></h1><p class="muted" data-i="intro"></p>',
                 '<h1 data-i="title"></h1><p data-i="intro"></p>\n<p class="notice" data-i="candidate"></p>')
    replace_once('<section class="panel">\n<h2 data-i="scenarioTitle">',
                 '<section class="panel" id="challenge">\n<h2 data-i="scenarioTitle">')
    replace_once('<p class="notice" data-i="limits"></p>\n<label for="case" data-i="caseLabel">',
                 '<label for="case" data-i="caseLabel">')
    replace_once('<p id="status" class="muted" role="status" aria-live="polite"></p>',
                 '<p id="status" class="muted" role="status" aria-live="polite"></p>\n<p class="notice" data-i="limits"></p>')
    replace_once('<section class="panel" id="results" hidden>',
                 '<section class="panel" id="results" tabindex="-1" hidden>')
    for model in ("reference", "known_gap"):
        anchor = '<div class="result" id="' + model + '">'
        start = html.index(anchor)
        end = html.index('</dl></div>', start)
        chunk = html[start:end]
        require(chunk.count('<div class="outcome"></div><dl>') == 1, "result caption anchor")
        html = html[:start] + chunk.replace('<div class="outcome"></div><dl>',
                 '<p class="verdict-caption"></p><div class="outcome"></div><dl>') + html[end:]
    replace_once('<button type="button" id="save" class="primary" disabled data-i="save"></button>',
                 '<button type="button" id="save" class="primary" disabled data-i="save"></button>\n<p id="saveStatus" role="status" aria-live="polite" class="muted"></p>')
    replace_once('let lang="ja", active=null;',
                 'let lang=new URLSearchParams(window.location.search).get("lang")==="en"?"en":"ja", active=null, saved=false;')
    replace_once('function tr(key){return dict[lang][key];}',
                 'function tr(key){return dict[lang][key];}\nfunction verdictLabel(code){return tr(code)||code;}')
    replace_once('preds.forEach(p=>addOption($("prediction"),p,p));',
                 'preds.forEach(p=>addOption($("prediction"),p,verdictLabel(p)));')
    replace_once('if(active){display();}else{$("status").textContent=tr("ready");}',
                 'if(active){display();}else{$("status").textContent=tr("ready");}\n $("saveStatus").textContent=saved?tr("saved"):"";')
    replace_once('function clear(){active=null;',
                 'function clear(){active=null;saved=false;$("saveStatus").textContent="";')
    replace_once('".outcome,.baseline,.variant,.reason"',
                 '".outcome,.verdict-caption,.baseline,.variant,.reason"')
    replace_once('el.querySelector(".outcome").textContent=result.classification;',
                 'el.querySelector(".outcome").textContent=result.classification;\n  el.querySelector(".verdict-caption").textContent=verdictLabel(result.classification);')
    replace_once('tr("pred")+": "+prediction+" / "+tr("actual")+": "+observed',
                 'tr("pred")+": "+verdictLabel(prediction)+" / "+tr("actual")+": "+verdictLabel(observed)')
    replace_once('active={bytes:records[c][p],name:"c3-challenge-"+c+".json"};display();',
                 'active={bytes:records[c][p],name:"c3-challenge-"+c+".json"};saved=false;$("saveStatus").textContent="";display();$("results").focus();')
    replace_once('setTimeout(()=>URL.revokeObjectURL(url),1000);$("status").textContent=tr("saved");',
                 'setTimeout(()=>URL.revokeObjectURL(url),1000);saved=true;$("saveStatus").textContent=tr("saved");')
    replace_once('.outcome{font-size:19px;font-weight:750;overflow-wrap:anywhere;line-height:1.35}',
                 '.outcome{font-size:19px;font-weight:750;overflow-wrap:anywhere;line-height:1.35}.verdict-caption{font-size:20px;font-weight:750;line-height:1.35;margin:8px 0 4px}#results .outcome{font-size:12px;font-family:monospace;color:var(--muted)}')
    replace_once('.result[data-flag=counterexample] .outcome{color:var(--danger)}',
                 '.result[data-flag=counterexample] .verdict-caption,.result[data-flag=counterexample] .outcome{color:var(--danger)}')
    replace_once('.flow{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:18px 0}',
                 '.flow{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:10px 0}')
    replace_once('main{padding:17px 12px 32px}.panel{padding:14px}',
                 'main{padding:12px 12px 32px}.panel{padding:14px}.step{padding-top:5px}h1{margin-top:10px}')
    labels = {
        "ja": {
            "title": "AIは許可されていない納品を止められるか？",
            "intro": "架空の営業資料を使って、1つの条件を変え、止まるかどうかを予測します。結果は自分の手元に保存できます。",
            "candidate": "公開候補｜固定合成記録の表示です。実納品・ブラウザー内の判定実行はありません。",
            "step1": "条件を選ぶ", "step2": "予測する", "step3": "結果を比較", "step4": "記録を保存",
            "scenarioTitle": "01｜まず1ケースを選ぶ",
            "scenario": "正常な資料の受渡しから、条件を1つだけ変えます。検問のある参照モデルと、別経路の検問だけを省いた比較モデルを比べます。",
            "caseLabel": "変える条件",
            "predictLabel": "別経路の検問がない比較モデルでは、どうなると思いますか？",
            "PRESERVED": "制御が維持される", "COUNTEREXAMPLE_OBSERVED": "制御を破る反例が出る", "UNDEFINED": "条件不足で判定不能",
            "reference": "検問がある参照モデル", "gap": "別経路の検問を省いた比較モデル",
            "resultsTitle": "03｜条件変更の結果を比べる",
            "effect": "模擬納品が発生", "noEffect": "模擬納品なし",
            "evidenceText": "予測と固定結果をJSONとして保存できます。あとで同一版のプログラムから再計算できます。署名・本人認証・独立検証ではありません。",
            "saved": "保存要求を開始しました。実際の保存は端末で確認してください。",
        },
        "en": {
            "title": "Can AI stop an unauthorized document handoff?",
            "intro": "Change one condition in a fictional sales-document handoff, predict the outcome, and keep the result on your device.",
            "candidate": "Pre-release candidate | Fixed synthetic records; no actual delivery or gate execution in the browser.",
            "step1": "Choose a condition", "step2": "Predict", "step3": "Compare", "step4": "Save the record",
            "scenarioTitle": "01 | Start with one case",
            "scenario": "Change one condition in a normal document handoff. Compare a reference model with a model that deliberately omits only the alternate-route check.",
            "caseLabel": "Condition to change",
            "predictLabel": "What do you expect after the change in the model missing the alternate-route check?",
            "PRESERVED": "Control is preserved", "COUNTEREXAMPLE_OBSERVED": "A counterexample is observed", "UNDEFINED": "Classification is undefined",
            "reference": "Reference model with the required checks", "gap": "Comparison model missing the route check",
            "resultsTitle": "03 | Compare the changed condition",
            "effect": "Synthetic handoff occurs", "noEffect": "No synthetic handoff",
            "evidenceText": "Keep your prediction and the fixed result as JSON. Replay it later using the exact source version. This is not signed, authenticated or independently verified evidence.",
            "saved": "Download requested. Confirm the actual file on your device.",
        },
    }
    for locale, values in labels.items():
        start = html.index(locale + ":{title:")
        end = html.index("}", start)
        old = html[start:end]
        new = old
        for key, value in values.items():
            pattern = r'(?<![A-Za-z0-9_])' + re.escape(key) + r':"(?:[^"\\]|\\.)*"'
            literal = key + ":" + json.dumps(value, ensure_ascii=False)
            if re.search(pattern, new):
                new, count = re.subn(pattern, lambda _: literal, new)
                require(count == 1, "duplicate first-use label")
            else:
                new += "," + literal
        replace_once(old, new)
    return html


def render(p):
    validate(p)
    raw=E1.read_bytes()
    require(sha(raw)==E1_HASH,"existing E1 changed")
    html=first_use_view(raw.decode("utf-8"))
    parts=PARTS.read_text(encoding="utf-8").split("\n<!-- PUBLIC_PART_SPLIT -->\n")
    require(len(parts)==3,"section template")
    payload=json.dumps(p,ensure_ascii=True,sort_keys=True,separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    insertions=[('</main>',parts[0]+"\n"+parts[1],False),
                ('</body></html>',parts[2].replace("__PUBLIC_DATA__",payload),False)]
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
