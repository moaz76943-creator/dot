import {T,mesh,ring} from '../src/studio.mjs';
import {seededRandom} from '../src/timing.mjs';
import {RoundedBoxGeometry} from '../../vendor/sources/three/examples/jsm/geometries/RoundedBoxGeometry.js';
export function precisionBox(w,h,d,r=.05){return new RoundedBoxGeometry(w,h,d,5,r)}
const involute=a=>Math.tan(a)-a;
// Involute spur gear approximation, standard 20° pressure angle. No engineering-grade tolerance claim.
export function precisionGear({pitchRadius,teeth,bore,thickness,pressureAngle=Math.PI/9}){
 const m=2*pitchRadius/teeth,root=pitchRadius-1.25*m,outer=pitchRadius+m,base=pitchRadius*Math.cos(pressureAngle);
 if(![pitchRadius,bore,thickness].every(Number.isFinite)||!Number.isInteger(teeth)||teeth<12||bore<=0||bore>=root||thickness<=0)throw new RangeError('invalid gear');
 const halfPitch=Math.PI/(2*teeth),toothStep=2*Math.PI/teeth;
 const offset=r=>halfPitch+involute(pressureAngle)-involute(Math.acos(Math.min(1,base/r)));
 const minFlank=Math.max(root,base),s=new T.Shape();let first=true;
 const p=(r,a)=>{const x=r*Math.cos(a),y=r*Math.sin(a);if(first){s.moveTo(x,y);first=false}else s.lineTo(x,y)};
 for(let tooth=0;tooth<teeth;tooth++){
  const center=tooth*toothStep;
  p(root,center-offset(minFlank));
  for(let j=0;j<=5;j++){const r=minFlank+(outer-minFlank)*j/5;p(r,center-offset(r))}
  for(let j=1;j<=5;j++)p(outer,center-offset(outer)+2*offset(outer)*j/5);
  for(let j=1;j<=5;j++){const r=outer-(outer-minFlank)*j/5;p(r,center+offset(r))}
  p(root,center+offset(minFlank));
  for(let j=1;j<=4;j++)p(root,center+offset(minFlank)+(toothStep-2*offset(minFlank))*j/4);
 }
 s.closePath();
 const hole=new T.Path();hole.absarc(0,0,bore,0,2*Math.PI,true);s.holes.push(hole);
 const g=new T.ExtrudeGeometry(s,{depth:thickness,bevelEnabled:true,bevelThickness:.012,bevelSize:.009,bevelSegments:3,curveSegments:48,steps:1});
 g.center();return g;
}
function fineGrain(){
 const rand=seededRandom(1784),n=256,data=new Uint8Array(n*n*4);
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){
 const j=4*(y*n+x),g=222+Math.round((rand()-.5)*8+Math.sin(y*2.4+x*.43)*3);
 data[j]=data[j+1]=data[j+2]=g;data[j+3]=255;
 }
 const t=new T.DataTexture(data,n,n,T.RGBAFormat);
 t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(2,2);t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;t.needsUpdate=true;return t;
}
function adjust(obj,color,roughness,bump,grain){
 obj.material.color.setHex(color);obj.material.roughness=roughness;
 obj.material.roughnessMap=grain;obj.material.bumpMap=grain;obj.material.bumpScale=bump;obj.material.needsUpdate=true;
}
export function refine(parts){
 const grain=fineGrain();
 adjust(parts.gearA,0xf1c276,.33,.0019,grain);
 adjust(parts.gearB,0xc7d3db,.30,.0016,grain);
 adjust(parts.plate,0x8596a4,.46,.002,grain);
 adjust(parts.frame,0x283847,.46,.001,grain);
 adjust(parts.cover,0x22897b,.42,0,grain);
 parts.cover.material.roughnessMap=null;parts.cover.material.bumpMap=null;parts.cover.material.needsUpdate=true;
 adjust(parts.aPin,0x596c77,.29,.001,grain);
 adjust(parts.bPin,0x596c77,.29,.001,grain);
 adjust(parts.aRing,0xcedce4,.29,.001,grain);
 // Structural base rail and two feet terminate at the floor. Root frame and feet move together.
 const baseMat=new T.MeshStandardMaterial({color:0x283747,metalness:.55,roughness:.39});
 const rubber=new T.MeshStandardMaterial({color:0x131a20,metalness:0,roughness:.84});
 mesh(parts.main,precisionBox(2.8,.13,.61,.035),baseMat,[0,-1.36,-.04]);
 for(const x of [-.92,.92])mesh(parts.main,precisionBox(.42,.09,.55,.025),rubber,[x,-1.455,-.01]);
 // Thin coaxial metal rings add visible machined hub definition, without decorative arrows or ungrounded claims.
 for(const [gear,rad,inner] of [[parts.gearA,.42,.35],[parts.gearB,.34,.27]]){
  const h=mesh(gear,ring(rad,inner,.035,96),gear.material,[0,0,.11]);h.rotation.x=Math.PI/2;
 }
}
