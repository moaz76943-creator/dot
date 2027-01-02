import test from 'node:test';
import assert from 'node:assert/strict';
import {prepareCue,fillCueFrame,cueStride} from './particle.mjs';

const base={totalFrames:90,seed:42,count:12,startFrame:15,emitFrames:12,lifeFrames:15,
 origin:[1,2,3],originJitter:[0,0,0],velocity:[3,0,0],velocityJitter:[0,0,0],
 acceleration:[0,0,0],scaleMin:1,scaleMax:1,fadeInFrames:0,fadeOutFrames:3,maxLive:12};
function out(plan){return new Float32Array(plan.count*cueStride)}
test('exact trigger, birth and half-open expiration at frame boundary',()=>{
 const p=prepareCue(base),b=out(p);
 assert.equal(fillCueFrame(p,14,b),0);assert.equal(fillCueFrame(p,15,b),1);assert.deepEqual([...b.slice(0,7)],[0,1,2,3,1,1,0]);
 assert.equal(fillCueFrame(p,29,b),12);assert.equal(fillCueFrame(p,30,b),11);assert.equal(b[0],1);
 assert.equal(fillCueFrame(p,41,b),0);assert.ok(b.every(x=>x===0));
});
test('analytic position and fade by age, no playback state',()=>{
 const p=prepareCue(base),b=out(p);
 fillCueFrame(p,20,b);assert.equal(b[0],0);assert.equal(b[1],1.5);assert.equal(b[6],5);
 fillCueFrame(p,29,b);assert.ok(Math.abs(b[4]-1/3)<1e-6);
});
test('seeded plans and full reused buffer deterministic shuffled/reversed seeks',()=>{
 const cfg={...base,originJitter:[.2,.2,.2],velocityJitter:[.5,.5,.5],scaleMax:2};
 const p=prepareCue(cfg),q=prepareCue(cfg),b=out(p),other=out(q),snap=[];
 for(let f=0;f<90;f++){const n=fillCueFrame(p,f,b);snap.push([n,[...b]])}
 for(const f of [89,17,15,0,26,15,44,20,29,30,14,89])assert.deepEqual([fillCueFrame(q,f,other),[...other]],snap[f]);
 for(let f=89;f>=0;f--)assert.deepEqual([fillCueFrame(q,f,other),[...other]],snap[f]);
});
test('stale tail cleared reusing buffer; changed seed changes actual initialized state',()=>{
 const p=prepareCue({...base,originJitter:[.1,.2,.3]}),q=prepareCue({...base,seed:43,originJitter:[.1,.2,.3]});
 const a=out(p),b=out(q);fillCueFrame(p,24,a);fillCueFrame(q,24,b);assert.notDeepEqual(a,b);
 fillCueFrame(p,15,a);assert.ok(a.slice(cueStride).every(x=>x===0));
});
test('peak budget counts same-frame bursts and overlapping lifetimes',()=>{
 assert.equal(prepareCue({...base,count:30,emitFrames:1,maxLive:30}).peakLive,30);
 assert.throws(()=>prepareCue({...base,count:30,emitFrames:1,maxLive:29}),/budget/);
 const p=prepareCue({...base,count:12,emitFrames:24,lifeFrames:2,fadeOutFrames:1,maxLive:1});assert.equal(p.peakLive,1);
});
test('bad lifetime/bounds/finite/frame and forged buffer refused',()=>{
 for(const patch of [{startFrame:89},{fadeInFrames:15,fadeOutFrames:1},{velocity:[0,NaN,0]},{seed:-1},{count:2049},{origin:[0,,0]},{count:0}]){
  assert.throws(()=>prepareCue({...base,...patch}));
 }
 const p=prepareCue(base);
 assert.throws(()=>fillCueFrame(p,90,out(p)));assert.throws(()=>fillCueFrame(p,-1,out(p)));
 assert.throws(()=>fillCueFrame({},15,out(p)));assert.throws(()=>fillCueFrame(p,15,new Float64Array(p.count*cueStride)));
});
test('plain immutable cue state, reject accessor/proxy or buffer subclass',()=>{
 const p=prepareCue(base);assert.ok(Object.isFrozen(p.particles[0].origin));
 let ran=false;const g={...base};Object.defineProperty(g,'seed',{get(){ran=true;return 42},enumerable:true});
 assert.throws(()=>prepareCue(g));assert.equal(ran,false);
 const proxy=new Proxy({}, {get(){ran=true;throw Error('executed')}});
 assert.throws(()=>prepareCue(proxy));assert.equal(ran,false);
 class Bad extends Float32Array{};assert.throws(()=>fillCueFrame(p,15,new Bad(p.count*cueStride)));
 const buffer=out(p);Object.defineProperty(buffer,'fill',{get(){ran=true;throw Error('executed')}});
 Object.defineProperty(buffer,'length',{get(){ran=true;throw Error('executed')}});
 assert.equal(fillCueFrame(p,15,buffer),1);assert.equal(ran,false);
 const shared=new Float32Array(new SharedArrayBuffer(p.count*cueStride*4));
 assert.throws(()=>fillCueFrame(p,15,shared));
});
