import test from 'node:test';
import assert from 'node:assert/strict';
import {preparePath, seekPath, cubicBounds, pathLimits} from './path.mjs';
const close=(a,b,tol=1e-10)=>assert.ok(Math.abs(a-b)<=tol, `${a} != ${b}`);
const pair=(a,b,tol=1e-10)=>a.forEach((n,i)=>close(n,b[i],tol));
const line=(a,b)=>[a,[a[0]+(b[0]-a[0])/3,a[1]+(b[1]-a[1])/3],[a[0]+2*(b[0]-a[0])/3,a[1]+2*(b[1]-a[1])/3],b];
const arch=[[0,0],[1,1],[2,1],[3,0]];
const constant=[[3,4],[3,4],[3,4],[3,4]];
test('linear derivative root retained for quadratic-degenerate cubic',()=>{
 const b=cubicBounds([arch]); close(b.maxY,.75);close(b.minY,0);close(b.minX,0);close(b.maxX,3);
 const shifted=arch.map(([x,y])=>[x-1e6,y+1e6]); close(cubicBounds([shifted]).maxY,1e6+.75,1e-9);
});
test('extrema for genuinely cubic path contain dense independent direct Bernstein evaluation',()=>{
 const segment=[[-2,5],[9,-10],[-6,11],[5,-7]], b=cubicBounds([segment]);
 for(let i=0;i<=10000;i++) {
  const t=i/10000,u=1-t;
  const p=[0,1].map(k=>u*u*u*segment[0][k]+3*u*u*t*segment[1][k]+3*u*t*t*segment[2][k]+t*t*t*segment[3][k]);
  assert.ok(p[0]>=b.minX-1e-10&&p[0]<=b.maxX+1e-10);
  assert.ok(p[1]>=b.minY-1e-10&&p[1]<=b.maxY+1e-10);
 }
});
test('constant-length straight path, endpoints, orientation and reverse',()=>{
 const p=preparePath([line([-2,3],[10,3])]);
 close(p.length,12);
 pair(seekPath(p,0).position,[-2,3]);pair(seekPath(p,1).position,[10,3]);
 for(let i=0;i<=100;i++){
  const f=i/100;
  pair(seekPath(p,f).position,[-2+12*f,3]);pair(seekPath(p,f).tangent,[1,0]);
  pair(seekPath(p,f,{reverse:true}).position,[10-12*f,3]);pair(seekPath(p,f,{reverse:true}).tangent,[-1,0]);
 }
 pair(seekPath(p,-1).position,[-2,3]);pair(seekPath(p,2).position,[10,3]);
});
test('zero-length and stationary endpoints have deterministic finite tangent',()=>{
 const p=preparePath([constant,constant]);assert.equal(p.length,0);
 const start=seekPath(p,0),mid=seekPath(p,.5),end=seekPath(p,1);
 for(const item of [start,mid,end]){pair(item.position,[3,4]);pair(item.tangent,[1,0]);}
 assert.equal(end.t,1);assert.equal(end.segment,1);
 pair(seekPath(p,0,{reverse:true}).tangent,[-1,0]);
 const stationary=preparePath([[[0,0],[0,0],[0,0],[1,0]]]);
 pair(seekPath(stationary,0).tangent,[1,0]);pair(seekPath(stationary,1).tangent,[1,0]);
});
test('joined cubic continuity and a zero-length middle segment',()=>{
 const p=preparePath([line([0,0],[1,0]),[[1,0],[1,0],[1,0],[1,0]],line([1,0],[1,1])]);
 close(p.length,2);pair(seekPath(p,.5).position,[1,0]); pair(seekPath(p,.5001).position,[1,.0002],1e-9);
 pair(seekPath(p,.4999).position,[.9998,0],1e-9);
});
test('canonical all-coordinates and resolution key, immutable table and no caller-input alias',()=>{
 const input=[arch.map(p=>p.slice())], p=preparePath(input,{samplesPerSegment:64});
 assert.equal(p.key,preparePath(input,{samplesPerSegment:64}).key);
 assert.notEqual(p.key,preparePath(input,{samplesPerSegment:65}).key);
 input[0][1][1]+=1; assert.notEqual(p.key,preparePath(input,{samplesPerSegment:64}).key);
 pair(p.segments[0][1],[1,1]);
 assert.throws(()=>p.rows[0].p[0]=99, TypeError);
 assert.throws(()=>p.rows.push({}), TypeError);
 const snap=seekPath(p,.4);assert.throws(()=>snap.position[0]=99,TypeError);assert.deepEqual(seekPath(p,.4),snap);
});
test('invalid, disconnected, 3D or excessive inputs fail before setup',()=>{
 const cases=[[],[[]],[[[0,0,0],[1,2],[2,3],[4,5]]],[[[0,0],[NaN,1],[2,3],[4,5]]],[[[0,0],[Infinity,1],[2,3],[4,5]]],[[[0,0],[1e10,1],[2,3],[4,5]]],[arch,line([4,0],[5,0])],Array(pathLimits.segments+1).fill(constant)];
 for(const x of cases)assert.throws(()=>preparePath(x));
 for(const n of [3,1025,NaN,4.5])assert.throws(()=>preparePath([arch],{samplesPerSegment:n}));
 assert.throws(()=>preparePath(Array(128).fill(constant),{samplesPerSegment:1024}));
 assert.throws(()=>seekPath(preparePath([arch]),NaN));
});
test('seek deterministic across shuffled frame order and repeated calls',()=>{
 const p=preparePath([arch,line([3,0],[4,2])],{samplesPerSegment:512});
 const expected=Array.from({length:901},(_,i)=>seekPath(p,i/900));
 let seed=7181, order=Array.from({length:901},(_,i)=>i);
 for(let i=900;i>0;i--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const j=seed%(i+1);[order[i],order[j]]=[order[j],order[i]];}
 for(const i of [...order,...order.slice().reverse(),...order.slice(0,50)])assert.deepEqual(seekPath(p,i/900),expected[i]);
 for(let i=0;i<901;i++){const forward=expected[i],back=seekPath(p,(900-i)/900,{reverse:true});pair(back.position,forward.position,1e-10);pair(back.tangent,forward.tangent.map(x=>-x),1e-10);}
});
test('arc length accuracy for an analytically integrable cubic',()=>{
 const primitive=u=>u*Math.sqrt(1+u*u)+Math.asinh(u);
 const exactLength=1.5*primitive(1);
 const integral=t=>.75*(primitive(1)-primitive(1-2*t));
 const path=preparePath([arch],{samplesPerSegment:512});
 close(path.length,exactLength,3e-6);
 for(let i=0;i<=1000;i++){
  const f=i/1000,at=seekPath(path,f);
  close(integral(at.t),f*exactLength,4e-6);
 }
});
