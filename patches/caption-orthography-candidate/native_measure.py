"""Measure actual synthetic FFmpeg/libass sample PNGs; no OCR or audio claims."""
from pathlib import Path
import subprocess,hashlib,json,os,numpy as np,re
p=Path(__file__).parent.resolve();o=p/'native-proof';ff=Path(os.environ.get('FFMPEG','/usr/bin/ffmpeg'))
font=Path(os.environ['APPROVED_FONT'])
def sha(q):return hashlib.sha256(Path(q).read_bytes()).hexdigest()
def image(q):
 raw=subprocess.check_output([str(ff),'-nostdin','-v','error','-threads','1','-protocol_whitelist','file','-f','image2','-i',str(q),'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-threads','1','-'],timeout=10)
 assert len(raw)==540*960*3
 return np.frombuffer(raw,dtype=np.uint8).reshape(960,540,3)
def bbox(m):
 y,x=np.where(m)
 return [int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1] if len(x) else None
def luminance(v):
 a=np.asarray(v,dtype=float)/255
 z=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
 return float(z@[.2126,.7152,.0722])
def ratio(v,b):
 a,c=luminance(v),luminance(b);return (max(a,c)+.05)/(min(a,c)+.05)
seq=[4,28,40,52,75];samples=[image(o/f'frame-{i:02}.png')for i in range(1,6)]
bg=samples[-1];color=bg[0,0,:];assert np.all(bg==color)
proof=[]
for i,(n,a)in enumerate(zip(seq,samples),1):
 changed=np.max(np.abs(a.astype('int16')-bg.astype('int16')),axis=2)>5
 # Solid interior colors, avoid antialias fringes for the contrast claim.
 active=(a[:,:,0]>200)&(a[:,:,1]>120)&(a[:,:,1]<235)&(a[:,:,2]<80)
 white=(a[:,:,0]>220)&(a[:,:,1]>220)&(a[:,:,2]>220)
 b=bbox(changed);y=bbox(active);w=bbox(white)
 if i<5:
  assert b and y and w and b[0]>=40 and b[2]<=500 and b[1]>=640 and b[3]<=810
  ac=np.median(a[active],axis=0);wc=np.median(a[white],axis=0)
  c1,c2=ratio(ac,color),ratio(wc,color)
  assert c1>=4.5 and c2>=4.5
 else:
  assert not b and not y and not w
  ac=wc=None;c1=c2=None
 proof.append({'frame':n,'pts_seconds':n/30,'sample_sha256':sha(o/f'frame-{i:02}.png'),'changed_bbox_half_open':b,'active_bbox_half_open':y,'white_bbox_half_open':w,'active_count':int(active.sum()),'white_count':int(white.sum()),'active_median_rgb':list(map(int,ac))if ac is not None else None,'white_median_rgb':list(map(int,wc))if wc is not None else None,'active_interior_contrast':round(c1,3)if c1 is not None else None,'white_interior_contrast':round(c2,3)if c2 is not None else None})
# Frame 28 highlights "reads", frame 40 highlights the neighboring literal decimal.
# Position checks on actual glyph color masks, not OCR recognition.
before,decimal=proof[1:3]
assert before['active_bbox_half_open'][2]<before['white_bbox_half_open'][0]
assert decimal['white_bbox_half_open'][2]<decimal['active_bbox_half_open'][0]
assert before['changed_bbox_half_open']==decimal['changed_bbox_half_open']
assert abs(before['white_bbox_half_open'][0]-decimal['active_bbox_half_open'][0])<=2
assert abs(before['white_bbox_half_open'][2]-decimal['active_bbox_half_open'][2])<=2
result={'status':'SYNTHETIC_NATIVE_LIBASS_SAMPLE_PASS','production_ready':False,'audio':False,'real_asr':False,'font_sha256':sha(font),'ffmpeg_sha256':sha(ff),'caption_source_sha256':sha(p/'candidate/engine/caption_ass.py'),'token_source_sha256':sha(p/'candidate/engine/spoken_tokens.py'),'fixture_sha256':sha(o/'fixture.json'),'ass_sha256':sha(o/'fixture.ass'),'background_rgb':list(map(int,color)),'resolution':[540,960],'native_fps':30,'native_equivalent_font_px':94,'safe_region_half_open':[40,640,500,810],'samples':proof,'limited_checks':['actual changed-pixel bounds','active/inactive interior contrast vs exact flat background','same phrase bbox during highlight swap','literal decimal active region matches the former white numeral region','blank after last synthetic event'],'limitations':['only five frame samples','no OCR or edge-contrast claim','no actual ASR or measured speech','no production gate qualification']}
(o/'pixel-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
