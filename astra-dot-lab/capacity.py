from audit import *
from concurrent.futures import ThreadPoolExecutor
import time,resource,os
def worker(i):
 t=time.monotonic()
 p=s.Popen(['/tmp/astrafoil','3','1','0','12','540','0'],stdout=s.PIPE)
 data=s.check_output(['ffmpeg','-v','error','-f','rawvideo','-video_size','540x960','-pixel_format','rgb24','-framerate','30','-i','-','-c:v','libx264','-threads','3','-crf','18','-pix_fmt','yuv420p','-f','h264','-'],stdin=p.stdout)
 assert p.wait()==0
 return [time.monotonic()-t,sha(data)]
r={}
for n in [1,2]:
 t=time.monotonic()
 with ThreadPoolExecutor(n) as e: jobs=list(e.map(worker,range(6)))
 r[n]=dict(seconds=time.monotonic()-t,latency=np.percentile([x[0] for x in jobs],[50,95]).tolist(),jobs=jobs)
assert len({x[1] for v in r.values() for x in v['jobs']})==1
(P/'capacity.json').write_text(json.dumps(r,indent=2))
print([(n,v['seconds'],v['latency']) for n,v in r.items()])
