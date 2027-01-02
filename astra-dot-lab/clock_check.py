from audit import *
def sample(name):
 v=run('ffmpeg','-v','error','-ss','26.5','-i',f'../inputb/Dot-Oven-034-{name}.mp4','-vf','crop=600:240:240:1320','-pix_fmt','gray','-f','rawvideo','-')
 return np.frombuffer(v,np.uint8).reshape(-1,240,600).astype(float)
if __name__=='__main__':
 d=np.abs(sample('raw')-sample('master'))
 r={i+795:int((x>60).sum()) for i,x in enumerate(d)}
 print(r);Path('phase2/endclock.json').write_text(json.dumps(r))
