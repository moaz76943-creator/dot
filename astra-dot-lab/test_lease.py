from jobs import *
import unittest,tempfile,shutil
from unittest.mock import patch
class Lease(unittest.TestCase):
 def test_only_reviewer(self):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);q=Queue(d/'q.db')
   spec=dict(job='j',topic='foil',fixture='foilpair',plan='a',inputs='b',worker='creator',file='Foil-Faces.mp4',commit='lab',branch='astra/dot-phase2',cpu=2,ram=1,seconds=30)
   with self.assertRaises(ValueError):q.add(dict(spec,cpu=-1))
   q.add(spec);ticket=q.take('j',2,1)
   with self.assertRaises(ValueError):q.transition('j',ticket['lease'],'reviewed_lab','PASS')
   p=d/spec['file'];shutil.copyfile('phase2/'+p.name,p)
   r=dict(ticket,sha=digest(p),streams=[dict(codec_name='h264',width=540,height=960,avg_frame_rate='30/1',nb_read_frames='120')])
   trusted={}
   for n,obj in [('tools',{'ffprobe':digest('/usr/bin/ffprobe')}),('source',{'foil.cpp':digest('foil.cpp')}),('qa',json.loads(Path('phase2/foil-pair.json').read_text()))]:
    path=d/(n+'.json');path.write_text(json.dumps(obj));r[n]=digest(path);trusted[n+'_body']=obj
   trusted.update(r)
   with self.assertRaises(ValueError):q.accept(ticket,r,d,'creator',trusted)
   now=time.time()
   with patch('jobs.time.time',side_effect=[now,now+31]):
    with self.assertRaisesRegex(ValueError,'stale at commit'):q.accept(ticket,r,d,'auditor',trusted)
   self.assertEqual(q.accept(ticket,r,d,'auditor',trusted),'reviewed_lab')
   with self.assertRaises(ValueError):q.accept(ticket,r,d,'auditor',trusted)
   self.assertIsNone(q.take('j',9,9))
