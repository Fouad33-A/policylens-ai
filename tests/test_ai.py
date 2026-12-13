"""Transport/schema tests with synthetic HTTP responses; NOT live AI evaluation."""
import unittest,threading,json
from http.server import HTTPServer,BaseHTTPRequestHandler
from policylens.ai import ask
from pathlib import Path
E=Path('examples');B=(E/'baseline.txt').read_text();C=(E/'candidate.txt').read_text();D=json.loads((E/'contracts.json').read_text());R=(E/'corrected.txt').read_text()
class AITests(unittest.TestCase):
    def setUp(self):
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                owner.request=json.loads(self.rfile.read(int(self.headers['Content-Length'])));self.send_response(200);self.end_headers();self.wfile.write(json.dumps({'model':'SYNTHETIC TEST STUB','choices':[{'message':{'content':owner.response}}]}).encode())
            def log_message(self,*args):pass
        self.server=HTTPServer(('127.0.0.1',0),Handler);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.port=self.server.server_port
    def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join()
    def test_contract_response(self):
        self.response=json.dumps(D);r=ask('contracts',B,C,'test',port=self.port);self.assertEqual(r['proposal'],D);self.assertFalse(r['verified']);self.assertIn('untrusted',self.request['messages'][0]['content'])
    def test_repair_response(self):
        self.response=json.dumps({'policy':R,'reason':'SC-01, SC-02'});r=ask('repair',B,C,'test',D,self.port);self.assertEqual(r['assessment']['after']['model_status'],'PASS');self.assertFalse(r['verified'])
    def test_invalid_json(self):
        self.response='not json';self.assertRaises(ValueError,ask,'contracts',B,C,'test',None,self.port)
    def test_unknown_type(self):
        self.response=json.dumps({'version':1,'contracts':[{'id':'x','op':'forbid','subject':'madeup','domain':'root','kind':'ability','name':'spawn'}]});self.assertRaises(ValueError,ask,'contracts',B,C,'test',None,self.port)
    def test_model_refusal(self):
        self.response=json.dumps({'error':'Ambiguous intent'});self.assertRaisesRegex(ValueError,'Model declined',ask,'contracts',B,C,'test',None,self.port)
if __name__=='__main__':unittest.main()
