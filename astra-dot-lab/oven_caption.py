"""Measure the real 78-event ASS overlay against the archived oven RGB before captions."""
from audit import *
from jobs import digest,require
from pixel_review import intervals
import time
def main(offset=0):
 z=zipfile.ZipFile('../inputb/Dot-Oven-034-source.zip');k=zipfile.ZipFile('../inputa/Muse-Dot-Repair-Kit.zip')
 ass=z.read(next(n for n in z.namelist() if n.endswith('/captions-v2.ass')))
 font=k.read('Muse-Dot/starter/engine_snapshot/assets/fonts/Montserrat_700Bold.ttf')
 require(sha(font)=='7fa93d7daa5c2f881a6727229c211782de6b76008fbd6346b3d7664e8fc83f43' and sha(ass)=='2b487fcd1d12115b73756169f72b0f40e21010c02198d8e31967c0a0d48a2e70','font or timing')
 raw=Path('../inputb/Dot-Oven-034-raw.mp4')
 require(digest(raw)=='f71814474159b8d1305fcec652d9accd185dba12d3658834580c737baea8c3dc','raw')
 text=ass.decode();events=[l for l in text.splitlines() if l.startswith('Dialogue:')]
 require(len(events)==78 and 'Caption,Montserrat,94,' in text and all('pos(540,1450)' in x for x in events),'layout')
 def seconds(t):
  h,m,s=t.split(':');return float(h)*3600+float(m)*60+float(s)
 ranges=[tuple(map(seconds,l.split(',')[1:3])) for l in events]
 def pipe(*args):return s.Popen(['ffmpeg','-v','error','-xerror',*args,'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=s.PIPE)
 with tempfile.TemporaryDirectory() as td:
  from relocate import candidate
  d=Path(td);(d/'c.ass').write_bytes(candidate(ass) if offset is None else ass.replace(b'pos(540,1450)',f'pos(540,{1450+offset})'.encode()));(d/'font.ttf').write_bytes(font)
  crop='crop=1080:512:0:1194'
  t=time.monotonic()
  mask=pipe('-f','lavfi','-i','color=c=black:s=1080x1920:r=30','-frames:v','806','-vf',f'ass={d}/c.ass:fontsdir={d},'+crop)
  source=pipe('-i',raw,'-vf',crop)
  def read(p):return np.frombuffer(p.stdout.read(1080*512*3),np.uint8).reshape(512,1080,3)
  lut=np.arange(256)/255;lut=np.where(lut<=.04045,lut/12.92,((lut+.055)/1.055)**2.4)
  def lum(rgb):return (lut[rgb]*[.2126,.7152,.0722]).sum(1)
  results=[];bounds=[];bad_time=[];unsafe=[]
  try:
   for i in range(806):
    fg=read(mask);bg=read(source);red=fg[:,:,0]
    y,x=np.nonzero(red>48)
    if bool(len(x))!=any(a<=i/30<b for a,b in ranges):bad_time.append(i)
    if not len(x):continue
    box=[int(x.min()),int(x.max()),int(y.min())+1194,int(y.max())+1194]
    if box[0]<80 or box[1]>=1000 or box[2]<1280 or box[3]>=1620:unsafe.append(i)
    bounds.append(box)
    core=red[y,x]>235;iy=y[core];ix=x[core]
    a=lum(fg[iy,ix]);b=lum(bg[iy,ix])
    contrast=(np.maximum(a,b)+.05)/(np.minimum(a,b)+.05)
    results.append([i,round(float(np.percentile(contrast,5)),3)])
  finally:
   mask.stdout.close();source.stdout.close()
   require(mask.wait()==0 and source.wait()==0,'decode')
  low=[i for i,c in results if c<4.5]
  info=dict(seconds=time.monotonic()-t,frames=806,events=len(events),visible=len(results),bad_clock=bad_time,unsafe=intervals(unsafe),bounds=[int(min(v)) if i%2==0 else int(max(v)) for i,v in enumerate(zip(*bounds))],low=len(low),low_intervals=intervals(low),worst=min(results,key=lambda r:r[1]))
  print(info)
  Path('phase2/oven-adaptive.json' if offset is None else 'phase2/oven-caption.json' if not offset else f'phase2/oven-caption-{1450+offset}.json').write_text(json.dumps(dict(**info,per_frame=results),indent=1))
if __name__=='__main__':
 for off in (0,84,-84,None):main(off)
