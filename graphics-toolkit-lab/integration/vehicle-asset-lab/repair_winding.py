"""Original, one-shot bounded repair of pinned derivative-v1 source defects.
Data-only geometry correction; no external engine or code execution.
"""
import collections, hashlib,json, math,pathlib,struct,sys
from inspect_data import parse, audit_geometry, digest, require, read

V1="93bad95889f87edab33339400648a7704bc4e04cdb1ef529badf398886ca2a38"
SHELLS={1:("BODY_Shell_Hero",0,1,2),2:("CABIN_Roof_Shell",3,4,5)}
# Original 138..165 cockpit leaves and 257..262 steering subtree; v1 removed five earlier leaves.
COCKPIT=("Cockpit_Floor","Center_Tunnel","Dashboard_Core","Dashboard_Accent","Center_Display","Dash_Vent_-0.42","Dash_Vent_-0.14","Dash_Vent_0.14","Dash_Vent_0.42","Driver_Seat_Base","Driver_Seat_Back","Driver_Seat_Bolster_Outer","Driver_Seat_Bolster_Inner","Driver_Headrest","Driver_Shoulder_Belt","Passenger_Seat_Base","Passenger_Seat_Back","Passenger_Seat_Bolster_Outer","Passenger_Seat_Bolster_Inner","Passenger_Headrest","Passenger_Shoulder_Belt","Digital_Gauge_Cluster","Shift_Selector","Door_Panel_-0.72","Door_Accent_-0.72","Door_Panel_0.72","Door_Accent_0.72","Rear_View_Mirror","Steering_Wheel","Wheel_Hub","Wheel_Spoke_0","Wheel_Spoke_2.0943951023931953","Wheel_Spoke_4.1887902047863905","STEERING_INPUT_CTRL")
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def acc(d,raw,i):
    a=d["accessors"][i];v=d["bufferViews"][a["bufferView"]]
    fmt="<"+{5126:"f",5123:"H"}[a["componentType"]]*{"SCALAR":1,"VEC3":3}[a["type"]]
    width=struct.calcsize(fmt);off=v.get("byteOffset",0)+a.get("byteOffset",0);end=off+width*a["count"]
    require(v["byteLength"]==end-off and not a.get("byteOffset") and "byteStride" not in v,"non-isolated accessor")
    require(sum(x["bufferView"]==a["bufferView"] for x in d["accessors"])==1,"shared bufferView")
    for j,w in enumerate(d["bufferViews"]):
        if j!=a["bufferView"]:
            wo=w.get("byteOffset",0);we=wo+w["byteLength"]
            require(end<=wo or off>=we,"overlapping binary range")
    return off,end,fmt,list(struct.iter_unpack(fmt,raw[off:end]))
def shell_metrics(vs,ns,idx):
    tris=[idx[k:k+3] for k in range(0,len(idx),3)]
    incidences=collections.Counter();directed=collections.Counter()
    volume=0.;agree=0
    for a,b,c in tris:
        volume+=dot(vs[a],cross(vs[b],vs[c]))/6
        n=cross(sub(vs[b],vs[a]),sub(vs[c],vs[a]))
        agree+=dot(n,tuple(sum(ns[j][k] for j in (a,b,c)) for k in range(3)))>1e-12
        ks=[tuple(round(q*1e6) for q in vs[x]) for x in (a,b,c)]
        for aa,bb in zip(ks,ks[1:]+ks[:1]):
            incidences[tuple(sorted((aa,bb)))]+=1;directed[(aa,bb)]+=1
    require(set(incidences.values())=={2} and all(directed[(a,b)]==directed[(b,a)] for a,b in directed),"not oriented closed shell")
    require(agree==len(tris),"face/vertex orientation mismatch")
    hits=[]
    # Rays are vertical, at known interior positions of both source shells.
    for x,z in [(-.86,.43),(-.86,-.43),(-.5,0),(0,.4),(0,0)]:
        h=[]
        for a,b,c in tris:
            p,q,r=(vs[j] for j in (a,b,c));u=sub(q,p);v=sub(r,p);n=cross(u,v)
            den=u[0]*v[2]-u[2]*v[0]
            if abs(den)<1e-10:continue
            s=((x-p[0])*v[2]-(z-p[2])*v[0])/den;t=(u[0]*(z-p[2])-u[2]*(x-p[0]))/den
            if s>=-1e-7 and t>=-1e-7 and s+t<=1+1e-7: h.append((p[1]+s*u[1]+t*v[1],n[1]))
        require(len(h)>=2,"ray missed closed shell")
        top=max(y for y,_ in h);bottom=min(y for y,_ in h)
        top_normals=[n for y,n in h if abs(y-top)<1e-7];bottom_normals=[n for y,n in h if abs(y-bottom)<1e-7]
        hits.append({"xz":[x,z],"top_y":top,"bottom_y":bottom,"top_normal_y":top_normals,"bottom_normal_y":bottom_normals})
    return {"signed_volume":volume,"triangles":len(tris),"closed_edge_count":len(incidences),"winding_agrees_with_normals":agree,"rays":hits}
