// Original bounded approximation of finite studio key: weighted directional samples.
// Pure parameter helper only; no renderer, vendor import, IO or automatic registration.
export const KEY_CENTER=Object.freeze([-4,5,5]);
export const KEY_INTENSITY=2.5;
const normalize=v=>{const n=Math.hypot(...v);return v.map(x=>x/n)};
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const finite=(x,lo,hi)=>typeof x==='number'&&Number.isFinite(x)&&x>=lo&&x<=hi;
function denseNumbers(a,min,max,lo,hi){
 if(!Array.isArray(a)||a.length<min||a.length>max)return false;
 for(let i=0;i<a.length;i++){const d=Object.getOwnPropertyDescriptor(a,String(i));if(!d||!Object.hasOwn(d,'value')||!finite(d.value,lo,hi))return false}
 return true;
}
export function finiteKeySamples(center,intensity,radius,shadowMapSize=512){
 if(!denseNumbers(center,3,3,-1e6,1e6)||Math.hypot(...center)<1e-6||
    !finite(intensity,0,1e4)||!finite(radius,0,1e6)||
    ![128,256,512,1024,2048].includes(shadowMapSize))throw Error('finite key parameters');
 const z=normalize(center),ref=Math.abs(z[1])>.999?[1,0,0]:[0,1,0];
 const u=normalize(cross(z,ref)),v=normalize(cross(z,u));
 const samples=[[0,0,.28],[1,0,.18],[-1,0,.18],[0,1,.18],[0,-1,.18]];
 return samples.map(([a,b,w])=>({position:center.map((x,i)=>x+radius*(a*u[i]+b*v[i])),
                                 intensity:intensity*w,shadowMapSize}));
}
export function broadKeySamples(){return finiteKeySamples(KEY_CENTER,KEY_INTENSITY,1.25,512)}
export const FOOTPRINTS=Object.freeze({rubber:Object.freeze({inner:.36,outer:.52}),
 steel:Object.freeze({inner:0,outer:.38}),cap:Object.freeze({inner:0,outer:.45})});
export function contactProfileOpacity(inner,outer,r,narrow=.052,broad=.145,narrowWeight=.20,broadWeight=.07){
 if(!finite(inner,0,1e6)||!finite(outer,inner,1e6)||!finite(r,0,1e6)||
    !finite(narrow,1e-6,1e6)||!finite(broad,narrow,1e6)||
    !finite(narrowWeight,0,1)||!finite(broadWeight,0,1)||narrowWeight+broadWeight>1)
    throw Error('contact profile');
 const d=Math.max(inner-r,r-outer,0);
 return narrowWeight*Math.exp(-d*d/(narrow*narrow))+broadWeight*Math.exp(-d*d/(broad*broad));
}
export function contactOpacity(id,r){
 if(typeof id!=='string'||!Object.hasOwn(FOOTPRINTS,id))throw Error('contact profile');
 const {inner,outer}=FOOTPRINTS[id];
 return contactProfileOpacity(inner,outer,r);
}
// Generic directed dark-to-light sampled profile, caller declares stable plateau endpoints.
export function penumbraWidth(samples,plateau=8){
 if(!Number.isInteger(plateau)||plateau<3||plateau>32||
    !denseNumbers(samples,2*plateau+4,256,0,255))throw Error('profile');
 const med=a=>{let b=[...a].sort((x,y)=>x-y);return b.length%2?b[(b.length-1)/2]:(b[b.length/2-1]+b[b.length/2])/2};
 const dark=samples.slice(0,plateau),lit=samples.slice(-plateau),lo=med(dark),hi=med(lit),contrast=hi-lo,spread=a=>Math.max(...a)-Math.min(...a);
 if(contrast<10||spread(dark)>3||spread(lit)>3)return{status:'UNKNOWN_PLATEAU',width:null};
 function crossAt(level){const crossings=[];for(let i=0;i<samples.length-1;i++)if(samples[i]<level&&samples[i+1]>=level){crossings.push(i+(level-samples[i])/(samples[i+1]-samples[i]));}return crossings.length===1?crossings[0]:null;}
 const p10=crossAt(lo+.1*contrast),p90=crossAt(lo+.9*contrast);if(p10===null||p90===null||p90<=p10)return{status:'UNKNOWN_EDGE',width:null};
 // Broad transition with a second shadow or multiple visible tiers is not automatically better.
 let maxStep=0,downStep=0;for(let i=Math.floor(p10);i<Math.ceil(p90);i++){maxStep=Math.max(maxStep,samples[i+1]-samples[i]);downStep=Math.max(downStep,samples[i]-samples[i+1]);}
 return{status:'PROFILE_MEASURED',width:p90-p10,contrast,lo,hi,p10,p90,maxStepFraction:maxStep/contrast,maxReverseStep:downStep};
}
