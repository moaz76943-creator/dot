from audit import *
def check(path):
 p=s.Popen(['ffmpeg','-v','error','-xerror','-i',path,'-vf','scale=144:256','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=s.PIPE)
 frames=[];delta=[];prev=None;avg=[]
 while True:
  b=p.stdout.read(144*256*3)
  if not b:break
  a=np.frombuffer(b,np.uint8).reshape(256,144,3)
  if prev is not None:delta.append(round(float(np.abs(a.astype(float)-prev).mean()),4))
  avg.append(round(float(a.mean()),3));prev=a
  if (len(avg)-1)%60==0:frames.append(a)
 if p.wait():raise ValueError('decode')
 sheet=np.concatenate(frames,axis=1)
 s.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{sheet.shape[1]}x256','-i','-','-frames:v','1',P/(path.stem+'.timeline.png')],input=sheet.tobytes(),check=True)
 return dict(n=len(avg),mean=avg,delta=delta)
if __name__=='__main__':
 d={x.name:check(x) for x in sorted(Path('../inputb').glob('*.mp4')) if 'mobile' not in x.name and 'raw' not in x.name}
 (P/'sequence.json').write_text(json.dumps(d))
 print([(k,v['n'],len([x for x in v['delta'] if x==0])) for k,v in d.items()])
