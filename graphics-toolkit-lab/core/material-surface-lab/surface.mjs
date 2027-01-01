import {T} from '../src/studio.mjs';
import {seededRandom} from '../src/timing.mjs';
const KINDS=Object.freeze(['ceramic','steel']);
function periodicNoise(rand,w,h){
 const grid=Float32Array.from({length:w*h},()=>rand());
 const get=(x,y)=>grid[((y%h+h)%h)*w+(x%w+w)%w];
 const smooth=x=>x*x*(3-2*x);
 return (u,v)=>{const x=u*w,y=v*h,i=Math.floor(x),j=Math.floor(y),fx=smooth(x-i),fy=smooth(y-j);
  const a=get(i,j)+(get(i+1,j)-get(i,j))*fx,b=get(i,j+1)+(get(i+1,j+1)-get(i,j+1))*fx;
  return a+(b-a)*fy};
}
export function generateSurface(kind,{size=256,seed=217}={}){
 if(!KINDS.includes(kind)||!Number.isInteger(seed)||![64,128,256].includes(size))throw new RangeError('invalid surface kind/seed/size');
 const rand=seededRandom(seed),fine=periodicNoise(rand,48,48),coarse=periodicNoise(rand,16,16);
 // Low U / high V frequency approximates circumferential machining microgrooves without paint bands.
 const brush=periodicNoise(rand,7,94),grain=periodicNoise(rand,32,75);
 const heights=new Float32Array(size*size),roughness=new Uint8Array(size*size*4),normal=new Uint8Array(size*size*4);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const u=x/size,v=y/size,i=y*size+x;
  const value=kind==='steel'?.72*brush(u,v)+.2*grain(u,v)+.08*fine(u,v):.57*fine(u,v)+.43*coarse(u,v);
  heights[i]=value;
  const r=Math.round(kind==='steel'?225+18*(value-.5):238+12*(value-.5)),j=i*4;
  roughness[j]=roughness[j+1]=roughness[j+2]=r;roughness[j+3]=255;
 }
 const h=(x,y)=>heights[((y+size)%size)*size+(x+size)%size];
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  // Periodic central difference. No colors are painted into the product.
  const strength=kind==='steel'?.83:.46;
  const nx=-strength*(h(x+1,y)-h(x-1,y)),ny=-strength*(h(x,y+1)-h(x,y-1)),len=Math.hypot(nx,ny,1),j=4*(y*size+x);
  normal[j]=Math.round((nx/len*.5+.5)*255);normal[j+1]=Math.round((ny/len*.5+.5)*255);normal[j+2]=Math.round((1/len*.5+.5)*255);normal[j+3]=255;
 }
 return {kind,size,seed,roughness,normal};
}
function map(data,size){
 const t=new T.DataTexture(data,size,size,T.RGBAFormat);
 t.wrapS=t.wrapT=T.RepeatWrapping;t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.needsUpdate=true;return t;
}
export function createSurfaceMaterial(kind,{mode='procedural',size=256,seed=217}={}){
 if(!KINDS.includes(kind)||!['plain','procedural'].includes(mode))throw new RangeError('invalid material preset');
 const params=kind==='steel'?{color:0xbcc9ce,metalness:.96,roughness:.31}:{color:0xe7dfca,metalness:0,roughness:.67};
 if(mode==='plain')return {material:new T.MeshStandardMaterial(params),metadata:{kind,mode,size:0,seed}};
 const d=generateSurface(kind,{size,seed}),normalMap=map(d.normal,size),roughnessMap=map(d.roughness,size);
 // No image color or albedo texture. Surface changes react to actual PBR lighting.
 const common={...params,normalMap,roughnessMap,normalScale:new T.Vector2(kind==='steel'?.58:.36,kind==='steel'?.58:.36)};
 const material=kind==='steel'?new T.MeshPhysicalMaterial({...common,anisotropy:.45,anisotropyRotation:0}):new T.MeshStandardMaterial(common);
 return {material,metadata:{kind,mode,size,seed,textureBytes:d.normal.byteLength+d.roughness.byteLength,anisotropy:kind==='steel'?.45:0},disposeMaps(){normalMap.dispose();roughnessMap.dispose()}};
}
