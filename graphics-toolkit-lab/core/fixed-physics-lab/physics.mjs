// Original bounded 2D disk motion planner. Not a Matter.js integration or engineering solver.
// All stepping occurs in constructTimeline(); seeks only read snapshots.
import {types} from "node:util";
const HZ=120, MAX_BODIES=24, MAX_FRAMES=1800, MAX_PAIRS_STEPS=8_000_000;
const EPS=1e-8, ITER=8;
const finite=(q,lo,hi)=>typeof q==='number'&&Number.isFinite(q)&&q>=lo&&q<=hi;
const n=(q,lo,hi,name)=>{if(!finite(q,lo,hi))throw new RangeError(name);return q};
const whole=(q,lo,hi,name)=>{n(q,lo,hi,name);if(!Number.isInteger(q))throw new RangeError(name);return q};
// Node-only admission for inert JSON-like data. Proxy check must precede any
// reflection; descriptor extraction never invokes a caller accessor.
const SCENE_KEYS=['width','height','fps','frames','gravity','restitution','disks'];
const DISK_KEYS=['id','radius','x','y','vx','vy','mass'];
function ownData(obj,keys,name){
 if(!obj||typeof obj!=='object'||types.isProxy(obj)||Object.getPrototypeOf(obj)!==Object.prototype)throw new TypeError(name+' plain non-proxy object required');
 const desc=Object.getOwnPropertyDescriptors(obj),own=Reflect.ownKeys(desc);
 if(own.length!==keys.length||own.some(k=>!keys.includes(k)))throw new TypeError(name+' exact keys required');
 const clean={};for(const k of keys){const d=desc[k];if(!d||!Object.hasOwn(d,'value'))throw new TypeError(name+' data descriptors required');clean[k]=d.value}
 return clean;
}
function denseDisks(arr){
 if(!arr||typeof arr!=='object'||types.isProxy(arr)||!Array.isArray(arr)||Object.getPrototypeOf(arr)!==Array.prototype)throw new TypeError('disks exact non-proxy array required');
 const length=Object.getOwnPropertyDescriptor(arr,'length');
 if(!length||!Object.hasOwn(length,'value')||!Number.isInteger(length.value)||length.value<1||length.value>MAX_BODIES)throw new RangeError('disk count');
 const size=length.value,keys=Reflect.ownKeys(arr);
 if(keys.length!==size+1)throw new TypeError('disks dense exact array required');
 const clean=[];for(let i=0;i<size;i++){const d=Object.getOwnPropertyDescriptor(arr,String(i));if(!d||!Object.hasOwn(d,'value'))throw new TypeError('disks dense data elements required');clean.push(ownData(d.value,DISK_KEYS,'disk'))}
 return clean;
}
const freeze=Object.freeze;
function validInput(input){
 const {width,height,fps,frames,gravity,restitution,disks:rawDisks}=ownData(input,SCENE_KEYS,'scene');
 n(width,.1,100,'width');n(height,.1,100,'height');if(![24,30,60].includes(fps))throw new RangeError('fps');
 whole(frames,1,MAX_FRAMES,'frames');n(gravity,0,100,'gravity');n(restitution,0,1,'restitution');
 const disks=denseDisks(rawDisks);
 const B=disks.length,S=(frames-1)*(HZ/fps),pairs=B*(B-1)/2;
 if(pairs*S*ITER>MAX_PAIRS_STEPS)throw new RangeError('pair step budget');
 const ids=new Set(),b=disks.map(d=>{
  if(typeof d.id!=='string'||!(/^[A-Za-z0-9_-]{1,32}$/).test(d.id)||ids.has(d.id))throw new TypeError('unique disk id');
  ids.add(d.id);const r=n(d.radius,.005,Math.min(width,height)*.45,'radius');
  return {id:d.id,r,x:n(d.x,r,width-r,'x'),y:n(d.y,r,height-r,'y'),vx:n(d.vx,-100,100,'vx'),vy:n(d.vy,-100,100,'vy'),invMass:1/n(d.mass,.01,100,'mass')};
 });
 // Sorted stable ASCII ids; no locale collation and no caller order dependency.
 b.sort((x,y)=>x.id<y.id?-1:x.id>y.id?1:0);
 for(let i=0;i<B;i++)for(let j=i+1;j<B;j++)if(Math.hypot(b[j].x-b[i].x,b[j].y-b[i].y)<b[i].r+b[j].r-EPS)throw new RangeError('initial overlap');
 return {width,height,fps,frames,gravity,restitution,b};
}
function bounds(d,w,h,e){
 // Floor y=0; upward +Y. Position projection and normal restitution only.
 if(d.x<d.r){d.x=d.r;if(d.vx<0)d.vx=-d.vx*e}
 if(d.x>w-d.r){d.x=w-d.r;if(d.vx>0)d.vx=-d.vx*e}
 if(d.y<d.r){d.y=d.r;if(d.vy<0)d.vy=-d.vy*e}
 if(d.y>h-d.r){d.y=h-d.r;if(d.vy>0)d.vy=-d.vy*e}
}
function pair(a,b,e){
 const dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy),over=a.r+b.r-d;
 if(over<=0)return;
 if(d<EPS)throw new RangeError('coincident center');
 const x=dx/d,y=dy/d,invm=a.invMass+b.invMass;
 // Mass-weighted correction of discretization penetration; no tangential friction.
 const c=over/invm;
 a.x-=x*c*a.invMass;a.y-=y*c*a.invMass;b.x+=x*c*b.invMass;b.y+=y*c*b.invMass;
 const v=(b.vx-a.vx)*x+(b.vy-a.vy)*y;
 if(v<0){const j=-(1+e)*v/invm;a.vx-=j*x*a.invMass;a.vy-=j*y*a.invMass;b.vx+=j*x*b.invMass;b.vy+=j*y*b.invMass}
}
export function constructTimeline(input){
 const c=validInput(input),{b,width,height,fps,frames,gravity,restitution:e}=c,dt=1/HZ,substeps=HZ/fps;
 const values=new Float64Array(frames*b.length*4);
 const minR=Math.min(...b.map(q=>q.r)),contactTolerance=minR*.005;
 let maxResidual=0,maxStepTravel=0,steps=0;
 function save(frame){for(let i=0;i<b.length;i++){const d=b[i],j=(frame*b.length+i)*4;values[j]=d.x;values[j+1]=d.y;values[j+2]=d.vx;values[j+3]=d.vy}}
 function contactResidual(){
  let residual=0;for(const d of b)residual=Math.max(residual,d.r-d.x,d.r-d.y,d.x+d.r-width,d.y+d.r-height);
  for(let i=0;i<b.length;i++)for(let j=i+1;j<b.length;j++)residual=Math.max(residual,b[i].r+b[j].r-Math.hypot(b[i].x-b[j].x,b[i].y-b[j].y));
  return residual;
 }
 function step(){
  for(const d of b){d.vy-=gravity*dt;const travel=Math.hypot(d.vx,d.vy)*dt;if(!finite(travel,0,minR*.5))throw new RangeError('substep travel budget: choose smaller speed/larger radii');maxStepTravel=Math.max(maxStepTravel,travel);d.x+=d.vx*dt;d.y+=d.vy*dt;bounds(d,width,height,e)}
  for(let k=0;k<ITER;k++){
   for(let i=0;i<b.length;i++)for(let j=i+1;j<b.length;j++)pair(b[i],b[j],e);
   for(const d of b)bounds(d,width,height,e);
  }
  const residual=contactResidual();maxResidual=Math.max(maxResidual,residual);
  if(!finite(residual,0,contactTolerance))throw new RangeError('unresolved contact: smaller scene or lower complexity required');
  if(b.some(d=>![d.x,d.y,d.vx,d.vy].every(Number.isFinite)))throw new RangeError('nonfinite state');
  steps++;
 }
 save(0);for(let f=1;f<frames;f++){for(let s=0;s<substeps;s++)step();save(f)}
 const metadata=freeze({solver:'original_disk_fixed_step_v1',fps,frames,substeps,stepHz:HZ,stepSeconds:dt,steps,diskCount:b.length,snapshotBytes:values.byteLength,maxResidual,contactTolerance,maxStepTravel,illustrative:true});
 function seek(frame){
  whole(frame,0,frames-1,'frame');
  return freeze(b.map((d,i)=>{const j=(frame*b.length+i)*4;return freeze({id:d.id,radius:d.r,x:values[j],y:values[j+1],vx:values[j+2],vy:values[j+3]})}));
 }
 return freeze({seek,metadata});
}
