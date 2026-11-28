import unittest
from patches import PatchError,apply,make_patch,scale_device_parameter
class PatchTests(unittest.TestCase):
 def test_roundtrip(self):
  data=b'title\nxm1 a b c d model w=1 l=2\n.end\n';p=scale_device_parameter(data,'xm1','w',2,42);x=apply(data,p);self.assertIn(b'w=2',x);self.assertEqual(data,apply(x,p,reverse=True))
 def test_wrong_hash_rejected(self):
  d=b'title\nxm1 a b c d model w=1 l=2\n.end\n';p=scale_device_parameter(d,'xm1','w',2,42)
  with self.assertRaises(PatchError): apply(d+b'*extra\n',p)
 def test_expression_and_units_rejected(self):
  for value in (b'{width}',b'1u',b"'2*x'"):
   d=b'title\nxm1 a b c d model w='+value+b' l=2\n.end\n'
   with self.assertRaises(PatchError):scale_device_parameter(d,'xm1','w',2,1)
 def test_duplicate_instance_rejected(self):
  d=b'title\nxm1 a b c d model w=1\nxm1 a b c d model w=2\n.end\n'
  with self.assertRaises(PatchError):scale_device_parameter(d,'xm1','w',2,1)
 def test_control_rejected(self):
  d=b'title\n.control\nxm1 a b c d model w=1\n.endc\n.end\n'
  with self.assertRaises(PatchError):scale_device_parameter(d,'xm1','w',2,1)
 def test_multiline_rejected(self):
  with self.assertRaises(PatchError):make_patch(b'a\nb\n',b'a\nb\n',b'a\nc\n',category='structural',seed=0,target='x')
if __name__=='__main__':unittest.main()