def patch(base):
    orig=read(base/"spectral-clean-v1.glb",8388608)
    require(digest(orig)["sha256"]==V1,"not pinned derivative")
    d,raw=parse(orig);raw=bytes(raw);mut=bytearray(raw)
    stats=[];patch_ranges=[]
    for i,(name,pidx,nidx,iidx) in SHELLS.items():
        node=d["nodes"][i];require(node["name"]==name and set(node)=={"mesh","name"},"shell node changed")
        p=d["meshes"][node["mesh"]]["primitives"]
        require(len(p)==1 and p[0]["attributes"]=={"POSITION":pidx,"NORMAL":nidx} and p[0]["indices"]==iidx,"shell mesh contract")
        po,pe,pf,vs=acc(d,raw,pidx);no,ne,nf,ns=acc(d,raw,nidx);io,ie,ixf,it=acc(d,raw,iidx)
        idx=[v[0] for v in it];before=shell_metrics(vs,ns,idx)
        require(before["signed_volume"]<0 and all(all(n<0 for n in r["top_normal_y"]) and all(n>0 for n in r["bottom_normal_y"]) for r in before["rays"]),"expected inward source")
        ns2=[tuple(-x for x in n) for n in ns]
        idx2=[a for j in range(0,len(idx),3) for a in (idx[j],idx[j+2],idx[j+1])]
        mut[no:ne]=b"".join(struct.pack(nf,*n) for n in ns2)
        mut[io:ie]=b"".join(struct.pack(ixf,n) for n in idx2)
        a=d["accessors"][nidx]
        if "min" in a or "max" in a:
            require("min" in a and "max" in a,"normal range metadata")
            a["min"],a["max"]=[-x for x in a["max"]],[-x for x in a["min"]]
        after=shell_metrics(vs,ns2,idx2)
        require(math.isclose(after["signed_volume"],-before["signed_volume"],rel_tol=1e-12) and all(all(n>0 for n in r["top_normal_y"]) and all(n<0 for n in r["bottom_normal_y"]) for r in after["rays"]),"outward proof failed")
        require(mut[po:pe]==raw[po:pe],"position changed")
        patch_ranges += [(no,ne),(io,ie)]
        stats.append({"name":name,"before":before,"after":after,"position_sha256":hashlib.sha256(raw[po:pe]).hexdigest(),"normal_range":[no,ne],"index_range":[io,ie]})
    # Graph surgery removes only explicitly named interior objects; verifies exact closed subtree first.
    drop=list(range(133,161))+list(range(252,258))
    require([d["nodes"][i]["name"] for i in drop]==list(COCKPIT),"interior node identity changed")
    excluded=set(drop)
    for i in drop:
        require(set(d["nodes"][i].get("children",[]))<=excluded,"interior controls contain exterior")
    dropped_meshes={d["nodes"][i]["mesh"] for i in drop if "mesh" in d["nodes"][i]}
    require(not any(n.get("mesh") in dropped_meshes for i,n in enumerate(d["nodes"]) if i not in excluded),"interior shares exterior mesh")
    nm={i:j for j,i in enumerate(i for i in range(len(d["nodes"])) if i not in excluded)}
    mm={i:j for j,i in enumerate(i for i in range(len(d["meshes"])) if i not in dropped_meshes)}
    nodes=[]
    for i,n in enumerate(d["nodes"]):
        if i in excluded:continue
        if "children" in n:n["children"]=[nm[c] for c in n["children"] if c in nm]
        if "mesh" in n:n["mesh"]=mm[n["mesh"]]
        nodes.append(n)
    d["nodes"]=nodes;d["meshes"]=[m for i,m in enumerate(d["meshes"]) if i in mm]
    for scene in d["scenes"]:scene["nodes"]=[nm[i] for i in scene["nodes"] if i in nm]
    # Byte identity of all non-specified BIN ranges.
    last=0
    for lo,hi in sorted(patch_ranges):
        require(lo>=last and raw[last:lo]==mut[last:lo],"unexpected BIN mutation")
        last=hi
    require(raw[last:]==mut[last:],"unexpected trailing mutation")
    jb=json.dumps(d,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode();jb+=b" "*((-len(jb))%4)
    padded=bytes(mut)+b"\0"*((-len(mut))%4)
    out=struct.pack("<4sII",b"glTF",2,28+len(jb)+len(padded))+struct.pack("<I4s",len(jb),b"JSON")+jb+struct.pack("<I4s",len(padded),b"BIN\0")+padded
    dd,rr=parse(out);geometry=audit_geometry(dd,rr)
    require(all(not any(k in n["name"].lower() for k in ("badge","plate_text","rear_plate","logo","brand","letter","headrest","steering_input_ctrl")) for n in dd["nodes"]),"unexpected marked/protruding node")
    require(not dd.get("animations") and "KHR_materials_transmission" not in dd["extensionsUsed"],"reintroduced glass/animation")
    tail={n["name"] for n in dd["nodes"] if "mesh" in n and any(p.get("material")==23 for p in dd["meshes"][n["mesh"]]["primitives"])}
    require(tail=={"Tail_Light_Bar_-1","Tail_Light_Bar_1"},"tail lamp binding drift")
    return out,{"source_v1":digest(orig),"derivative_v2":digest(out),"shells":stats,"dropped_interior_nodes":list(COCKPIT),"dropped_meshes_count":len(dropped_meshes),"only_Bin_patch_ranges":patch_ranges,"geometry":geometry,
                "unchanged_exterior_positions_and_other_bytes":True,"no_named_marks":True,"no_transmission":True,"visual_hold":True,
                "limitations":"Mathematical geometry repair only; actual exterior framing, body styling, no visible marks, lamp state, wheel protrusion, CPU and video quality still need visual review."}
if __name__=="__main__":
    base=pathlib.Path(sys.argv[1]);b,r=patch(base)
    with (base/"spectral-clean-v2.glb").open("xb") as f:f.write(b)
    print(json.dumps(r,indent=2))
