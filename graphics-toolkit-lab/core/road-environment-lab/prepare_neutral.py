"""Create a material/light-only follow-up from the exact reviewed temporary B fixture."""
from pathlib import Path
import argparse,hashlib,shutil,json
from prepare_pair import PIN,replace,sha
PIN_B='f5d26d5c8cf612eedcb49a820908c88b80a37c223d87334203ec13217f8e1fc9'
def prepare(src:Path,out:Path):
    src=src.resolve(strict=True);out=out.absolute()
    if out.exists() or out.parent.resolve(strict=True)!=out.parent:raise ValueError('fresh output required')
    pins=dict(PIN,**{'scene-refined.js':PIN_B,'refined.html':'9f36433fbde27c68dda75f241541997b66d8bc8790dbcd49a81c8601bb15f522',
      'core/road-environment-lab/road.mjs':'ca4a275eed6f56c2e00830cf16c8b3c8c74426de452cb434d50e417b21c3c06b',
      'core/src/studio.mjs':'7d39e67355191b754063bcf4c1541cb7728990e3b891cfc153fbf0a8b1a35e35'})
    for rel,want in pins.items():
        p=src/rel
        if p.resolve(strict=True)!=p or sha(p)!=want:raise ValueError('fixture source drift '+rel)
    out.mkdir()
    for rel in (*pins,'core/src/timing.mjs'):
        p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src/rel,p)
    shutil.copyfile(Path(__file__).with_name('neutral-road.mjs'),out/'core/road-environment-lab/neutral-road.mjs')
    s=(out/'scene-refined.js').read_text()
    s=replace(s,"import {roadMaterial,roadLighting,guardrail} from './core/road-environment-lab/road.mjs';",
      "import {guardrail} from './core/road-environment-lab/road.mjs';\nimport {neutralRoadMaterial as roadMaterial,neutralRoadLighting as roadLighting,neutralRailMaterial} from './core/road-environment-lab/neutral-road.mjs';")
    s=replace(s,"roadLighting(scene,{preset:'night',replaceLights:true});","roadLighting(scene,{replaceLights:true});")
    s=replace(s,"new THREE.MeshLambertMaterial({color:0x25343b})","new THREE.MeshLambertMaterial({color:0x35434a})")
    s=replace(s,"guardrail(rails,[[-22,z],[24,z]],{segments:48,posts:19,height:.74});","neutralRailMaterial(guardrail(rails,[[-22,z],[24,z]],{segments:48,posts:19,height:.74}));")
    (out/'scene-neutral.js').write_text(s)
    (out/'neutral.html').write_text(replace((out/'refined.html').read_text(),'src="./scene-refined.js"','src="./scene-neutral.js"'))
    assert all(sha(src/k)==v and sha(out/k)==v for k,v in pins.items())
    (out/'neutral-pins.json').write_text(json.dumps({'source_b_scene_sha256':PIN_B,'source_state_sha256':pins['scene-state.mjs'],'scene_neutral_sha256':sha(out/'scene-neutral.js'),'neutral_module_sha256':sha(out/'core/road-environment-lab/neutral-road.mjs'),'scope':'material/light only changes from pinned B; geometry/camera/traffic state untouched'},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();prepare(a.source,a.out)
