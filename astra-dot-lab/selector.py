from study import *
def decide(rows):
 candidates=[r for r in rows if r['margin']>=20 and r['top']>=120 and r['bottom']>=110 and r['min_layer_pixels']>500 and r['frames']==60]
 return max(candidates,key=lambda r:r['min_coverage'])['camera'] if candidates else None
def evaluate(i):
 p=s.Popen(['/tmp/astrafoil',str(i),'5','0','60','540','0'],stdout=s.PIPE)
 boxes=[];layers=[]
 for j in range(60):
  a=np.frombuffer(p.stdout.read(540*960*3),np.uint8).reshape(960,540,3)[:,:,0]
  boxes.append(bounds(a));layers.append(min(int((a==k).sum()) for k in [2,3]))
 assert p.wait()==0
 return dict(camera=i,frames=len(boxes),margin=min(x[0] for x in boxes),top=min(x[1] for x in boxes),bottom=min(x[2] for x in boxes),min_layer_pixels=min(layers),min_coverage=min(x[-1] for x in boxes),boxes=boxes)
if __name__=='__main__':
 rows=[evaluate(i) for i in range(4)];print(decide(rows),[{k:v for k,v in x.items() if k!='boxes'} for x in rows])
 assert decide([dict(rows[3],margin=0)]) is None and decide(rows)==3
 (P/'selector.json').write_text(json.dumps(dict(choice=decide(rows),rows=rows)))
