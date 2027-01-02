from audit import *
import time
def streams(p):
 return [sha(run('ffmpeg','-v','error','-i',p,'-map','0:'+i,'-c','copy','-f','data','-')) for i in ['a','v']]
def config(p):
 b=p.read_bytes();i=b.index(b'x264 - core');return b[i:b.index(b'\0',i)].decode('ascii','ignore')[:810]
if __name__=='__main__':
 ref=Path('../inputb/Dot-Oven-034-mobile.mp4');src=Path('../inputb/Dot-Oven-034-master.mp4')
 data={'reference':streams(ref),'config':config(ref)}
 with tempfile.TemporaryDirectory() as d:
  for name in ['first','second']:
   p=Path(d)/(name+'.mp4');t=time.monotonic()
   args=[] if name=='auto' else ['-threads:v','3','-x264-params','lookahead_threads=1:sync-lookahead=0:sliced-threads=1']
   run('ffmpeg','-v','error','-i',src,'-vf','scale=720:1280:flags=lanczos','-c:v','libx264','-preset','fast','-b:v','1215k','-maxrate','1397k','-bufsize','2065k',*args,'-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-ar','48000','-movflags','+faststart',p)
   data[name]=dict(seconds=time.monotonic()-t,sha=sha(p.read_bytes()),streams=streams(p),config=config(p))
   if name=='first':
    log=s.run(['ffmpeg','-v','info','-i',p,'-i',ref,'-lavfi','ssim','-an','-f','null','-'],stderr=s.PIPE,check=True).stderr.decode()
    data['ssim']=re.findall('All:([0-9.]+)',log)[-1]
   (P/'sliced.json').write_text(json.dumps(data,indent=2))
 assert data['first']['sha']==data['second']['sha']
