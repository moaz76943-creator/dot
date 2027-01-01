"""Prepare two local-only, exact-pinned traffic still fixtures. Does not render."""
from pathlib import Path
import argparse,hashlib,shutil,json
PIN={
 'scene.js':'d1818b6132efcc5a4dc62f1f6b007db497e90cee87d60626cd28169d20aad8cf',
 'scene-state.mjs':'bfa8d219e25acc14f880c4e4ce664239eb7e80519df77ea1a9f37d32c7e0a1c4',
 'reveal.html':'509ef945c6298178fe7abe4131cfabc2e5d04d637cedf99d29445487e365aaf4',
 'geometry/three.module.js':'61134198639a10885daf893fb29669ca26386e2a4cde76e8399f51e329f741f2',
 'geometry/three.core.js':'368dc78835287709a48939e8eb9a7a61d0732098bdf916e56840d458aae9ccf3',
 'geometry/RoundedBoxGeometry.js':'c1b7c9bd2cddff2e3f3a0723f618a3d364a47450e3d25771d21faed88410bec8',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
    if s.count(a)!=1:raise ValueError('source anchor changed')
    return s.replace(a,b,1)
def prepare(source:Path,out:Path):
    source=source.resolve(strict=True);out=out.absolute()
    if out.exists() or out.parent.resolve(strict=True)!=out.parent:raise ValueError('fresh regular output required')
    for rel,expected in PIN.items():
        p=source/rel
        if p.resolve(strict=True)!=p or not p.is_file() or sha(p)!=expected:raise ValueError('source identity changed: '+rel)
    out.mkdir()
    for rel in PIN:
        p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/rel,p)
    root=Path(__file__).resolve().parents[2]
    for rel in ['core/road-environment-lab/road.mjs','core/src/studio.mjs','core/src/timing.mjs']:
        p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,p)
    # Temp-only import adapter: same exact Three module instance as the pinned source.
    p=out/'core/src/studio.mjs';s=p.read_text()
    s=replace(s,"import * as T from '../../vendor/sources/three/build/three.module.js';","import * as T from '../../geometry/three.module.js';");p.write_text(s)
    s=(out/'scene.js').read_text()
    s=replace(s,"import {stateAt,SPEC} from './scene-state.mjs';","import {stateAt,SPEC} from './scene-state.mjs';\nimport {roadMaterial,roadLighting,guardrail} from './core/road-environment-lab/road.mjs';")
    s=replace(s,"const fill=new THREE.DirectionalLight(0xc4dafa,1.8);fill.position.set(-10,7,-12);scene.add(fill);",
      "const fill=new THREE.DirectionalLight(0xc4dafa,1.8);fill.position.set(-10,7,-12);scene.add(fill);\nroadLighting(scene,{preset:'night',replaceLights:true});scene.fog.near=18;scene.fog.far=60;")
    s=replace(s,"const roadMat=new THREE.MeshLambertMaterial({color:0x4c5359,map:asphalt});","const roadMat=roadMaterial({size:128,seed:9142,repeat:[24,2]}).material;")
    s=replace(s,"const shoulderMat=new THREE.MeshLambertMaterial({color:0x3e4548});","const shoulderMat=new THREE.MeshStandardMaterial({color:0x41464a,roughness:.93,metalness:0});")
    s=replace(s,"const lineMat=new THREE.MeshBasicMaterial({color:0xbfb8a2});","const lineMat=roadMaterial({kind:'paint',size:64,seed:919,repeat:[1,1]}).material;")
    s=replace(s,"const road=new THREE.Group();scene.add(road);","const road=new THREE.Group();scene.add(road);\nconst terrain=new THREE.Mesh(new THREE.PlaneGeometry(82,42),new THREE.MeshLambertMaterial({color:0x25343b}));terrain.rotation.x=-Math.PI/2;terrain.position.y=-.24;scene.add(terrain);")
    s=replace(s,"if(mode==='reveal'){b(road,.085,.28,.10,x,.14,2.10,edgeMat,.01);b(road,.085,.28,.10,x,.14,-2.10,edgeMat,.01);}","")
    s=replace(s,"if(mode==='reveal'){const railMat=new THREE.MeshLambertMaterial({color:0x71808a});b(road,46,.09,.08,1,.23,2.1,railMat,.018);b(road,46,.09,.08,1,.23,-2.1,railMat,.018);}",
      "if(mode==='reveal'){const rails=new THREE.Group();road.add(rails);rails.scale.y=.32;for(const z of [-2.1,2.1])guardrail(rails,[[-22,z],[24,z]],{segments:48,posts:19,height:.74});}")
    # Exact traffic state, car construction and camera block remain original text after the environmental replacements.
    (out/'scene-refined.js').write_text(s)
    h=(out/'reveal.html').read_text();(out/'refined.html').write_text(replace(h,'src="./scene.js"','src="./scene-refined.js"'))
    assert all(sha(source/k)==v and sha(out/k)==v for k,v in PIN.items())
    report={'source_pins':PIN,'refined_scene_sha256':sha(out/'scene-refined.js'),'refined_html_sha256':sha(out/'refined.html'),
            'road_module_sha256':sha(out/'core/road-environment-lab/road.mjs'),'temporary_adapter_sha256':sha(out/'core/src/studio.mjs'),
            'scope':'environment-only replacements (including scaled W-profile rail and terrain ground); unchanged original traffic state, car geometry/materials, point lights and camera logic'}
    (out/'pins.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();prepare(a.source,a.out)
