"""Owner-operated native acceptance on original fixtures; no deployment or SDK install."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from policylens.native import check, compiler_path
from policylens.core import digest

EXPECTED = {'baseline': 'PASS', 'candidate': 'PASS', 'corrected': 'PASS', 'invalid': 'FAIL'}


def evaluate(records, sources):
    by_role = {}
    for record in records:
        role = record.get('role')
        if role not in EXPECTED or role in by_role:
            return False
        by_role[role] = record
    return set(by_role) == set(EXPECTED) and all(
        by_role[role].get('sha256') == digest(sources[role])
        and by_role[role].get('status') == expected
        and isinstance(by_role[role].get('exit_code'), int)
        and (by_role[role]['exit_code'] == 0 if expected == 'PASS' else
             by_role[role]['exit_code'] > 0 and by_role[role]['exit_code'] not in range(129, 134))
        for role, expected in EXPECTED.items()
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compiler', required=True, type=Path)
    p.add_argument('--sdk-version', required=True, help='Operator-reported installed SDK version')
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    if a.output.exists():
        p.error('Choose a new output path; evidence is never overwritten')
    try:
        compiler = compiler_path(a.compiler)
        sources = {role: (ROOT / 'examples' / f'{role}.txt').read_text(encoding='utf-8') for role in EXPECTED}
        compiler_sha256 = hashlib.sha256(compiler.read_bytes()).hexdigest()
        evidence = check(compiler, sources)
        matches = evaluate(evidence['records'], sources)
        result = {'evidence_type': 'owner_operated_native_compiler_check',
                  'utc': datetime.now(timezone.utc).isoformat(),
                  'sdk_version_operator_reported': a.sdk_version,
                  'compiler_sha256': compiler_sha256,
                  'expected': EXPECTED, 'pattern_matches': matches,
                  'acceptance': 'REVIEW_REQUIRED' if matches else 'NOT_ACCEPTED',
                  'limitation': 'Review authentic diagnostics of invalid fixture before accepting. Compilation is not runtime verification. No automatic release gate change.',
                  **evidence}
        with a.output.open('x', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=True)
        print(f'Native evidence written: {a.output.name}; {result["acceptance"]}')
        return 0 if matches else 2
    except (OSError, ValueError) as exc:
        print(f'Native evidence not completed: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
