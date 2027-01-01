"""Independent raster evidence from actual captured PNGs; does not create or edit images."""
from pathlib import Path
import hashlib
import json
import sys
from PIL import Image

folder=Path(sys.argv[1])
capture=json.loads((folder/"capture.json").read_text())
records=[]
for item in capture["records"]:
    image_path=folder/item["name"]
    im=Image.open(image_path).convert("RGB")
    w,h=im.size
    assert (w,h)==(540,960)
    pix=im.load()
    lo_x,lo_y,hi_x,hi_y=w,h,-1,-1
    count=0
    for y in range(h):
        for x in range(w):
            color=pix[x,y]
            if color==(0,255,128):
                count+=1
                lo_x=min(lo_x,x);hi_x=max(hi_x,x)
                lo_y=min(lo_y,y);hi_y=max(hi_y,y)
            else:
                assert color==(19,29,43),f"unexpected rendered color {color}"
    assert count>0
    # Pixel-cell edges, not centers. Visible silhouette may be smaller than AABB.
    observed=[lo_x/w,lo_y/h,(hi_x+1)/w,(hi_y+1)/h]
    s=item["stats"];p=s["predicted"]
    safe=s["safeZone"]
    margins=[(observed[0]-safe[0])*w,(observed[1]-safe[1])*h,(safe[2]-observed[2])*w,(safe[3]-observed[3])*h]
    # Permit a raster-quantization tolerance of 1.5px for corners projection.
    tol=1.5
    assert observed[0]*w>=p["minX"]*w-tol
    assert observed[1]*h>=p["minY"]*h-tol
    assert observed[2]*w<=p["maxX"]*w+tol
    assert observed[3]*h<=p["maxY"]*h+tol
    projection_error=None
    if item["cameraMode"]=="planned":
        assert s["plannedSafe"] and min(margins)>=0
        assert lo_x>0 and lo_y>0 and hi_x<w-1 and hi_y<h-1
        projection_error=max(abs(a[k]-b[k]) for a,b in zip(s["plannedPoints"],s["actualProjectionPoints"]) for k in ["x","y"])
        assert projection_error<1e-10
    records.append(dict(name=item["name"],mode=item["cameraMode"],frame=item["frame"],pixelBoundsInclusive=[lo_x,lo_y,hi_x,hi_y],
      pixelCount=count,pngBytes=image_path.stat().st_size,sha256=hashlib.sha256(image_path.read_bytes()).hexdigest(),safeMarginPixels=margins,
      minSafeMarginPixels=min(margins),touchesRasterEdge=lo_x==0 or lo_y==0 or hi_x==w-1 or hi_y==h-1,
      predictedBox=p,projectionXYError=projection_error))
# A/B identity at initial pose, then fixed framing really clips in subsequent actual captures.
by_name={r["name"]:r for r in records}
assert by_name["planned-0.png"]["sha256"]==by_name["fixed-0.png"]["sha256"]
for frame in [30,60]:
    r=by_name[f"fixed-{frame}.png"]
    assert r["touchesRasterEdge"] and r["minSafeMarginPixels"]<0 and r["predictedBox"]["maxX"]>1
result={"status":"PASS_CONTROLLED_RASTER_FRAMING_ONLY","resolution":[540,960],
  "subjectColorRGB":[0,255,128],"backgroundColorRGB":[19,29,43],"initialABByteIdentity":True,
  "records":records,"minimumPlannedPixelMargin":min(r["minSafeMarginPixels"] for r in records if r["mode"]=="planned"),
  "scope":"six stills of controlled ID-mask fixture; no full video or cinema/art quality proof"}
print(json.dumps(result,indent=2))
