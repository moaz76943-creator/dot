import {T} from '../src/studio.mjs';import {smoother} from '../src/timing.mjs';import {productGeometry} from './products.mjs';
import {planCamera,poseAt} from '../camera-lab/camera.mjs';import {applyPlannedPose} from '../camera-visual-lab/adapter.mjs';
// Geometry-only deterministic projection preflight. It does not certify visual composition/aesthetics.
export function framingBounds({fov=48,targetX=-.08,frames=61,margin=.10}={}){
 if(!Number.isFinite(fov)||fov<=0||fov>=90||!Number.isFinite(targetX)||!Number.isInteger(frames)||frames<2||frames>120||!Number.isFinite(margin)||margin<0||margin>=1)throw new RangeError('invalid projection budget');
 const g=productGeometry(),entries=[[g.bearing,new T.Vector3(-.72,0,.4)],[g.cup,new T.Vector3(.56,0,-.2)]],camera=new T.PerspectiveCamera(fov,9/16,.05,80),v=new T.Vector3();
 const bounds={minX:Infinity,maxX:-Infinity,minY:Infinity,maxY:-Infinity};
 for(let i=0;i<frames;i++){
  const p=smoother(i/(frames-1));camera.position.set(2.05-.37*p,2+.12*p,5.1-.2*p);camera.lookAt(targetX,.63,0);camera.updateMatrixWorld(true);
  for(const [geo,offset]of entries){const a=geo.attributes.position;for(let j=0;j<a.count;j++){v.fromBufferAttribute(a,j).add(offset).project(camera);
   bounds.minX=Math.min(bounds.minX,v.x);bounds.maxX=Math.max(bounds.maxX,v.x);bounds.minY=Math.min(bounds.minY,v.y);bounds.maxY=Math.max(bounds.maxY,v.y)}}
 }
 g.bearing.dispose();g.cup.dispose();
 const edge=1-margin;
 return {fov,targetX,frames,margin,...bounds,pass:bounds.minX>=-edge&&bounds.maxX<=edge&&bounds.minY>=-edge&&bounds.maxY<=edge};
}

// Reuse shared camera planner and verified Three adapter, rather than implementing a second planner.
export function materialCameraPlan(){
 const g=productGeometry(),entries=[[g.bearing,new T.Vector3(-.72,0,.4)],[g.cup,new T.Vector3(.56,0,-.2)]],bounds=new T.Box3();
 for(const [geo,offset]of entries){geo.computeBoundingBox();const b=geo.boundingBox.clone().translate(offset);bounds.union(b);geo.dispose()}
 return planCamera({bounds:{min:bounds.min.toArray(),max:bounds.max.toArray()},target:[-.2,.63,0],viewport:{width:1080,height:1920},safeZone:[.05,.05,.95,.95],anchor:[.5,.5],fovY:56,near:.05,far:80,maxDistance:20,motion:{yaw:[24,19],pitch:[14,16],dolly:[1.04,1]},samples:61,allowFallback:false});
}
export function applyMaterialPose(camera,t,plan=materialCameraPlan()){applyPlannedPose(camera,poseAt(plan,smoother(t/2)))}
export function verifyMaterialPlan(plan=materialCameraPlan()){
 if(plan.status!=='PLANNED')return {pass:false,reason:plan.reason};
 const g=productGeometry(),entries=[[g.bearing,new T.Vector3(-.72,0,.4)],[g.cup,new T.Vector3(.56,0,-.2)]],camera=new T.PerspectiveCamera(),v=new T.Vector3();
 const bounds={minX:Infinity,maxX:-Infinity,minY:Infinity,maxY:-Infinity};let worst={margin:Infinity,frame:-1};
 for(let i=0;i<61;i++){
  applyMaterialPose(camera,i/30,plan);
  for(const [geo,offset]of entries){const a=geo.attributes.position;for(let j=0;j<a.count;j++){v.fromBufferAttribute(a,j).add(offset).project(camera);
   bounds.minX=Math.min(bounds.minX,v.x);bounds.maxX=Math.max(bounds.maxX,v.x);bounds.minY=Math.min(bounds.minY,v.y);bounds.maxY=Math.max(bounds.maxY,v.y);
   const margin=Math.min(.9+v.x,.9-v.x,.9+v.y,.9-v.y);if(margin<worst.margin)worst={margin,frame:i};
  }}
 }
 g.bearing.dispose();g.cup.dispose();return {...bounds,worst,pass:worst.margin>=0,base:plan.base,plannerMinScreenMargin:plan.minScreenMargin};
}
