import {T,mesh} from '../src/studio.mjs';
import {createSurfaceMaterial} from './surface.mjs';import {productGeometry} from './products.mjs';
// Separate tangent charts per face. Duplicate UV vertices only; original smooth normals retained.
export function splitSurfaceUV(input,{radius,height}){
 if(![radius,height].every(x=>Number.isFinite(x)&&x>0))throw new RangeError('invalid UV dimensions');
 const g=input.index?input.toNonIndexed():input.clone(),p=g.attributes.position,n=g.attributes.normal;
 const uv=new Float32Array(p.count*2);let planar=0,cylinder=0;
 for(let i=0;i<p.count;i+=3){
  const up=(Math.abs(n.getY(i))+Math.abs(n.getY(i+1))+Math.abs(n.getY(i+2)))/3>.65;
  if(up){planar++;for(let k=0;k<3;k++){const j=i+k;uv[j*2]=.5+p.getX(j)/(2*radius);uv[j*2+1]=.5+p.getZ(j)/(2*radius)}}
  else{cylinder++;
   const u=[0,1,2].map(k=>(Math.atan2(p.getZ(i+k),p.getX(i+k))+Math.PI)/(2*Math.PI));
   if(Math.max(...u)-Math.min(...u)>.5)for(let k=0;k<3;k++)if(u[k]<.5)u[k]+=1;
   for(let k=0;k<3;k++){const j=i+k;uv[j*2]=u[k];uv[j*2+1]=p.getY(j)/height}
  }
 }
 g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));return {g,planar,cylinder};
}
export function correctedMaterial(kind,seed){
 const o=createSurfaceMaterial(kind,{mode:'procedural',size:256,seed});
 const m=o.material;
 if(kind==='steel'){
  // No anisotropy and a subdued, slightly rougher metallic reflection; remove false spoke highlights.
  m.anisotropy=0;m.roughness=.43;m.normalScale.set(.115,.115);m.color.setHex(0xb7c2c8);m.envMapIntensity=.9;
 }else{
  m.roughness=.75;m.normalScale.set(.70,.70);m.color.setHex(0xd9cdb6);m.envMapIntensity=.85;
 }
 m.needsUpdate=true;
 return o;
}
export function mountCorrectedProducts(st){
 const scene=st.scene,raw=productGeometry(),bearing=splitSurfaceUV(raw.bearing,{radius:.765,height:.50}),cup=splitSurfaceUV(raw.cup,{radius:.57,height:1.424});
 raw.bearing.dispose();raw.cup.dispose();
 const steel=correctedMaterial('steel',616),ceramic=correctedMaterial('ceramic',747);
 mesh(scene,bearing.g,steel.material,[-.72,0,.40]);mesh(scene,cup.g,ceramic.material,[.56,0,-.20]);
 // Increase shape contrast without new lighting passes or painted color texture.
 scene.traverse(o=>{if(o.isHemisphereLight)o.intensity*=.80});
 return {mode:'corrected',geometry:{bearing:{planar:bearing.planar,cylinder:bearing.cylinder},cup:{planar:cup.planar,cylinder:cup.cylinder}},normalScale:{steel:.115,ceramic:.70},anisotropy:0,textureSize:256};
}
