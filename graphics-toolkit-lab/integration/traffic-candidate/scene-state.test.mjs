import test from 'node:test';
import assert from 'node:assert/strict';
import {SPEC,SHOTS,sampleTraffic,stateAt,peakDecelerationEvents} from './scene-state.mjs';
test('continuous illustrative time: vehicles always moving forward, in road, no overlap',()=>{
 let minGap=Infinity,minVelocity=Infinity;
 for(let i=0;i<=1080;i++){
  const state=sampleTraffic(i/120);
  minGap=Math.min(minGap,state.minGap);
  for(const c of state.cars){
   minVelocity=Math.min(minVelocity,c.velocity);
   assert.ok(Number.isFinite(c.x)&&Number.isFinite(c.wheelPhase));
   assert.ok(c.x-SPEC.bodyLength/2>=SPEC.roadMinX&&c.x+SPEC.bodyLength/2<=SPEC.roadMaxX);
  }
 }
 assert.ok(minGap>.20);assert.ok(minVelocity>.13);
});
test('deceleration maxima occur later but at successively more rearward road positions',()=>{
 const events=peakDecelerationEvents();
 for(let i=1;i<events.length;i++){assert.ok(events[i].time>events[i-1].time);assert.ok(events[i].x<events[i-1].x);}
 assert.ok(events.every(x=>x.velocity>0&&x.deceleration>0));
});
test('brake lights tied to deceleration only, one pulse per car, no oscillating flashes',()=>{
 for(let i=0;i<SPEC.count;i++){
  let rises=0,prev=false;
  for(let k=0;k<=1080;k++){
   const c=sampleTraffic(k/120).cars[i],on=c.brakeLight>0;
   if(on&&!prev)rises++;prev=on;
   assert.equal(on,c.deceleration>0);
   assert.ok(c.brakeLight>=0&&c.brakeLight<=1);
  }
  assert.equal(rises,1);
 }
});
test('exact 900-frame half-open cut coverage, all retimed samples bounded',()=>{
 let last=0;
 for(const s of SHOTS){assert.equal(s.start,last);last=s.end;assert.ok(s.end>s.start)}
 assert.equal(last,SPEC.totalFrames);
 for(let f=0;f<SPEC.totalFrames;f++){const q=stateAt(f);assert.equal(q.frame,f);assert.ok(q.traffic.minGap>.20);}
 for(const invalid of [-1,900,NaN,1.5])assert.throws(()=>stateAt(invalid));
});
test('absolute seek deterministic, shuffled and reverse frame order',()=>{
 const reference=Array.from({length:900},(_,i)=>stateAt(i));
 let seed=5137,ids=reference.map((_,i)=>i);
 for(let i=899;i>0;i--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const j=seed%(i+1);[ids[i],ids[j]]=[ids[j],ids[i]];}
 for(const i of [...ids,...ids.slice().reverse()])assert.deepEqual(stateAt(i),reference[i]);
});
test('analytic position derivative corresponds to positive velocity at smooth sample times',()=>{
 for(let step=1;step<90;step++){
  const t=step/10,h=.000001;
  const a=sampleTraffic(t-h),b=sampleTraffic(t+h),c=sampleTraffic(t);
  for(let i=0;i<SPEC.count;i++)assert.ok(Math.abs((b.cars[i].x-a.cars[i].x)/(2*h)-c.cars[i].velocity)<1e-7);
 }
});
