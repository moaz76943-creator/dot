import {T,mesh} from '../src/studio.mjs';
import {seededRandom} from '../src/timing.mjs';
// Tiny deterministic roughness + fine bump texture; no external maps.
function brushedTexture(seed=713){
 const rand=seededRandom(seed),n=128,data=new Uint8Array(n*n*4);
 const rows=Array.from({length:n},()=>rand());
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){
   const fine=rand(),b=128+40*(rows[y]-.5)+12*(fine-.5)+12*Math.sin(y*.42+x*.028);
   const k=4*(x+y*n);data[k]=data[k+1]=data[k+2]=Math.max(0,Math.min(255,b));data[k+3]=255;
 }
 const tex=new T.DataTexture(data,n,n,T.RGBAFormat);
 tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(1.8,2.8);
 tex.magFilter=T.LinearFilter;tex.minFilter=T.LinearMipmapLinearFilter;tex.generateMipmaps=true;tex.needsUpdate=true;return tex;
}
function pbr(color,metalness,roughness,maps={}){
 return new T.MeshStandardMaterial({color,metalness,roughness,...maps});
}
function studioReflection(renderer){
 const env=new T.Scene();env.background=new T.Color(0x677783);
 for(const [color,intensity,p,w,h] of [
 [0xffe7cf,3.8,[0,2.8,5],4.5,2.7],
 [0xbadfff,2.7,[4,0,1.5],1.45,5.2],
 [0xfff5e2,4.4,[-4,2,-1],1.5,4.9],
 [0xe8f4ff,2.0,[.0,5,-1.1],4.8,2.6],
 [0x7298b7,.85,[0,-3,3.2],4,2]
 ]){
  const panel=mesh(env,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color,toneMapped:false,side:T.DoubleSide}),p);
  panel.material.color.multiplyScalar(intensity);panel.lookAt(0,0,0);
 }
 const pm=new T.PMREMGenerator(renderer),map=pm.fromScene(env,.085,.1,25,{size:128});
 pm.dispose();env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});return map;
}
function backgroundTexture(){
 const n=128,data=new Uint8Array(n*n*4);
 const bg0=new T.Color(0x0c1725),bg1=new T.Color(0x53707e);
 // Texture stores linear values; it is unlit and tone-mapped by the renderer.
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){
 const nx=(x/(n-1)-.43),ny=(y/(n-1)-.58),k=(x+y*n)*4;
 const w=.8*Math.exp(-(nx*nx*3.2+ny*ny*2.2));
 data[k]=255*(bg0.r+(bg1.r-bg0.r)*w);data[k+1]=255*(bg0.g+(bg1.g-bg0.g)*w);data[k+2]=255*(bg0.b+(bg1.b-bg0.b)*w);data[k+3]=255;
 }
 const t=new T.DataTexture(data,n,n,T.RGBAFormat);t.magFilter=T.LinearFilter;t.minFilter=T.LinearFilter;t.needsUpdate=true;return t;
}
// Limited, deterministic approximate contact occlusion (not physical ray tracing).
function contact(parent,pos,size,opacity){
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{opacity:{value:opacity}},
 vertexShader:'varying vec2 vUV;void main(){vUV=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec2 vUV;uniform float opacity;void main(){vec2 d=(vUV-.5)*2.;float r=length(d);float a=(1.-smoothstep(.34,1.,r))*opacity;gl_FragColor=vec4(0.015,0.025,0.034,a);}'});
 const o=mesh(parent,new T.PlaneGeometry(...size),m,pos);return o;
}
export function enhance(st,parts){
 const {scene,renderer}=st;
 const old=st.environment;st.environment=studioReflection(renderer);scene.environment=st.environment.texture;old.dispose();
 scene.background=backgroundTexture();
 renderer.toneMappingExposure=.98;
 scene.traverse(o=>{
  if(o.isHemisphereLight)o.intensity=.95;
  if(o.isDirectionalLight)o.intensity*=.68;
 });
 const grain=brushedTexture();
 // Subtle bump and roughness; the color is not painted directly into the image.
 const brush={bumpMap:grain,bumpScale:.023,roughnessMap:grain};
 parts.frame.material=pbr(0x263644,.65,.39,{...brush,bumpScale:.006});
 parts.plate.material=pbr(0x8895a4,.91,.53,{...brush,bumpScale:.009});
 parts.gearA.material=pbr(0xd7a454,.93,.39,brush);
 parts.gearB.material=pbr(0xabbfcb,.97,.45,brush);
 parts.aPin.material=pbr(0x394653,.8,.32,brush);
 parts.bPin.material=pbr(0x4a5862,.8,.34,brush);
 parts.aRing.material=pbr(0xccdce5,.92,.33,brush);
 parts.cover.material=pbr(0x238779,.37,.39,{...brush,bumpScale:.013});
 parts.grip.material=pbr(0x29393e,.38,.45);
 parts.boltMesh.material=pbr(0x8a752e,.79,.4,brush);
 parts.floor.material=pbr(0x273845,.07,.69);
 contact(parts.main,[-.48,.35,.041],[2.0,2.0],.26);
 contact(parts.main,[.58,-.48,.045],[1.63,1.63],.24);
 const sh=contact(scene,[0,-1.47,0],[3.4,1.25],.38);sh.rotation.x=-Math.PI/2;
}
