"""Read-only metadata/geometry inspection of two exact bounded reviewed-source GLBs.
Not a complete glTF validator or a renderer; no import, render, decompression or network.
"""
import hashlib, json, math, pathlib, struct, sys, zlib
PINS = {
 "spectral": ("34499c501908818a2b08e589a7aecf963343cee7", "spectral_gt_rs_game_ready.glb", 8388608, "f5b814848453a6c75a48f5047fdadaa7bdc78969", "8f40c549094ff25ff1e2a8cdc597f29f78195b9a"),
 "jujuba": ("8cfbbb49c0f230852fe197ba0ae6ce880e5bd277", "models/street_hatchback_jujuba.glb", 1048576, "532e412da34e896e2a9a3453430006dfeae18d28", "6ca207ef004cb69d03041e7e5c288a2be4968045"),
}
ALLOWED = {"KHR_materials_clearcoat", "KHR_materials_transmission", "KHR_materials_emissive_strength"}
COMPS = {5123: ("H",2), 5126:("f",4)}
DIM = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}
def require(condition, message):
    if not condition:
        raise ValueError(message)
def digest(b):
    return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def read(path,cap):
    require(path.is_file() and not path.is_symlink(), "not regular local file")
    with path.open("rb") as f:
        b=f.read(cap+1)
    require(len(b)<=cap,"oversized file")
    return b
def pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key")
        d[k]=v
    return d
def reject_constant(v):
    raise ValueError("nonfinite JSON")
def metadata(x,depth=0):
    require(depth<=32,"deep metadata")
    if type(x) is dict:
        require(len(x)<=1024,"oversized object")
        for k,v in x.items():
            require(k.lower()!="uri" and k.lower()!="url","URI field rejected")
            metadata(v,depth+1)
        if "extensions" in x:
            require(set(x["extensions"])<=ALLOWED,"unsupported extension")
    elif type(x) is list:
        require(len(x)<=4096,"oversized array")
        for v in x: metadata(v,depth+1)
    elif isinstance(x,float): require(math.isfinite(x),"nonfinite JSON value")
    elif isinstance(x,str): require(len(x)<=4096,"oversized string")
def indexed(seq,i):
    require(type(i) is int and 0<=i<len(seq),"invalid index")
    return seq[i]
def nonnegative(x):
    require(type(x) is int and x>=0,"invalid count/offset")
    return x
def parse(b):
    require(len(b)>=28,"short GLB")
    magic,ver,size=struct.unpack_from("<4sII",b)
    require((magic,ver,size)==(b"glTF",2,len(b)),"magic/version/length")
    n,k=struct.unpack_from("<I4s",b,12)
    require(k==b"JSON" and n%4==0 and n<=524288 and 20+n+8<=len(b),"first chunk")
    m,k=struct.unpack_from("<I4s",b,20+n)
    require(k==b"BIN\0" and m%4==0 and 28+n+m==len(b),"BIN chunk")
    d=json.loads(b[20:20+n],object_pairs_hook=pairs,parse_constant=reject_constant)
    metadata(d)
    require(d["asset"]["version"]=="2.0","wrong asset version")
    require(not d.get("extensionsRequired") and set(d.get("extensionsUsed",[]))<=ALLOWED,"unsupported required extension")
    require(len(d["buffers"])==1 and 0<=m-d["buffers"][0]["byteLength"]<=3,"buffer length")
    return d,memoryview(b)[28+n:28+n+d["buffers"][0]["byteLength"]]
def png(blob):
    require(bytes(blob[:8])==b"\x89PNG\r\n\x1a\n","PNG signature")
    p=8; dims=None; ended=False
    while p+12<=len(blob):
        n,k=struct.unpack_from(">I4s",blob,p); end=p+12+n
        require(end<=len(blob),"PNG chunk bounds")
        require(zlib.crc32(blob[p+4:p+8+n])&0xffffffff==struct.unpack_from(">I",blob,p+8+n)[0],"PNG CRC")
        if p==8:
            require(k==b"IHDR" and n==13,"PNG IHDR")
            dims=struct.unpack_from(">II",blob,p+8)
            require(all(0<v<=2048 for v in dims),"texture dimension cap")
        if k==b"IEND":
            require(n==0 and end==len(blob),"PNG trailing data"); ended=True; break
        p=end
    require(ended and dims is not None,"PNG incomplete")
    return list(dims)
