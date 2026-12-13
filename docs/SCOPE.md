# Scope and engineering guarantees

## Implemented subset

- Semicolon-delimited type declarations, custom ability declarations, comments and explicit allow rules. Source and target sets, `self`, `channel connect`, and `self:ability` (or equivalent single type target) supported. Static ability names from QNX 8.0 reference and explicitly declared custom names; narrower identifier grammar excludes hyphenated custom names.
- Root-only ability grants and `nonroot` grants (both domains); explicit channel connect mapped into both domains, with domain-specific `channel_connect` normalized to the same representation. No implicit default channel grants modeled.
- Decimal, octal and hex bounded numeric intervals; exact integer domain limited to 0 through 2^53−1 for safe browser JSON round-trips. A wildcard models a bare unrestricted grant. Named range declarations, open-ended ranges, custom permission classes, default rules, attributes, derive rules, `unlock` and `noinherit` are intentionally unsupported and produce incomplete analysis. Ability-specific range validity is left to the native compiler; the supported parser is not a full compiler.
- Named `settypeid` and `channel_connect` targets, simple named `gain_priv` declarations. `gain_priv` consistency must be validated by the real compiler. Graph paths model only declared same-domain settypeid reachability; do not infer successful type change, inherited ability state or actual privilege gain. A reachable destination with newly declared or expanded ability generates a potential indirect exposure, not an exploit claim. No IPC transitivity is assumed.
- Max input 200,000 characters per policy, 128 types, rule body 1,024 tokens, bounded expansion/exposure. Fail closed when bounds or syntax are unsupported. Evidence line references are statement start lines; range evidence is grouped by grant.

## Numeric interval semantics

Current indexed QNX 8.0 Abilities documentation states that the *compiler* coalesces contiguous or overlapping subranges, while a runtime access request spanning a range must fit a single resulting subrange. The engine now normalizes source intervals accordingly, preserving genuine gaps. The first implementation used separate intervals; its regression test was corrected and expanded. The fictional Atlas fixtures and exact AI correction were compiled successfully by the SDK operator. This does not independently validate every supported semantic rule.

Sources (official, accessed for implementation):
- https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/secpol_language.html
- https://qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/abilities.html (indexed note on compilation; direct non-www open failed)
- https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/abilities_reference.html
- https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/s/secpolcompile.html

## Contract document

`{"version":1,"contracts":[...]}`. Each contract has unique `id`, `op`, `subject`, `domain` (`root`/`nonroot`), `name`, optional `intent`. For `forbid`, `require`, `limit`, include `kind` (`channel` or `ability`). `forbid` means no explicit grant; `require` means some explicit grant or every specified value/interval covered; `limit` means no declared grant or all declared values within allowed boundaries. To require a limited grant combine require and limit. `forbid_path` and `require_path` omit kind/values and name an existing destination type. Path contracts exclude self paths. Numeric values are inclusive pairs; named values for supported symbolic abilities; omission or `["*"]` is a whole-grant test (require means some grant, limit wildcard is unrestricted). No claim about implicit runtime permissions. Contract approval is a human action, reset when policy or contracts change in the UI.

## Trust model

The source parser and schema/reference validation determine bounded model findings. Unapproved, unsupported or invalid input is incomplete. Approved violation blocks; model pass requires all contracts satisfied. Overall release remains incomplete unless native compiler verification is configured and succeeds on both source inputs. A model or compiler pass is not assurance beyond the declared contracts. An isolated correction reports resolved and broken contracts, and new/changed grants or paths; manual review remains required. A correction can preserve only declared requirements, not arbitrary application behavior.

Loopback only; host, origin and random request token checks; no cross-origin access, no automatic model/tool calls, no external URLs in inference adapter, no redirects, no shell, no file writes from AI. Model text is untrusted; schema validation and reviewer approval do not guarantee the interpretation matches intent. The local compiler is an explicitly operator-selected trusted executable, never derived from uploaded policies or model responses. Native output is bounded and license failures distinguished. This prototype has not undergone a complete independent security review.
