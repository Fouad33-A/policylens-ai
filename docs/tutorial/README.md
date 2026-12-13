# A compiler-valid policy is not necessarily an intent-valid policy
## A reproducible QNX 8.0 security-policy release gate with PolicyLens AI
**Fouad Alameddine | Novaris Group affiliation | QNX 8.0 Codelab | v1.2 | 13 December 2026**  
The Refraction 0.3 local Atlas workflow was accepted on 13 December 2026. This tutorial uses authentic desktop captures and independently reproduced offline CLI results. Native and live AI results are recorded owner-operated evidence, not a new compiler or cloud rerun. A sampled mobile viewport was visually checked; hosted HTTPS and runtime security are separate.

### Learning objective
You are reviewing a fictional robot's next release. Its telemetry service has gained a connection and a broader user ID permission. The compiler can accept the new policy, but the change conflicts with security intent. You will find the drift, preserve a legitimate logging improvement, verify an isolated correction, and distinguish policy validity from contract satisfaction. You will leave with a runnable host-side review gate and machine-readable evidence.

**Audience:** QNX developers, integrators and security reviewers comfortable with a terminal and basic JSON. **Estimated learner time:** 30–45 minutes with prerequisites installed; optional AI/native setup varies. No target OS boot or hardware required. No paid service required. This is an educational source-analysis exercise, not a production deployment or security certification.