def audit_geometry(d,raw):
    views=d["bufferViews"]; access=d["accessors"]; nodes=d["nodes"]; meshes=d["meshes"]
    require(len(nodes)<=512 and len(meshes)<=512 and len(access)<=1024 and len(views)<=1024,"complexity cap")
    ranges=[]
    for v in views:
        off=nonnegative(v.get("byteOffset",0)); n=nonnegative(v["byteLength"])
        require(v["buffer"]==0 and 0<n and off+n<=len(raw),"buffer view")
        require("byteStride" not in v,"interleaved layout not supported by this check")
        ranges.append((off,n))
    values=[]; total_components=0
    for a in access:
        require("sparse" not in a and not a.get("normalized",False),"unsupported accessor")
        fmt,width=COMPS[a["componentType"]]; dim=DIM[a["type"]]
        off,n=indexed(ranges,a["bufferView"])
        offset=nonnegative(a.get("byteOffset",0)); count=nonnegative(a["count"])
        total_components+=count*dim
        require(0<count and total_components<=2500000 and offset+count*dim*width<=n and (off+offset)%width==0,"accessor bounds")
        vals=[x for x in struct.iter_unpack("<"+fmt*dim,raw[off+offset:off+offset+count*dim*width])]
        if fmt=="f":
            require(all(math.isfinite(x) and abs(x)<1e7 for v in vals for x in v),"nonfinite or extreme accessor")
        for key,func in [("min",min),("max",max)]:
            if key in a:
                require(len(a[key])==dim and all(math.isclose(func(v[j] for v in vals),a[key][j],rel_tol=1e-5,abs_tol=1e-6) for j in range(dim)),"declared min/max mismatch")
        values.append(vals)
    tri=[]
    for mesh in meshes:
        count=0
        for pr in mesh["primitives"]:
            require(pr.get("mode",4)==4 and not pr.get("targets"),"unsupported primitive")
            a=indexed(access,pr["attributes"]["POSITION"])
            require(a["type"]=="VEC3" and a["componentType"]==5126,"bad position data")
            for k,i in pr["attributes"].items():
                require(indexed(access,i)["count"]==a["count"],"attribute count mismatch")
            if "indices" in pr:
                ix=indexed(access,pr["indices"]); idx=indexed(values,pr["indices"])
                require(ix["type"]=="SCALAR" and ix["componentType"]==5123 and all(0<=v[0]<a["count"] for v in idx),"vertex index bounds")
                n=len(idx)
            else: n=a["count"]
            require(n%3==0,"triangle index count")
            if "material" in pr: indexed(d["materials"],pr["material"])
            count+=n//3
        tri.append(count)
    seen=set()
    def visit(i,chain=()):
        require(i not in chain and i not in seen, "cycle or shared node")
        node=indexed(nodes,i); seen.add(i)
        for key,dim in [("translation",3),("rotation",4),("scale",3),("matrix",16)]:
            if key in node:
                require(len(node[key])==dim and all(type(x) in (int,float) and math.isfinite(x) and abs(x)<1e7 for x in node[key]),"node transform")
        require("camera" not in node and "skin" not in node,"camera/skin unsupported")
        for c in node.get("children",[]): visit(c,chain+(i,))
    for i in indexed(d["scenes"],d.get("scene",0))["nodes"]: visit(i)
    require(len(seen)==len(nodes),"orphan node")
    drawn=sum(indexed(tri,n["mesh"]) for n in nodes if "mesh" in n)
    require(drawn<=200000,"one model triangle cap")
    images=[]
    for item in d.get("images",[]):
        require(item["mimeType"]=="image/png","image MIME")
        off,n=indexed(ranges,item["bufferView"])
        dims=png(raw[off:off+n])
        images.append({"name":item.get("name"),"dimensions":dims})
    require(sum(i["dimensions"][0]*i["dimensions"][1]*4 for i in images)<=64*1024*1024,"texture budget")
    for t in d.get("textures",[]):
        indexed(images,t["source"])
        if "sampler" in t: indexed(d["samplers"],t["sampler"])
    for m in d.get("materials",[]):
        for block in [m,m.get("pbrMetallicRoughness",{})]:
            for key,val in block.items():
                if key.endswith("Texture"): indexed(d["textures"],val["index"])
    for anim in d.get("animations",[]):
        for s in anim["samplers"]:
            require(indexed(access,s["input"])["type"]=="SCALAR","animation input")
            indexed(access,s["output"])
        for c in anim["channels"]:
            indexed(anim["samplers"],c["sampler"])
            indexed(nodes,c["target"]["node"])
    return {"nodes":len(nodes),"meshes":len(meshes),"accessors":len(access),"triangle_count_unique":sum(tri),"triangle_count_node_instances":drawn,
            "image_metadata_crc_only":images,"animation_count":len(d.get("animations",[]))}
