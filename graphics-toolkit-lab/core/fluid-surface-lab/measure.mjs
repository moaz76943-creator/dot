import {createSurface,createInletRipple} from './surface.mjs';import {performance} from 'node:perf_hooks';import {createHash} from 'node:crypto';
const rows=[];for(const cells of [32,64,96]){
 const s=createSurface(2,1.5,cells,cells,.25),w=createInletRipple(-.55,.12,2,27,.025,.30,1.1,.6);
 const hash=createHash('sha256'),times=[];let maxMeanError=0,maxNormalErr=0;
 for(let f=0;f<60;f++){
  const t=performance.now(),q=s.seek(f,30,.40+.001*f,.025,w);times.push(performance.now()-t);
  hash.update(new Uint8Array(q.positions.buffer));hash.update(new Uint8Array(q.normals.buffer));maxMeanError=Math.max(maxMeanError,Math.abs(q.meanError));
  for(let j=0;j<q.normals.length;j+=3)maxNormalErr=Math.max(maxNormalErr,Math.abs(1-Math.hypot(q.normals[j],q.normals[j+1],q.normals[j+2])));
 }
 times.sort((a,b)=>a-b);rows.push({...s.metadata,frames:60,totalMs:times.reduce((a,b)=>a+b,0),p50Ms:times[30],p95Ms:times[57],maxMs:times[59],maxMeanError,maxNormalErr,digest:hash.digest('hex')});
}
console.log(JSON.stringify({node:process.version,rows,rendered:false,notes:'CPU generation only, timings exclude WebGL upload, rendering, hashing, and diagnostic validation. Cold/warm combined; not a full-render estimate.'},null,2));
