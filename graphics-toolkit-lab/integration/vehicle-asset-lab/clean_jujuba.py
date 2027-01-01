"""Original bounded data-only clean Jujuba road vehicle, no loader/run."""
import collections,hashlib,json,math,pathlib,struct,sys
from inspect_data import parse,audit_geometry,read,inspect,digest,PINS,require

def access(d,raw,i):
    a=d["accessors"][i];v=d["bufferViews"][a["bufferView"]]
    f="<"+{5126:"f",5123:"H"}[a["componentType"]]*{"SCALAR":1,"VEC3":3}[a["type"]]
    off=v.get("byteOffset",0)+a.get("byteOffset",0)
    return list(struct.iter_unpack(f,raw[off:off+struct.calcsize(f)*a["count"]]))
def sub(a,b): return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def inspect_orientation(d,raw):
    out=[]
    for i,m in enumerate(d["meshes"]):
        for p in m["primitives"]:
            vs=access(d,raw,p["attributes"]["POSITION"]);ns=access(d,raw,p["attributes"]["NORMAL"]);ix=[x[0] for x in access(d,raw,p["indices"])]
            ed=collections.Counter();directed=collections.Counter();sgn=[0,0,0];vol=0
            for j in range(0,len(ix),3):
                a,b,c=ix[j:j+3]
                q=dot(cross(sub(vs[b],vs[a]),sub(vs[c],vs[a])),[sum(ns[t][k] for t in (a,b,c)) for k in range(3)])
                sgn[0 if q>1e-12 else 1 if q < -1e-12 else 2]+=1
                vol+=dot(vs[a],cross(vs[b],vs[c]))/6
                vv=[tuple(round(x*1e6) for x in vs[t]) for t in (a,b,c)]
                for aa,bb in zip(vv,vv[1:]+vv[:1]):ed[tuple(sorted((aa,bb)))]+=1;directed[(aa,bb)]+=1
            closed=set(ed.values())=={2} and all(directed[(bb,aa)]==n for (aa,bb),n in directed.items())
            require(sgn[1:]==[0,0],"normal versus winding mismatch")
            if closed:require(vol>0,"inward closed primitive")
            out.append({"mesh":i,"material":p["material"],"triangles":len(ix)//3,"normals_agree":sgn[0],"closed":closed,"signed_volume":vol if closed else None,"edge_incidence_counts":dict(collections.Counter(ed.values()))})
    return out
def actual_bounds(d,raw):
    bounds={};rays=[];global_low=[float("inf")]*3;global_high=[-float("inf")]*3
    def walk(i,offset=(0,0,0)):
        n=d["nodes"][i];require(not any(k in n for k in ("matrix","rotation","scale")),"unexpected transform")
        offset=[x+y for x,y in zip(offset,n.get("translation",[0,0,0]))]
        if "mesh" in n:
            low=[float("inf")]*3;hi=[-float("inf")]*3
            for p in d["meshes"][n["mesh"]]["primitives"]:
                vs=access(d,raw,p["attributes"]["POSITION"]);vs=[[x+y for x,y in zip(v,offset)] for v in vs]
                for v in vs:
                    for j,x in enumerate(v): low[j]=min(low[j],x);hi[j]=max(hi[j],x)
                if p["material"] in (0,1):
                    ix=[x[0] for x in access(d,raw,p["indices"])]
                    rays.extend([tuple(vs[ix[j+k]] for k in range(3)) for j in range(0,len(ix),3)])
            bounds[n["name"]]={"min":low,"max":hi}
            for j in range(3):global_low[j]=min(global_low[j],low[j]);global_high[j]=max(global_high[j],hi[j])
        for c in n.get("children",[]):walk(c,offset)
    for i in d["scenes"][d.get("scene",0)]["nodes"]:walk(i)
    samples=[]
    for x,z in [(0,0),(.2,0),(-.2,0),(0,.4),(0,-.4)]:
        hits=[]
        for p,q,r in rays:
            u=sub(q,p);v=sub(r,p);n=cross(u,v);den=u[0]*v[2]-u[2]*v[0]
            if abs(den)<1e-10:continue
            s=((x-p[0])*v[2]-(z-p[2])*v[0])/den;t=(u[0]*(z-p[2])-u[2]*(x-p[0]))/den
            if s>=-1e-7 and t>=-1e-7 and s+t<=1+1e-7:hits.append((p[1]+s*u[1]+t*v[1],n[1]))
        require(hits,"missing upper body surface")
        top=max(y for y,_ in hits);norm=[n for y,n in hits if abs(y-top)<1e-7]
        require(all(n>0 for n in norm),"inward highest body face")
        samples.append({"xz":[x,z],"top_y":top,"top_normal_y":norm})
    return {"min":global_low,"max":global_high,"node_bounds":bounds,"upper_rays":samples}
def clean(base):
    original=inspect(base,"jujuba");b=read(base/"jujuba.glb",PINS["jujuba"][2]);d,raw=parse(b);raw=bytes(raw)
    require([m["name"] for m in d["materials"]]==["Body","Glass","Housing","Black","Chrome","Plate","Headlights","Taillights","Headliner","Seat","Wheel","Shadow"],"material identity mismatch")
    require(d["nodes"][16]["name"]=="Shadow" and d["nodes"][16]["mesh"]==10 and len(d["nodes"])==17 and len(d["meshes"])==11,"shadow identity")
    # Source body texture has small grille/badge-like elements; source plate texture contains faux text.
    # Uniform opaque PBR surfaces remove all their texture references, including light masks.
    new={0:("DOT_BODY",[.085,.16,.23,1],.55,.32),1:("Glass",[.009,.015,.022,1],0,.32),
         5:("DOT_PLAIN_PANEL",[.085,.16,.23,1],.55,.32),6:("Headlights",[.72,.77,.8,1],.0,.27),
         7:("DOT_TAIL_RED_OFF",[.6,.012,.009,1],0,.3)}
    for i,(name,color,metal,rough) in new.items():
        d["materials"][i]={"name":name,"alphaMode":"OPAQUE","pbrMetallicRoughness":{"baseColorFactor":color,"metallicFactor":metal,"roughnessFactor":rough}}
    # Retain the original wheel PNG only after source texture inspection: stylized dark rubber & metallic rim, no legible marks.
    old=d["textures"][4];require(old["source"]==2 and d["images"][2]["name"]=="street_hatchback_jujuba_wheel","wheel texture identity")
    d["materials"][10]["pbrMetallicRoughness"]["baseColorTexture"]["index"]=0
    d["materials"][10]["pbrMetallicRoughness"]["roughnessFactor"]=.65
    old["source"]=0;d["textures"]=[old];d["images"]=[d["images"][2]]
    d["materials"].pop();d["nodes"].pop();d["meshes"].pop()
    d["scenes"][0]["nodes"].remove(16)
    for n in d["nodes"]:n.pop("extras",None) # no source part directives retained
    orientation=inspect_orientation(d,raw)
    bounds=actual_bounds(d,raw)
    require(abs(bounds["min"][1])<1e-6,"ground mismatch")
    require(bounds["node_bounds"]["Interior"]["max"][1]<bounds["max"][1],"interior protrudes beyond roof")
    jb=json.dumps(d,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode();jb+=b" "*((-len(jb))%4)
    padded=raw+b"\0"*((-len(raw))%4)
    out=struct.pack("<4sII",b"glTF",2,28+len(jb)+len(padded))+struct.pack("<I4s",len(jb),b"JSON")+jb+struct.pack("<I4s",len(padded),b"BIN\0")+padded
    dd,rr=parse(out);geom=audit_geometry(dd,rr)
    require(bytes(rr)==raw and not dd.get("extensionsUsed") and not dd.get("animations"),"binary mutation/extensions")
    require(sum("baseColorTexture" in m["pbrMetallicRoughness"] for m in dd["materials"])==1,"unexpected texture still bound")
    require([n["name"] for n in dd["nodes"] if "mesh" in n and any(pr.get("material")==7 for pr in dd["meshes"][n["mesh"]]["primitives"])]==["Taillights"],"tail lamp binding mismatch")
    return out,{"source":original["asset"],"source_revision":original["revision"],"source_license":original["license"],"derivative":digest(out),"BIN_unchanged":True,"BIN_sha256":hashlib.sha256(raw).hexdigest(),"material_edits":new,"remaining_image":"wheel only visually inspected extracted PNG (stylized rim/rubber no text observed)","removed_shadow_node_and_mesh":True,"geometry":geom,"orientation":orientation,"bounds":bounds,"visual_review":"HOLD; source is retro low-poly, body texture now intentionally plain; actual exterior marks, proportions and empty cabin need real local review","render_ready":False,"public_ready":False}
if __name__=="__main__":
    p=pathlib.Path(sys.argv[1]);b,r=clean(p)
    with (p/"jujuba-clean-v1.glb").open("xb") as f:f.write(b)
    print(json.dumps(r,indent=2))
