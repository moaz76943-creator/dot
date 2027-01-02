from audit import *
import time,resource,csv,math
def render(s,m,f,n,w,a):
 return run('/tmp/astrafoil',*map(str,(s,m,f,n,w,a)))
def bounds(im):
 y,x=np.nonzero(im)
 if not len(x):raise ValueError('empty')
 h,w=im.shape
 return [int(min(x.min(),w-1-x.max())),int(y.min()),int(h-1-y.max()),len(x)/(w*h)]
def study():
 data={}
 rows=[]
 for shot in range(4):
  masks=np.frombuffer(render(shot,5,0,60,270,0),np.uint8).reshape(60,480,270,3)[:,:,:,0]
  data[str(shot)]=[bounds(x) for x in masks]
  data['layers'+str(shot)]=[[int((x==j).sum()) for j in [2,3]] for x in masks]
  ims=[]
  for m,a in [(0,0),(1,0),(2,0),(3,0),(4,0),(1,1),(1,2),(1,3)]:
   t=time.monotonic();im=render(shot,m,52,1,270,a);elapsed=time.monotonic()-t
   arr=np.frombuffer(im,np.uint8).reshape(480,270,3)
   rows.append([shot,m,a,elapsed,arr[masks[52]==2].mean(),(arr==255).mean()])
   ims.append(arr[125:355])
  run_img=np.concatenate(ims,axis=1);s.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','2160x230','-i','-','-frames:v','1',P/f'study{shot}.png'],input=run_img.tobytes(),check=True)
  assert render(shot,1,17,2,144,0)==render(shot,1,17,1,144,0)+render(shot,1,18,1,144,0)
 with open(P/'study.csv','w') as f:
  c=csv.writer(f);c.writerow(['shot','light','material','seconds','upper_mean_RGB','clipped_channel_fraction']);c.writerows(rows)
 (P/'bounds.json').write_text(json.dumps(data))
 for i in range(4):print(i,np.min(data[str(i)],0),np.min(data['layers'+str(i)],0))
if __name__=='__main__':study()
