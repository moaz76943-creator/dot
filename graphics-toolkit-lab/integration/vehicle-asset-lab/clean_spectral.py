"""Build a data-only, non-production derivative of exactly pinned CC0 Spectral.
No loader, rendering, network, installation or upstream executable code.
"""
import copy, hashlib, json, pathlib, struct, sys
from inspect_data import PINS, parse, audit_geometry, inspect, digest, read, require

EXPECTED = {61:"Badge_Side_Left",62:"Badge_Side_Right",63:"Badge_Rear",64:"Rear_Plate",65:"Plate_Text"}
HUBS = {79:"Rear_Left_Hub_Cap",97:"Rear_Right_Hub_Cap",115:"Front_Left_Hub_Cap",133:"Front_Right_Hub_Cap",258:"Wheel_Hub"}
BARS = {172:"Tail_Light_Bar_-1",180:"Tail_Light_Bar_1"}
LINES = {195:"Rear_Left_Brake_Line",206:"Rear_Right_Brake_Line",217:"Front_Left_Brake_Line",228:"Front_Right_Brake_Line"}
GLASS = [1,2]
def build(base):
    result=inspect(base,"spectral")
    b=read(base/"spectral.glb",PINS["spectral"][2])
    d,raw=parse(b); raw=bytes(raw)
    original_data_hash=hashlib.sha256(raw).hexdigest()
    for group in (EXPECTED,HUBS,BARS,LINES):
        for i,name in group.items(): require(d["nodes"][i]["name"]==name,"pinned name mismatch")
    removed_meshes={d["nodes"][i]["mesh"] for i in EXPECTED}
    require(len(removed_meshes)==len(EXPECTED) and all(not d["nodes"][i].get("children") for i in EXPECTED),"unexpected mark structure")
    mats=d["materials"]
    tail=copy.deepcopy(mats[18]); tail["name"]="DOT_TAIL_BAR_RED_OFF"
    tail["extensions"]["KHR_materials_emissive_strength"]["emissiveStrength"]=0
    new_tail=len(mats); mats.append(tail)
    changed_nodes=[]
    def replace_material(i,old,new):
        m=d["nodes"][i]["mesh"]; selected=d["meshes"][m]
        require(sum(n.get("mesh")==m for n in d["nodes"])==1,"shared mesh; refuse unsafe assignment")
        require(all(p.get("material")==old for p in selected["primitives"]),"material binding mismatch")
        for p in selected["primitives"]: p["material"]=new
        changed_nodes.append({"source_index":i,"name":d["nodes"][i]["name"],"from":old,"to":new})
    for i in BARS: replace_material(i,18,new_tail)
    for i in HUBS: replace_material(i,7,4)
    for i in LINES: replace_material(i,18,19)
    for i in GLASS:
        m=mats[i]; p=m["pbrMetallicRoughness"]
        require("KHR_materials_transmission" in m["extensions"],"glass extension missing")
        del m["extensions"]["KHR_materials_transmission"]
        m["alphaMode"]="OPAQUE"; p["baseColorFactor"]=[0.009,0.015,0.022,1]
        p["metallicFactor"]=0.; p["roughnessFactor"]=0.32
        m["extensions"]["KHR_materials_clearcoat"]["clearcoatFactor"]=0.
    d["extensionsUsed"].remove("KHR_materials_transmission")
    emission_changes=[]
    for i,m in enumerate(mats):
        e=m.get("extensions",{}).get("KHR_materials_emissive_strength")
        if e and e["emissiveStrength"]!=0:
            emission_changes.append({"index":i,"from":e["emissiveStrength"],"to":0})
            e["emissiveStrength"]=0
    clips=[x["name"] for x in d.pop("animations",[])]
    node_map={i:j for j,i in enumerate(i for i in range(len(d["nodes"])) if i not in EXPECTED)}
    mesh_map={i:j for j,i in enumerate(i for i in range(len(d["meshes"])) if i not in removed_meshes)}
    nodes=[]
    for i,n in enumerate(d["nodes"]):
        if i in EXPECTED: continue
        if "children" in n: n["children"]=[node_map[c] for c in n["children"] if c in node_map]
        if "mesh" in n: n["mesh"]=mesh_map[n["mesh"]]
        nodes.append(n)
    d["nodes"]=nodes
    d["meshes"]=[m for i,m in enumerate(d["meshes"]) if i in mesh_map]
    for scene in d["scenes"]: scene["nodes"]=[node_map[i] for i in scene["nodes"] if i in node_map]
    # Do not rewrite original binary. Removed geometry bytes remain unreachable through
    # the scene mesh graph and are still subjected to the bounded numeric audit.
    jb=json.dumps(d,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
    jb+=b" "*((-len(jb))%4); padded=raw+b"\0"*((-len(raw))%4)
    out=struct.pack("<4sII",b"glTF",2,28+len(jb)+len(padded))+struct.pack("<I4s",len(jb),b"JSON")+jb+struct.pack("<I4s",len(padded),b"BIN\0")+padded
    dd,rr=parse(out); stats=audit_geometry(dd,rr)
    require(hashlib.sha256(rr).hexdigest()==original_data_hash,"BIN drift")
    require(not dd.get("animations") and "KHR_materials_transmission" not in dd["extensionsUsed"],"unexpected animation or transmission")
    require(all(not any(k in n["name"].lower() for k in ("badge","plate_text","rear_plate","logo","brand","letter")) for n in dd["nodes"]),"remaining named mark")
    def bound(mat):
        return {n["name"] for n in dd["nodes"] if "mesh" in n and any(p.get("material")==mat for p in dd["meshes"][n["mesh"]]["primitives"])}
    require(bound(new_tail)==set(BARS.values()) and not bound(18) and not bound(7),"unexpected lamp/mark binding")
    require(all(m.get("extensions",{}).get("KHR_materials_emissive_strength",{}).get("emissiveStrength",0)==0 for m in dd["materials"]),"emission not off")
    report={"source":result["asset"],"source_revision":result["revision"],"source_license":result["license"],"derivative":digest(out),
            "unchanged_bin_sha256":original_data_hash,"removed_source_nodes":EXPECTED,"removed_mesh_indices":sorted(removed_meshes),
            "material_binding_edits":changed_nodes,"glass_material_indices":GLASS,"glass_transmission_removed":True,"glass_alpha_mode":"OPAQUE","glass_rgb":[0.009,0.015,0.022],"glass_roughness":0.32,
            "original_emission_edits":emission_changes,"new_tail_material_index":new_tail,"new_tail_nodes":sorted(bound(new_tail)),"removed_clips":clips,"geometry":stats,
            "visual_review":"HOLD: actual geometry identity, marks including hub geometry, opaque glazing, wheel contact, no characters and brakes require visual test",
            "render_ready":False,"public_ready":False,"limitations":["same limited data-only checker","source BIN retained including unreachable removed mesh bytes","no visual inspection","no CPU benchmark"]}
    return out,report
if __name__=="__main__":
    p=pathlib.Path(sys.argv[1]); out,report=build(p)
    target=p/"spectral-clean-v1.glb"
    with target.open("xb") as f: f.write(out)
    print(json.dumps(report,indent=2))
