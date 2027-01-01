import {T,mesh} from '../src/studio.mjs';
export const MODES=Object.freeze(['alpha','physical-half','physical-quarter']);
export function glassMaterial(mode){
 if(!MODES.includes(mode))throw new RangeError('unknown glass mode');
 if(mode==='alpha')return new T.MeshStandardMaterial({color:0xa9d2dd,transparent:true,opacity:.19,roughness:.13,metalness:.12,depthWrite:false,side:T.FrontSide,envMapIntensity:1.5});
 // Screen-space transmission in Three.js, not full path tracing.
 return new T.MeshPhysicalMaterial({color:0xf5ffff,metalness:0,roughness:.065,transmission:.96,thickness:.14,ior:1.47,attenuationDistance:2.5,attenuationColor:0xb9e7e7,side:T.FrontSide,clearcoat:.22,clearcoatRoughness:.08,envMapIntensity:1.3});
}
export function vesselGeometry(segments=72){
 if(!Number.isInteger(segments)||segments<32||segments>96)throw new RangeError('invalid segment budget');
 // Closed profile with thick floor, continuous rounded wall and lip; same geometry in all modes.
 const profile=[[0,.05],[.40,.05],[.57,.065],[.64,.09],[.69,.145],[.72,.23],[.73,.39],[.73,1.83],[.73,1.98],[.722,2.025],[.706,2.048],[.68,2.05],[.66,2.032],[.651,2.004],[.65,1.86],[.65,.40],[.64,.25],[.62,.20],[.56,.175],[.35,.17],[0,.17]].map(([x,y])=>new T.Vector2(x,y));
 return new T.LatheGeometry(profile,segments);
}
export function glassEnvironment(st){
 const env=new T.Scene();env.background=new T.Color(0x566879);
 for(const [position,w,h,color,amount] of [
 [[-3.7,2.5,3.8],2.4,6,0xffe9d2,4.6],
 [[3.5,1.7,2.2],1.6,4.5,0xe9f5ff,3.3],
 [[0,4.8,-1],5.5,2,0xdceeff,3],
 [[-3.2,1,-3.3],2,3.6,0x8bc2ec,2]
 ]){
  const p=mesh(env,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color,toneMapped:false,side:T.DoubleSide}),position);p.material.color.multiplyScalar(amount);p.lookAt(0,0,0);
 }
 const pm=new T.PMREMGenerator(st.renderer),old=st.environment;
 st.environment=pm.fromScene(env,.09,.1,30,{size:128});st.scene.environment=st.environment.texture;old.dispose();pm.dispose();env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
 st.scene.background=new T.Color(0x253847);
 st.renderer.toneMappingExposure=1.06;
 st.scene.traverse(o=>{if(o.isDirectionalLight)o.intensity*=.8;if(o.isHemisphereLight)o.intensity*=.8});
}
export function mountGlass(st,mode){
 const material=glassMaterial(mode);
 if(mode==='physical-half')st.renderer.transmissionResolutionScale=.5;
 if(mode==='physical-quarter')st.renderer.transmissionResolutionScale=.25;
 const glass=mesh(st.scene,vesselGeometry(),material,[0,.13,0]);glass.renderOrder=5;
 if(mode==='alpha'){
  for(const [theta,span,opacity] of [[-.35,.15,.16],[.83,.10,.19]]){
   const shine=mesh(st.scene,new T.CylinderGeometry(.732,.732,1.63,10,1,true,theta,span),new T.MeshBasicMaterial({color:0xe9fcff,transparent:true,opacity,depthWrite:false}),[0,1.26,0]);shine.renderOrder=6;
  }
 }
 return {glass,mode,stats:{geometryVertices:glass.geometry.attributes.position.count,triangles:glass.geometry.index.count/3,transmission:material.transmission||0,transmissionScale:mode==='alpha'?null:st.renderer.transmissionResolutionScale}};
}
