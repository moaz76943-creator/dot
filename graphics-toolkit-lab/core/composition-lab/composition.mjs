// Original composition director wrapper. Uses camera-lab for every projection.
import {planCamera,poseAt} from '../camera-lab/camera.mjs';
const F=Object.freeze,EPS=1e-8;
const check=(condition,message)=>{if(!condition)throw new RangeError(message)};
const finite=Number.isFinite;
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
function vector(v,n,label){
 check(Array.isArray(v)&&v.length===n,label+" requires dense vector");
 const out=[];
 for(let i=0;i<n;i++){check(Object.hasOwn(v,i)&&finite(v[i])&&Math.abs(v[i])<=1e6,label+" requires finite dense vector");out.push(v[i]);}
 return F(out);
}
function box(value){
 const min=vector(value?.min,3,"bounds.min"),max=vector(value?.max,3,"bounds.max");
 check(min.every((v,i)=>v<=max[i]),"inverted object bounds");
 return F({min,max});
}
function crop(value,label){
 const r=vector(value,4,label);
 check(r.every(x=>x>=0&&x<=1)&&r[0]<r[2]&&r[1]<r[3],label+" invalid rectangle");return r;
}
const area=r=>Math.max(0,r[2]-r[0])*Math.max(0,r[3]-r[1]);
const intersect=(a,b)=>[Math.max(a[0],b[0]),Math.max(a[1],b[1]),Math.min(a[2],b[2]),Math.min(a[3],b[3])];
const overlaps=(a,b)=>area(intersect(a,b))>EPS;
const within=(p,b)=>p.every((v,i)=>v>=b.min[i]-EPS&&v<=b.max[i]+EPS);
const boxWithin=(a,b)=>within(a.min,b)&&within(a.max,b);
const lerp=(a,b,t)=>a+(b-a)*t;
const mix=(a,b,t)=>a.map((x,i)=>lerp(x,b[i],t));
const boxAt=(a,b,t)=>({min:mix(a.min,b.min,t),max:mix(a.max,b.max,t)});
function unionBoxes(items,key){
 return F({min:F([0,1,2].map(i=>Math.min(...items.map(o=>o[key].min[i])))),
   max:F([0,1,2].map(i=>Math.max(...items.map(o=>o[key].max[i]))))});
}
function rectUnion(rects){
 // Exact union area of projected axis-aligned rectangles (not silhouette/occlusion area).
 const xs=[...new Set(rects.flatMap(r=>[r[0],r[2]]))].sort((a,b)=>a-b);
 let sum=0;
 for(let i=1;i<xs.length;i++){
  const lo=xs[i-1],hi=xs[i];if(hi<=lo)continue;
  const intervals=rects.filter(r=>r[0]<=lo&&r[2]>=hi).map(r=>[r[1],r[3]]).sort((a,b)=>a[0]-b[0]);
  if(!intervals.length)continue;
  let start=intervals[0][0],end=intervals[0][1],length=0;
  for(const [y0,y1] of intervals.slice(1)){if(y0>end){length+=end-start;start=y0;end=y1;}else end=Math.max(end,y1);}
  sum+=(hi-lo)*(length+end-start);
 }
 return sum;
}
function projectedRect(p){
 const xs=p.projectedCorners.map(v=>v.x),ys=p.projectedCorners.map(v=>v.y);
 if(!xs.every(finite)||!ys.every(finite))return null;
 return [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];
}
function freeCrops(safe,exclude){
 if(!exclude||!overlaps(safe,exclude))return [safe];
 // Stable rectangular slab for entire shot. Conservative when objects could wrap around caption.
 return [
  intersect(safe,[safe[0],safe[1],exclude[0],safe[3]]),
  intersect(safe,[exclude[2],safe[1],safe[2],safe[3]]),
  intersect(safe,[safe[0],safe[1],safe[2],exclude[1]]),
  intersect(safe,[safe[0],exclude[3],safe[2],safe[3]])
 ].filter(r=>r[2]-r[0]>.01&&r[3]-r[1]>.01);
}
function anchors(region,desired,maxShift){
 const dx=Math.min(.001,(region[2]-region[0])/10),dy=Math.min(.001,(region[3]-region[1])/10);
 const x0=Math.max(region[0]+dx,desired[0]-maxShift),x1=Math.min(region[2]-dx,desired[0]+maxShift);
 const y0=Math.max(region[1]+dy,desired[1]-maxShift),y1=Math.min(region[3]-dy,desired[1]+maxShift);
 if(x0>x1||y0>y1)return [];
 const x=clamp(desired[0],x0,x1),y=clamp(desired[1],y0,y1),cx=(x0+x1)/2,cy=(y0+y1)/2;
 const candidates=[[x,y],[cx,cy],[x,cy],[cx,y],[lerp(x0,x1,.25),lerp(y0,y1,.25)],[lerp(x0,x1,.75),lerp(y0,y1,.75)]];
 return [...new Map(candidates.map(a=>[JSON.stringify(a),a])).values()];
}
function options(input){
 check(input?.camera&&typeof input.camera==="object","camera config required");
 const c=input.camera,w=c.viewport?.width,h=c.viewport?.height;
 check(finite(w)&&finite(h)&&w>=1&&h>=1&&w<=16384&&h<=16384,"invalid viewport");
 const safe=crop(c.safeZone??[.08,.08,.92,.84],"safe zone");
 const minMargin=input.minMarginPixels??12,gap=input.captionGapPixels??8,maxShift=input.maxFocalAnchorShift??.20;
 const minimum=input.minOccupancy??.20;
 check(finite(minMargin)&&minMargin>=0&&finite(gap)&&gap>=0,"invalid margins");
 check(finite(minimum)&&minimum>=0&&minimum<=1,"minOccupancy must be full-frame area fraction");
 check(finite(maxShift)&&maxShift>=0&&maxShift<=.5,"focal shift gap invalid");
 const inset=[safe[0]+minMargin/w,safe[1]+minMargin/h,safe[2]-minMargin/w,safe[3]-minMargin/h];
 check(area(inset)>0,"minimum margin leaves no safe crop");
 const cap=input.captionExclusion?crop(input.captionExclusion,"caption exclusion"):null;
 const exclusion=cap?F([cap[0]-gap/w,cap[1]-gap/h,cap[2]+gap/w,cap[3]+gap/h]):null;
 const desired=vector(input.focalAnchor??c.anchor??[(safe[0]+safe[2])/2,(safe[1]+safe[3])/2],2,"focal anchor");
 check(desired.every(v=>v>=0&&v<=1),"focal anchor outside screen");
 const raw=input.objects??[{bounds:c.bounds,boundsEnd:c.boundsEnd??c.bounds}];
 check(Array.isArray(raw)&&raw.length>=1&&raw.length<=8,"1..8 object boxes required");
 const objects=F(Array.from({length:raw.length},(_,i)=>{
  check(Object.hasOwn(raw,i),"sparse object list");
  return F({bounds:box(raw[i]?.bounds),boundsEnd:box(raw[i]?.boundsEnd??raw[i]?.bounds)});
 }));
 const bounds=c.bounds?box(c.bounds):unionBoxes(objects,"bounds");
 const boundsEnd=c.boundsEnd?box(c.boundsEnd):c.bounds?bounds:unionBoxes(objects,"boundsEnd");
 check(objects.every(o=>boxWithin(o.bounds,bounds)&&boxWithin(o.boundsEnd,boundsEnd)),"object outside authoritative framing bounds");
 const target=vector(c.target,3,"focal target"),targetEnd=vector(c.targetEnd??c.target,3,"focal target end");
 const samples=c.samples??91;
 check(Number.isInteger(samples)&&samples>=2&&samples<=4096,"invalid sample count");
 // A focal anchor in a void between disconnected boxes is not treated as a hero.
 for(let i=0;i<samples;i++){
  const t=i/(samples-1),p=mix(target,targetEnd,t);
  check(objects.some(o=>within(p,boxAt(o.bounds,o.boundsEnd,t))),"focal target outside all object boxes");
 }
 return F({camera:F({...c,bounds,boundsEnd,target,targetEnd,samples,allowFallback:false}),objects,safe,inset:F(inset),exclusion,
  desired,minMargin,maxShift,minimum,w,h,samples});
}
function projections(plan,cfg,t){
 const p=poseAt(plan,t),rects=[];
 for(const o of cfg.objects){
  // Reuse vetted camera projection at unchanged pose/target/lens, replacing only the measured AABB.
  const local={...plan,config:{...plan.config,bounds:o.bounds,boundsEnd:o.boundsEnd}};
  const rect=projectedRect(poseAt(local,t));
  if(!rect)return {pose:p,rects:[],occupancy:0,safe:false,reason:"invalid object projection"};
  rects.push(rect);
 }
 const occupancy=rectUnion(rects);
 const full=projectedRect(p);
 const inside=full&&full[0]>=cfg.inset[0]-EPS&&full[1]>=cfg.inset[1]-EPS&&full[2]<=cfg.inset[2]+EPS&&full[3]<=cfg.inset[3]+EPS;
 const gapOK=!cfg.exclusion||rects.every(r=>!overlaps(r,cfg.exclusion));
 const focal=cfg.objects.some(o=>within(p.target,boxAt(o.bounds,o.boundsEnd,t)));
 const safe=p.safe&&inside&&gapOK&&focal;
 return {pose:p,rects,occupancy,safe,reason:safe?null:"crop, caption separation, or focal target constraint failed"};
}
function evaluate(plan,cfg){
 let worst=Infinity,average=0,margin=Infinity;
 for(let i=0;i<cfg.samples;i++){
  const p=projections(plan,cfg,i/(cfg.samples-1));
  if(!p.safe)return null;
  worst=Math.min(worst,p.occupancy);average+=p.occupancy;
  const r=projectedRect(p.pose);
  margin=Math.min(margin,(r[0]-cfg.safe[0])*cfg.w,(r[1]-cfg.safe[1])*cfg.h,(cfg.safe[2]-r[2])*cfg.w,(cfg.safe[3]-r[3])*cfg.h);
 }
 return {minimumOccupancy:worst,averageOccupancy:average/cfg.samples,minimumMarginPixels:margin};
}
export function planComposition(input){
 const cfg=options(input),regions=freeCrops(cfg.inset,cfg.exclusion);
 const theoreticalMax=Math.max(0,...regions.map(area));
 if(theoreticalMax+EPS<cfg.minimum)return F({status:"REJECTED",reason:"requested occupancy exceeds available crop area upper bound",theoreticalMax,requested:cfg.minimum});
 let best=null,checked=0;
 const lists=regions.filter(r=>area(r)+EPS>=cfg.minimum).map(region=>({region,points:anchors(region,cfg.desired,cfg.maxShift)}));
 // Stable round-robin keeps distinct caption-safe slabs in the search. Bound
 // total projection work even with 4K samples and 8 compound objects.
 const availableAnchors=lists.reduce((n,r)=>n+r.points.length,0);
 const anchorLimit=Math.max(1,Math.min(availableAnchors,Math.floor(400000/(2*cfg.samples*(cfg.objects.length+1)))));
 const candidates=[];
 for(let rank=0;rank<6&&candidates.length<anchorLimit;rank++)
  for(const {region,points} of lists)if(points[rank]&&candidates.length<anchorLimit)candidates.push({region,anchor:points[rank]});
 for(const {region,anchor} of candidates){
   // Bounds geometry, lens, motion and target remain unchanged. No hidden orbit/dolly fallback.
   const cameraPlan=planCamera({...cfg.camera,safeZone:region,anchor});
   if(!cameraPlan.ok)continue;
   // Camera solver already proves this interval on declared samples. Try its close-fit minimum
   // and reserve value; reproject all actual sample frames before choosing either.
   for(const base of new Set([cameraPlan.base,Math.min(cameraPlan.interval.maximumBase,cameraPlan.interval.minimumBase*(1+1e-10))])){
    checked++;
    const plan=F({...cameraPlan,base});
    const quality=evaluate(plan,cfg);if(!quality)continue;
    const deviation=Math.hypot(anchor[0]-cfg.desired[0],anchor[1]-cfg.desired[1]);
    const candidate={plan,quality,anchor:F(anchor),region:F(region),deviation};
    if(!best||quality.minimumOccupancy>best.quality.minimumOccupancy+EPS||
      (Math.abs(quality.minimumOccupancy-best.quality.minimumOccupancy)<=EPS&&
       (quality.averageOccupancy>best.quality.averageOccupancy+EPS||
        (Math.abs(quality.averageOccupancy-best.quality.averageOccupancy)<=EPS&&deviation<best.deviation))))best=candidate;
   }
 }
 if(!best||best.quality.minimumOccupancy+EPS<cfg.minimum)return F({status:"REJECTED",reason:"requested occupancy/focal/caption constraints not reached in bounded framing search",requested:cfg.minimum,theoreticalMax,checked,availableAnchors,anchorsTested:candidates.length,bestMinimum:best?.quality.minimumOccupancy??null});
 return F({status:"PLANNED",search:"bounded stable region/anchor search; not global optimum",config:cfg,checked,theoreticalMax,availableAnchors,anchorsTested:candidates.length,
  requested:cfg.minimum,plan:best.plan,anchor:best.anchor,region:best.region,focalDeviation:best.deviation,...best.quality});
}
export function compositionPoseAt(result,fraction){
 check(result?.status==="PLANNED","cannot seek rejected composition");
 const resultAt=projections(result.plan,result.config,fraction),safe=resultAt.safe&&resultAt.occupancy+EPS>=result.requested;
 return F({...resultAt,rects:F(resultAt.rects.map(F)),safe,reason:safe?null:resultAt.reason??"minimum occupancy not reached at this fraction"});
}
