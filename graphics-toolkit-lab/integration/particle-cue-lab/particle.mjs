// Original absolute-frame analytic particle cue. No renderer, ticker, runtime import.
import {types} from 'node:util';
import {seededRandom,clamp,mix} from '../../core/src/timing.mjs';
const MAX_COUNT=2048, MAX_FRAMES=1800, STRIDE=7, FPS=30;
const made=new WeakSet();
const typedProto=Object.getPrototypeOf(Float32Array.prototype);
const typedLength=Object.getOwnPropertyDescriptor(typedProto,"length").get;
const typedBuffer=Object.getOwnPropertyDescriptor(typedProto,"buffer").get;
const typedFill=Float32Array.prototype.fill;
function need(ok,msg){if(!ok)throw new RangeError(msg)}
function fields(v,keys){
 need(v!==null&&typeof v==='object'&&!types.isProxy(v)&&Object.getPrototypeOf(v)===Object.prototype,'plain data required');
 const d=Object.getOwnPropertyDescriptors(v),names=Reflect.ownKeys(d);
 need(names.length===keys.length&&keys.every(k=>Object.hasOwn(d,k))&&names.every(k=>typeof k==='string'&&Object.hasOwn(d[k],'value')),'exact data fields');
}
function int(x,lo,hi){need(Number.isInteger(x)&&x>=lo&&x<=hi,'integer bound');return x}
function num(x,lo,hi){need(typeof x==='number'&&Number.isFinite(x)&&x>=lo&&x<=hi,'finite numeric bound');return x}
function vec(v,lo,hi){
 need(v!==null&&typeof v==='object'&&!types.isProxy(v)&&Array.isArray(v)&&Object.getPrototypeOf(v)===Array.prototype&&v.length===3,'dense vec3');
 const d=Object.getOwnPropertyDescriptors(v);
 need(Reflect.ownKeys(d).length===4&&[0,1,2].every(i=>Object.hasOwn(d,i)&&Object.hasOwn(d[i],'value')),'dense vec3 data');
 return [num(v[0],lo,hi),num(v[1],lo,hi),num(v[2],lo,hi)];
}
function freezeTree(o){if(o&&typeof o==='object'){for(const x of Object.values(o))freezeTree(x);Object.freeze(o)}return o}

// Contract: scene-local units, explicit origin/velocity/acceleration offsets.
// This is an illustrative cue, never a quantitative physical simulation.
export function prepareCue(input){
 fields(input,['totalFrames','seed','count','startFrame','emitFrames','lifeFrames','origin','originJitter','velocity','velocityJitter','acceleration','scaleMin','scaleMax','fadeInFrames','fadeOutFrames','maxLive']);
 const total=int(input.totalFrames,1,MAX_FRAMES),count=int(input.count,1,MAX_COUNT);
 const start=int(input.startFrame,0,total-1),emit=int(input.emitFrames,1,total),life=int(input.lifeFrames,1,total);
 const fadeIn=int(input.fadeInFrames,0,life),fadeOut=int(input.fadeOutFrames,0,life);
 need(fadeIn+fadeOut<=life,'fade windows exceed lifetime');
 const maxLive=int(input.maxLive,1,MAX_COUNT);
 const origin=vec(input.origin,-1000,1000),originJitter=vec(input.originJitter,0,100);
 const velocity=vec(input.velocity,-100,100),velocityJitter=vec(input.velocityJitter,0,100);
 const acceleration=vec(input.acceleration,-100,100);
 const scaleMin=num(input.scaleMin,.001,100),scaleMax=num(input.scaleMax,scaleMin,100);
 const seed=int(input.seed,0,0xffffffff),random=seededRandom(seed);
 const particles=[];
 for(let i=0;i<count;i++){
   const birth=start+Math.floor(i*emit/count);
   need(birth+life<=total,'particle lifetime exceeds timeline');
   particles.push({birth,origin:origin.map((x,k)=>x+(random()*2-1)*originJitter[k]),
      velocity:velocity.map((x,k)=>x+(random()*2-1)*velocityJitter[k]),scale:mix(scaleMin,scaleMax,random())});
 }
 // Sliding active population bound; lifetimes are common and birth order sorted.
 let first=0,peak=0;
 for(let i=0;i<count;i++){
   while(first<i&&particles[first].birth+life<=particles[i].birth)first++;
   peak=Math.max(peak,i-first+1);
 }
 need(peak<=maxLive,'maximum live particle budget exceeded');
 const plan=freezeTree({totalFrames:total,count,life,fadeIn,fadeOut,acceleration,particles,
                       peakLive:peak,stride:STRIDE,fps:FPS});
 made.add(plan);return plan;
}

function upperBound(particles,t){
 let lo=0,hi=particles.length;
 while(lo<hi){const mid=(lo+hi)>>>1;if(particles[mid].birth<=t)lo=mid+1;else hi=mid}
 return lo;
}
export const cueStride=STRIDE;
// Reuse caller-owned buffer; clear tail to ensure byte order-independent seek.
// Rows [id,x,y,z,opacity,scale,ageFrames], only first activeCount rows valid.
export function fillCueFrame(plan,frame,out){
 need(made.has(plan),'prepare valid cue first');int(frame,0,plan.totalFrames-1);
 need(out!==null&&typeof out==='object'&&!types.isProxy(out)&&ArrayBuffer.isView(out)&&
      Object.getPrototypeOf(out)===Float32Array.prototype&&typedLength.call(out)===plan.count*STRIDE&&
      !(typedBuffer.call(out) instanceof SharedArrayBuffer),
      'exact Float32Array capacity required');
 typedFill.call(out,0);
 const first=upperBound(plan.particles,frame-plan.life),end=upperBound(plan.particles,frame);
 let at=0;
 for(let i=first;i<end;i++){
   const p=plan.particles[i],age=frame-p.birth,t=age/FPS;
   const opacity=Math.min(plan.fadeIn?clamp(age/plan.fadeIn):1,
                          plan.fadeOut?clamp((plan.life-age)/plan.fadeOut):1);
   out[at++]=i;
   for(let k=0;k<3;k++)out[at++]=p.origin[k]+p.velocity[k]*t+plan.acceleration[k]*t*t/2;
   out[at++]=opacity;out[at++]=p.scale;out[at++]=age;
 }
 return end-first;
}
