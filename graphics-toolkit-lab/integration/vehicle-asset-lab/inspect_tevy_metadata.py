"""Pinned compressed asset metadata-only triage. Intentionally never decodes."""
import hashlib,json,math,pathlib,struct,sys
from inspect_data import read,require,pairs,reject_constant,nonnegative,indexed,digest
PIN="888340c9d14c2076639f40a339c4fe10913bd6afa5897538cdb6f6d58c314681"
META="06ca9e19884fa462e328ef417aa4a0a5e9a6224774df6080c2462b4aaf1bf1ba"
OBSERVED={"EXT_meshopt_compression","KHR_materials_clearcoat","KHR_materials_emissive_strength","KHR_materials_ior","KHR_materials_transmission","KHR_mesh_quantization","KHR_texture_basisu"}
REQUIRED={"EXT_meshopt_compression","KHR_mesh_quantization","KHR_texture_basisu"}
COMP_BYTES={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}
DIMS={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}
def check_meta(x,depth=0):
    require(depth<=32,"deep JSON")
    if type(x) is dict:
        require(len(x)<=1024,"object cap")
        for k,v in x.items():
            require(k.lower() not in ("uri","url"),"external reference field")
            check_meta(v,depth+1)
        if "extensions" in x:require(set(x["extensions"])<=OBSERVED,"unreviewed extension")
    elif type(x) is list:
        require(len(x)<=4096,"array cap")
        for v in x:check_meta(v,depth+1)
    elif type(x) is str:require(len(x)<=4096,"string cap")
    elif type(x) is float:require(math.isfinite(x),"nonfinite")
