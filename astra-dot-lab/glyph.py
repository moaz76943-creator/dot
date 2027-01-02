from audit import *
def gate(bg,mask,fill,forbidden=None):
 if bg is None or mask is None or forbidden is None or bg.shape[:2]!=mask.shape or forbidden.shape!=mask.shape:raise ValueError('missing evidence')
 core=mask>230;edge=mask>8
 y,x=np.nonzero(edge)
 if not core.any():raise ValueError('empty')
 def L(col):
  t=col/255.
  return np.where(t<=.04045,t/12.92,((t+.055)/1.055)**2.4)@np.array([.2126,.7152,.0722])
 a=L(bg[core]);b=L(fill);r=(np.maximum(a,b)+.05)/(np.minimum(a,b)+.05)
 safe=bool(x.min()>=80 and x.max()<1000 and y.min()>=1280 and y.max()<1620)
 p=float(np.percentile(r,5));blocked=int((edge&forbidden).sum())
 return dict(contrast_p05=p,blocked=blocked,safe=safe,ok=safe and p>=4.5 and not blocked)
def words(t):return re.findall(r"\d+(?:[.,]\d+)*(?:%|°[CF])?|[A-Za-z]+(?:['’][a-z]+)?",t)
def demo():
 z=zipfile.ZipFile('../inputb/Dot-Oven-034-source.zip');k=zipfile.ZipFile('../inputa/Muse-Dot-Repair-Kit.zip')
 font=k.read('Muse-Dot/starter/engine_snapshot/assets/fonts/Montserrat_700Bold.ttf')
 assert sha(font)=='7fa93d7daa5c2f881a6727229c211782de6b76008fbd6346b3d7664e8fc83f43'
 bg=np.frombuffer(run('ffmpeg','-v','error','-i','../inputb/Dot-Oven-034-raw.mp4','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'),np.uint8).reshape(1920,1080,3)
 with tempfile.TemporaryDirectory() as d:
  d=Path(d);(d/'f.ttf').write_bytes(font)
  style=z.read(next(x for x in z.namelist() if x.endswith('/captions-v2.ass'))).decode().split('Dialogue:')[0].replace('1,3,0,5','1,0,0,5')
  def mask(y):
   (d/'m.ass').write_text(style+r'Dialogue: 0,0:00:00.00,0:00:01.00,Caption,,0,0,0,,{\an5\pos(540,'+str(y)+')}HEAT ESCAPES\n')
   return np.frombuffer(run('ffmpeg','-v','error','-f','lavfi','-i','color=black:s=1080x1920','-vf',f'ass={d}/m.ass:fontsdir={d}','-frames:v','1','-pix_fmt','gray','-f','rawvideo','-'),np.uint8).reshape(1920,1080)
  ban=np.zeros((1920,1080),bool);ban[0:260]=1;ban[440:1260,120:960]=1
  res=[]
  for i,y in enumerate([1340,1520,320,1380]):
   m=mask(y);c=np.array([255]*3 if i!=3 else [0]*3)
   res.append(gate(bg,m,c,ban))
   frame=(bg*(1-m[:,:,None]/255)+c*m[:,:,None]/255).astype(np.uint8)
   s.run(['ffmpeg','-v','error','-f','rawvideo','-s','1080x1920','-pix_fmt','rgb24','-i','-','-frames:v','1','-vf','scale=270:480','-y',P/f'g{i}.png'],input=frame.tobytes(),check=True)
  print(res);(P/'contrast.json').write_text(json.dumps(res,indent=2))
  assert any(x['ok'] for x in res) and not all(x['ok'] for x in res)
if __name__=='__main__':demo()
