// Original isolated pilot adapter; existing E scene setup is unchanged.
import {T} from './core/src/studio.mjs';
import {smoother} from './core/src/timing.mjs';
import {planComposition,compositionPoseAt} from './core/composition-lab/composition.mjs';
import {applyPlannedPose} from './core/camera-visual-lab/adapter.mjs';
import {applyMaterialPose} from './core/material-surface-lab/framing.mjs';
const objectBounds=o=>{o.updateMatrixWorld(true);const b=new T.Box3().setFromObject(o,true);return {min:b.min.toArray(),max:b.max.toArray()}};
export function makePilot(st,proof,products){
 if(products.length!==2||proof.plan.status!=='PLANNED')throw new Error('E scene asset mismatch');
 const steel=products.find(o=>o.material.metalness===1),ceramic=products.find(o=>o.material.metalness===0);
 if(!steel||!ceramic)throw new Error('expected E conductor/dielectric');
 const ordered=[steel,ceramic],objects=ordered.map(o=>({bounds:objectBounds(o)}));
 const c=proof.plan.config;
 // Focus on bearing shell interior (radius .5 from the bearing center); baseline target was in the gap.
 const candidate=planComposition({camera:{bounds:c.bounds,target:[-.22,.25,.4],viewport:{width:c.width,height:c.height},safeZone:c.safe,
    fovY:c.fovY,near:c.near,far:c.far,maxDistance:c.maxDistance,minDistance:c.minDistance,motion:{yaw:c.yaw,pitch:c.pitch,dolly:c.dolly},samples:61},
    objects,minOccupancy:.12,minMarginPixels:6,focalAnchor:[.5,.47],maxFocalAnchorShift:.25});
 if(candidate.status!=='PLANNED')throw new Error('composition candidate rejected: '+candidate.reason);
 const mats=[new T.MeshBasicMaterial({color:0xff0000,toneMapped:false}),new T.MeshBasicMaterial({color:0x00ff00,toneMapped:false})];
 let mode='baseline',mask=false,last=0;
 const summary={baselineDistance:proof.plan.base,candidateDistance:candidate.plan.base,baselineTarget:proof.plan.config.target,
    candidateTarget:candidate.plan.config.target,candidateAnchor:candidate.anchor,candidateMinOccupancy:candidate.minimumOccupancy,objects,
    materialMetalness:ordered.map(o=>o.material.metalness),materialRoughness:ordered.map(o=>o.material.roughness),
    geometryVertices:ordered.map(o=>o.geometry.attributes.position.count)};
 function render(t){
  last=t;
  if(mode==='baseline')applyMaterialPose(st.camera,t,proof.plan);
  else{const q=compositionPoseAt(candidate,smoother(t/2));if(!q.safe)throw new Error(q.reason);applyPlannedPose(st.camera,q.pose)}
  if(mask){
   const saved=st.scene.children.map(o=>[o,o.visible]),background=st.scene.background,tone=st.renderer.toneMapping,materials=ordered.map(o=>o.material);
   try{
    for(const child of st.scene.children)if(!ordered.includes(child))child.visible=false;
    st.scene.background=new T.Color(0);st.renderer.toneMapping=T.NoToneMapping;
    ordered.forEach((o,i)=>{o.material=mats[i]});st.render();
   }finally{
    ordered.forEach((o,i)=>{o.material=materials[i]});for(const [o,vis]of saved)o.visible=vis;
    st.scene.background=background;st.renderer.toneMapping=tone;
   }
  }else st.render();
  window.DOT_CAMERA_PILOT={mode,mask,seconds:t,summary,position:st.camera.position.toArray()};
 }
 window.__pilotSet=(m,k)=>{if(!['baseline','candidate'].includes(m)||typeof k!=='boolean')throw new Error('bad pilot mode');mode=m;mask=k;render(last)};
 return{render};
}
