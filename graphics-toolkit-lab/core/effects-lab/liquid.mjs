import {T,mesh,ring} from '../src/studio.mjs';
import {settings,state,bubbleSeeds,bubbleAt} from './state.mjs';
// Fixed topology radial surface. Vertex effect vanishes at boundary to avoid an open joint.
function disk(radius,segments,rings){
 const p=[0,0,0],ix=[];
 for(let r=1;r<=rings;r++)for(let j=0;j<segments;j++){
 const a=j*2*Math.PI/segments,rr=radius*r/rings;p.push(rr*Math.cos(a),0,rr*Math.sin(a));
 }
 for(let j=0;j<segments;j++)ix.push(0,1+(j+1)%segments,1+j);
 for(let r=1;r<rings;r++)for(let j=0;j<segments;j++){
 const a=1+(r-1)*segments+j,b=1+(r-1)*segments+(j+1)%segments,c=1+r*segments+j,d=1+r*segments+(j+1)%segments;
 ix.push(a,b,c,b,d,c);
 }
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(ix);g.computeVertexNormals();return g;
}
function shell(parent,segments){
 const r=.71,profile=[[.0,.10],[.68,.10],[.72,.16],[.72,2.04],[.69,2.08],[.65,2.04],[.65,.2],[0,.20]].map(([x,y])=>new T.Vector2(x,y));
 const mat=new T.MeshStandardMaterial({color:0xb3dce9,transparent:true,opacity:.15,roughness:.12,metalness:.18,side:T.FrontSide,depthWrite:false,envMapIntensity:1.5});
 const g=mesh(parent,new T.LatheGeometry(profile,segments),mat);g.renderOrder=4;
 // Low-cost curved reflection strips emulate broad studio softboxes, not ray traced glass.
 for(const [start,span,op] of [[-.38,.19,.14],[.78,.1,.18]]){
  const shine=mesh(parent,new T.CylinderGeometry(.723,.723,1.72,8,1,true,start,span),new T.MeshBasicMaterial({color:0xdff7ff,transparent:true,opacity:op,depthWrite:false}),[0,1.09,0]);shine.renderOrder=5;
 }
 // Top lip has its own precise solid geometry to reinforce glass thickness.
 const rim=mesh(parent,ring(r,.65,.064,segments),new T.MeshStandardMaterial({color:0x99d7e8,metalness:.45,roughness:.16,transparent:true,opacity:.8}),[0,2.06,0]);
 return g;
}
export function createLiquidEffect(parent,options={}){
 const cfg=settings(options),group=new T.Group();parent.add(group);
 const steel=new T.MeshStandardMaterial({color:0x8ba7ba,metalness:.75,roughness:.23});
 const base=new T.MeshStandardMaterial({color:0x253849,metalness:.42,roughness:.38});
 mesh(group,new T.CylinderGeometry(.79,.83,.14,cfg.radialSegments),base,[0,.06,0]);
 mesh(group,ring(.78,.70,.05,cfg.radialSegments),steel,[0,.16,0]);
 const mat=new T.MeshStandardMaterial({color:0x079bc9,metalness:.28,roughness:.21,transparent:true,opacity:.64,depthWrite:false});
 const body=mesh(group,new T.CylinderGeometry(.65,.65,1,cfg.radialSegments,1,true),mat);body.renderOrder=1;
 const u={time:{value:0},amplitude:{value:0}};
 const topMat=new T.MeshStandardMaterial({color:0x51cde1,roughness:.11,metalness:.31,side:T.DoubleSide});
 topMat.onBeforeCompile=shader=>{
  shader.uniforms.dotTime=u.time;shader.uniforms.dotAmplitude=u.amplitude;
  shader.vertexShader='uniform float dotTime; uniform float dotAmplitude;\n'+shader.vertexShader;
  shader.vertexShader=shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfloat radial=clamp(length(position.xz)/.65,0.,1.);transformed.y+=sin(position.x*11.+dotTime*6.)*cos(position.z*10.-dotTime*4.)*dotAmplitude*(1.-radial*radial);');
 };
 const top=mesh(group,disk(.65,cfg.radialSegments,cfg.rings),topMat);
 const bottom=mesh(group,new T.CircleGeometry(.65,cfg.radialSegments),mat,[0,.22,0]);bottom.rotation.x=-Math.PI/2;
 const bubbleGeo=new T.SphereGeometry(1,8,6),bubbleMat=new T.MeshStandardMaterial({color:0xadf9ff,metalness:.12,roughness:.17,transparent:true,opacity:.62});
 const bubbles=new T.InstancedMesh(bubbleGeo,bubbleMat,cfg.bubbles);group.add(bubbles);
 const seeds=bubbleSeeds(cfg),d=new T.Object3D();bubbles.renderOrder=2;
 shell(group,cfg.radialSegments);
 function seek(t){
  const s=state(t,cfg),h=s.height;
  group.rotation.y=s.angle;body.scale.y=h;body.position.y=.22+h/2;top.position.y=.22+h;
  u.time.value=s.time;u.amplitude.value=s.wave;
  for(let i=0;i<seeds.length;i++){
   const v=bubbleAt(s,seeds[i]);d.position.set(...v.position);d.position.y+=.22;d.scale.setScalar(Math.max(.0001,v.scale));d.updateMatrix();bubbles.setMatrixAt(i,d.matrix);
  }
  bubbles.instanceMatrix.needsUpdate=true;return s;
 }
 return {group,seek,settings:cfg,geometryStats:{surfaceVertices:top.geometry.attributes.position.count,bodyTriangles:body.geometry.index.count/3,bubbles:cfg.bubbles},dispose(){group.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});parent.remove(group)}};
}
