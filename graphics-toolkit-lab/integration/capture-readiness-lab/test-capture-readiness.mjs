import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createCaptureGuard} from './capture-readiness.mjs';

function page(overrides={}) {
 const x={state:{ready:true,frame:0,revision:0},errors:[],captures:0,seeks:[],reads:0,
   async evaluate(expr){assert.match(expr,/SCENE_READY/);assert.match(expr,/DOT_CAPTURE_STATE/);this.reads++;return {...this.state};},
   async seek(t){this.seeks.push(Math.round(t*30));this.state={ready:true,frame:Math.round(t*30),revision:this.state.revision+1};},
   async capture(){this.captures++;return Buffer.from('synthetic');},...overrides};
 return x;
}
const guard=(p,extra={})=>createCaptureGuard(p,{totalFrames:60,timeoutMs:250,pollMs:2,...extra});
test('async scene initialization waits before any seek; exact requested state accepted',async()=>{
 const p=page({state:{ready:false,frame:null,revision:null}});
 const timer=setTimeout(()=>{p.state={ready:true,frame:0,revision:0};},15);
 try {const r=await guard(p).captureFrame(15);assert.deepEqual(p.seeks,[15]);assert.equal(r.receipt.frame,15);assert.equal(p.captures,1);assert.ok(p.reads>=4);}
 finally{clearTimeout(timer);}
});
test('actual f15→f0 mismatch reproduced; zero screenshots and lease discarded',async()=>{
 const p=page({async seek(t){this.seeks.push(Math.round(t*30));}});
 const g=guard(p);await assert.rejects(g.captureFrame(15),/REQUESTED_FRAME_NOT_READY/);
 assert.equal(p.captures,0);await assert.rejects(g.captureFrame(59),/PAGE_POISONED/);
});
test('same frame repeated must commit fresh revision',async()=>{
 const p=page();const g=guard(p);
 const a=await g.captureFrame(5),b=await g.captureFrame(5);assert.equal(b.receipt.revision,a.receipt.revision+1);
});
test('same frame stale commit is rejected before screenshot',async()=>{
 const p=page({async seek(){}});await assert.rejects(guard(p).captureFrame(0),/FRESH_COMMIT_MISSING/);assert.equal(p.captures,0);
});
test('out-of-order explicit frame state works, no wallclock',async()=>{
 const p=page(),g=guard(p);
 for (const i of [59,15,0,20]) assert.equal((await g.captureFrame(i)).receipt.frame,i);
 assert.deepEqual(p.seeks,[59,15,0,20]);
});
test('revision drifts during screenshot including same-frame ABA',async()=>{
 const p=page({async capture(){this.captures++;this.state.revision+=2;return Buffer.from('wrong');}});
 const g=guard(p);await assert.rejects(g.captureFrame(15),/CAPTURE_STATE_DRIFT/);assert.equal(p.captures,1);
 await assert.rejects(g.captureFrame(59),/PAGE_POISONED/);
});
test('frame changes during screenshot',async()=>{
 const p=page({async capture(){this.state.frame=59;return Buffer.from('wrong');}});
 await assert.rejects(guard(p).captureFrame(15),/CAPTURE_STATE_DRIFT/);
});
test('scene readiness lost after seek',async()=>{
 const p=page({async seek(){this.state.ready=false;}});await assert.rejects(guard(p).captureFrame(15),/REQUESTED_FRAME_NOT_READY/);
 assert.equal(p.captures,0);
});
test('scene never ready times out without seek/capture',async()=>{
 const p=page({state:{ready:false,frame:null,revision:null}});await assert.rejects(guard(p,{timeoutMs:25}).captureFrame(15),/TIMEOUT_READY/);
 assert.equal(p.seeks.length,0);assert.equal(p.captures,0);
});
test('hung seek consumes shared bounded timeout and requires discard',async()=>{
 const p=page({async seek(){return new Promise(()=>{});}}),g=guard(p,{timeoutMs:20});
 await assert.rejects(g.captureFrame(15),/TIMEOUT_SEEK/);assert.equal(p.captures,0);await assert.rejects(g.captureFrame(15),/PAGE_POISONED/);
});
test('hung screenshot no output and no retry',async()=>{
 const p=page({async capture(){return new Promise(()=>{});}}),g=guard(p,{timeoutMs:20});
 await assert.rejects(g.captureFrame(15),/TIMEOUT_CAPTURE/);await assert.rejects(g.captureFrame(15),/PAGE_POISONED/);
});
test('invalid/legacy missing states reject before capture',async()=>{
 for (const state of [null,{ready:true,frame:0},{ready:true,frame:NaN,revision:0},{ready:true,frame:0,revision:-1},{ready:1,frame:0,revision:0}]) {
  const p=page({async evaluate(){return state;}});await assert.rejects(guard(p).captureFrame(15),/STATE_INVALID/);assert.equal(p.captures,0);
 }
});
test('state accessor and proxy not invoked',async()=>{
 let effects=0;
 const raw={get ready(){effects++;return true;},frame:0,revision:0};
 for(const state of [raw,new Proxy(raw,{getPrototypeOf(){effects++;return Object.prototype;}})]){
  const p=page({async evaluate(){return state;}});await assert.rejects(guard(p).captureFrame(15),/STATE_INVALID/);
 }
 assert.equal(effects,0);
});
test('independent caller cannot acquire twice or execute concurrently',async()=>{
 const p=page(),g=guard(p);assert.throws(()=>guard(p),/ALREADY_OWNED/);
 const first=g.captureFrame(15);await assert.rejects(g.captureFrame(59),/CONCURRENT/);await assert.rejects(first,/POISONED/);
 assert.equal(p.captures,0);
});
test('page errors and invalid frame fail without screenshot',async()=>{
 const p=page({errors:['scene failure']}),g=guard(p);
 await assert.rejects(g.captureFrame(60),/FRAME_INVALID/);await assert.rejects(g.captureFrame(15),/PAGE_ERRORS/);assert.equal(p.captures,0);
});