## 0. Prepare the lab
Obtain PolicyLens AI 0.3.0 from the public source repository: [https://github.com/Fouad33-A/policylens-ai](https://github.com/Fouad33-A/policylens-ai). Use the GitHub Code menu to clone or download ZIP, extract into a fresh directory and enter the folder containing README.md and policylens/. Use Python 3.10 or later; standard-library dependencies only. The deterministic CLI and automated checks were reproduced on Python 3.13.5 / Linux. The recorded native workflow ran on Windows; QNX SDP 8.0.6 is operator-reported. Node v22.16.0 was used for optional UI/report checks. Use a modern browser for interactive steps.

For native verification, obtain QNX SDP 8.0 through the official QNX Everywhere channel under an applicable license: https://qnx.software/en/developers/get-started/qnx-everywhere . Install and initialize your own SDK environment according to official instructions. `secpolcompile` runs on Windows or Linux [2]. No QNX binaries or license material are bundled. Native step can be skipped without compromising reproducibility of the deterministic exercise; it cannot be skipped for a full release PASS. Use an existing approved GroqCloud Free account only for the optional live AI exercise. No credentials in commands or repository. Never send real policies to the fictional cloud demo.

Check your location in the source tree:

```text
PolicyLens_AI/
  README.md
  examples/{baseline,candidate,corrected,invalid}.txt
  examples/contracts.json
  policylens/{core,native,cloud,server,__main__}.py
  tests/  tools/  evidence/  docs/
```

```sh
python --version
python -m unittest discover -s tests
```
Observed release test result: `Ran 126 tests` / `OK`. Test counts may change in later versions. If module not found, return to the folder containing `policylens/`. If Python is named `python3`, use that command throughout. Do not install unnecessary packages. Start with a fresh copy, keep the fixtures unmodified for the optional cloud stage.

## 1. Read the QNX-specific security policy
QNX policies assign abilities and channel permissions to security types [1]. `secpolcompile` validates policy syntax and supported semantics; it does not take your separately documented application requirements as input [2]. In this lab, explicit grant rules are the objects of analysis. The QNX `nonroot` keyword extends an ability grant to both root and non-root processes [1]. `setuid` grants refer to UID values or inclusive intervals. `channel connect` describes an explicit permission, not a measured runtime connection.

Open `examples/baseline.txt` and `examples/candidate.txt` in a text editor. The following illustration is a source-level schematic, not a network trace:

```text
Approved baseline                     Candidate additions/changes
telemetry_t ───→ logger_t             telemetry_t ──→ control_t  [added]
control_t   ───→ logger_t             telemetry UID 100–110 → 100–199
telemetry UID 100–110                 logger UID 200 [new, intended]
```

![Figure 1: fictional Atlas declared grants](figure_01_atlas.png)

*Figure 1. Fictional Atlas explicit permissions; arrows represent declared channel grants only. Both original logging connections remain in the candidate.*

Observe the actual candidate rules:

```text
allow telemetry_t control_t:channel connect;
allow telemetry_t self:ability { nonroot setuid:100-199 };
allow logger_t self:ability { nonroot setuid:200 };
```

![Actual Atlas input panes, captured in integrated Refraction 0.3](02_atlas_inputs.png)

*Figure 1a. Actual recorded Atlas input panes (fictional source). The schematic above explains the declared grants; this capture is not a runtime trace.*

Question: which of these rules should the team reject? A plain diff cannot decide. The logger UID 200 change is intended; reverting every addition would lose it. We need executable intent.

## 2. Translate intent into contracts
Open `examples/contracts.json`. Each contract names a subject type, domain, operation and channel/ability (or declared transition destination for path contracts). `id` is unique, `intent` is human-readable, and `values` is an array of inclusive numeric pairs or supported names. Example actual contract:

```json
{"id":"SC-02","op":"limit","subject":"telemetry_t","domain":"nonroot","kind":"ability","name":"setuid","values":[[100,110]],"intent":"Telemetry UID boundary"}
```

| ID | Meaning | Candidate expected | Reference correction expected |
|---|---|---|---|
| SC-01 | forbid nonroot telemetry → control explicit grant | FAIL | PASS |
| SC-02 | limit nonroot telemetry setuid to 100–110 | FAIL | PASS |
| SC-03 | require nonroot telemetry → logger | PASS | PASS |
| SC-04 | require nonroot logger setuid 200 | PASS | PASS |

`forbid` requires absence of the selected explicit grant. `require` checks that a grant exists, or covers every specified value/interval. `limit` accepts either no such grant or a grant confined to allowed values. To demand a grant and cap it, use both `require` and `limit`; the four Atlas contracts intentionally do not require telemetry setuid itself. A wildcard models an unrestricted grant; numeric intervals are inclusive, and overlapping/contiguous ranges normalize together [3]. `forbid_path`/`require_path` concern declared same-domain `settypeid` reachability, not actual privilege escalation or transitive IPC. Review `docs/SCOPE.md` for supported grammar, bounds and excluded constructs.

![Actual reviewed contract JSON and approval checkbox](04_approved_contracts.png)

*Figure 1b. Actual owner-approved live draft in the local integrated workflow. In the offline exercise, you review the corresponding reference contracts instead.*

Approval is not a security guarantee. It indicates that the reviewer understands and accepts these explicit checks for these inputs. The UI resets approval when relevant inputs change. In the CLI, use `--approved` only after genuine review.

## 3. Reproduce the blocked candidate (no AI, no SDK)

```sh
python -m policylens assess examples/baseline.txt examples/candidate.txt examples/contracts.json --approved --output candidate-evidence.json
```

On PowerShell, inspect `$LASTEXITCODE`; in bash, `echo $?` immediately after the command. Expected exit **1**. Open `candidate-evidence.json` in an editor. Expected key results (excerpt, not entire generated JSON):

```json
{"model_status":"BLOCK","release_status":"BLOCK","native_status":"NOT VERIFIED"}
```

Check SC-01 and SC-02: source line 7 adds a connection; line 8 broadens the range. SC-03 and SC-04 pass. Six semantic findings arise because added/expanded grants are represented separately in the two domains. Do not report six distinct defects. Your goal is to understand the two violated contracts, not maximize findings.

To demonstrate fail-closed approval, repeat without `--approved`, output to `unapproved-evidence.json`. Expected model INCOMPLETE and exit 2. Do not use approval to suppress failures. An approved violation remains BLOCK.

## 4. Assess a counterfactual correction
Compare `examples/corrected.txt`: no telemetry-to-control line, telemetry setuid 100–110 restored, logging and logger UID 200 preserved. It is a **hand-authored reference**; do not label it AI-generated. The source is separate from `candidate.txt`.

```sh
python -m policylens repair examples/baseline.txt examples/candidate.txt examples/contracts.json examples/corrected.txt --approved --model-only --output repair-model.json
```

Exit **0** means the explicitly selected *model-only* gate passes. Inspect `after.model_status`, `after.release_status`, `resolved`, `broken`, `new_or_changed_grants`. Expected model PASS, release INCOMPLETE, native NOT VERIFIED, both failed IDs resolved, none broken, no new/changed grants relative to candidate. The two remaining baseline-relative findings are the intended logger grant in both domains. The root-domain UID and connection restrictions are also changed; review their consequences rather than treating a four-contract pass as complete behavior preservation.

```sh
python -m policylens repair examples/baseline.txt examples/candidate.txt examples/contracts.json examples/corrected.txt --approved --output repair-release.json
```

Expected default exit **2**, not 0. Without native checks a full release is incomplete. This is deliberate. The default gate is not the same as `--model-only`.

### Controlled regression exercise
Copy `examples/corrected.txt` to `regression.txt`. In that copy only, replace `setuid:100-110` with `setuid:100-199`. Run:

```sh
python -m policylens repair examples/baseline.txt examples/candidate.txt examples/contracts.json regression.txt --approved --model-only --output regression-evidence.json
```

Expected exit 1; SC-02 fails, SC-01 resolves, three contracts pass. Restore the narrower range; run to a different output file and check 4/4 again. A second exercise: remove the logger UID 200 line from a separate copy; SC-04 should fail. These negative controls expose a repair that reintroduces a violation or discards intended functionality. Do not touch the canonical fixtures. Unsupported syntax is INCOMPLETE, not a safe fallback.

## 5. Add real QNX 8.0 native validation (licensed host)
QNX documents `secpolcompile` as a host utility; without `-o` it validates source without writing a compiled policy [2]. The adapter never pushes a policy or invokes a shell. First verify the trusted installed executable path. In PowerShell, replace the example path with the actual installation path and the reported SDK version with yours:

```powershell
$compiler = 'C:\path\to\secpolcompile.exe'
python tools/native_acceptance.py --compiler $compiler --sdk-version 8.0.6 --output native-evidence.json
$LASTEXITCODE
```

Linux: supply the actual absolute installed `secpolcompile` executable path in quotes, not a command guessed from PATH. Use a new output filename (acceptance script refuses overwrite). Expected pattern baseline PASS, candidate PASS, corrected PASS, invalid FAIL; exit 0 only when pattern matches and output acceptance is `REVIEW_REQUIRED`. Inspect actual invalid-fixture diagnostic, not merely exit code. License/unavailable errors are not meaningful negative-control results. Native records include input fingerprints, exit and diagnostics. The SDK version is operator-reported. No target is required, no `-o`, no runtime policy load.

Now run both release decisions in PowerShell:

```powershell
python -m policylens assess examples/baseline.txt examples/candidate.txt examples/contracts.json --approved --compiler $compiler --output candidate-native.json
$LASTEXITCODE
python -m policylens repair examples/baseline.txt examples/candidate.txt examples/contracts.json examples/corrected.txt --approved --compiler $compiler --output corrected-native.json
$LASTEXITCODE
```

Expected first: exit 1, model BLOCK / native PASS / release BLOCK. Second: exit 0, model PASS / native PASS / release PASS if all checks succeeded. A native FAIL blocks; an unavailable native check prevents full PASS. The earlier owner-operated fixture evidence matched PASS/PASS/PASS/FAIL. The accepted 0.3 recorded Atlas workflow separately confirmed native PASS on the original and corrected assessments. The earlier four-fixture run was not repeated for this source distribution; learners should reproduce it on their own licensed host. Do not imply that the native acceptance script itself changes any subsequent assessment's gate; the compiler must be supplied to the assessment invocation.

```text
Reviewed contract set ──→ deterministic source model ──┐
                                                       ├──→ release verdict
Trusted installed QNX compiler ─→ native validity ──────┘
Isolated proposed source ──→ reassess BOTH checks; never apply automatically
```
![Figure 2: independent model and native checks](figure_02_workflow.png)

*Figure 2. Separate modeled and native checks. A release PASS is bounded by these checks and still needs engineering review.*

| Model | Native | Release |
|---|---|---|
| BLOCK | PASS / not verified | BLOCK |
| PASS | PASS | PASS |
| PASS | NOT VERIFIED / UNAVAILABLE | INCOMPLETE |
| any | FAIL | BLOCK |
| INCOMPLETE | PASS / not verified | INCOMPLETE |

![Supplementary status matrix](figure_03_status_matrix.png)

## 6. Repeat in the browser without AI
Set `POLICYLENS_AI=off` (PowerShell `$env:POLICYLENS_AI='off'`; bash `export POLICYLENS_AI=off`). Run `python -m policylens serve` or add `--compiler $compiler` on the licensed host. Visit `http://127.0.0.1:8765/`. Click **Load Atlas robot example**; read the four reference contracts; check **I have reviewed and approve these contracts for these inputs**. Click **Run deterministic assessment**. Inspect model, native and release status; read line references. Click **Load example correction**, then **Assess proposed correction**. Confirm original still displayed; export evidence JSON and printable report. Stop with Ctrl+C. If port occupied, stop only your own old server or use `--port 8766` and matching loopback URL. Hosted simulation tests do not prove live HTTPS availability.

![Actual original candidate result: model BLOCK, native PASS, release BLOCK, 2/4](05_blocked_candidate.png)

*Figure 3. Recorded integrated Refraction 0.3 local Atlas result: two approved contracts fail; the native compiler accepts the source, but release is BLOCK. Without a configured compiler, native remains NOT VERIFIED.*

![Actual isolated live correction](06_live_correction.png)

*Figure 4a. Actual AI-proposed source in its isolated pane; the candidate is not overwritten. The reference correction in the no-AI exercise is a separate, hand-authored teaching fixture.*

![Actual corrected result: 4/4, native PASS, release PASS](07_verified_correction.png)

*Figure 4b. Actual recorded corrected assessment: 4/4, two resolved, none broken, no new or expanded grants relative to the candidate. The bounded release PASS is still subject to engineering review.*

## 7. Optional live AI: treat the draft as untrusted
Only use the original fictional Atlas inputs with an independently authorized existing GroqCloud Free account. No payment or paid fallback. Stop the deterministic server before starting:

```powershell
python tools/serve_cloud_local.py --compiler $compiler
```

Without SDK omit `--compiler $compiler`. Enter FREE only after verifying plan and authority; enter key at hidden prompt. Do not record or disclose it. At the loopback URL load Atlas and choose the exact combined preset: “Non-root telemetry must not connect to control. Limit its setuid grants to 100–110. Preserve its logging channel and logger UID 200.” Click **AI · Draft contracts**. Inspect actual output, compare each operational field with step 2, approve only if intent is faithfully represented. IDs and wording may differ; cloud repair allows matching operational contracts only. If mismatched, decline approval; do not change the requirements to conceal a failure. Run deterministic assessment. Click **AI · Propose correction**, inspect isolated source, then **Assess proposed correction**. Review any extra restrictions, preserve evidence before changing inputs. If result differs from historical example, describe actual result; do not manufacture a pass.

**Recorded integrated 0.3 local Atlas run (13 December 2026).** The recorded UI showed genuine GroqCloud `openai/gpt-oss-120b` output: draft 3.794 s and correction 1.911 s (inference durations only, not total workflow). Original: model BLOCK / native PASS / release BLOCK, 2/4. Corrected: model PASS / native PASS / release PASS, 4/4, SC-01 and SC-02 resolved, none broken, no new or expanded grants relative to the candidate. Baseline and approved contract fingerprints remained unchanged. Corrected SHA-256 `3d5aeb285a0609216aa1b71c9db4d3ec7d18279eaf3ed7e18264a5a750eab9ee`. The observed timing is not an authenticated provider log and is not included in the exported JSON. This is one accepted fictional workflow, not a general reliability benchmark. Root-domain restrictions also change and require review.

![Live draft and actual provider result](03_live_contracts.png)

*Figure 5. Actual draft capture from the accepted local session, before approval. No simulated AI output.*

**Ambiguity challenge:** after preserving prior evidence, select “Telemetry must be secure.” Draft once. A responsible outcome is decline/request clarification; never approve an invented constraint. Ambiguous preset is disallowed for cloud repair. Rewrite intent into testable subject/domain/grant/boundary questions, then return to a supported preset or perform local manual contract evaluation. No provider calls required to learn the principle. Respect throttling/backoff and shared budgets; no automatic retry. If Free capacity unavailable, use reference fixtures and clearly label them. Never use a custom or confidential policy in the cloud demo.

## 8. Evidence, CI, and troubleshooting
For CLI or CI, exit 0=selected gate PASS, 1=BLOCK, 2=INCOMPLETE/input failure; explicitly choose whether you are gating on model or full release. Default is full release. Keep JSON per run and review approved contract fingerprints and source line references. Example CI step (shell; requires an installed trusted compiler):

```sh
python -m policylens assess examples/baseline.txt examples/candidate.txt examples/contracts.json --approved --compiler "$COMPILER" --output gate-evidence.json
```

Set `COMPILER` to the actual trusted path outside the source repository. Human approval must be backed by a real review process; do not blindly add `--approved` to a production pipeline. CI must not suppress nonzero statuses. Do not turn this educational prototype into an unattended production gate without separate engineering and security review.

Verify report pair locally (after browser repair export; use actual downloaded filenames):

```python
import json, html, re
from pathlib import Path
j = json.loads(Path('policylens-evidence.json').read_text(encoding='utf-8'))
h = Path('policylens-report.html').read_text(encoding='utf-8')
embedded = re.search(r'<pre[^>]*>(.*?)</pre>', h, re.S).group(1)
assert json.loads(html.unescape(embedded)) == j
assert j['before']['hashes']['baseline'] == j['after']['hashes']['baseline']
assert j['before']['hashes']['contracts'] == j['after']['hashes']['contracts']
print('Report JSON agrees; baseline and contracts unchanged')
```

![Actual export controls after corrected assessment](08_export_controls_detail.png)

*Figure 6a. Actual export controls in the accepted local workflow (detail cropped from the captured frame).*

![Actual HTML evidence report](09_evidence_report.png)

*Figure 6b. Actual exported HTML report. The accompanying JSON and embedded JSON were parsed and verified equal in the supplied accepted evidence.*

Native evidence, when present, must agree with respective assessment hashes for baseline and candidate. Review raw diagnostics locally before release; redact private paths from shareable copies and label redaction. Fingerprints provide consistency checks, not cryptographic signing or proof of execution identity.

| Symptom | Resolution |
|---|---|
| Unexpected PASS with no compiler | Distinguish model PASS from release INCOMPLETE; inspect all three status fields. |
| Unapproved or unsupported input | Review updated contracts; consult `docs/SCOPE.md`; do not silently skip unsupported rules. |
| Compiler absent/license error | Use real licensed installed executable, initialize SDK environment; keep native UNAVAILABLE or NOT VERIFIED until verified. |
| Incorrect contract or ambiguous draft | Do not approve; clarify intent. Cloud repair requires exact matching operational fields of selected preset. |
| AI error/429/quota | Respect shown countdown; no automatic retry; use reference teaching exercise. |
| Port/host/token error | Use actual loopback origin, reload page, correct port; do not disable security checks. |
| Hosted preview model PASS but INCOMPLETE | Expected; native compiler is unavailable in hosted mode. Do local native exercise separately. |

Optional repeatability checks from the repository root:

```sh
python tests/http_smoke.py
python tests/hosted_smoke.py
node --check policylens/web/app.js
node tests/release_ui_smoke.js
node tests/report_smoke.js evidence/atlas-integrated-evidence.json
```

Observed offline rerun: 9 local HTTP, 11 hosted simulation, 3 UI-state and 2 report checks passed. Node optional, no external service invoked. The repository includes the MIT license and reviewed fictional evidence; no credentials or proprietary SDK binaries are bundled.

## 9. Knowledge check and conclusion
1. Why did native compilation accept the original candidate? It checks policy validity, not the four separately supplied engineering contracts. 
2. Why is `limit` not equivalent to `require`? Absence satisfies a limit; existence is a different condition. 
3. Why preserve logger UID 200? It is a legitimate required change. 
4. Why is a model PASS not full release PASS without the native check? The prototype intentionally separates the two independent verdicts. 
5. Why review root-domain changes? `nonroot` extends ability grants to both domains, and the correction has consequences beyond the specifically approved nonroot checks. 
6. Is PASS evidence of runtime safety? No. Effective runtime privileges, deployed enforcement, unsupported language, integration and certification are outside this source model.

You have reproduced a bounded QNX host-side release review, not deployed a policy. The most important outcome is not the green status; it is the ability to explain the requirements, evidence and limitations behind a decision.

## References and validation
[1] QNX SDP 8.0, System Security Guide, Security policy language (types, abilities, nonroot, channel connect): https://qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/secpol_language.html  
[2] QNX SDP 8.0 Utilities Reference, secpolcompile (host platforms, no `-o` validation): https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/s/secpolcompile.html  
[3] QNX SDP 8.0 System Security Guide, Abilities (coalescing intervals): https://qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/abilities.html  
[4] QNX SDP 8.0, Implementing security policies (host compilation workflow): https://qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/using_security_policies.html  
Implementation: PolicyLens AI 0.3.0, repository README, docs/SCOPE.md, source and tests. Evidence: [recorded Atlas workflow and compiler evidence](../../evidence/README.md), 13 December 2026. Authentic captured figures illustrate that run; offline tests do not establish a new native or cloud result. Local evidence is not hosted acceptance.