def inspect(base):
    metadata_bytes=read(base/"tevy-family-sedan.json",65536);require(digest(metadata_bytes)["sha256"]==META,"metadata drift")
    meta=json.loads(metadata_bytes);require(meta["license"]=="CC0-1.0" and meta["version"]==1,"provenance")
    f=next(f for f in meta["files"] if f["lod"]==1)
    b=read(base/"tevy-sedan-lod1.glb",1200000);require(len(b)==f["bytes"]==1006584 and digest(b)["sha256"]==f["sha256"]==PIN,"source identity")
    require(struct.unpack_from("<4sII",b)==(b"glTF",2,len(b)),"header")
    j,k=struct.unpack_from("<I4s",b,12);require(k==b"JSON" and j%4==0 and j<=262144 and 20+j+8<=len(b),"JSON chunk")
    n,k=struct.unpack_from("<I4s",b,20+j);require(k==b"BIN\0" and n%4==0 and 28+j+n==len(b),"BIN chunk")
    d=json.loads(b[20:20+j],object_pairs_hook=pairs,parse_constant=reject_constant);check_meta(d)
    raw=memoryview(b)[28+j:]
    require(d["asset"]["version"]=="2.0" and set(d["extensionsUsed"])==OBSERVED and set(d["extensionsRequired"])==REQUIRED,"extension/format change")
    # Only the compressed source buffer is physically present. Virtual buffer 1 is
    # a fallback allocation, not valid uncompressed geometry to pass to old gate.
    require(len(d["buffers"])==2 and d["buffers"][0]["byteLength"]==n,"physical buffer")
    fallback=d["buffers"][1];require(fallback["extensions"]["EXT_meshopt_compression"]["fallback"] is True and fallback["byteLength"]<=2*1024*1024,"fallback")
    views=d["bufferViews"];access=d["accessors"];require(len(views)<=512 and len(access)<=512,"geometry cap")
    ext_count=0;decoded_bytes=0
    for v in views:
        buf=indexed(d["buffers"],v["buffer"]);size=nonnegative(v["byteLength"]);off=nonnegative(v.get("byteOffset",0))
        require(size>0 and off+size<=buf["byteLength"],"view bounds")
        e=v.get("extensions",{}).get("EXT_meshopt_compression")
        if e is not None:
            require(v["buffer"]==1 and e["buffer"]==0,"compressed source/destination")
            c=nonnegative(e["count"]);stride=nonnegative(e["byteStride"]);o=nonnegative(e.get("byteOffset",0));z=nonnegative(e["byteLength"])
            require(0<c<=250000 and 0<stride<=256 and c*stride==size and 0<z and o+z<=len(raw),"compressed allocation/range")
            require(e["mode"] in ("ATTRIBUTES","TRIANGLES","INDICES") and e.get("filter","NONE") in ("NONE","OCTAHEDRAL","QUATERNION","EXPONENTIAL"),"unsupported mode/filter")
            ext_count+=1;decoded_bytes+=size
        else:require(v["buffer"]==0,"fallback read without decoder")
    require(decoded_bytes<=2*1024*1024,"total decoded view cap")
    total=0
    for a in access:
        require("sparse" not in a,"sparse not reviewed");v=indexed(views,a["bufferView"])
        count=nonnegative(a["count"]);off=nonnegative(a.get("byteOffset",0));es=COMP_BYTES[a["componentType"]]*DIMS[a["type"]]
        stride=v.get("byteStride",es)
        require(count>0 and stride>=es and off+stride*(count-1)+es<=v["byteLength"],"virtual accessor span")
        total+=count*DIMS[a["type"]]
    require(total<=2000000,"virtual accessor components cap")
    imgs=[]
    for i,im in enumerate(d["images"]):
        require(im["mimeType"]=="image/ktx2","unexpected format")
        v=indexed(views,im["bufferView"]);require(v["buffer"]==0 and not v.get("extensions"),"image buffer")
        off=v.get("byteOffset",0);tex=raw[off:off+v["byteLength"]]
        require(len(tex)>=80 and bytes(tex[:12])==b"\xabKTX 20\xbb\r\n\x1a\n","KTX2 header")
        fmt,type_size,w,h,depth,layers,faces,levels,supercomp=struct.unpack_from("<9I",tex,12)
        require(0<w<=2048 and 0<h<=2048 and depth==0 and layers in (0,1) and faces==1 and 1<=levels<=12 and 80+24*levels<=len(tex),"texture dimensions/levels")
        for l in range(levels):
            o,z,uz=struct.unpack_from("<3Q",tex,80+24*l)
            require(z>0 and o+z<=len(tex) and uz<=64*1024*1024,"KTX2 level bounds")
        imgs.append({"name":im["name"],"width":w,"height":h,"levels":levels,"supercompression":supercomp})
    for t in d["textures"]:indexed(imgs,t["extensions"]["KHR_texture_basisu"]["source"])
    tri=[]
    for m in d["meshes"]:
        count=0
        for p in m["primitives"]:
            require(p.get("mode",4)==4,"non-triangle primitive")
            a=indexed(access,p["attributes"]["POSITION"]);require(a["type"]=="VEC3","position type")
            for i in p["attributes"].values():require(indexed(access,i)["count"]==a["count"],"attribute count")
            q=indexed(access,p["indices"]);require(q["type"]=="SCALAR" and q["componentType"] in (5121,5123,5125) and q["count"]%3==0,"index metadata")
            indexed(d["materials"],p["material"]);count+=q["count"]//3
        tri.append(count)
    nodes=d["nodes"];seen=set()
    def visit(i,chain=()):
        require(i not in seen and i not in chain,"invalid graph")
        n=indexed(nodes,i);seen.add(i)
        require("skin" not in n and "camera" not in n,"skin/camera")
        for c in n.get("children",[]):visit(c,chain+(i,))
    for i in indexed(d["scenes"],d["scene"])["nodes"]:visit(i)
    require(len(seen)==len(nodes) and not d.get("skins") and not d.get("animations"),"graph/animations")
    count=sum(indexed(tri,n["mesh"]) for n in nodes if "mesh" in n)
    require(count==f["triangles"],"declared triangle count differs")
    return {"asset":digest(b),"official_metadata":digest(metadata_bytes),"license":"CC0-1.0","url":"https://tevy.dev"+f["path"],"required_extensions":sorted(REQUIRED),"physical_bin_bytes":len(raw),"virtual_fallback_bytes":fallback["byteLength"],
            "compressed_view_count":ext_count,"declared_decoded_bytes":decoded_bytes,"declared_drawn_triangles":count,"textures_metadata_only":imgs,
            "nodes":len(nodes),"meshes":len(d["meshes"]),"glass_material_transmission":d["materials"][18]["extensions"]["KHR_materials_transmission"],"named_mark_nodes":[n["name"] for n in nodes if "plate" in n.get("name","").lower()],
            "lamp_names":[n["name"] for n in nodes if "taillamp" in n.get("name","").lower()],
            "result":"HOLD_UNSUPPORTED_COMPRESSED_REQUIRED_EXTENSIONS_NOT_DECODED","render_ready":False,"public_ready":False,
            "limitations":["declared geometry metadata only; no decoded index/position/normal validation, KTX2 no decode, no runtime or visual review; source glass/plates fail policy"]}
if __name__=="__main__":print(json.dumps(inspect(pathlib.Path(sys.argv[1])),indent=2))
