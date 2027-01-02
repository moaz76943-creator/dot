import test from 'node:test';import assert from 'node:assert/strict';
import {profile,compile,gridAxes} from './deform.mjs';
const near=(a,b,tol=1e-8)=>assert.ok(Math.abs(a-b)<=tol,`${a} != ${b}`);
const cfg=()=>({width:370,height:490,bands:[{y0:40,y1:200,endScale:.55,ripple:.035,phase:.2},{y0:220,y1:450,endScale:.3,ripple:-.06,phase:-1}],rigid:[{y0:100,y1:130}],keyframes:[{time:0,progress:0},{time:.7,progress:1},{time:1.4,progress:1},{time:2,progress:0}]});

test('reject malformed dimensions, overlap, close boundaries, invalid compression, ripple, keys and null',()=>{
 for(const edit of [c=>c.width=NaN,c=>c.height=0,c=>c.bands[0].y1=500,c=>c.bands[1].y0=190,c=>c.bands[0].endScale=0,c=>c.bands[0].endScale=1.1,c=>c.bands[0].ripple=.12,c=>c.bands[0].ripple=null,c=>c.rigid=null,c=>c.rigid.push({y0:120,y1:140}),c=>c.rigid[0].y0=40+1e-8,c=>c.keyframes[0].progress=.2,c=>c.keyframes[2].time=.7,c=>c.keyframes[2].progress=1.01,c=>c.bands[0].command='none']){const c=cfg();edit(c);assert.throws(()=>profile(c),RangeError)}
 assert.throws(()=>compile({},0),RangeError);assert.throws(()=>gridAxes({},1,1),RangeError);
});
test('exact identity at zero start and return; exact bottom anchoring, fixed width and top translation',()=>{
 const p=profile(cfg());for(const t of [0,2])for(const x of [0,110.3,370])for(const y of [0,31.4,100,130,290,449,490])assert.deepEqual(compile(p,t).mapPoint(x,y),[x,y]);
 const f=compile(p,1);for(const x of [0,45,370]){for(const y of [450,460,489,490])assert.deepEqual(f.mapPoint(x,y),[x,y]);for(const y of [0,5.5,39.99,40]){const q=f.mapPoint(x,y);assert.equal(q[0],x);near(q[1]-y,f.topShift);}}near(f.topShift,130*.45+230*.7);near(f.mappedHeight,490-f.topShift);assert.equal(f.mapPoint(0,0)[1],f.topShift);
});
test('protected rigid insert crossing a compressible band and uncompressed gap are exact translations',()=>{
 const p=profile(cfg()),f=compile(p,.7);for(const [a,b] of [[100,130],[200,220]]){const da=f.mapPoint(0,a)[1]-a;for(const x of [0,190,370])for(const y of [a,a+(b-a)*.37,b]){near(f.mapPoint(x,y)[1]-y,da);if(y>a&&y<b)assert.deepEqual(f.jacobian(x,y),{dx_dx:1,dx_dy:0,dy_dx:0,dy_dy:1,det:1})}};
 const c=cfg();c.rigid=[{y0:180,y1:250}];const g=compile(profile(c),.7);for(const x of [0,370])near(g.mapPoint(x,250)[1]-g.mapPoint(x,180)[1],70);
});
test('all shared boundaries are exact endpoints and continuous regardless of ripple',()=>{
 const p=profile(cfg());for(const t of [.1,.4,.7,1.6]){const f=compile(p,t);for(const x of [0,31,181,369,370])for(let i=1;i+1<p.cuts.length;i++){const y=p.cuts[i],a=f.mapPoint(x,y),b=f.mapPoint(370-x,y);assert.equal(a[1],b[1]);near(a[1],f.rows[i-1].out1);near(a[1],f.rows[i].out0);assert.equal(f.inverseY(x,a[1]),y);assert.ok(f.mapPoint(x,y+1e-5)[1]>a[1]&&f.mapPoint(x,y-1e-5)[1]<a[1]);}}});
