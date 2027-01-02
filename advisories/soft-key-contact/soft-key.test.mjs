import test from 'node:test';
import assert from 'node:assert/strict';
import {broadKeySamples,finiteKeySamples,KEY_CENTER,KEY_INTENSITY,contactOpacity,
        contactProfileOpacity,FOOTPRINTS,penumbraWidth} from './soft-key.mjs';

const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9);
test('original five samples preserve weighted centroid and total intensity',()=>{
 const q=broadKeySamples(); assert.equal(q.length,5);
 near(q.reduce((s,v)=>s+v.intensity,0),KEY_INTENSITY);
 for(let k=0;k<3;k++)near(q.reduce((s,v)=>s+v.position[k]*v.intensity/KEY_INTENSITY,0),KEY_CENTER[k]);
 assert.ok(q.every(v=>v.shadowMapSize===512));
 assert.equal(q.reduce((s,v)=>s+v.shadowMapSize**2,0),5*512**2);
});
test('generic near pole center has finite symmetric offsets',()=>{
 const center=[0,8,0], q=finiteKeySamples(center,4,2,256);
 for(const v of q){assert.ok(v.position.every(Number.isFinite));assert.equal(v.shadowMapSize,256)}
 for(let k=0;k<3;k++)near(q.reduce((s,v)=>s+v.position[k]*v.intensity/4,0),center[k]);
 for(let i=1;i<q.length;i++)near(Math.hypot(...q[i].position.map((x,k)=>x-center[k])),2);
});
test('offset plane perpendicular to light center',()=>{
 const c=[1,2,3],q=finiteKeySamples(c,1,3);
 for(const v of q.slice(1)){const offset=v.position.map((x,i)=>x-c[i]);near(offset.reduce((sum,x,i)=>sum+x*c[i],0),0)}
});
test('invalid finite key inputs reject',()=>{
 for(const x of [[0,0,0],[1,,3],[1,Infinity,3]])assert.throws(()=>finiteKeySamples(x,2,1));
 assert.throws(()=>finiteKeySamples([1,2,3],-1,1));
 assert.throws(()=>finiteKeySamples([1,2,3],1,-1));
 assert.throws(()=>finiteKeySamples([1,2,3],1,2,300));
});
test('getter array rejected without evaluating accessor',()=>{
 let calls=0;const x=[1,2,3];Object.defineProperty(x,1,{get(){calls++;return 2}});
 assert.throws(()=>finiteKeySamples(x,1,1));assert.equal(calls,0);
});
test('zero radius same position, fresh independent samples',()=>{
 const c=[2,3,4];let q=finiteKeySamples(c,3,0);
 assert.ok(q.every(v=>v.position.every((x,k)=>x===c[k])));
 q[0].position[0]=99;assert.equal(finiteKeySamples(c,3,0)[0].position[0],2);
});
test('legacy contact shapes bounded and annular center clear',()=>{
 for(const id of Object.keys(FOOTPRINTS)){const {inner,outer}=FOOTPRINTS[id];
  assert.ok(contactOpacity(id,(inner+outer)/2)>.26);
  assert.ok(contactOpacity(id,outer+.05)>contactOpacity(id,outer+.15));
  assert.ok(contactOpacity(id,outer+.5)<.001);
 }
 assert.ok(contactOpacity('rubber',0)<.001);
 assert.throws(()=>contactOpacity('bad',.3));
});
test('generic footprint supports solid and annular with continuous edge',()=>{
 near(contactProfileOpacity(0,2,0),.27);
 near(contactProfileOpacity(1,2,1),.27);
 assert.ok(contactProfileOpacity(1,2,.1)<.001);
 assert.ok(contactProfileOpacity(1,2,2.000001)>.2699);
});
test('invalid contact profiles reject',()=>{
 for(const p of [[2,1,1],[0,1,-1],[0,1,NaN],[0,1,1,0],[0,1,1,.2,.1],[0,1,1,.1,.2,.8,.3]])
  assert.throws(()=>contactProfileOpacity(...p));
});
test('penumbra linear reference and weak contrast unknown',()=>{
 const v=[...Array(8).fill(100),...Array.from({length:11},(_,i)=>100+i*4),...Array(8).fill(140)];
 const r=penumbraWidth(v);assert.equal(r.status,'PROFILE_MEASURED');near(r.width,8);
 const bad=[...v];bad[1]=120;assert.equal(penumbraWidth(bad).status,'UNKNOWN_PLATEAU');
 assert.equal(penumbraWidth(Array(32).fill(110)).status,'UNKNOWN_PLATEAU');
});
test('tiered profile reports step severity not automatic quality',()=>{
 const v=[...Array(8).fill(80),...Array(8).fill(110),...Array(8).fill(140),...Array(8).fill(180)];
 const r=penumbraWidth(v);assert.equal(r.status,'PROFILE_MEASURED');
 near(r.maxStepFraction,.4);assert.equal(r.maxReverseStep,0);
});
test('multiple crossings and malformed arrays reject/unknown',()=>{
 const a=[...Array(8).fill(80),100,90,80,120,150,180,...Array(8).fill(180)];
 assert.equal(penumbraWidth(a).status,'UNKNOWN_EDGE');
 const sparse=Array(20);assert.throws(()=>penumbraWidth(sparse,3));
 assert.throws(()=>penumbraWidth(Array(32).fill(10),0));
});
