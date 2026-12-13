import unittest
from unittest.mock import patch
from policylens.cloud import Quota,QuotaWait,reservation,build,fixture,PRESETS
class QuotaRelease(unittest.TestCase):
    def test_local_no_fixed_wait_when_budget_allows(self):
        q=Quota(interval=0);q.acquire(5000);q.release(1800);q.acquire(5000);q.release(1700)
        self.assertEqual(q.daily_tokens,3500)
    def test_rolling_limit_and_expiry(self):
        q=Quota(interval=0)
        with patch('policylens.cloud.time.monotonic',return_value=100):q.acquire(5000);q.release(4000)
        with patch('policylens.cloud.time.monotonic',return_value=101):
            with self.assertRaises(QuotaWait) as e:q.acquire(5000)
            self.assertEqual(e.exception.retry_after,59);self.assertEqual(q.count,1)
        with patch('policylens.cloud.time.monotonic',return_value=160):q.acquire(5000);q.release(1000)
    def test_hosted_interval(self):
        q=Quota(interval=20)
        with patch('policylens.cloud.time.monotonic',return_value=100):q.acquire(5000);q.release(1000)
        with patch('policylens.cloud.time.monotonic',return_value=105):
            with self.assertRaises(QuotaWait) as e:q.acquire(5000)
            self.assertEqual(e.exception.retry_after,15);self.assertEqual(q.status()['cooldown_seconds'],15)
    def test_failure_keeps_reservation(self):
        q=Quota(interval=0);q.acquire(5000);q.release();self.assertEqual(q.daily_tokens,5000)
        with self.assertRaises(QuotaWait):q.acquire(5000)
    def test_daily_token_limit(self):
        q=Quota(tokens_per_day=6000);q.acquire(5000);q.release(2000)
        with self.assertRaisesRegex(ValueError,'daily'):q.acquire(5000)
    def test_all_presets_fit_budget(self):
        for p in PRESETS:self.assertLessEqual(reservation(build('contracts',fixture('baseline'),fixture('candidate'),p)),8000)
if __name__=='__main__':unittest.main()
