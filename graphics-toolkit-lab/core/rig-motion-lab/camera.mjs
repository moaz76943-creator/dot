import {T} from '../src/studio.mjs';import {planCamera,poseAt} from '../camera-lab/camera.mjs';import {applyPlannedPose} from '../camera-visual-lab/adapter.mjs';import {smoother} from '../src/timing.mjs';
// Sample actual articulated hierarchy including load throughout motion, before camera rendering.
export function planRigCamera(rig){
 const bounds=new T.Box3();
 for(let i=0;i<=60;i++){rig.seek(i/30);bounds.union(new T.Box3().setFromObject(rig.group))}
 const plan=planCamera({bounds:{min:bounds.min.toArray(),max:bounds.max.toArray()},target:[0,.75,.2],viewport:{width:1080,height:1920},safeZone:[.07,.07,.93,.90],anchor:[.5,.48],fovY:52,near:.05,far:80,maxDistance:25,motion:{yaw:[-8,7],pitch:[13,17],dolly:[1.03,1]},samples:61,allowFallback:false});
 if(plan.status!=='PLANNED')throw new Error('rig camera planning rejected');return plan;
}
export function rigCameraAt(camera,t,plan){applyPlannedPose(camera,poseAt(plan,smoother(t/2)))}
export function verifyRigCamera(rig,plan){
 const camera=new T.PerspectiveCamera(),v=new T.Vector3(),x={minX:Infinity,maxX:-Infinity,minY:Infinity,maxY:-Infinity};
 for(let i=0;i<=60;i++){
  rig.seek(i/30);rigCameraAt(camera,i/30,plan);
  rig.group.traverse(o=>{if(!o.isMesh)return;const p=o.geometry.attributes.position;
   for(let j=0;j<p.count;j++){v.fromBufferAttribute(p,j).applyMatrix4(o.matrixWorld).project(camera);
    x.minX=Math.min(x.minX,v.x);x.maxX=Math.max(x.maxX,v.x);x.minY=Math.min(x.minY,v.y);x.maxY=Math.max(x.maxY,v.y)}
  });
 }
 return {...x,pass:x.minX>=-.86&&x.maxX<=.86&&x.minY>=-.8&&x.maxY<=.86};
}
