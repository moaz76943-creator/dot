import {T,mesh} from '../src/studio.mjs';
import {seededRandom} from '../src/timing.mjs';
export function dielectricF0(ior){
 if(!Number.isFinite(ior)||ior<1||ior>2.5)throw new RangeError('invalid IOR');
 return ((ior-1)/(ior+1))**2;
}
// Independent scalar roughness, with no dependency on the surface normal/height seed.
export function independentRoughness({size=128,seed=908}={}){
 if(![64,128].includes(size)||!Number.isInteger(seed))throw new RangeError('roughness budget exceeded');
 const rand=seededRandom(seed),data=new Uint8Array(size*size*4);
 for(let i=0;i<size*size;i++){
 const r=235+Math.round((rand()-.5)*6);data[i*4]=data[i*4+1]=data[i*4+2]=r;data[i*4+3]=255;
 }
 return data;
}
function roughMap(){
 const t=new T.DataTexture(independentRoughness(),128,128,T.RGBAFormat);t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.needsUpdate=true;return t;
}
export function conductorPreset(previous){
 if(!previous?.isMaterial)throw new TypeError('existing normal-bearing material required');
 return new T.MeshPhysicalMaterial({color:0xb7c2c8,metalness:1,roughness:.43,normalMap:previous.normalMap,normalScale:new T.Vector2(.115,.115),roughnessMap:roughMap(),anisotropy:0,envMapIntensity:.9});
}
export function ceramicPreset(previous){
 if(!previous?.isMaterial)throw new TypeError('existing normal-bearing material required');
 return new T.MeshPhysicalMaterial({color:0xd9cdb6,metalness:0,ior:1.5,roughness:.65,normalMap:previous.normalMap,normalScale:new T.Vector2(.28,.28),envMapIntensity:.85,clearcoat:0,transmission:0});
}
// One PMREM per scene: long bright strip, broad fill, overhead/rim and dark flag to provide specular contrast.
export function contrastRig(st){
 const env=new T.Scene();env.background=new T.Color(0x43515b);
 const panels=[
 {p:[-3.9,2.4,3.1],w:1.6,h:5.3,c:0xffead7,n:4.4},
 {p:[2.8,1.8,3.2],w:3.4,h:3.9,c:0xecf6ff,n:1.65},
 {p:[.15,4.9,-1.2],w:5.0,h:1.45,c:0xf3f8ff,n:2.85},
 {p:[-2.8,1.4,-3.2],w:1.45,h:3.0,c:0x8fb3d4,n:1.4},
 {p:[-.8,1.5,4.1],w:.65,h:3.0,c:0x10161c,n:1}
 ];
 for(const q of panels){const o=mesh(env,new T.PlaneGeometry(q.w,q.h),new T.MeshBasicMaterial({color:q.c,toneMapped:false,side:T.DoubleSide}),q.p);o.material.color.multiplyScalar(q.n);o.lookAt(0,0,0)}
 const pm=new T.PMREMGenerator(st.renderer),old=st.environment;
 st.environment=pm.fromScene(env,.08,.1,30,{size:128});st.scene.environment=st.environment.texture;old.dispose();pm.dispose();
 env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
 return {panels:panels.length,pmremSize:128,noBakedHighlight:true};
}
export function applyPBRPresets(st,productMeshes){
 if(productMeshes.length!==2)throw new Error('one conductor plus one dielectric required');
 const steel=productMeshes.find(x=>x.material.metalness>.8),ceramic=productMeshes.find(x=>x.material.metalness===0);
 if(!steel||!ceramic)throw new Error('missing expected material categories');
 const a=steel.material,b=ceramic.material;steel.material=conductorPreset(a);ceramic.material=ceramicPreset(b);
 // Normal textures reused intentionally; unused roughness map released without touching shared normal maps.
 a.roughnessMap?.dispose();a.dispose();b.dispose();
 return {mode:'pbr-studio',metalness:[steel.material.metalness,ceramic.material.metalness],ceramicIOR:ceramic.material.ior,ceramicF0:dielectricF0(ceramic.material.ior),roughnessIndependent:steel.material.roughnessMap!==steel.material.normalMap,roughnessTextureBytes:128*128*4};
}