test('positive analytic Jacobian and numerical derivative over variable examples; roundtrip inverse',()=>{
 const examples=[cfg(),{width:16.7,height:19.6,bands:[{y0:0,y1:4.3,endScale:.05,ripple:.12},{y0:5,y1:19.6,endScale:.82,ripple:-.021}],rigid:[{y0:6.1,y1:10.2}],keyframes:[{time:0,progress:0},{time:1,progress:1}]},{width:987.5,height:1300.7,bands:[{y0:1.2,y1:1190,endScale:.73,ripple:.03}],keyframes:[{time:0,progress:0},{time:1,progress:1}]}];
 for(const example of examples){const p=profile(example);for(const t of [0,.31,.7,1]){const f=compile(p,t);assert.ok(f.minJacobianBound>0);for(const x of [0,p.width*.31,p.width]){let prev=-Infinity;for(let i=0;i<=88;i++){const y=p.height*i/88,v=f.mapPoint(x,y);assert.equal(v[0],x);assert.ok(v[1]>prev);prev=v[1];near(f.inverseY(x,v[1]),y,1e-8);assert.ok(f.jacobian(x,y).det>=f.minJacobianBound-1e-10);}for(const r of f.rows){const y=(r.y0+r.y1)/2,h=1e-5;const fd=(f.mapPoint(x,y+h)[1]-f.mapPoint(x,y-h)[1])/(2*h);near(fd,f.jacobian(x,y).det,2e-7);}}}}
});
test('nonovershooting keyframe hold and return; increasing compression progress does not move points upward',()=>{
 const p=profile(cfg());for(const x of [0,55,170,370])for(let i=0;i<=40;i++){const y=p.height*i/40;let prev=-Infinity;for(let j=0;j<=100;j++){const f=compile(p,.7*j/100),v=f.mapPoint(x,y)[1];assert.ok(f.progress>=0&&f.progress<=1);assert.ok(v>=prev-1e-10);prev=v;}let old=Infinity;for(let j=0;j<=100;j++){const f=compile(p,1.4+.6*j/100),v=f.mapPoint(x,y)[1];assert.ok(v<=old+1e-10);old=v;}}
 assert.equal(compile(p,.7).progress,1);assert.equal(compile(p,1.2).progress,1);
});
test('batched grid exact endpoints and agreement, all tessellated triangles never fold',()=>{
 const p=profile(cfg()),{xs,ys}=gridAxes(p,19,17),n=xs.length;assert.ok(p.cuts.every(y=>ys.includes(y)));const out=new Float64Array(xs.length*ys.length*2);
 for(let f=0;f<=60;f++){const s=compile(p,2*f/60);assert.equal(s.mapGrid(xs,ys,out),out);for(let j=0;j<ys.length;j++)for(let i=0;i<n;i++){const idx=2*(j*n+i);const q=s.mapPoint(xs[i],ys[j]);assert.equal(out[idx],q[0]);near(out[idx+1],q[1],1e-10);if(j+1<ys.length&&i+1<n){const dx=out[idx+2]-out[idx],dy1=out[idx+2*n+1]-out[idx+1],dy2=out[idx+2*n+3]-out[idx+3];assert.ok(dx*dy1>0&&dx*dy2>0);}}}
});
test('reject query outside source/mapped bounds, invalid time and malformed or oversized grid',()=>{
 const p=profile(cfg()),f=compile(p,1);for(const [x,y] of [[-1,0],[0,-1],[371,20],[0,491],[NaN,4]])assert.throws(()=>f.mapPoint(x,y),RangeError);
 assert.throws(()=>f.inverseY(0,f.topShift-1),RangeError);assert.throws(()=>f.inverseY(0,491),RangeError);assert.throws(()=>compile(p,2.01),RangeError);
 assert.throws(()=>f.mapGrid([0,10,9,370],[0,490]),RangeError);assert.throws(()=>f.mapGrid([0,1e-9,370],[0,490]),RangeError);assert.throws(()=>f.mapGrid([0,370],[0,490],new Float32Array(8)),RangeError);assert.throws(()=>gridAxes(p,.01,.01),RangeError);const c=cfg();c.bands[0].y0=40+1e-6;const q=profile(c),g=gridAxes(q,10,10);assert.ok(g.ys.includes(40+1e-6));assert.ok(!g.ys.includes(40));
});
test('empty compression profile remains identity through all envelope keyframes',()=>{const p=profile({width:2.5,height:3.7,bands:[],keyframes:[{time:0,progress:0},{time:1,progress:1}]});for(const t of [0,.5,1])for(const y of [0,.1,3.7])assert.deepEqual(compile(p,t).mapPoint(1,y),[1,y]);});

test('sparse or inherited/accessor elements fail closed without invoking getters',()=>{
 for(const field of ['bands','rigid','keyframes']){const c=cfg();c[field].length+=1;assert.throws(()=>profile(c),RangeError,field);}
 const c=cfg();const hole=[c.bands[0],,c.bands[1]];Object.setPrototypeOf(hole,Object.assign(Object.create(Array.prototype),{1:{y0:201,y1:219,endScale:.7}}));c.bands=hole;assert.throws(()=>profile(c),RangeError);
 const p=profile(cfg()),f=compile(p,.7);assert.throws(()=>f.mapGrid([0,,370],[0,490]),RangeError);assert.throws(()=>f.mapGrid([0,370],[0,,490]),RangeError);
 let calls=0;const axis=[0,120,370];Object.defineProperty(axis,1,{get(){calls++;return 120;}});assert.throws(()=>f.mapGrid(axis,[0,490]),RangeError);
 const k=cfg();Object.defineProperty(k.keyframes,1,{get(){calls++;return {time:.7,progress:1};}});assert.throws(()=>profile(k),RangeError);assert.equal(calls,0);
});
