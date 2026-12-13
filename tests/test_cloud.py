"""Synthetic tests, never contact a real inference provider."""
import unittest,json,os,urllib.error,io
from unittest.mock import patch,MagicMock
from policylens import cloud
B=cloud.fixture('baseline');C=cloud.fixture('candidate');R=cloud.fixture('corrected');D=json.loads((cloud.ROOT/'examples/contracts.json').read_text());P=cloud.PRESETS[0]

def response(task='contracts',**overrides):
    if task=='contracts':
        rows=[]
        for c in D['contracts']:
            x=dict(c);x['reference']=x.pop('kind')+':'+x.pop('name');x['values']=['-'.join(map(str,v)) if isinstance(v,list) else v for v in c.get('values',[])];rows.append(x)
        result={'status':'ok','reason':'fictional synthetic test','contracts':rows}
    else:result={'status':'ok','reason':'SC-01 and SC-02','policy':R}
    result.update(overrides)
    return {'model':cloud.MODEL,'choices':[{'finish_reason':'stop','message':{'content':json.dumps(result)}}],'usage':{'total_tokens':100}}

class CloudTests(unittest.TestCase):
    def test_strict_schema(self):
        r=cloud.build('contracts',B,C,P);self.assertTrue(r['response_format']['json_schema']['strict']);self.assertEqual(r['model'],cloud.MODEL);self.assertNotIn('tools',r)
        def check(s):
            if s['type']=='object':
                self.assertFalse(s['additionalProperties']);self.assertEqual(set(s['required']),set(s['properties']));[check(v) for v in s['properties'].values()]
            if s['type']=='array':check(s['items'])
        for schema in (cloud.response_schema('contracts',B,C),cloud.response_schema('repair',B,C)):check(schema)
    def test_cloud_data_block(self):
        for b,c,p in [(B+'secret',C,P),(B,C+'secret',P),(B,C,'secret')]:
            with self.assertRaisesRegex(ValueError,'restricted'):cloud.build('contracts',b,c,p)
    def test_repair_redaction(self):
        d=json.loads(json.dumps(D));d['contracts'][0]['intent']='PRIVATE-INTENT';d['contracts'][0]['id']='PRIVATE-ID'
        r=cloud.build('repair',B,C,P,d);s=json.dumps(r);self.assertNotIn('PRIVATE',s);self.assertIn('SC-01',s)
    def test_contract_validation(self):
        r=cloud._output('contracts',response(),B,C,None);self.assertEqual(r['proposal'],D);self.assertFalse(r['verified'])
    def test_repair_verification(self):
        r=cloud._output('repair',response('repair'),B,C,D);self.assertEqual(r['assessment']['after']['model_status'],'PASS');self.assertEqual(r['assessment']['after']['release_status'],'INCOMPLETE');self.assertFalse(r['verified'])
    def test_wrong_model(self):
        r=response();r['model']='unknown';self.assertRaises(ValueError,cloud._output,'contracts',r,B,C,None)
    def test_truncated(self):
        r=response();r['choices'][0]['finish_reason']='length';self.assertRaises(ValueError,cloud._output,'contracts',r,B,C,None)
    def test_bad_reference(self):
        r=response();d=json.loads(r['choices'][0]['message']['content']);d['contracts'][0]['subject']='unknown';r['choices'][0]['message']['content']=json.dumps(d);self.assertRaises(ValueError,cloud._output,'contracts',r,B,C,None)
    def test_schema_exact_typed_reference_vocabulary(self):
        props=cloud.response_schema('contracts',B,C)['properties']['contracts']['items']['properties']
        self.assertEqual(set(props['subject']['enum']),{'telemetry_t','control_t','logger_t'})
        self.assertIn('channel:control_t',props['reference']['enum']);self.assertIn('ability:setuid',props['reference']['enum'])
        self.assertNotIn('channel:control',props['reference']['enum']);self.assertNotIn('channel:setuid',props['reference']['enum'])
        self.assertNotIn('kind',props);self.assertNotIn('name',props)
    def test_reject_alias_even_if_provider_violates_schema(self):
        r=response();d=json.loads(r['choices'][0]['message']['content']);d['contracts'][0]['reference']='channel:control';r['choices'][0]['message']['content']=json.dumps(d)
        self.assertRaisesRegex(ValueError,'noncanonical',cloud._output,'contracts',r,B,C,None)
    def test_reject_invalid_reference_operation_pair(self):
        r=response();d=json.loads(r['choices'][0]['message']['content']);d['contracts'][0]['reference']='path:control_t';r['choices'][0]['message']['content']=json.dumps(d)
        self.assertRaisesRegex(ValueError,'Path reference',cloud._output,'contracts',r,B,C,None)
    def test_rejected_live_diagnostic_redaction(self):
        r=response();d=json.loads(r['choices'][0]['message']['content']);d['contracts'][0]['reference']='channel:control';d['contracts'][0]['id']='synthetic-key';d['contracts'][0]['intent']='PRIVATE-FREEFORM';r['choices'][0]['message']['content']=json.dumps(d)
        with patch.dict(os.environ,{'GROQ_API_KEY':'synthetic-key','POLICYLENS_FREE_PLAN_CONFIRMED':'1'},clear=True),patch('policylens.cloud.urllib.request.build_opener') as op:
            op.return_value.open.return_value.__enter__.return_value.read.return_value=json.dumps(r).encode()
            with self.assertRaises(cloud.CloudProposalError) as caught:cloud.ask_cloud('contracts',B,C,P,quota=cloud.Quota(interval=0))
            ev=json.dumps(caught.exception.evidence);self.assertIn('channel:control',ev);self.assertNotIn('synthetic-key',ev);self.assertNotIn('PRIVATE-FREEFORM',ev);self.assertEqual(op.return_value.open.call_count,1)
    def test_decline(self):self.assertRaisesRegex(ValueError,'declined',cloud._output,'contracts',response(status='declined',contracts=[]),B,C,None)
    def test_credential_required(self):
        with patch.dict(os.environ,{},clear=True):self.assertRaisesRegex(ValueError,'not configured',cloud.ask_cloud,'contracts',B,C,P)
    def test_free_confirmation_required(self):
        with patch.dict(os.environ,{'GROQ_API_KEY':'dummy'},clear=True):self.assertFalse(cloud.configured())
    def test_transport_and_metadata(self):
        with patch.dict(os.environ,{'GROQ_API_KEY':'synthetic-key','POLICYLENS_FREE_PLAN_CONFIRMED':'1'},clear=True),patch('policylens.cloud.urllib.request.build_opener') as op:
            op.return_value.open.return_value.__enter__.return_value.read.return_value=json.dumps(response()).encode()
            r=cloud.ask_cloud('contracts',B,C,P,quota=cloud.Quota(interval=0));req=op.return_value.open.call_args.args[0]
            self.assertEqual(req.get_header('User-agent'),'PolicyLens-AI/0.2.0');self.assertEqual(req.get_header('Accept'),'application/json');self.assertEqual(req.full_url,cloud.URL);self.assertEqual(req.get_header('Authorization'),'Bearer synthetic-key');self.assertNotIn('synthetic-key',json.dumps(r));self.assertEqual(r['usage']['total_tokens'],100)
    def test_429_no_retry(self):
        with patch.dict(os.environ,{'GROQ_API_KEY':'synthetic-key','POLICYLENS_FREE_PLAN_CONFIRMED':'1'},clear=True),patch('policylens.cloud.urllib.request.build_opener') as op:
            op.return_value.open.side_effect=urllib.error.HTTPError(cloud.URL,429,'quota',{},io.BytesIO(b'synthetic-key'))
            q=cloud.Quota(interval=0)
            with self.assertRaisesRegex(ValueError,'HTTP 429'):cloud.ask_cloud('contracts',B,C,P,quota=q)
            self.assertEqual(op.return_value.open.call_count,1);self.assertFalse(q.busy)
            with self.assertRaises(cloud.QuotaWait):q.acquire(1)
    def test_quota_concurrency(self):
        q=cloud.Quota(maximum=1,interval=0);q.acquire();self.assertRaisesRegex(ValueError,'busy',q.acquire);q.release();self.assertRaisesRegex(ValueError,'daily',q.acquire)
    def test_quota_cooldown(self):
        q=cloud.Quota(interval=65);q.acquire();q.release();self.assertRaisesRegex(ValueError,'cooldown',q.acquire)
    def test_repair_invalid_doc(self):self.assertRaises(ValueError,cloud.build,'repair',B,C,P,None)
    def test_unverified_incorrect_repair(self):
        r=cloud._output('repair',response('repair',policy=C),B,C,D);self.assertEqual(r['assessment']['after']['model_status'],'BLOCK');self.assertFalse(r['verified'])
if __name__=='__main__':unittest.main()
