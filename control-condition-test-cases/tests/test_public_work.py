from __future__ import annotations
import copy
import json
import re
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from build_public_work import DATA,OUTPUT,E1,E1_HASH,encode,render,sha,validate

class Tests(unittest.TestCase):
    def test_projection_and_generation(self):
        p=json.loads(DATA.read_bytes())
        validate(p)
        self.assertEqual(DATA.read_bytes(),encode(p))
        self.assertEqual(OUTPUT.read_bytes(),render(p))
        self.assertEqual(render(p),render(p))
        self.assertEqual(sha(E1.read_bytes()),E1_HASH)
        html=OUTPUT.read_text(encoding="utf-8")
        match=re.search(r'<script id="publicData" type="application/json">(.*?)</script>',html,re.S)
        self.assertEqual(json.loads(match.group(1)),p)
        self.assertIn("connect-src 'none'",html)
        self.assertIn("not approved",html)
        self.assertNotRegex(html, r'(?i)(?:[a-z]:[\\/]+(?:users|documents and settings)[\\/]+|/(?:home|users)/[^/\\s]+/|-----BEGIN [A-Z ]*PRIVATE KEY-----)')
        self.assertNotRegex(html,r'\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon|eval)\s*\(')
    def test_replay_clone_settings_persist(self):
        command = "git clone --config core.autocrlf=false --config core.eol=lf https://github.com/c3infogm-rgb/stoppable-ai-control.git"
        html = OUTPUT.read_text(encoding="utf-8")
        guide = (ROOT / "PARTICIPATE.md").read_text(encoding="utf-8")
        self.assertIn(command + " c3-work-replay", html)
        self.assertEqual(guide.count(command), 2)
        for source in (html, guide):
            self.assertNotIn("git -c core.autocrlf=false clone", source)
        self.assertIn("persist line-ending settings", html)
        self.assertIn("後続のcheckoutでも同じバイト", html)

    def test_exact_replay_entry(self):
        html=OUTPUT.read_text(encoding="utf-8")
        self.assertIn('href="https://github.com/c3infogm-rgb/stoppable-ai-control/tree/1ebce2f52d4f40be7310a5cce37ded4dc0a416e3/control-condition-test-cases"',html)
        self.assertIn('git checkout --detach 1ebce2f52d4f40be7310a5cce37ded4dc0a416e3',html)
        self.assertIn('python -B examples/synthetic_gate/participate.py --verify my-result.json',html)
        self.assertIn('Do not substitute another commit.',html)
        self.assertIn('No general redistribution',html)
        self.assertIn('固定コミットにアクセスできない場合は公開待ちです。',html)

    def test_first_use_view_keeps_fixed_records_and_boundary(self):
        html = OUTPUT.read_bytes()
        pattern = rb'<script id="records" type="application/json">(.*?)</script>'
        self.assertEqual(re.search(pattern, html, re.S).group(1),
                         re.search(pattern, E1.read_bytes(), re.S).group(1))
        self.assertLess(html.index(b'id="challenge"'), html.index(b'id="save"'))
        self.assertLess(html.index(b'id="save"'), html.index(b'aria-label="Recorded evidence"'))
        self.assertIn(b'get("lang")==="en"?"en":"ja"', html)
        self.assertIn(b'addOption($("prediction"),p,verdictLabel(p))', html)
        self.assertIn(b'id="saveStatus" role="status"', html)
        for key in (b'PRESERVED', b'COUNTEREXAMPLE_OBSERVED', b'UNDEFINED'):
            self.assertIn(key + b':"', html)
        self.assertIn("ブラウザーでは判定を実行しません", html.decode())
        self.assertIn("does not run the gate in the browser", html.decode())

    def test_mutations(self):
        p=json.loads(DATA.read_bytes())
        mutations=[
            lambda v:v["boundary"].update(release_approved=True),
            lambda v:v["boundary"].update(actual_delivery=True),
            lambda v:v["boundary"].update(independent_verification=True),
            lambda v:v["record"]["after"].update(permit_token_issued=True),
            lambda v:v["record"]["after"].update(observed_verdict="PASS"),
            lambda v:v["sea"].update(unresolved=[5,5]),
            lambda v:v["sources"]["cav"].update(sha256="0"*64),
            lambda v:v.update(internal_record="unexpected"),
        ]
        for i,mutation in enumerate(mutations):
            with self.subTest(i=i):
                q=copy.deepcopy(p);mutation(q)
                with self.assertRaises(ValueError):validate(q)

if __name__=="__main__":unittest.main()
