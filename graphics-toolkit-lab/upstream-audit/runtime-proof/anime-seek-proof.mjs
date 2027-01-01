import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {performance} from 'node:perf_hooks';
import {frameTime,evaluateTrack,linear,seededRandom} from '../../core/src/timing.mjs';
const start=performance.now(), manifest=JSON.parse(readFileSync(new URL('../code/CODE-MANIFEST.json',import.meta.url)));
const entry=manifest.tools.find(t=>t.name==='anime');
assert(entry && entry.commit==='271ec6787976305647d63cb4d406a8b3ca4fe447');
const sha=b=>createHash('sha256').update(b).digest('hex');
for(const f of entry.files) assert.equal(sha(readFileSync(new URL('../code/anime/'+f.path,import.meta.url))),f.sha256,'source integrity');
const {engine}=await import('../code/anime/src/engine/index.js');
const {createTimeline}=await import('../code/anime/src/timeline/index.js');
engine.pause(); engine.useDefaultMainLoop=false; engine.timeUnit='ms';
let calls=0;
const results=[];
function clockCase(length,fps) {
 const target={x:0,y:0};
const timeline=createTimeline({autoplay:false,onUpdate:()=>calls++});
 const moveStart=.2*length,moveEnd=.8*length, yStart=.05*length,yEnd=.45*length;
 timeline.add(target,{x:[0,100],duration:(moveEnd-moveStart)*1000,ease:'linear'},moveStart*1000);
 timeline.add(target,{y:[0,20],duration:(yEnd-yStart)*1000,ease:'linear'},yStart*1000);
 // The tail hold is part of our requested composition; the renderer clamps seeks to duration.
 const keyX=[{at:moveStart,value:0},{at:moveEnd,value:100,ease:linear}];
 const keyY=[{at:yStart,value:0},{at:yEnd,value:20,ease:linear}];
 const frameCount=Math.floor(length*fps), expected=new Map(), elapsed=performance.now();
 let maxError=0,maxReplay=0,samples=0;
 const record=(frame,first)=>{
  const time=frameTime(frame,fps);
  timeline.seek(time*1000,1);
  const got=[target.x,target.y], want=[evaluateTrack(time,keyX),evaluateTrack(time,keyY)];
  for(let i=0;i<2;i++){
   assert(Number.isFinite(got[i]));
   maxError=Math.max(maxError,Math.abs(got[i]-want[i]));
  }
  if(first)expected.set(frame,got);
  else for(let i=0;i<2;i++)maxReplay=Math.max(maxReplay,Math.abs(expected.get(frame)[i]-got[i]));
  samples++;
  return {frame,time,values:got,reference:want};
 };
 for(let f=0;f<=frameCount;f++)record(f,true);
 for(let f=frameCount;f>=0;f--)record(f,false);
 let rng=seededRandom(7181), shuffled=Array.from({length:frameCount+1},(_,i)=>i);
 for(let i=shuffled.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[shuffled[i],shuffled[j]]=[shuffled[j],shuffled[i]]}
 for(const f of shuffled)record(f,false);
 for(let j=0;j<10;j++)record(Math.floor(frameCount/2),false);
 const anchors=[0,Math.floor(frameCount/10),Math.floor(frameCount/2),Math.floor(frameCount*.9),frameCount].map(f=>record(f,false));
 assert(maxError<=.002,JSON.stringify({length,fps,maxError,anchors}));
 assert(maxReplay<=1e-10,JSON.stringify({length,fps,maxReplay,anchors}));
 assert.deepEqual(anchors[0].values,[0,0]); assert.deepEqual(anchors.at(-1).values,[100,20]);
 timeline.cancel();
 return {lengthSeconds:length,fps,frameCountInclusive:frameCount+1,samples,maxAbsoluteValueError:maxError,maxReplayOrderError:maxReplay,elapsedMs:performance.now()-elapsed,anchors};
}
for(const length of [2,8,30])for(const fps of [24,30,60])results.push(clockCase(length,fps));
const loops=[];
for(const alternate of [false,true]) {
 const target={x:0};
 const timeline=createTimeline({autoplay:false,loop:2,alternate,onUpdate:()=>calls++});
 timeline.add(target,{x:[0,1],duration:1000,ease:'linear'},0);
 assert.equal(timeline.duration,3000); assert.equal(timeline.iterationCount,3);
 let maxError=0,maxReplay=0; const map=new Map();
 for(const order of [Array.from({length:301},(_,i)=>i),Array.from({length:301},(_,i)=>300-i)]) {
  for(const i of order) {
   const t=i*10,phase=t===3000?1:(t%1000)/1000;
   const want=alternate&&Math.floor(t/1000)%2&&t<3000?1-phase:phase;
   timeline.seek(t,1);
   maxError=Math.max(maxError,Math.abs(want-target.x));
   if(map.has(i))maxReplay=Math.max(maxReplay,Math.abs(map.get(i)-target.x));else map.set(i,target.x);
  }
 }
 assert(maxError<=.002);assert(maxReplay<=1e-10);
 loops.push({alternate,totalDurationMs:timeline.duration,iterations:timeline.iterationCount,samples:602,maxError,maxReplay});
 timeline.cancel();
}
assert.equal(calls,0,'muted seek called onUpdate');
engine.pause();
console.log(JSON.stringify({status:'PASS',scope:'plain-object absolute-time seek only; no visual rendering or audio',commit:entry.commit,sourceFilesVerified:entry.files.length,node:process.version,defaultLoop:engine.useDefaultMainLoop,callbackCalls:calls,wallMs:performance.now()-start,totalSeekSamples:results.reduce((a,b)=>a+b.samples,0)+loops.reduce((a,b)=>a+b.samples,0),loopCases:loops,maxValueError:Math.max(...results.map(r=>r.maxAbsoluteValueError)),maxReplayOrderError:Math.max(...results.map(r=>r.maxReplayOrderError)),cases:results},null,2));
