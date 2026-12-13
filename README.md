# PolicyLens AI — Security release assurance for QNX

**Version 0.3.0 · Refraction** | QNX Global Hackathon — Developer Tooling & Host Tools

Entrant and copyright holder: **Fouad Alameddine** (individual), affiliated with Novaris Group. MIT licensed. Independent project; no QNX endorsement implied.

Convert engineering requirements into human-approved executable contracts. Compare explicit policy grants, detect regressions and independently assess isolated AI-proposed corrections. The original policy is never automatically modified. PolicyLens is a bounded source model, not a complete QNX compiler, runtime security verification system or certification authority.

## Quick start (no API key, SDK or third-party Python dependencies)

Requires Python 3.10+ and a modern browser. Download or clone the [repository](https://github.com/Fouad33-A/policylens-ai) using its GitHub Code menu; extract if necessary and open a terminal in the folder containing this README. No package installation is necessary. For an isolated environment, optionally run `python -m venv .venv` and activate it (PowerShell: `.venv\Scripts\Activate.ps1`; bash: `source .venv/bin/activate`). If activation is restricted, use the installed Python directly; do not change security settings.

The application runs on a Windows or Linux development host. It analyzes QNX SDP 8.0 security policy source and optionally invokes the installed host `secpolcompile` utility (8.0.6 operator-reported in acceptance). No QNX target hardware, QEMU image, target binary or policy deployment is required for this host-tool exercise. The host toolchain is Python plus optional licensed QNX SDP 8.0; Node.js is only for optional test checks.

```sh
python -m policylens serve
```

Open `http://127.0.0.1:8765/`. Click Load Atlas robot example, review the reference contracts, approve them and run the deterministic assessment. Expect BLOCK (2/4 contracts satisfied). Load example correction (hand-authored, not AI) and assess. Expect model PASS (4/4), release INCOMPLETE without the native compiler. Export JSON and printable HTML. Stop the server with Ctrl+C. No deployment occurs.

## Live AI (optional)

Use an independently authorized GroqCloud Free account and an existing API key. No paid fallback. Only original fictional Atlas policy inputs and six listed requirement presets are sent. Repair contracts must match the selected preset; arbitrary policies and custom contracts stay local. The provider key never goes into the browser, repository, commands or reports.

```sh
python tools/serve_cloud_local.py
```

Confirm `FREE` and enter the key at the hidden prompt. Load Atlas, draft contracts, review/approve, assess, propose correction, assess the proposal and export. No fixed local cooldown; rolling estimated token budgets and provider throttling still apply. One concurrent request. AI can decline or fail; no automatic retry. AI output is unverified until independently assessed, and human engineering review remains required. The optional existing llama.cpp-compatible local endpoint is supported in default local mode; no model/runtime is bundled.

## Native QNX verification (optional)

Use your own licensed installed QNX SDP and initialize its environment. Supply the full trusted `secpolcompile` path. For Windows PowerShell (replace path with your SDK installation):

```powershell
python tools/native_acceptance.py --compiler 'C:\path\to\secpolcompile.exe' --sdk-version 8.0.6 --output native-evidence.json
python tools/serve_cloud_local.py --compiler 'C:\path\to\secpolcompile.exe'
```

For native-only operation without cloud: `python -m policylens serve --compiler <full-path>`. Review expected PASS/PASS/PASS/FAIL on the original baseline/candidate/corrected/invalid fixtures. Compilation is an opt-in host check without deployment or policy loading. The hosted preview cannot invoke a native compiler; a successful corrected model remains release INCOMPLETE there. See `evidence/README.md` for actual owner-operated QNX evidence.

## Reproduce and test

```sh
python -m policylens assess examples/baseline.txt examples/candidate.txt examples/contracts.json --approved
python -m policylens repair examples/baseline.txt examples/candidate.txt examples/contracts.json examples/corrected.txt --approved --model-only
python -m unittest discover -s tests
python tests/http_smoke.py
python tests/hosted_smoke.py
```

First CLI exit 1, second exit 0 for the explicitly selected bounded model gate. Default exit status: 0 = release PASS (model + native), 1 = BLOCK, 2 = INCOMPLETE or input failure. HTTP hosted simulation does not make provider calls. Optional developer checks require Node.js: `node --check policylens/web/app.js`, `node tests/release_ui_smoke.js`, `node tests/report_smoke.js evidence/atlas-integrated-evidence.json`. Optional browser smoke requires preinstalled Playwright and Chromium; no installation is required for normal use.

## Learn and inspect

- [Illustrated QNX codelab](docs/tutorial/README.md) — full reproducible offline workflow, optional live AI and licensed native checks, negative controls and troubleshooting.
- [Supported language and trust model](docs/SCOPE.md).
- [Recorded evidence and provenance](evidence/README.md) — actual Atlas BLOCK-to-PASS evidence, not runtime certification.
- [Optional hosting configuration](docs/HOSTING.md) — hosted deployment is not required to run the project.

The Refraction interface is integrated. Local desktop acceptance and a sampled 400 × 584 responsive viewport were verified on 13 December 2026. Fresh native and live AI execution require your own authorized SDK/account; the offline reference exercise requires neither. No hosted HTTPS deployment is claimed.

## License and third-party services

[MIT License](LICENSE), copyright (c) 2026 Fouad Alameddine. QNX SDP, GroqCloud, GPT-OSS and optional llama.cpp are external tools/services/models governed by their own terms. No SDK, model weights, runtime binaries, credentials or film production inputs are included. The application and tutorial use original fictional policies and original Refraction graphics; no external network assets are needed for the offline workflow.
