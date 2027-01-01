import {clamp,smoother} from '../src/timing.mjs';
export const SPEC=Object.freeze({upper:.92,fore:.79,shoulderY:.43,toolOffset:.18,payloadHeight:.16});
export const JOINTS=Object.freeze({baseYaw:Object.freeze([-2.9,-.25]),shoulder:Object.freeze([-.25,1.65]),elbow:Object.freeze([-2.5,-.25]),wrist:Object.freeze([-1.6,1.6])});
const freezePose=(p)=>Object.freeze({...p});
const P={
 hover:freezePose({yaw:-2.55,x:1.28,y:.28}),
 pick:freezePose({yaw:-2.55,x:1.28,y:.09}),
 raised:freezePose({yaw:-2.55,x:1.02,y:.85}),
 turned:freezePose({yaw:-.51,x:1.02,y:.85}),
 place:freezePose({yaw:-.51,x:1.28,y:.34}),
 retreat:freezePose({yaw:-.51,x:1.28,y:.54})
};
export const CLIPS=Object.freeze({
 idle:Object.freeze({from:P.hover,to:P.hover}),
 approach:Object.freeze({from:P.hover,to:P.pick}),
 lift:Object.freeze({from:P.pick,to:P.raised}),
 turn:Object.freeze({from:P.raised,to:P.turned}),
 reveal:Object.freeze({from:P.turned,to:P.place}),
 retreat:Object.freeze({from:P.place,to:P.retreat})
});
const TIMELINE=Object.freeze([['idle',0,.13],['approach',.13,.30],['lift',.30,.72],['turn',.72,1.34],['reveal',1.34,1.78],['retreat',1.78,2]].map(Object.freeze));
export function limitPose(p){
 for(const [k,[lo,hi]]of Object.entries(JOINTS))if(!Number.isFinite(p[k])||p[k]<lo-1e-9||p[k]>hi+1e-9)throw new RangeError('joint outside limit: '+k);
 return Object.freeze({...p});
}
export function solveIK({yaw,x,y}){
 if(![yaw,x,y].every(Number.isFinite))throw new RangeError('finite IK target required');
 const {upper:a,fore:b}=SPEC,d2=x*x+y*y,c=(d2-a*a-b*b)/(2*a*b);
 if(c<-1||c>1)throw new RangeError('unreachable target');
 const e=-Math.acos(clamp(c,-1,1)),s=Math.atan2(y,x)-Math.atan2(b*Math.sin(e),a+b*Math.cos(e));
 return limitPose({baseYaw:yaw,shoulder:s,elbow:e,wrist:-s-e});
}
export function poseForClip(name,fraction){
 if(!Object.hasOwn(CLIPS,name)||!Number.isFinite(fraction))throw new RangeError('invalid clip/fraction');
 const {from,to}=CLIPS[name],p=smoother(clamp(fraction)),target={};
 for(const k of ['yaw','x','y'])target[k]=from[k]+(to[k]-from[k])*p;
 return Object.freeze({clip:name,target:Object.freeze(target),joints:solveIK(target)});
}
export function worldWrist(joints){
 const {upper:a,fore:b,shoulderY}=SPEC,{baseYaw:q,shoulder:s,elbow:e}=joints;
 const x=a*Math.cos(s)+b*Math.cos(s+e),y=shoulderY+a*Math.sin(s)+b*Math.sin(s+e);
 return [Math.cos(q)*x,y,-Math.sin(q)*x];
}
function payloadAttached(joints){
 const [x,y,z]=worldWrist(joints);return [x,y-SPEC.toolOffset-SPEC.payloadHeight/2,z];
}
export const DOCKS=Object.freeze({source:Object.freeze(payloadAttached(solveIK(P.pick))),destination:Object.freeze(payloadAttached(solveIK(P.place)))});
export function rigState(t){
 if(!Number.isFinite(t))throw new RangeError('finite time required');
 const time=clamp(t,0,2),[name,start,end]=TIMELINE.find(([,a,b])=>time>=a&&time<b)??TIMELINE.at(-1),p=poseForClip(name,(time-start)/(end-start));
 const held=time>=.30&&time<1.78,position=held?payloadAttached(p.joints):time<.30?DOCKS.source:DOCKS.destination;
 return Object.freeze({...p,time,held,position:Object.freeze([...position])});
}
