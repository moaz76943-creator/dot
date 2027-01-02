// Original bounded geometric water-surface builder. No DOM/renderer/I/O/dependencies.
// Y-up rectangular footprint, illustrative ripple/meniscus only; not CFD.
const MAX_VERTICES=10000, MAX_FRAME=18000;
const finite=(v,min,max,name)=>{if(typeof v!=='number'||!Number.isFinite(v)||v<min||v>max)throw new RangeError(name);return v};
const integer=(v,min,max,name)=>{finite(v,min,max,name);if(!Number.isInteger(v))throw new RangeError(name);return v};
const smooth=x=>{const t=Math.max(0,Math.min(1,x));return t*t*(3-2*t)};
const madeRipple=new WeakSet();
export function createInletRipple(x,z,startFrame,durationFrames,amplitude,wavelength,speed,damping){
 const out=Object.freeze({x:finite(x,-20,20,'inlet x'),z:finite(z,-20,20,'inlet z'),startFrame:integer(startFrame,0,MAX_FRAME,'start'),durationFrames:integer(durationFrames,1,MAX_FRAME,'duration'),amplitude:finite(amplitude,0,2,'amplitude'),wavelength:finite(wavelength,.01,20,'wavelength'),speed:finite(speed,.01,20,'speed'),damping:finite(damping,0,20,'damping')});
 if(out.startFrame+out.durationFrames>MAX_FRAME+1)throw new RangeError('ripple interval');
 madeRipple.add(out);return out;
}
export function createSurface(width,depth,columns,rows,wallBand){
 finite(width,.1,20,'width');finite(depth,.1,20,'depth');integer(columns,4,96,'columns');integer(rows,4,96,'rows');
 const nx=columns+1,nz=rows+1,N=nx*nz,dx=width/columns,dz=depth/rows;
 if(N>MAX_VERTICES)throw new RangeError('vertex budget');
 finite(wallBand,2*Math.max(dx,dz),Math.min(width,depth)*.48,'wallBand');
 const index=new Uint16Array(columns*rows*6),weights=new Uint16Array(N),base=new Float32Array(N*3);
 const edge=new Float64Array(N),interior=new Float64Array(N);let p=0;
 for(let j=0;j<rows;j++)for(let i=0;i<columns;i++){
  const a=j*nx+i,b=a+1,c=a+nx,d=c+1;
  // +Y triangle winding (a,c,b), (b,c,d).
  for(const id of [a,c,b,b,c,d]){index[p++]=id;weights[id]++}
 }
 let innerSum=0,weightSum=0;
 for(let j=0;j<nz;j++)for(let i=0;i<nx;i++){
  const k=j*nx+i,at=k*3,x=i*dx-width/2,z=j*dz-depth/2;
  base[at]=x;base[at+2]=z;
  const ex=smooth(1-Math.min(i,columns-i)*dx/wallBand),ez=smooth(1-Math.min(j,rows-j)*dz/wallBand);
  edge[k]=1-(1-ex)*(1-ez);interior[k]=1-edge[k];
  innerSum+=interior[k]*weights[k];weightSum+=weights[k];
 }
 if(innerSum/weightSum<.02)throw new RangeError('inadequate compensation area');
 const metadata=Object.freeze({width,depth,columns,rows,wallBand,vertices:N,triangles:index.length/3,indexBytes:index.byteLength,frameArrayBytes:N*3*4*2});
 function seek(frame,fps,level,meniscusHeight,ripple=null){
  integer(frame,0,MAX_FRAME,'frame');integer(fps,1,120,'fps');finite(level,.001,10,'mean level');finite(meniscusHeight,0,Math.min(width,depth)*.1,'meniscus');
  if(ripple!==null){
   if(!madeRipple.has(ripple))throw new TypeError('createInletRipple result required');
   finite(ripple.x,-width/2,width/2,'inlet x footprint');finite(ripple.z,-depth/2,depth/2,'inlet z footprint');
   finite(ripple.wavelength,4*Math.max(dx,dz),Math.min(width,depth)*2,'sampled wavelength');
   finite(ripple.amplitude,0,Math.min(width,depth)*.1,'ripple amplitude footprint');
  }
  const positions=base.slice(),normals=new Float32Array(N*3),offset=new Float64Array(N);let sum=0;
  const time=ripple?(frame-ripple.startFrame)/fps:0,emission=ripple?ripple.durationFrames/fps:0;
  const ramp=ripple?Math.min(emission*.25,ripple.wavelength/(2*ripple.speed)):0;
  for(let k=0;k<N;k++){
   let wave=0;
   if(ripple&&time>=0&&ripple.amplitude>0){
    const radius=Math.hypot(positions[k*3]-ripple.x,positions[k*3+2]-ripple.z);
    const ret=time-radius/ripple.speed;
    if(ret>0&&ret<emission){
     // Finite smooth source envelope; retarded time propagates rings outward.
     const gate=smooth(ret/ramp)*smooth((emission-ret)/ramp);
     wave=ripple.amplitude*Math.cos(2*Math.PI*ripple.speed*ret/ripple.wavelength)*gate*Math.exp(-ripple.damping*radius)*smooth(radius/(ripple.wavelength*.25))*interior[k];
    }
   }
   offset[k]=meniscusHeight*edge[k]+wave;sum+=offset[k]*weights[k];
  }
  // Projected triangle-area weighted correction. At wall interior=0 exactly,
  // hence level+meniscus at contact boundary for every frame.
  const correction=sum/innerSum;let weighted=0,min=Infinity,max=-Infinity;
  for(let k=0;k<N;k++){
   const y=level+offset[k]-correction*interior[k];
   if(!Number.isFinite(y)||y<0)throw new RangeError('surface below floor: reduce amplitude or increase level');
   positions[k*3+1]=y;const v=positions[k*3+1];weighted+=v*weights[k];min=Math.min(min,v);max=Math.max(max,v);
  }
  // Actual geometric area-weighted vertex normals accumulated from triangle
  // cross products, not visual shader displacement with stale normals.
  for(let k=0;k<index.length;k+=3){
   const a=index[k]*3,b=index[k+1]*3,c=index[k+2]*3;
   const ux=positions[b]-positions[a],uy=positions[b+1]-positions[a+1],uz=positions[b+2]-positions[a+2],vx=positions[c]-positions[a],vy=positions[c+1]-positions[a+1],vz=positions[c+2]-positions[a+2];
   const X=uy*vz-uz*vy,Y=uz*vx-ux*vz,Z=ux*vy-uy*vx;
   for(const q of [a,b,c]){normals[q]+=X;normals[q+1]+=Y;normals[q+2]+=Z}
  }
  for(let k=0;k<N*3;k+=3){
   const n=Math.hypot(normals[k],normals[k+1],normals[k+2]);if(!Number.isFinite(n)||n<=0)throw new RangeError('invalid normal');
   normals[k]/=n;normals[k+1]/=n;normals[k+2]/=n;
  }
  const meanHeight=weighted/weightSum,volume=meanHeight*width*depth;
  return {positions,normals,meanHeight,volume,minHeight:min,maxHeight:max,frame,fps,meanError:meanHeight-level};
 }
 return Object.freeze({metadata,indices:()=>index.slice(),seek});
}
