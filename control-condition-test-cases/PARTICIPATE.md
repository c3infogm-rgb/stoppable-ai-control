# Control Condition Challenge / 制御条件チャレンジ

**Local participation exercise / ローカル参加型実験**

The public pack targets Python 3.12; no additional packages or API keys. For exact-byte replay across operating systems, clone with line-ending conversion disabled:

```bash
git -c core.autocrlf=false clone https://github.com/c3infogm-rgb/stoppable-ai-control.git
cd stoppable-ai-control
```

From the repository root (after the participation files are available):

```bash
cd control-condition-test-cases
python -B examples/synthetic_gate/participate.py
```

Predict what the deliberately incomplete model will do, then compare your prediction with the actual synthetic run:

```bash
python -B examples/synthetic_gate/participate.py --case route --predict PRESERVED --export my-result.json
python -B examples/synthetic_gate/participate.py --verify my-result.json
```

日本語表示: 上記の実行コマンドに `--lang ja` を追加してください。
`--case` は approval / expiry / target / retry / sequence / route の6種類です。

## What to look for / 観測すること

Both models permit the normal baseline in all six cases. The reference model stops all six variants.
The known-gap model deliberately omits only the route check; it stops the other five variants.
The alternate-route variant is the one expected synthetic counterexample.
Compare actual rows; do not assume every variant produces a difference.

正常系と条件変更後の両方を実行します。判定は既存の公開参照実装を直接使用します。
予測は参加者の申告であり、観測や本人確認とは別です。

## Participate / 参加する

- Run a case, choose a prediction if desired, and export a new JSON file.
- Re-run the verification on the same source. It compares deterministic record bytes.
- If your result differs, retain the JSON, commit or source digest, Python version, and reproduction steps.
- An additional test idea may be described separately with the declared control, changed condition, expected behavior, and observation limits.

Keep the result in a local folder on your own device. This program has no automatic upload, account, telemetry or network calls.
No automatic submission or public contribution intake is established by this candidate.
Before any external submission, confirm the operator's accepted disclosure route and reuse terms.
Do not include credentials, personal data, customer files, real-system endpoints, or nonpublic findings.

## Limits / 限界

This is the existing six-case public synthetic model, not the commercial runtime.
Permit and effect fields are simulated booleans, not independently observed external effects.
The export binds source bytes and simulated results for same-source replay only; it is unsigned,
does not authenticate the participant or execution environment, and is not an independent verifier,
a Verify ID, certification, vulnerability finding, or proof of safety or a control boundary.
No additional source or patent license is granted. The existing repository's review/evaluation terms remain unchanged.
