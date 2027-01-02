from audit import *
from jobs import require
import time
def study():
 with tempfile.TemporaryDirectory() as tmp:
  exe=Path(tmp)/'scene'
  run('g++','-O3','-fopenmp','foil.cpp','-o',exe)
  def args(cam,mode,start,n,width,mat=0):return [exe,*map(str,[cam,mode,start,n,width,mat])]
  def frame(cam,f,mode=1,mat=0):return np.frombuffer(run(*args(cam,mode,f,1,270,mat)),np.uint8).reshape(480,270,3)
  masks={}
  for cam,start in [(4,0),(5,60)]:
   a=np.frombuffer(run(*args(cam,5,start,60,270)),np.uint8).reshape(60,480,270,3)[:,:,:,0]
   masks[cam]=dict(min_external=int((a==4).sum((1,2)).min()),min_inner=int((a==5).sum((1,2)).min()),boundary_pixels=int(np.count_nonzero(a[:,:,[0,-1]])+np.count_nonzero(a[:,[0,-1],:])))
   print(masks[cam],flush=True)
  mask=frame(5,90,5)[:,:,0]
  a=frame(5,90);b=frame(5,90,1,1);diff=np.abs(a.astype(float)-b).mean(2)
  exp={'masks':masks,'outer_changed':int((diff[mask==4]>1).sum()),'other_changed':int((diff[mask!=4]>0).sum())}
  require(exp['outer_changed']>500 and exp['other_changed']==0 and masks[5]['min_inner']>500 and masks[5]['min_external']>500 and not any(x['boundary_pixels'] for x in masks.values()),'visibility')
  t=time.monotonic();path=Path('phase2/Foil-Faces.mp4')
  enc=s.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-video_size','720x1280','-pixel_format','rgb24','-framerate','30','-i','-','-vf','scale=540:960:flags=lanczos','-c:v','libx264','-threads','3','-crf','16','-pix_fmt','yuv420p','-movflags','faststart',path],stdin=s.PIPE)
  try:
   for cam,start in [(4,0),(5,60)]:s.run(args(cam,1,start,60,720),stdout=enc.stdin,check=True)
  finally:enc.stdin.close();require(enc.wait()==0,'encode')
  exp.update(elapsed=time.monotonic()-t,sha=sha(path.read_bytes()))
  run('ffmpeg','-v','error','-y','-i',path,'-vf',"select='eq(mod(n,60),0)+eq(mod(n,60),30)+eq(mod(n,60),59)',scale=198:352,tile=3x2",'-frames:v','1','phase2/foil-pair.jpg')
  Path('phase2/foil-pair.json').write_text(json.dumps(exp,indent=2));print(exp)
if __name__=='__main__':study()
