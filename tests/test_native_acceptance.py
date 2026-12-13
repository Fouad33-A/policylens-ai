import unittest
from tools.native_acceptance import evaluate, EXPECTED
from policylens.core import digest

class NativeAcceptancePatternTests(unittest.TestCase):
    def setUp(self):
        self.sources = {role: role for role in EXPECTED}
        self.records = [{'role': role, 'sha256': digest(role), 'status': status,
                         'exit_code': 0 if status == 'PASS' else 1}
                        for role, status in EXPECTED.items()]
    def test_expected(self): self.assertTrue(evaluate(self.records, self.sources))
    def test_invalid_pass(self):
        self.records[-1].update(status='PASS', exit_code=0)
        self.assertFalse(evaluate(self.records, self.sources))
    def test_invalid_license_error(self):
        self.records[-1].update(exit_code=129)
        self.assertFalse(evaluate(self.records, self.sources))
    def test_hash_mismatch(self):
        self.records[0]['sha256'] = 'wrong'
        self.assertFalse(evaluate(self.records, self.sources))
    def test_duplicate(self): self.assertFalse(evaluate(self.records + [self.records[0]], self.sources))
    def test_missing(self): self.assertFalse(evaluate(self.records[:-1], self.sources))
    def test_valid_failure(self):
        self.records[0].update(status='FAIL', exit_code=1)
        self.assertFalse(evaluate(self.records, self.sources))
    def test_negative_return(self):
        self.records[-1]['exit_code'] = -1
        self.assertFalse(evaluate(self.records, self.sources))
