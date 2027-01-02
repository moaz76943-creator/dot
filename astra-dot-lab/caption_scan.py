from window_ab import *
def check_clip():
 z=zipfile.ZipFile(next(Path('../inputc').glob('*.zip')))
 k=zipfile.ZipFile('../inputa/Muse-Dot-Repair-Kit.zip')
 f=k.read('Muse-Dot/starter/engine_snapshot/assets/fonts/Montserrat_700Bold.ttf')
 require(sha(f)=='7fa93d7daa5c2f881a6727229c211782de6b76008fbd6346b3d7664e8fc83f43','font')
 with tempfile.TemporaryDirectory() as d:
  d=Path(d);(d/'f.ttf').write_bytes(f)
  b=z.read('proof/window-wipe-v2.mp4')
  require(sha(b)=='6b478aea8e51007bc762f2888fe463083d9ad75ddf4de323e9dffe9f3c31ddad','video')
  p=d/'wipe.mp4';p.write_bytes(b)
  source=zipfile.ZipFile('../inputb/Dot-Oven-034-source.zip')
  style=source.read(next(x for x in source.namelist() if x.endswith('/captions-v2.ass'))).decode().split('Dialogue:')[0].replace('1,3,0,5','1,0,0,5')
  candidates=[];tests=[]
  for x,y in [(540,1440),(765,1340),(765,1440),(765,1550)]:
   (d/'mask.ass').write_text(style+r'Dialogue: 0,0:00:00.00,0:00:03.00,Caption,,0,0,0,,{\an5\pos('+str(x)+','+str(y)+')}Still foggy\n')
   mask=np.frombuffer(ff('-f','lavfi','-i','color=black:s=1080x1920','-vf',f'ass={d}/mask.ass:fontsdir={d}','-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'),np.uint8).reshape(1920,1080)
   for c in (255,8):
    tests.append(dict(x=x,y=y,gray=c,results=[]))
    candidates.append((mask,np.array([c]*3)))
  proc=s.Popen(['ffmpeg','-v','error','-i',p,'-vf','scale=1080:1920','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=s.PIPE)
  for i in range(75):
   a=np.frombuffer(proc.stdout.read(1080*1920*3),np.uint8).reshape(1920,1080,3)
   r,g,bb=a[960:].astype(np.int16).transpose(2,0,1)
   ban=np.zeros((1920,1080),bool);ban[960:]=(g-r>40)&(g-bb>0)&(bb-r>20)
   for record,(m,c) in zip(tests,candidates):
    record['results'].append(gate(a,m,c,ban))
  require(proc.wait()==0,'decoder');proc.stdout.close()
  for rec in tests:
   v=rec.pop('results')
   rec.update(safe=all(x['safe'] for x in v),worst=min(x['contrast_p05'] for x in v),overlap_frames=sum(x['blocked']>0 for x in v),passing=sum(x['ok'] for x in v))
  print(tests);Path('phase2/captions.json').write_text(json.dumps(tests,indent=2))
if __name__=='__main__': check_clip()
