import {preparePath,seekPath} from '../path-lab/path.mjs';
import {clamp,progress,easeOutCubic,linear} from '../src/timing.mjs';
export const FLOW=preparePath([
 [[-.85,.88],[-.85,.40],[-.48,.18],[-.10,.18]],
 [[-.10,.18],[.50,.18],[.84,-.35],[.85,-.87]]
],{samplesPerSegment:48});
const START=.06,ARRIVAL=1.36;
export function flowState(t){
 if(!Number.isFinite(t))throw new RangeError('finite time required');
 const time=clamp(t,0,2),fraction=progress(time,START,ARRIVAL,linear),p=seekPath(FLOW,fraction);
 const activated=progress(time,ARRIVAL,1.72,easeOutCubic);
 return Object.freeze({time,fraction,position:p.position,tangent:p.tangent,distance:p.distance,activation:activated,driveAngle:Math.max(0,time-ARRIVAL)*5.7});
}
export function revealPoints(s){
 if(!Number.isFinite(s?.fraction)||!Array.isArray(s.position))throw new TypeError('flow state required');
 // Immutable LUT: no topology generation or re-sampling cubic during animation.
 const full=FLOW.rows.filter(r=>r.s<s.distance).map(r=>r.p);
 if(!full.length)full.push(FLOW.rows[0].p);
 full.push(s.position);
 return full;
}
export function strokePath(s,project){
 if(typeof project!=='function')throw new TypeError('projection function required');
 return revealPoints(s).map((p,i)=>{
 const q=project(p);if(!Array.isArray(q)||q.length!==2||!q.every(Number.isFinite))throw new RangeError('invalid projected point');
 return (i===0?'M':'L')+q.map(v=>v.toFixed(2)).join(',');
 }).join(' ');
}
