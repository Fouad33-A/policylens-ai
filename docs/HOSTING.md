# Hosted demonstration — deployment runbook

Optional deployment; verify provider eligibility, available free capacity and account status first. This release does not claim a deployed service. Use a dedicated free Python web service behind HTTPS, not a public home-machine listener. Render Free is the preferred previously assessed candidate; verify current plan, no payment method, and applicable limits before provisioning. Do not activate paid billing or grant unnecessary permissions.

| Setting | Value |
|---|---|
| Build command | `python -m unittest discover -s tests` |
| Start command | `python -m policylens serve --hosted --port "$PORT"` |
| Health check | `/health` (verify proxy forwards exact canonical Host) |
| POLICYLENS_ORIGIN | Exact assigned HTTPS origin without trailing slash |
| POLICYLENS_AI | `off` initially; `groq` only after authorized AI acceptance |
| POLICYLENS_FREE_PLAN_CONFIRMED | `1` only after verifying Free plan |
| GROQ_API_KEY | Existing dedicated key supplied privately as server secret |
| POLICYLENS_DEMO_CODE | Owner-generated random code ≥20 characters, shared privately with judges if permitted |

No SDK binaries, internal corporate records, keys or private paths in repository. No public credentials. Hosted mode requires exact Host, Origin and request token; AI additionally requires access code. Deterministic endpoints are public; only fictional data should be used. No production service or runtime certification. Free infrastructure may sleep/restart or become unavailable. No uptime guarantee.

Quota: one concurrent, 20-second minimum hosted interval, 30 requests/process/UTC day, rolling estimated 8k tokens/min and 200k/day; estimates reserve output ceiling and reconcile provider usage when present. Shared provider 429 backoff; no automatic retry or paid fallback. Restart resets process counters, not provider limits. Provider free plan is the financial safeguard; no account-level durable protection is claimed.

Deployment acceptance: open actual HTTPS URL, verify health, no exposed secrets, deterministic BLOCK then model PASS/release INCOMPLETE, rejected code and custom repair data, live AI with correct code, countdown and exports, mobile/desktop operation. Provide judges private code through a permitted channel or agree an alternative before submission. Never fake native status. Show genuine native evidence separately.
