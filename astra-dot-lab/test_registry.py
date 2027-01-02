from registry import *
import unittest
class Registry(unittest.TestCase):
 def test_fail_closed(self):
  alias={'object':{'oven':'oven','cooker':'oven'},'mechanism':{'opening':'door','door':'door'},'benefit':{'save heat':'heat','less heat loss':'heat','speed':'time'}}
  snap={k:dict(source=k,verified=True,time=50,rows=[]) for k in SOURCES}
  q=dict(id='034',object='Oven',mechanism='opening',benefit='Save heat')
  def check():return decide(q,snap,alias,60,15)
  self.assertEqual(check(),'REVIEW')
  snap['muse']['time']=20;self.assertEqual(check(),'HOLD');snap['muse']['time']=50
  row=dict(q,object='cooker',mechanism='Door',benefit='less_heat_loss',status='rejected',sha='version1')
  snap['dot']['rows']=[row]
  self.assertEqual(check(),'DUPLICATE')
  q['parent']='version1';self.assertEqual(check(),'REVISION_REVIEW')
  snap['scheduled']['rows']=[row];self.assertEqual(check(),'DUPLICATE')
  q['benefit']='speed';self.assertEqual(check(),'HOLD_NEAR_DUPLICATE')
  q['object']='unknown';self.assertEqual(check(),'HOLD')
  del snap['active'];self.assertEqual(check(),'HOLD')
