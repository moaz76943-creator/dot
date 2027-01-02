import unittest,tempfile,copy,sqlite3,os
from jobs import *
from mesh import fixture,inspect_glb,shell
from glyph import words,gate,np,sha
from study import bounds
class Lab(unittest.TestCase):
 def test_mesh(self):
  for rev in (True,False):
   b=fixture(rev);self.assertAlmostEqual(inspect_glb(b,sha(b)),(-1 if rev else 1)/6)
  for b in [fixture()[:-4],b'a'*4194305,fixture(extra={'extensionsRequired':['EXT_meshopt_compression']}),fixture(extra={'images':[{'uri':'https://invalid.example'}]}),fixture(extra={'skins':[]}),fixture(extra={'animations':[]})]:
   with self.assertRaises(ValueError):inspect_glb(b,sha(b))
  with self.assertRaises(ValueError):inspect_glb(fixture(),'0'*64)
  with self.assertRaises(ValueError):shell([(0,0,0)]*4,[(0,1,2)]*4)
 def test_pixels(self):
  m=np.zeros((1920,1080),np.uint8);m[1400:1410,500:525]=255;bg=np.zeros((*m.shape,3),np.uint8)
  self.assertTrue(gate(bg,m,np.ones(3)*255,m==1)['ok'])
  self.assertFalse(gate(bg,m,np.ones(3)*255,m>0)['ok'])
  self.assertFalse(gate(bg,m,np.zeros(3),m==1)['ok'])
  with self.assertRaises(ValueError):gate(None,m,np.zeros(3),m==1)
  self.assertEqual(words("It's 3.25% at 2.5°C"),["It's",'3.25%','at','2.5°C'])
  with self.assertRaises(ValueError):bounds(np.zeros((2,2)))
  self.assertEqual(bounds(np.ones((10,10)))[0],0)
 def test_queue(self):
  with tempfile.TemporaryDirectory() as d:
   db=d+'/queue';q=Queue(db);q2=Queue(db)
   item=dict(job='a',topic='foil',fixture='A',plan='P',inputs='I',worker='render',file='h3.mp4',commit='test',branch='astra/dot-lab',cpu=3,ram=2,seconds=60)
   q.add(item);q.add(dict(item,job='b',topic='pan'))
   with self.assertRaises(sqlite3.IntegrityError):q.add(dict(item,job='c'))
   t=q.take('a',4,4);self.assertIsNone(q2.take('a',4,4));self.assertIsNone(q.take('b',4,4))
   q.transition('a',t['lease'],'retry','frame30')
   old=q2.take('a',4,4,now=1);fresh=q.take('a',4,4)
   self.assertEqual(fresh['resume'],'frame30')
   with self.assertRaises(ValueError):q2.transition('a',old['lease'],'reviewed_lab','end')
   q.transition('a',fresh['lease'],'hold','bad');self.assertTrue(q2.take('b',4,4))
   self.assertEqual(slots(9,9,10,[(1,4,3,2,0),(2,8,8,8,0),(3,12,9,9,0)]),2)
 def test_review(self):
  with tempfile.TemporaryDirectory() as d:
   d=Path(d);p=d/'h3.mp4';p.write_bytes(Path('proof/h3.mp4').read_bytes())
   spec=dict(job='x',topic='foil',fixture='v',file=p.name,worker='w',plan='p',inputs='i',commit='c',branch='b')
   ticket=dict(spec=spec,lease='new')
   r=dict(**ticket,sha=digest(p),streams=[dict(codec_name='h264',width=540,height=960,avg_frame_rate='30/1',nb_read_frames='60')])
   trusted={}
   for name,body in [('source',dict(cpp=digest('foil.cpp'))),('tools',dict(ffprobe=digest('/usr/bin/ffprobe'))),('qa',dict(status='lab-only'))]:
    f=d/(name+'.json');f.write_text(json.dumps(body));trusted[name+'_body']=body;r[name]=digest(f)
   trusted.update(copy.deepcopy(r))
   self.assertEqual(review(ticket,r,d,'reviewer',trusted),'reviewed_lab')
   for key in spec:
    with self.subTest(key=key),self.assertRaises(ValueError):review(ticket,dict(r,spec=dict(spec,**{key:'wrong'})),d,'reviewer',trusted)
   for key in ('lease','sha','qa','source','tools','streams'):
    with self.subTest(key=key),self.assertRaises(ValueError):review(ticket,dict(r,**{key:'wrong'}),d,'reviewer',trusted)
   for rec,actor in [(None,'r'),({'pass':True},'r'),(r,'w')]:
    with self.assertRaises(ValueError):review(ticket,rec,d,actor,trusted)
   p.unlink()
   with self.assertRaises(ValueError):review(ticket,r,d,'r',trusted)
 def test_motion(self):
  import subprocess
  for i in range(4):
   raw=subprocess.check_output(['ffmpeg','-v','error','-i',f'proof/h{i}.mp4','-vf','scale=135:240','-pix_fmt','gray','-f','rawvideo','-'])
   a=np.frombuffer(raw,np.uint8).reshape(-1,240,135).astype(float)
   self.assertEqual(len(a),60);self.assertTrue((np.abs(np.diff(a,axis=0)).mean((1,2))>.08).all())
   d=json.loads(Path('proof/bounds.json').read_text())
   self.assertTrue(min(x[0] for x in d[str(i)])>=10)
   self.assertGreater(np.min(d['layers'+str(i)]),0)
   for sign in (-1,1):
    angle=-sign*np.pi/2
    self.assertAlmostEqual(-.66*np.sin(angle)*sign*.032/.66,.032)
