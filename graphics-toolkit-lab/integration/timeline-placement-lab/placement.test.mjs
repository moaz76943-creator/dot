import test from 'node:test';
import assert from 'node:assert/strict';
import {compileTimeline,seekFrame} from './placement.mjs';

const label=(id,at)=>({kind:'label',id,at});
const frame=n=>({kind:'frame',frame:n});
const ref=(kind,id,offsetFrames=0)=>({kind,ref:id,offsetFrames});
const clip=(id,targets,property,at,durationFrames,from=0,to=1,staggerFrames=0,ease='linear')=>({
 kind:'clip',id,targets,property,at,durationFrames,staggerFrames,from,to,ease});
const plan=entries=>({totalFrames:90,entries});
const baseline=()=>plan([
 label('HOOK',frame(0)),
 clip('hook',['hero'],'opacity',ref('label','HOOK'),15),
 label('REVEAL',ref('after','hook')),
 clip('reveal',['hero'],'x',ref('label','REVEAL'),30,0,120),
 clip('stagger',['cardA','cardB','cardC'],'scale',ref('with','reveal',3),10,0,1,4),
 label('EXPLAIN',ref('after','stagger',2)),
 clip('explain',['hero'],'opacity',ref('label','EXPLAIN'),15,1,.75)
]);
const track=(rows,t,p)=>rows.find(x=>x.target===t&&x.property===p);
test('exact first 15 frames hook, reveal at frame 15, distinct stagger',()=>{
 const c=compileTimeline(baseline());assert.deepEqual(c.entries.find(x=>x.id==='hook'),{kind:'clip',id:'hook',startFrame:0,endFrame:15});
 for(let f=0;f<15;f++)assert.equal(track(seekFrame(c,f),'hero','opacity').activeClip,'hook');
 assert.equal(track(seekFrame(c,15),'hero','opacity').activeClip,null);
 assert.equal(track(seekFrame(c,15),'hero','x').activeClip,'reveal');
 assert.deepEqual(['cardA','cardB','cardC'].map(x=>c.tracks.find(t=>t.target===x).segments[0].startFrame),[18,22,26]);
});
test('stagger distinct target/property allowed; accidental shared writer rejected',()=>{
 const c=compileTimeline(baseline());assert.equal(c.tracks.length,5);
 const p=baseline();p.entries.push(clip('double',['cardB'],'scale',frame(24),9,0,1));
 assert.throws(()=>compileTimeline(p),/collision/);
 p.entries.pop();p.entries.push(clip('different',['cardB'],'rotation',frame(24),9,0,1));
 assert.equal(compileTimeline(p).tracks.length,6);
});
test('half-open adjacency allowed if same endpoint; no hidden jump',()=>{
 const p=plan([clip('a',['obj'],'x',frame(0),10,0,10),clip('b',['obj'],'x',ref('after','a'),10,10,20)]);
 const c=compileTimeline(p);
 assert.equal(seekFrame(c,9)[0].value,9);assert.equal(seekFrame(c,10)[0].value,10);
 assert.equal(seekFrame(c,20)[0].value,20);
 p.entries[1].from=8;assert.throws(()=>compileTimeline(p),/discontinuity/);
});
test('unknown, forward, circular reference fails without deferred resolution',()=>{
 for(const p of [
  plan([clip('a',['obj'],'x',ref('label','x'),3)]),
  plan([clip('a',['obj'],'x',ref('after','b'),3),clip('b',['obj'],'y',frame(1),3)]),
  plan([label('a',ref('label','b')),label('b',ref('label','a'))]),
 ])assert.throws(()=>compileTimeline(p),/unknown or forward/);
});
test('arbitrary frame seeks equivalent and frozen, bounds and forged compiled rejected',()=>{
 const c=compileTimeline(baseline()),seq=Array.from({length:c.totalFrames},(_,f)=>seekFrame(c,f));
 for(const f of [89,5,45,0,45,14,26,22,89,15,0])assert.deepEqual(seekFrame(c,f),seq[f]);
 for(let f=89;f>=0;f--)assert.deepEqual(seekFrame(c,f),seq[f]);
 assert.throws(()=>seekFrame(c,90));assert.throws(()=>seekFrame({},0));
 assert.ok(Object.isFrozen(c.tracks[0].segments[0]));assert.ok(Object.isFrozen(seq[0][0]));
});
test('invalid frames, duplicate IDs/targets, unsafe accessors and proxy',()=>{
 for(const p of [
   plan([clip('a',['obj'],'x',frame(89),2)]),
   plan([clip('a',['obj'],'x',frame(-1),3)]),
   plan([clip('a',['obj'],'x',frame(.5),3)]),
   plan([clip('a',['obj','obj'],'x',frame(0),3)]),
   plan([label('a',frame(0)),clip('a',['obj'],'x',frame(0),3)]),
   plan([clip('a',['obj'],'x',frame(0),3,NaN,1)]),
 ])assert.throws(()=>compileTimeline(p));
 let ran=false;const c=clip('a',['obj'],'x',frame(0),3);
 Object.defineProperty(c,'from',{get(){ran=true;return 0},enumerable:true});
 assert.throws(()=>compileTimeline(plan([c])));assert.equal(ran,false);
 const proxy=new Proxy({}, {get(){ran=true;throw Error('executed')}});
 assert.throws(()=>compileTimeline(plan([proxy])));assert.equal(ran,false);
});
test('relative offsets and group end use last stagger, no hidden current-time reference',()=>{
 const c=compileTimeline(baseline());
 const stagger=c.entries.find(x=>x.id==='stagger'),explain=c.entries.find(x=>x.id==='EXPLAIN');
 assert.equal(stagger.endFrame,36);assert.equal(explain.startFrame,38);
 assert.throws(()=>compileTimeline(plan([label('a',frame(0)),clip('a1',['obj'],'x',ref('label','a',-1),3)])));
});
