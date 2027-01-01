import {T} from '../src/studio.mjs';import {mountFoil,updateRibbon} from './foil.mjs';
const baseRotation=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),Math.PI/2),localAxis=new T.Vector3(0,1,0);
export function rollerQuaternion(i,t){if(![0,1].includes(i)||!Number.isFinite(t))throw new RangeError('invalid roller pose');return baseRotation.clone().multiply(new T.Quaternion().setFromAxisAngle(localAxis,(i?1:-1)*t*.83));}
export function correctedCamera(camera,t){const k=Math.max(0,Math.min(1,t/2));camera.position.set(2.05-.4*k,5.75+.12*k,9.5-.25*k);camera.fov=39;camera.updateProjectionMatrix();camera.lookAt(0,.2,.4);camera.updateMatrixWorld();}
export function correctedMount(canvas){
 const x=mountFoil(canvas,'B'),{st,sheets,rollers}=x;
 function render(t){for(const q of sheets)updateRibbon(q.obj.geometry,q.side,t);for(let i=0;i<2;i++)rollers[i].quaternion.copy(rollerQuaternion(i,t));correctedCamera(st.camera,t);st.render()}
 return {...x,render,stats:{...x.stats,mode:'C',sameCamera:false,correction:'fixed axis and safer upper camera; unchanged foil geometry, materials, lighting and cap/roller geometry'}};
}
export function projectedBounds(camera,geometry,world=new T.Matrix4()){
 const v=new T.Vector3(),a=geometry.attributes.position,range={minX:1,maxX:-1,minY:1,maxY:-1};
 for(let i=0;i<a.count;i++){v.fromBufferAttribute(a,i).applyMatrix4(world).project(camera);range.minX=Math.min(range.minX,v.x);range.maxX=Math.max(range.maxX,v.x);range.minY=Math.min(range.minY,v.y);range.maxY=Math.max(range.maxY,v.y)}return range;
}
