import unittest,numpy as np
from shells import orient
class Geometry(unittest.TestCase):
 def test_separate(self):
  p=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],float)
  t=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]])
  v=np.vstack([p,p+2]);f=np.vstack([t,4+t[:,::-1]])
  fixed,n,parts=orient(v,f)
  self.assertEqual([x['flipped'] for x in parts],[False,True])
  self.assertTrue(np.array_equal(t,fixed[:4]))
  self.assertTrue(np.allclose(np.linalg.norm(n,axis=1),1))
  self.assertFalse(any(x['flipped'] for x in orient(v,fixed)[2]))
  for bad in (f[:-1],f+1,np.vstack([f,f[0]]),f[:,0:2]):
   with self.assertRaises(ValueError):orient(v,bad)
  with self.assertRaises(ValueError):orient(np.vstack([p,p*.3+.1]),f)
  with self.assertRaises(ValueError):orient(v,np.vstack([t[0,::-1],t[1:],f[4:]]))