def inspect(base,key):
    pin,path,cap,blob,licblob=PINS[key]
    b=read(base/(key+".glb"),cap); lic=read(base/(key+"-LICENSE"),16384)
    tree=json.loads(read(base/(key+"-tree.json"),2*1024*1024))
    require(tree["sha"]==pin and not tree.get("truncated"),"tree identity")
    for name,bb,sha in [(path,b,blob),("LICENSE",lic,licblob)]:
        entry=next(x for x in tree["tree"] if x["path"]==name)
        require(entry["type"]=="blob" and entry["mode"]=="100644" and entry["size"]==len(bb) and entry["sha"]==sha==digest(bb)["git_blob"],"pinned blob mismatch")
    require(b"CC0" in lic,"missing CC0")
    d,raw=parse(b); geometry=audit_geometry(d,raw)
    mats=d["materials"]
    def bindings(i):
        return [n.get("name") for n in d["nodes"] if "mesh" in n and any(pr.get("material")==i for pr in d["meshes"][n["mesh"]]["primitives"])]
    windows=[]
    for i,m in enumerate(mats):
        if "glass" in m.get("name","").lower():
            windows.append({"material_index":i,"name":m["name"],"alpha_mode":m.get("alphaMode","OPAQUE"),"alpha":m.get("pbrMetallicRoughness",{}).get("baseColorFactor",[1,1,1,1])[-1],
                            "transmission":m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0),"nodes":bindings(i)})
    lights=[{"material_index":i,"name":m["name"],"nodes":bindings(i),"emissive_factor":m.get("emissiveFactor"),"emissive_strength":m.get("extensions",{}).get("KHR_materials_emissive_strength",{}).get("emissiveStrength",1)} for i,m in enumerate(mats) if "tail" in m.get("name","").lower()]
    marks=[{"index":i,"name":n.get("name")} for i,n in enumerate(d["nodes"]) if any(k in n.get("name","").lower() for k in ("badge","plate_text","rear_plate","logo","brand","letter"))]
    mark_materials=[{"index":i,"name":m["name"],"nodes":bindings(i)} for i,m in enumerate(mats) if "plate" in m.get("name","").lower() or "badge" in m.get("name","").lower()]
    return {"revision":pin,"path":path,"asset":digest(b),"license":digest(lic),"geometry":geometry,
            "extensions_used":d.get("extensionsUsed",[]),"external_uri_fields":False,"glass":windows,"taillights":lights,
            "mark_nodes":marks,"mark_materials":mark_materials,
            "data_structure":"PASS_LIMITED_CHECKS_NOT_FULL_VALIDATOR","visual_policy":"HOLD_NONOPAQUE_GLASS_AND_MARKS",
            "render_ready":False,"public_ready":False,"limitations":["not full specification validator","no image decoding","no visual review nor guarantee no character geometry based on names","no loader/runtime test"]}
if __name__=="__main__":
    print(json.dumps({k:inspect(pathlib.Path(sys.argv[1]),k) for k in PINS},indent=2))
