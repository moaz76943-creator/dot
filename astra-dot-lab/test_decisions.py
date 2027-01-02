from decisions import *
import tempfile,unittest
class Routing(unittest.TestCase):
 def test_no_self_release(self):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);p=d/'qa';p.write_text('fixture')
   exp={'qa':digest(p)}
   c=dict.fromkeys('rights pretext audio hook meaning verify native provenance independent_receipt'.split(),True)
   c.update(sev0=0,vision=85,measured_tools=20)
   self.assertEqual(route(c,exp,d)['state'],'REFER_TO_DOT_AND_SALEEM')
   for k,v in [('hook',False),('vision',84),('sev0',True),('measured_tools',19),('vision',float('nan')),('independent_receipt',False)]:
    self.assertTrue(route(dict(c,**{k:v}),exp,d)['state'].startswith('HOLD'))
   p.write_text('changed');self.assertEqual(route(c,exp,d)['changed'],['qa'])
   p.unlink();self.assertEqual(route(c,exp,d)['missing'],['qa'])
