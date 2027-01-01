"""Read-only measurement of actual captured beauty images and isolated geometry-ID passes."""
from pathlib import Path
import hashlib,json,statistics,sys
from PIL import Image
folder=Path(sys.argv[1])
capture=json.loads((folder/"capture.json").read_text())
records=[]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stats(values):
    values.sort();n=len(values)
    return {"mean":statistics.fmean(values),"std":statistics.pstdev(values),"p10":values[int(.1*(n-1))],
            "p90":values[int(.9*(n-1))],"luma_ge_250_fraction":sum(x>=250 for x in values)/n}
for item in capture["records"]:
    a=folder/item["name"];b=folder/item["mask"]
    assert digest(a)==item["pngSha256"] and digest(b)==item["maskSha256"]
    beauty=Image.open(a).convert("RGB");mask=Image.open(b).convert("RGB")
    w,h=mask.size;assert (w,h)==(540,960) and beauty.size==mask.size
    m=mask.load();p=beauty.load();boxes=[{"name":"steel","min_x":w,"min_y":h,"max_x":-1,"max_y":-1,"count":0,"luma":[]},{"name":"ceramic","min_x":w,"min_y":h,"max_x":-1,"max_y":-1,"count":0,"luma":[]}]
    for y in range(h):
        for x in range(w):
            color=m[x,y]
            if color==(0,0,0):continue
            assert color in ((255,0,0),(0,255,0)),f"unexpected mask pixel {color}"
            r=boxes[0 if color[0]==255 else 1];r["count"]+=1
            r["min_x"]=min(r["min_x"],x);r["min_y"]=min(r["min_y"],y);r["max_x"]=max(r["max_x"],x);r["max_y"]=max(r["max_y"],y)
            rgb=p[x,y];r["luma"].append(.2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2])
    for r in boxes:
        assert r["count"]>0;r["luma_stats"]=stats(r.pop("luma"));r["pixel_area_fraction"]=r["count"]/(w*h)
    full=[min(r["min_x"] for r in boxes),min(r["min_y"] for r in boxes),max(r["max_x"] for r in boxes),max(r["max_y"] for r in boxes)]
    margins=[full[0]-.05*w,full[1]-.05*h,.95*w-(full[2]+1),.95*h-(full[3]+1)]
    assert min(margins)>=0
    if item["mode"]=="candidate":assert min(margins)>=3
    records.append({"name":item["name"],"mode":item["mode"],"frame":item["frame"],"full_mask_bbox_inclusive":full,"safe_margin_pixels_540":min(margins),
      "visible_geometry_id_area_fraction":sum(r["count"] for r in boxes)/(w*h),"objects":boxes,
      "capture_combined_ms":item["combinedMs"],"beauty_sha256":item["pngSha256"],"mask_sha256":item["maskSha256"]})
relative=[]
for frame in [5,30,59]:
    baseline=next(r for r in records if r["frame"]==frame and r["mode"]=="baseline")
    candidate=next(r for r in records if r["frame"]==frame and r["mode"]=="candidate")
    relative.append({"frame":frame,"baseline_fraction":baseline["visible_geometry_id_area_fraction"],"candidate_fraction":candidate["visible_geometry_id_area_fraction"],
      "relative_pixel_area_gain_percent":100*(candidate["visible_geometry_id_area_fraction"]/baseline["visible_geometry_id_area_fraction"]-1)})
result={"status":"PASS_CONTROLLED_THREE_STILL_COMPARISON_HOLD_PRODUCTION","sourceHash":capture["sourceHash"],"stagedSourceHash":capture["stagedSourceHash"],
        "localSourceHashes":capture["localSources"],"resolution":[540,960],"summary":capture["records"][0]["state"]["summary"],
        "records":records,"relative":relative,"candidate_min_actual_margin_px_540":min(r["safe_margin_pixels_540"] for r in records if r["mode"]=="candidate"),
        "mask_scope":"Actual separate color-ID render of two product geometries, same camera; other geometry hidden, light/material replaced only during mask. Not a beauty silhouette segmentation or external benchmark.",
        "timing_scope":"One browser, mixed sequential order; first baseline cold, native render by another worker overlapped. Measurements confounded, no throughput claim."}
print(json.dumps(result,indent=2))
