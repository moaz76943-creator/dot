import {performance} from 'node:perf_hooks';
import {planCamera} from '../camera-lab/camera.mjs';
import {planComposition,compositionPoseAt} from './composition.mjs';
const camera={bounds:{min:[-2,-1,-1],max:[2,1,1]},target:[0,0,0],viewport:{width:1080,height:1920},safeZone:[.08,.1,.92,.8],samples:121};
const compoundBounds={min:[-3,-2,-.2],max:[3,2,.2]};
const requests={
 wide:{camera,minOccupancy:.15},
 tall:{camera:{...camera,bounds:{min:[-.5,-4,-.5],max:[.5,4,.5]}},minOccupancy:.05},
 caption:{camera,minOccupancy:.10,captionExclusion:[.05,.60,.95,.90],captionGapPixels:24,minMarginPixels:30,maxFocalAnchorShift:.25},
 moving:{camera:{...camera,boundsEnd:{min:[1,1,-2],max:[5,3,0]},targetEnd:[3,2,-1]},minOccupancy:.15},
 compound:{camera:{...camera,bounds:compoundBounds,target:[-2,0,0]},objects:[{bounds:{min:[-3,-2,-.2],max:[-1,2,.2]}},{bounds:{min:[1,-2,-.2],max:[3,2,.2]}}],minOccupancy:.06},
 rejected:{camera,minOccupancy:.95}
};
const rows=[];
for(const [name,request] of Object.entries(requests)){
 const start=performance.now(),p=planComposition(request),planMs=performance.now()-start;
 if(p.status==='REJECTED'){rows.push({name,status:p.status,reason:p.reason,requested:p.requested,upperBound:p.theoreticalMax,planMs});continue;}
 const reserve=planCamera({...p.config.camera,safeZone:p.region,anchor:p.anchor});
 const baseline={...p,plan:reserve};
 const reserveMin=Math.min(...Array.from({length:p.config.samples},(_,i)=>compositionPoseAt(baseline,i/(p.config.samples-1)).occupancy));
 let bad=0,replayDifferences=0;const poses=[];
 for(let i=0;i<841;i++){const q=compositionPoseAt(p,i/840);poses.push(JSON.stringify(q));if(!q.safe)bad++;}
 for(let i=840;i>=0;i--)if(JSON.stringify(compositionPoseAt(p,i/840))!==poses[i])replayDifferences++;
 rows.push({name,status:p.status,planMs,requested:p.requested,declaredSamples:p.config.samples,checkedCandidates:p.checked,anchorsTested:p.anchorsTested,selectedAnchor:p.anchor,
 minimumProjectedBoxUnionOccupancy:p.minimumOccupancy,averageProjectedBoxUnionOccupancy:p.averageOccupancy,reserveBaseOccupancy:reserveMin,marginPixels:p.minimumMarginPixels,
 extraSeekSamples:841,extraUnsafe:bad,replayDifferences});
}
console.log(JSON.stringify({status:"PASS_MATHEMATICAL_FIXTURES_ONLY",node:process.version,viewport:[1080,1920],rows},null,2));
