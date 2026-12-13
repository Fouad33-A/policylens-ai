"""Offline tests of the fictional repair boundary and shared provider backoff."""
import json, unittest
from unittest.mock import patch
from policylens import cloud

class ReleaseBoundary(unittest.TestCase):
    def test_all_specific_presets_allow_matching_repair(self):
        for preset in cloud.PRESETS[:5]:
            doc=cloud.preset_contracts(preset)
            for i,row in enumerate(doc['contracts']):
                row.update(id=f'LOCAL-{i}',intent='PRIVATE-TEXT')
            request=cloud.build('repair',cloud.fixture('baseline'),cloud.fixture('candidate'),preset,doc)
            self.assertNotIn('PRIVATE-TEXT',json.dumps(request))
            self.assertNotIn('LOCAL-',json.dumps(request))
            self.assertLessEqual(cloud.reservation(request),8000)
    def test_mismatch_and_custom_numbers_rejected(self):
        b,c=cloud.fixture('baseline'),cloud.fixture('candidate')
        for preset,doc in [(cloud.PRESETS[1],cloud.preset_contracts(cloud.PRESETS[0])),(cloud.PRESETS[5],cloud.preset_contracts(cloud.PRESETS[0]))]:
            with self.assertRaisesRegex(ValueError,'matching'):cloud.build('repair',b,c,preset,doc)
        doc=cloud.preset_contracts(cloud.PRESETS[2]);doc['contracts'][0]['values']=[[111,222]]
        with self.assertRaisesRegex(ValueError,'matching'):cloud.build('repair',b,c,cloud.PRESETS[2],doc)
    def test_reordered_and_explicit_wildcard_allowed(self):
        doc=cloud.preset_contracts(cloud.PRESETS[0]);doc['contracts'].reverse()
        for row in doc['contracts']:
            if 'values' not in row:row['values']=['*']
        cloud.build('repair',cloud.fixture('baseline'),cloud.fixture('candidate'),cloud.PRESETS[0],doc)
    def test_provider_backoff_shared_across_requests(self):
        q=cloud.Quota(interval=0)
        with patch('policylens.cloud.time.monotonic',return_value=100):q.defer(45)
        with patch('policylens.cloud.time.monotonic',return_value=105):
            self.assertEqual(q.status()['cooldown_seconds'],40)
            with self.assertRaises(cloud.QuotaWait) as e:q.acquire(100)
            self.assertEqual(e.exception.retry_after,40)
            self.assertEqual(q.count,0)
        with patch('policylens.cloud.time.monotonic',return_value=145):q.acquire(100);q.release(100)
