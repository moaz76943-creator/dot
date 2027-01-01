import test from 'node:test';
import assert from 'node:assert/strict';
import {planCamera,poseAt} from './camera.mjs';
const base={bounds:{min:[-2,-1,-1],max:[2,1,1]},target:[0,0,0],viewport:{width:1080,height:1920},safeZone:[.08,.10,.92,.80],samples:61};
const close=(a,b,tol=1e-9)=>assert.ok(Math.abs(a-b)<=tol,`${a} != ${b}`);
function verifySamples(plan){
 assert.ok(plan.ok);
 const c=plan.config;
 for(let i=0;i<c.samples;i++){
  const f=i/(c.samples-1),p=poseAt(plan,f);
  assert.ok(p.safe,`clipping at ${i}`);
  assert.equal(p.projectedCorners.length,8);
  for(const corner of p.projectedCorners){
   assert.ok(corner.x>=c.safe[0]-1e-8&&corner.x<=c.safe[2]+1e-8);
   assert.ok(corner.y>=c.safe[1]-1e-8&&corner.y<=c.safe[3]+1e-8);
   assert.ok(corner.depth>=c.near-1e-8&&corner.depth<=c.far+1e-8);
  }
  close(Math.hypot(...p.forward),1); close(Math.hypot(...p.right),1);close(Math.hypot(...p.up),1);
  close(p.forward.reduce((s,x,k)=>s+x*p.right[k],0),0);
  close(Math.hypot(...p.position.map((x,k)=>x-p.target[k])),p.distance);
 }
}
test('wide object: all projected corners inside safe area through orbit/dolly',()=>{
 const plan=planCamera({...base,motion:{yaw:[-35,35],pitch:[10,18],dolly:[1.15,.94]}});
 assert.equal(plan.status,"PLANNED"); verifySamples(plan);
 assert.notDeepEqual(poseAt(plan,0).position,poseAt(plan,1).position);
});
test('tall object: fit respects restricted top/bottom crop',()=>{
 const plan=planCamera({...base,bounds:{min:[-.5,-4,-.5],max:[.5,4,.5]},safeZone:[.15,.20,.86,.70],motion:{yaw:[10,30],pitch:[-10,15]}});
 assert.equal(plan.status,"PLANNED");verifySamples(plan);
});
test('moving object/target, explicit optical shift and exact endpoint tracking',()=>{
 const input={...base,boundsEnd:{min:[1,1,-2],max:[5,3,0]},targetEnd:[3,2,-1],anchor:[.32,.36],motion:{yaw:[-20,45],pitch:[5,12],dolly:[1.1,.95]},samples:121};
 const plan=planCamera(input);assert.equal(plan.status,"PLANNED");verifySamples(plan);
 const start=poseAt(plan,0),end=poseAt(plan,1),mid=poseAt(plan,.5);
 assert.deepEqual(start.target,[0,0,0]);assert.deepEqual(end.target,[3,2,-1]);assert.deepEqual(mid.target,[1.5,1,-.5]);
 close(mid.opticalShiftNDC[0],-.36);close(mid.opticalShiftNDC[1],.28);
});
test('uniform dolly moves subject larger without leaving safe zone',()=>{
 const plan=planCamera({...base,motion:{yaw:[0,0],pitch:[0,0],dolly:[1.5,1]}});
 verifySamples(plan);const a=poseAt(plan,0),b=poseAt(plan,1);
 const spread=p=>Math.max(...p.projectedCorners.map(c=>c.x))-Math.min(...p.projectedCorners.map(c=>c.x));
 assert.ok(a.distance>b.distance&&spread(a)<spread(b));
});
test('impossible requested motion explicitly reduces to static recenter',()=>{
 const plan=planCamera({...base,maxDistance:20,anchor:[.35,.4],motion:{yaw:[0,40],pitch:[0,10],dolly:[4,.25]}});
 assert.equal(plan.status,"FALLBACK");assert.equal(plan.profile,"static-recenter");assert.ok(plan.reason);
 verifySamples(plan);assert.deepEqual(plan.config.dolly,[1,1]);assert.deepEqual(plan.config.yaw,[0,0]);
});
test('impossible distance or crop rejected; no blind fallback pose',()=>{
 const plan=planCamera({...base,maxDistance:2});
 assert.equal(plan.status,"REJECTED");assert.ok(plan.reason);assert.throws(()=>poseAt(plan,.5));
 const noFallback=planCamera({...base,maxDistance:20,allowFallback:false,motion:{dolly:[4,.25]}});
 assert.equal(noFallback.status,"REJECTED");
});
test('invalid inputs and out-of-range seeks fail',()=>{
 const cases=[{bounds:{min:[1,1,1],max:[0,0,0]}},{target:[100,0,0]},{target:[NaN,0,0]},{anchor:[0,.4]},{safeZone:[.8,.1,.2,.9]},{viewport:{width:0,height:100}},{fovY:0},{far:.01},{samples:2.5},{motion:{pitch:[80,0]}},{motion:{yaw:[0,400]}},{motion:{dolly:[.01,1]}}];
 for(const patch of cases) assert.throws(()=>planCamera({...base,...patch}));
 const plan=planCamera(base);for(const x of [-1,1.1,NaN,Infinity])assert.throws(()=>poseAt(plan,x));
});
test('random/reverse absolute sample seeks are identical, and arbitrary frames are independently guarded',()=>{
 const plan=planCamera({...base,targetEnd:[.6,.3,.1],motion:{yaw:[-55,55],pitch:[-25,30],dolly:[1.4,.9]},samples:121});
 verifySamples(plan);const frames=Array.from({length:721},(_,i)=>i/720);
 const expected=frames.map(t=>poseAt(plan,t));let seed=78219;
 const perm=frames.map((_,i)=>i);
 for(let i=perm.length-1;i>0;i--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const j=seed%(i+1);[perm[i],perm[j]]=[perm[j],perm[i]];}
 for(const i of [...perm,...perm.slice().reverse(),...perm.slice(0,47)])assert.deepEqual(poseAt(plan,frames[i]),expected[i]);
 for(const p of expected){assert.equal(p.safe,p.reason===null)}
});
test('sparse sampling is not a continuous guarantee; guarded intermediate seek rejects',()=>{
 const input={...base,bounds:{min:[-4,-.3,-.1],max:[4,.3,.1]},motion:{yaw:[-65,65],pitch:[0,0],dolly:[1,1]}};
 const sparse=planCamera({...input,samples:2});
 assert.equal(sparse.status,"PLANNED");verifySamples(sparse);
 const mid=poseAt(sparse,.5);
 assert.equal(mid.safe,false);assert.ok(mid.reason);assert.ok(mid.minScreenMargin<0);
 const dense=planCamera({...input,samples:841});
 assert.equal(dense.status,"PLANNED");verifySamples(dense);
 assert.ok(poseAt(dense,.5).safe);
});
test('sparse input vectors fail explicitly before planning',()=>{
 const inherited=[0,,0];Object.setPrototypeOf(inherited,Object.assign(Object.create(Array.prototype),{1:0}));
 const cases=[
  [{target:[0,,0]}, "target"],
  [{target:inherited}, "target"],
  [{targetEnd:[0,0,,]}, "targetEnd"],
  [{bounds:{min:[-2,,-1],max:[2,1,1]}}, "box.min"],
  [{boundsEnd:{min:[-2,-1,-1],max:[2,,1]}}, "box.max"],
  [{safeZone:[.08,,.92,.80]}, "safeZone"],
  [{anchor:[.4,,]}, "anchor"],
  [{motion:{yaw:[0,,]}}, "yaw"],
  [{motion:{pitch:[,0]}}, "pitch"],
  [{motion:{dolly:[1,,]}}, "dolly"]
 ];
 for(const [patch,label] of cases)assert.throws(()=>planCamera({...base,...patch}),new RegExp(label.replace(".","\\.")+".*dense"));
 assert.throws(()=>planCamera({...base,samples:[61,,]}),/sample count outside range/);
});
