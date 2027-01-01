import {T} from '../src/studio.mjs';import {roadMaterial,roadLighting} from './road.mjs';
// A restrained, neutral charcoal version. No geometry, car, brake-lamp or camera changes.
export function neutralRoadMaterial(options={}){
 if(options.kind==='paint')return roadMaterial(options);
 const result=roadMaterial({...options,size:256,repeat:[32,3]});
 const m=result.material,d=m.map?.image?.data;
 if(!d)throw new Error('neutral preset requires procedural asphalt');
 for(let i=0;i<d.length;i+=4){const level=Math.max(0,Math.min(255,Math.round(60+(d[i]-54)*.40)));d[i]=d[i+1]=d[i+2]=level}
 m.map.needsUpdate=true;m.normalScale.set(.13,.13);m.roughness=.96;
 return {...result,meta:{...result.meta,variant:'neutral-charcoal',albedoContrastScale:.40,normalScale:.13}};
}
export function neutralRoadLighting(scene,{replaceLights=false}={}){
 const base=roadLighting(scene,{preset:'day',replaceLights});
 const sky=0x53616c;scene.background=new T.Color(sky);scene.fog.color.setHex(sky);
 const lights=scene.children.filter(o=>o.isHemisphereLight||o.isDirectionalLight);
 if(lights.length!==3)throw new Error('expected explicit road light set');
 const h=lights.find(o=>o.isHemisphereLight),d=lights.filter(o=>o.isDirectionalLight);
 h.color.setHex(0xe1eaf2);h.groundColor.setHex(0x68727a);h.intensity=1.5;
 d[0].color.setHex(0xf1f5f9);d[0].intensity=2.4;d[1].color.setHex(0xcbddea);d[1].intensity=1.5;
 return {...base,preset:'neutral-twilight',ambientIntensity:1.5,keyIntensity:2.4,fillIntensity:1.5};
}
export function neutralRailMaterial(result){
 // Matte-coated metal on same rail mesh. Avoid dark high-metalness material with no environment map.
 result.rail.material.color.setHex(0x9aa5ad);result.rail.material.metalness=.28;result.rail.material.roughness=.52;
 result.supports.material.color.setHex(0x74808a);result.supports.material.metalness=.20;result.supports.material.roughness=.63;
}
