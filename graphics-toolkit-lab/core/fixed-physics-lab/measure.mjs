import {performance} from 'node:perf_hooks';import {createHash} from 'node:crypto';import {constructTimeline} from './physics.mjs';import {seededRandom} from '../src/timing.mjs';
const rng=seededRandom(482),disks=Array.from({length:8},(_,i)=>({id:'d'+i,x:.8+i*.9,y:1+rng()*3,vx:(rng()-.5)*.4,vy:0,radius:.24,mass:1}));
const cfg={width:8,height:6,fps:30,frames:840,gravity:2.5,restitution:.45,disks};
const start=performance.now(),t=constructTimeline(cfg),precomputeMs=performance.now()-start;
const a=performance.now(),rows=Array.from({length:cfg.frames},(_,i)=>t.seek(i)),sequentialSeekMs=performance.now()-a;
const b=performance.now(),ordered=Array.from({length:840},(_,i)=>(i*839+317)%840);let identical=true;for(const i of ordered){if(JSON.stringify(t.seek(i))!==JSON.stringify(rows[i]))identical=false}const reverseCheckMs=performance.now()-b;
const digest=createHash('sha256').update(JSON.stringify(rows)).digest('hex');
console.log(JSON.stringify({node:process.version,fixtureSeed:482,metadata:t.metadata,precomputeMs,sequentialSeekMs,reverseCheckMs,seekCount:ordered.length,identical,digest,rendered:false,upstreamRuntime:false},null,2));
