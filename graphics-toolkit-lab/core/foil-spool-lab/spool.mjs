import {T,studio,mesh,ring} from '../src/studio.mjs';
import {preparePath,seekPath} from '../path-lab/path.mjs';
import {foilMaterials,ribbonGeometry,SPECS} from '../foil-hero-lab/foil.mjs';
import {softContact} from '../material-surface-lab/products.mjs';
export const SPOOL=Object.freeze({radius:.32,centerY:.326,centerZ:-1.42,width:1.94,thickness:.006,coreOuter:.13,coreInner:.097,speed:.28,duration:2});
const s=SPOOL;
// Arc coordinate begins at the exact bottom tangency and travels along worktop, then curls.
export const path=preparePath([
 [[s.centerZ,.003],[-.85,.003],[-.30,.003],[.0,.003]],
 [[0,.003],[.50,.003],[.83,.14],[1.02,.45]],
 [[1.02,.45],[1.22,.77],[1.12,1.06],[.84,1.15]]
],{samplesPerSegment:512});
export function spoolState(t){if(!Number.isFinite(t)||t<0||t>s.duration)throw new RangeError('time');const travel=s.speed*t;return {travel,leading:path.length-.57+travel,angle:travel/s.radius}}
const axis=new T.Vector3(0,1,0),base=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),Math.PI/2);
export function spin(t){return base.clone().multiply(new T.Quaternion().setFromAxisAngle(axis,-spoolState(t).angle))}
export function pointAt(u,d,t,face){
 if(![1,-1].includes(face)||!Number.isFinite(u)||Math.abs(u)>1||!Number.isFinite(d)||d<0||d>path.length)throw new RangeError('surface');
 const q=seekPath(path,d/path.length),[z,y]=q.position,[tz,ty]=q.tangent,m=d-spoolState(t).travel;
 // No ripple at the actual contact line or near spool. Creases move with material coordinate.
 const ramp=Math.max(0,Math.min(1,(z-s.centerZ-.40)/.65)),curl=Math.max(0,Math.min(1,y/.25)),env=ramp*ramp;
 const wave=.009*Math.sin(23.7*m+11.1*u)+.006*Math.sin(37.4*m-15.9*u)+.004*Math.sin(57.2*m+7.5*u);
 // Positive-only low contact ripple; curled section can bend either way.
 const raw=env*(wave*curl+(wave+.019)*(1-curl)*.45),wr=y<.04?Math.max(0,raw):raw,n=face*s.thickness/2+wr;
 return [u*s.width/2,y+tz*n,z-ty*n];
}
export function updateSpool(g,t){const n=(SPECS.steps+1)*(SPECS.across+1),a=g.attributes.position,end=spoolState(t).leading;
 for(let i=0;i<=SPECS.steps;i++)for(let j=0;j<=SPECS.across;j++){const k=i*(SPECS.across+1)+j,u=2*j/SPECS.across-1,d=i/SPECS.steps*end;a.setXYZ(k,...pointAt(u,d,t,1));a.setXYZ(k+n,...pointAt(u,d,t,-1))}a.needsUpdate=true;g.computeVertexNormals();g.computeBoundingSphere();}
export function spoolCamera(c,t){const k=t/s.duration;c.position.set(3.25-.18*k,3.8+.10*k,6.75-.18*k);c.fov=40.5;c.updateProjectionMatrix();c.lookAt(0,-.15,-.12);c.updateMatrixWorld();}
export function spoolParts(mats){
 const group=new T.Group(),foil=mesh(group,ring(s.radius,s.coreOuter,s.width,96),mats[0],[0,s.centerY,s.centerZ]);foil.name='roll-foil';
 const cardboard=mesh(group,ring(s.coreOuter,s.coreInner,s.width+.014,72),new T.MeshStandardMaterial({color:0xba9d77,roughness:.93,metalness:0}),[0,s.centerY,s.centerZ]);cardboard.name='cardboard-core';cardboard.rotation.z=Math.PI/2;foil.rotation.z=Math.PI/2;
 // A few concentric winding lines on end faces, not decorative labels. Very low contrast.
 const rims=new T.MeshStandardMaterial({color:0xaeb6bf,metalness:1,roughness:.52});
 for(const side of [-1,1])for(const r of [.155,.195,.245,.29]){const o=mesh(group,ring(r+.0012,r,.0015,72),rims,[side*(s.width/2+.001),s.centerY,s.centerZ]);o.rotation.z=Math.PI/2;o.name='winding-ring'}
 group.updateMatrixWorld(true);return {group,foil,cardboard};
}
function studioReflection(st){
 const env=new T.Scene();env.background=new T.Color(0x727b86);
 const add=(p,w,h,e,c=0xffffff)=>{const o=mesh(env,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:c,side:T.DoubleSide,toneMapped:false}),p);o.material.color.multiplyScalar(e);o.lookAt(0,0,0)};
 // Large area, not narrow artificial repeated stripes. Reflect into camera from flat sheet.
 const view=new T.Vector3(3.15,3.85,6.65).normalize(),reflect=new T.Vector3(-view.x,view.y,-view.z);add(reflect.multiplyScalar(5).toArray(),5.5,2.3,3.2,0xfff7ec);
 add([-3,4,2.5],2.2,4.7,2.4);add([3.1,3.6,-3.5],4,3.1,1.55,0xe5f4ff);add([0,-1.6,4],3.8,2.5,1.1);add([0,5,0],6,4,1.4);
 const pm=new T.PMREMGenerator(st.renderer),old=st.environment;st.environment=pm.fromScene(env,.06,.1,30,{size:128});st.scene.environment=st.environment.texture;old.dispose();pm.dispose();env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
}
export function mountSpool(canvas){
 const st=studio(canvas,{exposure:1.04}),mats=foilMaterials('B'),{scene,camera}=st;studioReflection(st);scene.background=new T.Color(0x737b85);scene.fog=new T.Fog(0x737b85,12,23);
 const floor=mesh(scene,new T.PlaneGeometry(38,38),new T.MeshStandardMaterial({color:0x65727c,roughness:.85,metalness:0}),[0,-.0005,0]);floor.rotation.x=-Math.PI/2;
 const shadow=softContact(scene,0,s.centerZ,2.45,.89);shadow.position.y=-.0003;const sheetShadow=softContact(scene,0,-.33,2.2,2.65);sheetShadow.material.uniforms.strength.value=.20;sheetShadow.position.y=-.0002;
 const parts=spoolParts(mats);scene.add(parts.group);const sheet=mesh(scene,ribbonGeometry(1),mats);
 function render(t){const q=spin(t);parts.foil.quaternion.copy(q);parts.cardboard.quaternion.copy(q);updateSpool(sheet.geometry,t);spoolCamera(camera,t);st.render()}
 return {st,render,sheet,...parts,stats:{mode:'spool-E',spec:SPOOL,pathLength:path.length,contact:'sheet lower face on worktop and top meets spool bottom tangent; integral continuous strip',notPhysicalSimulation:true}};
}
// Reusable geometric occlusion probe. Returns only visibility against listed opaque
// blockers; does not imply pixel-level/material/lighting visibility or semantic quality.
export function contactVisibility(camera,target,blockers){
 const p=new T.Vector3(...target),origin=camera.position.clone(),direction=p.clone().sub(origin),distance=direction.length();
 if(distance<=.004)throw new RangeError('target at camera');
 const ray=new T.Raycaster(origin,direction.normalize(),.001,distance-.002);
 for(const o of blockers)o.updateWorldMatrix(true,true);
 return ray.intersectObjects(blockers,true).length===0;
}
