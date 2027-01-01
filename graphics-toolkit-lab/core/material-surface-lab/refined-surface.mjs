import {mountCorrectedProducts} from './corrected-surface.mjs';
import {materialCameraPlan,verifyMaterialPlan} from './framing.mjs';
export function mountRefinedProducts(st){
 const before=new Set(st.scene.children),stats=mountCorrectedProducts(st);
 const newMeshes=st.scene.children.filter(o=>o.isMesh&&!before.has(o));
 const ceramic=newMeshes.find(x=>x.material.metalness===0);
 if(!ceramic)throw new Error('missing ceramic mesh');
 ceramic.material.normalScale.set(.28,.28);ceramic.material.roughnessMap=null;ceramic.material.roughness=.75;ceramic.material.needsUpdate=true;
 for(const o of st.scene.children){if(o.isDirectionalLight)o.intensity*=.82;if(o.isHemisphereLight)o.intensity*=.95}
 const plan=materialCameraPlan(),projection=verifyMaterialPlan(plan);if(!projection.pass)throw new Error('product framing preflight rejected');
 return {plan,stats:{...stats,mode:'refined',normalScale:{steel:.115,ceramic:.28},ceramicRoughnessMap:false,projection,fov:plan.config.fovY}};
}
