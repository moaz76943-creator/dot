from audit import *
import resource,time,os,csv,shutil,fcntl,platform
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def measure(stage,fn):
 u=resource.getrusage(resource.RUSAGE_CHILDREN);t=time.monotonic();r=fn();v=resource.getrusage(resource.RUSAGE_CHILDREN)
 rows.append([stage,time.monotonic()-t,v.ru_utime+v.ru_stime-u.ru_utime-u.ru_stime,v.ru_maxrss,512*(v.ru_oublock-u.ru_oublock)])
 return r
def evidence(p):
 packets=run('ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=pts,dts,duration,data_hash','-of','csv',p)
 frames=run('ffmpeg','-v','error','-xerror','-i',p,'-map','0:v:0','-f','framehash','-hash','sha256','-')
 if len([x for x in frames.splitlines() if not x.startswith(b'#')])!=60 or len(packets.splitlines())!=60:raise ValueError('count')
 return dict(bytes=digest(p),pixels=sha(frames),packets=sha(packets))
def build(src,dst,w=1080):
 a=s.Popen(['ffmpeg','-v','error','-i',src,'-frames:v','60','-vf',f'scale={w}:{w*16//9}','-pix_fmt','yuv420p','-f','rawvideo','-'],stdout=s.PIPE)
 try:
  s.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{w}x{w*16//9}','-r','30','-i','-','-vcodec','libx264','-threads','3','-preset','fast','-crf','18','-movflags','faststart',dst],stdin=a.stdout,check=True)
 finally:a.stdout.close();status=a.wait()
 if status:raise ValueError('decoder')
def restore(obj,dst,expected):
 if obj.is_symlink() or digest(obj)!=expected['bytes']:raise ValueError('untrusted cache')
 os.link(obj,dst)
 if evidence(dst)!=expected:raise ValueError('receipt mismatch')
rows=[]
if __name__=='__main__':
 src=Path('../inputb/Dot-Oven-034-raw.mp4')
 assert digest(src)=='f71814474159b8d1305fcec652d9accd185dba12d3658834580c737baea8c3dc'
 recipe=dict(raw=digest(src),adapter=digest(__file__),machine=platform.machine(),bins=[digest(shutil.which(x)) for x in ('ffmpeg','ffprobe')],range=[0,60],width=1080,frame_rate=30,dependencies=sha(run('ffmpeg','-version')))
 key=sha(json.dumps(recipe,sort_keys=True).encode())
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)/f'{key}.mp4'
  measure('cold',lambda:build(src,p));exp=measure('verify',lambda:evidence(p))
  for i in range(5):
   q=Path(d)/f'{i}.mp4'
   measure('restore',lambda:restore(p,q,exp))
   q.unlink()
   measure('cold',lambda:build(src,q))
   assert measure('verify',lambda:evidence(q))==exp
   q.unlink()
  bad=Path(d)/'bad';bad.write_bytes(p.read_bytes()[:-10])
  try:restore(bad,q,exp)
  except ValueError:pass
  else:raise RuntimeError('accepted corruption')
  size=p.stat().st_size
  for i in range(3):
   q=Path(d)/f'p{i}.mp4';measure('preview',lambda:build(src,q,540));assert evidence(q)
  with open(P/'bench.csv','w') as f:
   c=csv.writer(f);c.writerow(['stage','seconds','child_cpu_s','cumulative_child_peak_KiB','child_block_bytes']);c.writerows(rows)
  series={k:[v[1] for v in rows if v[0]==k] for k in set(x[0] for x in rows)}
  series['build_checked']=np.add(series['cold'],series['verify']).tolist()
  stats={k:[len(v),*np.percentile(v,[50,95])] for k,v in series.items()}
  print(stats);(P/'reuse.json').write_text(json.dumps(dict(recipe=recipe,key=key,proof=exp,size=size,stats=stats,corruption='rejected'),indent=2))
