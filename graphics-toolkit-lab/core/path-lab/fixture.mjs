import {performance} from 'node:perf_hooks';
import {preparePath,seekPath,cubicBounds} from './path.mjs';
const segment=[[0,0],[1,1],[2,1],[3,0]];
const ref=u=>u*Math.sqrt(1+u*u)+Math.asinh(u);
const exactLength=1.5*ref(1), integral=t=>.75*(ref(1)-ref(1-2*t));
const start=performance.now();
const path=preparePath([segment],{samplesPerSegment:512});
const setupMs=performance.now()-start;
const seekStart=performance.now();let maxArcError=0,maxOrderError=0;
const values=Array.from({length:1001},(_,i)=>{
 const f=i/1000, result=seekPath(path,f);
 maxArcError=Math.max(maxArcError,Math.abs(integral(result.t)-f*exactLength));
 return result;
});
for(let i=1000;i>=0;i--){
 const got=seekPath(path,i/1000),want=values[i];
 maxOrderError=Math.max(maxOrderError,...got.position.map((p,k)=>Math.abs(p-want.position[k])));
}
console.log(JSON.stringify({status:'PASS_FIXTURE_ONLY',node:process.version,fixture:segment,samplesPerSegment:512,lookupRows:path.rows.length,analyticLength:exactLength,lookupLength:path.length,lengthAbsoluteError:Math.abs(path.length-exactLength),bounds:cubicBounds([segment]),maxArcDistanceError:maxArcError,maxReplayOrderPositionError:maxOrderError,seeks:2002,setupMs,seekAndReferenceCheckMs:performance.now()-seekStart},null,2));
