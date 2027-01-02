from audit import *
from jobs import require
from glyph import gate
# Source is an existing paired wipe from Dot. No new synthetic wiping or AI imagery.
def ff(*args):return run('ffmpeg','-v','error','-y',*args)
def planes(p,filters,pix,w,h):
 a=ff('-i',p,'-vf',filters,'-pix_fmt',pix,'-f','rawvideo','-')
 return np.frombuffer(a,np.uint8).reshape(75,h,w,-1)
def trial():
 z=zipfile.ZipFile(next(Path('../inputc').glob('*.zip')))
 b=z.read('proof/window-wipe-v2.mp4')
 require(sha(b)=='6b478aea8e51007bc762f2888fe463083d9ad75ddf4de323e9dffe9f3c31ddad','source')
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);src=d/'a.mp4';src.write_bytes(b)
  crops=[(540,474,0,0),(378,332,26,142),(316,278,24,196)]
  out=[];files=[]
  for j,(w,h,x,y) in enumerate(crops):
   f=d/f'v{j}.mp4';files.append(f)
   track=f"({474-h})*(n/74)" 
   graph=f'[0:v]split[a][b];[a]crop={w}:{h}:{x}:{track}:exact=1,scale=540:474:flags=lanczos[top];[b]crop={w}:{h}:{x}:485+{track}:exact=1,scale=540:474:flags=lanczos[bottom];[top][bottom]vstack,pad=540:960:0:6:color=0x17242e,setsar=1'
   ff('-i',src,'-filter_complex',graph,'-c:v','libx264','-threads','3','-crf','17','-pix_fmt','yuv420p',f)
   gray=planes(f,'format=gray','gray',540,960)[:,:,:,0]
   a=gray[:,6:480].astype(np.int16);b=gray[:,480:954].astype(np.int16)
   # Estimate residual difference after registration. The bottom pane starts at y=485.
   delta=np.abs(a-b)
   # Descriptive upper band only. Initial cloth and crop differences can bias it.
   absdiff=[round(float((delta[i,35:182]>30).mean()),4) for i in [0,30,45,60,74]]
   out.append(dict(crop=crops[j],diff_fraction=absdiff,frames=len(gray),sha=sha(f.read_bytes())))
  ff(*sum((['-i',f] for f in files),[]),'-filter_complex','[0:v][1:v][2:v]concat=n=3:v=1:a=0','-c:v','libx264','-threads','3','-crf','17','-movflags','faststart','phase2/Window-ABC.mp4')
  print(out);Path('phase2/window-ab.json').write_text(json.dumps(out,indent=2))
  ff('-i','phase2/Window-ABC.mp4','-vf',"select='eq(mod(n,75),0)+eq(mod(n,75),40)+eq(mod(n,75),70)',scale=180:320,tile=3x3",'-frames:v','1','phase2/window-ab.jpg')
if __name__=='__main__':trial()
