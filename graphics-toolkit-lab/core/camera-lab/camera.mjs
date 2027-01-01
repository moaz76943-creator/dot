// Original camera framing math. No external renderer, random state, or auto-registration.
const freeze=Object.freeze;
const EPS=1e-8, MAX=1e6;
const finite=Number.isFinite;
const add=(a,b)=>a.map((x,i)=>x+b[i]);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const mul=(a,s)=>a.map(x=>x*s);
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.hypot(...a);
const unit=a=>mul(a,1/norm(a));
const lerp=(a,b,t)=>a+(b-a)*t;
const mix=(a,b,t)=>a.map((x,i)=>lerp(x,b[i],t));
const radians=d=>d*Math.PI/180;
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
function check(ok,msg){if(!ok)throw new RangeError(msg)}
function vector(v,n,label){
 check(Array.isArray(v)&&v.length===n,label+" must be dense finite bounded vector");
 const dense=[];
 for(let i=0;i<n;i++){
  check(Object.hasOwn(v,i),label+" must be dense finite bounded vector");
  const x=v[i];
  check(finite(x)&&Math.abs(x)<=MAX,label+" must be dense finite bounded vector");
  dense.push(x);
 }
 return freeze(dense);
}
function box(b){
 const min=vector(b?.min,3,"box.min"),max=vector(b?.max,3,"box.max");
 check(min.every((x,i)=>x<=max[i]),"inverted bounds");
 return freeze({min,max});
}
function inBox(p,b){return p.every((x,i)=>x>=b.min[i]&&x<=b.max[i])}
function cornerList(b){
 const out=[];
 for(let i=0;i<8;i++)out.push(b.min.map((x,j)=>(i&(1<<j))?b.max[j]:x));
 return out;
}
function checkedScalar(v,lo,hi,label){check(finite(v)&&v>=lo&&v<=hi,label+" outside range");return v}
function config(input){
 check(input&&typeof input==="object","camera input required");
 const bounds=box(input.bounds),boundsEnd=box(input.boundsEnd??input.bounds);
 const target=vector(input.target,3,"target"),targetEnd=vector(input.targetEnd??input.target,3,"targetEnd");
 check(inBox(target,bounds)&&inBox(targetEnd,boundsEnd),"focal subject outside bounds");
 const width=checkedScalar(input.viewport?.width,1,16384,"viewport.width");
 const height=checkedScalar(input.viewport?.height,1,16384,"viewport.height");
 const safe=vector(input.safeZone??[.08,.08,.92,.84],4,"safeZone [left,top,right,bottom]");
 check(safe.every(v=>v>=0&&v<=1)&&safe[2]-safe[0]>=.01&&safe[3]-safe[1]>=.01,"invalid safe zone");
 const anchor=vector(input.anchor??[(safe[0]+safe[2])/2,(safe[1]+safe[3])/2],2,"anchor");
 check(anchor[0]>safe[0]+EPS&&anchor[0]<safe[2]-EPS&&anchor[1]>safe[1]+EPS&&anchor[1]<safe[3]-EPS,"anchor must be strictly inside safe zone");
 const yaw=vector(input.motion?.yaw??[0,20],2,"yaw"),pitch=vector(input.motion?.pitch??[8,8],2,"pitch"),dolly=vector(input.motion?.dolly??[1.08,1],2,"dolly");
 check(yaw.every(v=>Math.abs(v)<=360)&&Math.abs(yaw[1]-yaw[0])<=180,"yaw angle/sweep outside range");
 check(pitch.every(v=>Math.abs(v)<=70),"pitch outside safe range");
 check(dolly.every(v=>v>=.25&&v<=4),"dolly factors outside .25..4");
 const fovY=checkedScalar(input.fovY??40,5,120,"fovY"), near=checkedScalar(input.near??.02,.0001,MAX,"near"),far=checkedScalar(input.far??2000,.0002,MAX,"far");
 const minDistance=checkedScalar(input.minDistance??.05,.0001,MAX,"minDistance"),maxDistance=checkedScalar(input.maxDistance??1000,.0002,MAX,"maxDistance");
 check(far>near&&maxDistance>=minDistance,"invalid clipping or distance range");
 const samples=checkedScalar(input.samples??91,2,4096,"sample count");
 check(Number.isInteger(samples),"sample count must be integer");
 const allowFallback=input.allowFallback??true;
 check(typeof allowFallback==="boolean","invalid allowFallback");
 return freeze({bounds,boundsEnd,target,targetEnd,width,height,safe,anchor,yaw,pitch,dolly,fovY,near,far,minDistance,maxDistance,samples,allowFallback,
    tanY:Math.tan(radians(fovY)/2),tanX:Math.tan(radians(fovY)/2)*width/height});
}
function sample(cfg,t){
 const target=mix(cfg.target,cfg.targetEnd,t), bounds={min:mix(cfg.bounds.min,cfg.boundsEnd.min,t),max:mix(cfg.bounds.max,cfg.boundsEnd.max,t)};
 const yaw=radians(lerp(...cfg.yaw,t)),pitch=radians(lerp(...cfg.pitch,t));
 const out=[Math.cos(pitch)*Math.sin(yaw),Math.sin(pitch),Math.cos(pitch)*Math.cos(yaw)];
 const forward=mul(out,-1),right=unit(cross(forward,[0,1,0])),up=cross(right,forward);
 const factor=lerp(...cfg.dolly,t);
 const corners=cornerList(bounds);
 return {target,bounds,out,forward,right,up,factor,corners};
}
function constraints(cfg,s){
 let minimum=cfg.minDistance,maximum=cfg.maxDistance;
 for(const p of s.corners){
   const rel=sub(p,s.target),x=dot(rel,s.right),y=dot(rel,s.up),z=dot(rel,s.out);
   const widthGap=x>=0?cfg.safe[2]-cfg.anchor[0]:cfg.anchor[0]-cfg.safe[0];
   const heightGap=y>=0?cfg.anchor[1]-cfg.safe[1]:cfg.safe[3]-cfg.anchor[1];
   const needed=Math.max(cfg.near+EPS,Math.abs(x)/(2*cfg.tanX*widthGap),Math.abs(y)/(2*cfg.tanY*heightGap));
   minimum=Math.max(minimum,z+needed);
   maximum=Math.min(maximum,z+cfg.far-EPS);
 }
 return {minimum,maximum};
}
function project(cfg,s,distance){
 const points=s.corners.map(p=>{
   const rel=sub(p,s.target),depth=distance-dot(rel,s.out);
   if(!(depth>0))return freeze({x:null,y:null,depth});
   return freeze({x:cfg.anchor[0]+dot(rel,s.right)/(2*cfg.tanX*depth),
                  y:cfg.anchor[1]-dot(rel,s.up)/(2*cfg.tanY*depth),depth});
 });
 const minMargin=Math.min(...points.map(p=>p.x===null?-Infinity:Math.min(
   p.x-cfg.safe[0],cfg.safe[2]-p.x,p.y-cfg.safe[1],cfg.safe[3]-p.y)));
 const clipOK=points.every(p=>p.depth>=cfg.near-EPS&&p.depth<=cfg.far+EPS);
 const safe=clipOK&&minMargin>=-EPS&&points.every(p=>finite(p.x)&&finite(p.y));
 return {points:freeze(points),minMargin,clipOK,safe};
}
function solve(cfg){
 let lo=0,hi=Infinity,limitingMin=0,limitingMax=0;
 for(let i=0;i<cfg.samples;i++){
   const s=sample(cfg,i/(cfg.samples-1)), {minimum,maximum}=constraints(cfg,s);
   if(minimum/s.factor>lo){lo=minimum/s.factor;limitingMin=i;}
   if(maximum/s.factor<hi){hi=maximum/s.factor;limitingMax=i;}
 }
 const interval=freeze({minimumBase:lo,maximumBase:hi,limitingMin,limitingMax});
 if(!finite(lo)||!finite(hi)||lo>hi)return freeze({ok:false,reason:"framing/near/far/distance ranges conflict at declared samples",interval});
 // Small safety reserve when allowed; keep close enough to make hero readable.
 const base=Math.min(lo*1.02,hi);
 let margin=Infinity;
 for(let i=0;i<cfg.samples;i++){
   const s=sample(cfg,i/(cfg.samples-1));const p=project(cfg,s,base*s.factor);
   if(!p.safe)return freeze({ok:false,reason:"sample validation failed",failedSample:i,interval});
   margin=Math.min(margin,p.minMargin);
 }
 return freeze({ok:true,base,interval,sampleCount:cfg.samples,minScreenMargin:margin});
}
export function planCamera(input){
 const cfg=config(input), first=solve(cfg);
 if(first.ok)return freeze({status:"PLANNED",profile:"requested",reason:null,config:cfg,...first});
 if(cfg.allowFallback){
   // Explicitly remove orbit/dolly and recenter optical anchor in the declared crop.
   // Still track the moving subject. No cropping or wider FOV hidden from caller.
   const alternate=freeze({...cfg,yaw:freeze([cfg.yaw[0],cfg.yaw[0]]),pitch:freeze([cfg.pitch[0],cfg.pitch[0]]),dolly:freeze([1,1]),
      anchor:freeze([(cfg.safe[0]+cfg.safe[2])/2,(cfg.safe[1]+cfg.safe[3])/2])});
   const second=solve(alternate);
   if(second.ok)return freeze({status:"FALLBACK",profile:"static-recenter",reason:first.reason,requestedInterval:first.interval,config:alternate,...second});
   return freeze({status:"REJECTED",profile:null,reason:first.reason+"; static-recenter also failed",requestedInterval:first.interval,fallbackInterval:second.interval});
 }
 return freeze({status:"REJECTED",profile:null,reason:first.reason,requestedInterval:first.interval});
}
export function poseAt(plan,fraction){
 check(plan?.status==="PLANNED"||plan?.status==="FALLBACK","cannot seek rejected shot");
 check(finite(fraction)&&fraction>=0&&fraction<=1,"fraction outside 0..1");
 const cfg=plan.config,s=sample(cfg,fraction),distance=plan.base*s.factor;
 const p=project(cfg,s,distance),distanceOK=distance>=cfg.minDistance-EPS&&distance<=cfg.maxDistance+EPS;
 return freeze({fraction,position:freeze(add(s.target,mul(s.out,distance))),target:freeze(s.target),
   forward:freeze(s.forward),up:freeze(s.up),right:freeze(s.right),distance,
   fovY:cfg.fovY,near:cfg.near,far:cfg.far,aspect:cfg.width/cfg.height,
   // NDC optical shift needed for the anchor; renderer must implement this explicitly.
   opticalShiftNDC:freeze([2*cfg.anchor[0]-1,1-2*cfg.anchor[1]]),
   projectedCorners:p.points,minScreenMargin:p.minMargin,safe:p.safe&&distanceOK,
   reason:p.safe&&distanceOK?null:"seek lies outside validated framing; reject this frame"});
}
