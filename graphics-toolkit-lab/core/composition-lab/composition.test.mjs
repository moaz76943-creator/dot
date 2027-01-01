import test from 'node:test';
import assert from 'node:assert/strict';
import {planCamera} from '../camera-lab/camera.mjs';
import {planComposition,compositionPoseAt} from './composition.mjs';
const camera={bounds:{min:[-2,-1,-1],max:[2,1,1]},target:[0,0,0],viewport:{width:1080,height:1920},safeZone:[.08,.1,.92,.8],samples:61};
const close=(a,b,tol=1e-8)=>assert.ok(Math.abs(a-b)<=tol,`${a} != ${b}`);
function verify(p){
 assert.equal(p.status,"PLANNED");
 for(let i=0;i<p.config.samples;i++){
  const t=i/(p.config.samples-1),q=compositionPoseAt(p,t);assert.ok(q.safe,JSON.stringify({t,reason:q.reason}));
  assert.ok(q.occupancy+1e-8>=p.requested);
 }
 assert.ok(p.minimumMarginPixels+1e-5>=p.config.minMargin);
}
test('wide product improves or equals reserved camera fit while keeping required margin',()=>{
 const p=planComposition({camera,minOccupancy:.15,minMarginPixels:12});
 verify(p);
 const reserve=planCamera({...p.config.camera,safeZone:p.region,anchor:p.anchor});
 assert.ok(p.plan.base<=reserve.base+1e-8);
 const old={...p,plan:reserve};
 const minimum=Math.min(...Array.from({length:p.config.samples},(_,i)=>compositionPoseAt(old,i/(p.config.samples-1)).occupancy));
 assert.ok(p.minimumOccupancy>=minimum-1e-8);
});
test('tall thin product gets honest area occupancy, not merely large vertical span',()=>{
 const tall=planComposition({camera:{...camera,bounds:{min:[-.5,-4,-.5],max:[.5,4,.5]}},minOccupancy:.05});
 verify(tall);assert.ok(tall.minimumOccupancy<.2);
 const impossible=planComposition({camera:{...camera,bounds:{min:[-.5,-4,-.5],max:[.5,4,.5]}},minOccupancy:.3});
 assert.equal(impossible.status,"REJECTED");assert.ok(impossible.reason.includes("bounded framing search"));assert.ok(impossible.bestMinimum<.3);
});
test('caption exclusion + requested pixel margin enforced for whole shot',()=>{
 const p=planComposition({camera,minOccupancy:.10,captionExclusion:[.05,.60,.95,.90],captionGapPixels:24,minMarginPixels:30,maxFocalAnchorShift:.25});
 verify(p);
 for(let i=0;i<61;i++)for(const r of compositionPoseAt(p,i/60).rects)assert.ok(r[3]<=.60-24/1920+1e-8);
 const rejected=planComposition({camera,minOccupancy:.7,captionExclusion:[0,.45,1,1]});
 assert.equal(rejected.status,"REJECTED");assert.ok(rejected.reason.includes("upper bound"));
});
test('compound product occupancy excludes gap and overlapping box area counted only once',()=>{
 const bounds={min:[-3,-2,-.2],max:[3,2,.2]},c={...camera,bounds,target:[-2,0,0]};
 const compound=[{bounds:{min:[-3,-2,-.2],max:[-1,2,.2]}},{bounds:{min:[1,-2,-.2],max:[3,2,.2]}}];
 const p=planComposition({camera:c,objects:compound,minOccupancy:.06});verify(p);
 const filled=planComposition({camera:c,minOccupancy:.06});verify(filled);
 assert.ok(p.minimumOccupancy<filled.minimumOccupancy);
 const repeated=planComposition({camera:c,objects:[{bounds},{bounds}],minOccupancy:.06});verify(repeated);
 close(repeated.minimumOccupancy,filled.minimumOccupancy);
 assert.equal(planComposition({camera:c,objects:compound,minOccupancy:.1}).status,"REJECTED");
 assert.throws(()=>planComposition({camera:{...c,target:[0,0,0]},objects:compound}),/focal target outside all object boxes/);
});
test('moving focal subject and bounds maintain one continuous absolute-time shot',()=>{
 const p=planComposition({camera:{...camera,boundsEnd:{min:[1,1,-2],max:[5,3,0]},targetEnd:[3,2,-1],motion:{yaw:[-30,35],pitch:[5,12],dolly:[1.1,.9]}},minOccupancy:.12});
 verify(p);
 assert.deepEqual(compositionPoseAt(p,0).pose.target,[0,0,0]);
 assert.deepEqual(compositionPoseAt(p,.5).pose.target,[1.5,1,-.5]);
 assert.deepEqual(compositionPoseAt(p,1).pose.target,[3,2,-1]);
 const a=compositionPoseAt(p,.49999).pose.position,b=compositionPoseAt(p,.50001).pose.position;
 assert.ok(Math.hypot(...a.map((v,i)=>v-b[i]))<.01);
});
test('impossible occupancy or constrained focal anchor is rejected explicitly',()=>{
 const impossible=planComposition({camera,minOccupancy:.95});
 assert.equal(impossible.status,"REJECTED");assert.ok(impossible.theoreticalMax<.95);
 const anchorBlocked=planComposition({camera,minOccupancy:.04,captionExclusion:[.10,.33,.90,.75],focalAnchor:[.5,.5],maxFocalAnchorShift:0});
 assert.equal(anchorBlocked.status,"REJECTED");
 assert.throws(()=>compositionPoseAt(anchorBlocked,.5),/rejected composition/);
});
test('invalid and sparse nested data fail early',()=>{
 for(const patch of [{minOccupancy:NaN},{minOccupancy:1.2},{minMarginPixels:-1},{captionExclusion:[.2,.8,.1,.9]},{focalAnchor:[.2,,]},{objects:[,{bounds:camera.bounds}]},{objects:[{bounds:{min:[-5,-1,-1],max:[2,1,1]}}]}])
  assert.throws(()=>planComposition({camera,...patch}));
});
test('random frame seek replay deterministic, non-sample pose independently guarded',()=>{
 const p=planComposition({camera:{...camera,samples:61,motion:{yaw:[-45,60],pitch:[-8,22],dolly:[1.2,.92]}},minOccupancy:.1});
 verify(p);const frames=Array.from({length:241},(_,i)=>i/240),expected=frames.map(t=>compositionPoseAt(p,t));
 let state=1952; const order=frames.map((_,i)=>i);
 for(let i=240;i>0;i--){state=(Math.imul(state,1664525)+1013904223)>>>0;const j=state%(i+1);[order[i],order[j]]=[order[j],order[i]];}
 for(const i of [...order,...order.slice().reverse()])assert.deepEqual(compositionPoseAt(p,frames[i]),expected[i]);
 for(const q of expected)assert.equal(q.safe,q.reason===null);
});
