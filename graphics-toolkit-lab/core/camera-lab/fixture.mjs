import {performance} from 'node:perf_hooks';
import {planCamera,poseAt} from './camera.mjs';
const request={bounds:{min:[-3,-.8,-1],max:[3,.8,1]},boundsEnd:{min:[-1,0,-1],max:[5,1.6,1]},target:[0,0,0],targetEnd:[2,.8,0],
 viewport:{width:1080,height:1920},safeZone:[.09,.10,.91,.76],anchor:[.43,.36],motion:{yaw:[-48,48],pitch:[-8,15],dolly:[1.3,.92]},samples:841};
const a=performance.now(),plan=planCamera(request),planningMs=performance.now()-a;
if(!plan.ok)throw new Error(plan.reason);
let minMargin=Infinity,minDepth=Infinity,maxDepth=0,unsafe=0,replayMismatch=0;
const first=performance.now(), poses=[];
for(let i=0;i<request.samples;i++){
 const p=poseAt(plan,i/(request.samples-1));poses.push(JSON.stringify(p));
 minMargin=Math.min(minMargin,p.minScreenMargin);
 for(const c of p.projectedCorners){minDepth=Math.min(minDepth,c.depth);maxDepth=Math.max(maxDepth,c.depth);}
 if(!p.safe)unsafe++;
}
for(let i=request.samples-1;i>=0;i--){const p=poseAt(plan,i/(request.samples-1));if(JSON.stringify(p)!==poses[i])replayMismatch++;}
if(unsafe||replayMismatch)throw new Error("Fixture failed");
console.log(JSON.stringify({status:"PASS_PROJECTION_FIXTURE_ONLY",node:process.version,request,planStatus:plan.status,baseDistance:plan.base,planningMs,
  posePassMs:performance.now()-first,declaredSamples:request.samples,cornersPerSample:8,posesEvaluated:request.samples*2,minimumScreenMargin:minMargin,minimumConservativePixelMargin:minMargin*Math.min(request.viewport.width,request.viewport.height),minDepth,maxDepth,unsafe,replayMismatch},null,2));
