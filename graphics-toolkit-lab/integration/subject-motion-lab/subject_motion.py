"""Small, fail-closed camera/hero motion diagnostic on declared ROI pairs.
Only NumPy + FFmpeg; not object recognition, semantic understanding, or release QA.
"""
from __future__ import annotations
import argparse, hashlib, json, subprocess
from pathlib import Path
import numpy as np

W,H,FPS=180,320,30
LIMIT=150
HERO_RAW_MIN=3.0
HERO_RESIDUAL_MAX=2.5
HERO_EXCESS_MIN=2.0

def digest(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def decode(path):
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=r_frame_rate,avg_frame_rate,nb_frames','-of','json',str(path)]))
    m=meta['streams'][0]
    if m['r_frame_rate']!='30/1' or m['avg_frame_rate']!='30/1':raise ValueError('requires existing native 30fps source')
    if not m.get('nb_frames','').isdigit() or not 2<=int(m['nb_frames'])<=LIMIT:raise ValueError('bounded source frame count required')
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-vf',f'scale={W}:{H}:flags=area,format=gray','-frames:v',str(LIMIT),'-f','rawvideo','-'])
    if len(raw)!=int(m['nb_frames'])*W*H:raise ValueError('decoded frame count mismatch')
    return np.frombuffer(raw,np.uint8).reshape(-1,H,W)

def mask_rects(shape,rects):
    h,w=shape; m=np.zeros(shape,bool)
    for box in rects:
        if len(box)!=4 or not(0<=box[0]<box[2]<=1 and 0<=box[1]<box[3]<=1):raise ValueError('bad normalized rectangle')
        x0,y0,x1,y1=box;m[round(y0*h):round(y1*h),round(x0*w):round(x1*w)]=True
    return m

def bilinear(image,x,y):
    h,w=image.shape
    ok=(x>=0)&(x<w-1)&(y>=0)&(y<h-1)
    xx=np.clip(x,0,w-1.001);yy=np.clip(y,0,h-1.001)
    i=xx.astype(int);j=yy.astype(int);u=xx-i;v=yy-j
    z=(1-v)*((1-u)*image[j,i]+u*image[j,i+1])+v*((1-u)*image[j+1,i]+u*image[j+1,i+1])
    return z,ok

def transform(x,y,shape,s,dx,dy):
    h,w=shape;cx=(w-1)/2;cy=(h-1)/2
    return (x-cx)*s+cx+dx,(y-cy)*s+cy+dy

def trimmed_abs(a,b,ok):
    if ok.sum()<30:return float('inf')
    v=np.abs(a[ok]-b[ok]);q=np.quantile(v,.85)
    return float(np.mean(v[v<=q]))

def smooth(a):
    return sum(np.roll(np.roll(a,dy,axis=0),dx,axis=1) for dy in (-1,0,1) for dx in (-1,0,1))/9.

def estimate(a,b,bg):
    """Background-only similarity search. No learned flow. Reject weak support.
    Map a-frame coordinates to b-frame coordinates; constrained uniform scale,
    vertical/horizontal translation. Rotation, parallax, occlusion and cuts unknown."""
    h,w=a.shape; yy,xx=np.nonzero(bg[::3,::3]);xx=xx*3;yy=yy*3
    # Select textured, declared background, not title or hero. Avoid clipping search.
    gx=np.abs(np.roll(a,1,axis=1)-np.roll(a,-1,axis=1))
    gy=np.abs(np.roll(a,1,axis=0)-np.roll(a,-1,axis=0))
    keep=(xx>=10)&(xx<w-11)&(yy>=10)&(yy<h-11)&((gx[yy,xx]+gy[yy,xx])>=3)
    xx=xx[keep].astype(float);yy=yy[keep].astype(float)
    if len(xx)<50:return {'valid':False,'reason':'insufficient textured background','sample_points':len(xx)}
    aa=smooth(a)[yy.astype(int),xx.astype(int)];bb=smooth(b)
    def score(s,dx,dy):
        x,y=transform(xx,yy,a.shape,s,dx,dy);z,ok=bilinear(bb,x,y)
        if ok.mean()<.85:return float('inf')
        return trimmed_abs(aa,z,ok)
    # prefer identity if scores tie; no free large affine fit to moving hero
    def rank(q):return (q[0],abs(q[1]-1)*30+abs(q[2])+abs(q[3]))
    coarse=[(score(s,dx,dy),s,dx,dy) for s in (.94,.97,1.,1.03,1.06) for dx in range(-8,9,2) for dy in range(-8,9,2)]
    best=min(coarse,key=rank)
    _,s0,x0,y0=best
    fine=[(score(s,dx,dy),s,dx,dy) for s in (s0-.015,s0,s0+.015) if .925<=s<=1.075 for dx in range(x0-3,x0+4) if -10<=dx<=10 for dy in range(y0-3,y0+4) if -10<=dy<=10]
    best=min([best]+fine,key=rank)
    score1,s,dx,dy=best;identity=score(1.,0,0)
    # Model fit on actual textured background; high residual/cut => no inference.
    valid=np.isfinite(score1) and score1<=10
    return {'valid':bool(valid),'reason':None if valid else 'background alignment residual too high/cut or transform outside model','sample_points':len(xx),'scale':round(float(s),5),'dx':int(dx),'dy':int(dy),'bg_smoothed_trimmed_mae':round(float(score1),4),'identity_trimmed_mae':round(float(identity),4)}

def residual(a,b,m,fit):
    yy,xx=np.nonzero(m)
    x,y=transform(xx.astype(float),yy.astype(float),a.shape,fit['scale'],fit['dx'],fit['dy'])
    z,ok=bilinear(b,x,y)
    if ok.mean()<.75:return None
    d=np.abs(a[yy,xx]-z)
    return float(np.mean(d[ok])),float(np.mean(np.abs(a[yy,xx]-b[yy,xx]))),float(ok.mean())

def compare(a,b,hero,bg):
    if a.shape!=b.shape or a.shape!=hero.shape or a.shape!=bg.shape or np.any(hero&bg):raise ValueError('shape mismatch or overlapping declared ROIs')
    if hero.sum()<50 or bg.sum()<100:raise ValueError('too little ROI support')
    a=np.asarray(a,dtype=np.float32);b=np.asarray(b,dtype=np.float32)
    fit=estimate(a,b,bg)
    if not fit['valid']:return {'status':'UNKNOWN','fit':fit}
    mh=residual(a,b,hero,fit);mb=residual(a,b,bg,fit)
    if mh is None or mb is None:return {'status':'UNKNOWN','fit':fit,'reason':'insufficient ROI overlap'}
    aligned,raw,coverage=mh;back,rawback,_=mb;excess=aligned-back
    if rawback>2.0 and back>=rawback*.95:
        return {'status':'UNKNOWN','fit':fit,'reason':'background fit does not improve unsmoothed full ROI by at least 5%','bg_raw_mae':round(rawback,4),'bg_aligned_mae':round(back,4),'hero_raw_mae':round(raw,4),'hero_aligned_mae':round(aligned,4)}
    if raw<HERO_RAW_MIN:status='LOW_HERO_CHANGE'
    elif aligned<HERO_RESIDUAL_MAX or excess<HERO_EXCESS_MIN:status='CAMERA_ONLY_OR_LOW_LOCAL_CHANGE'
    else:status='LOCAL_HERO_RESIDUAL'
    return {'status':status,'fit':fit,'hero_raw_mae':round(raw,4),'hero_aligned_mae':round(aligned,4),'bg_raw_mae':round(rawback,4),'bg_aligned_mae':round(back,4),'hero_minus_bg_residual':round(excess,4),'hero_overlap':round(coverage,4)}

def analyze(path,shots):
    frames=decode(path);results=[]
    for shot in shots:
        hero=mask_rects(frames[0].shape,shot['hero']);bg=mask_rects(frames[0].shape,shot['background'])
        for start,end in shot['pairs']:
            if not 0<=start<end<len(frames) or end-start>12:raise ValueError('pair outside bounded native frames')
            r=compare(frames[start],frames[end],hero,bg)
            results.append({'shot':shot['id'],'frames':[start,end],'timestamps_s':[round(start/FPS,6),round(end/FPS,6)],**r})
    return {'sha256':digest(path),'native_frames':len(frames),'decoded_shape':[W,H],'results':results}

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    plan=json.loads(Path(a.plan).read_text());report={'status':'HOLD_DIAGNOSTIC_ONLY','scope':'Declared ROIs and native timestamps; background fit must improve unsmoothed ROI (when raw MAE>2); no comprehension, object detection, universal freeze or release claim. Synthetic-only thresholds, alignment assumes small uniform scale and translation. Cuts/occlusions/parallax/low texture UNKNOWN.','thresholds':{'hero_raw_min':HERO_RAW_MIN,'hero_residual_max':HERO_RESIDUAL_MAX,'hero_excess_min':HERO_EXCESS_MIN},'manual_constraints':plan['manual_constraints'],'clips':{}}
    for item in plan['clips']:
        path=Path(item['path']);actual=digest(path)
        if actual!=item['sha256']:raise ValueError('input SHA mismatch')
        report['clips'][item['id']]=analyze(path,item['shots'])
    Path(a.out).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:[(x['shot'],x['frames'],x['status']) for x in v['results']] for k,v in report['clips'].items()},indent=2))
if __name__=='__main__':main()
