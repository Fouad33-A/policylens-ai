import unittest
from unittest.mock import patch
from policylens.native import apply,compiler_path
class NativeGateTests(unittest.TestCase):
    def test_missing_compiler(self):self.assertRaises(ValueError,compiler_path,'missing-secpolcompile')
    def test_native_pass(self):
        with patch('policylens.native.check',return_value={'records':[{'status':'PASS'},{'status':'PASS'}]}):
            self.assertEqual(apply({'model_status':'PASS'},None,'b','c')['release_status'],'PASS')
    def test_native_fail(self):
        with patch('policylens.native.check',return_value={'records':[{'status':'PASS'},{'status':'FAIL'}]}):
            self.assertEqual(apply({'model_status':'PASS'},None,'b','c')['release_status'],'BLOCK')
    def test_license_unavailable(self):
        with patch('policylens.native.check',return_value={'records':[{'status':'PASS'},{'status':'UNAVAILABLE'}]}):
            self.assertEqual(apply({'model_status':'PASS'},None,'b','c')['release_status'],'INCOMPLETE')
    def test_model_block(self):
        with patch('policylens.native.check',return_value={'records':[{'status':'PASS'},{'status':'PASS'}]}):
            self.assertEqual(apply({'model_status':'BLOCK'},None,'b','c')['release_status'],'BLOCK')
