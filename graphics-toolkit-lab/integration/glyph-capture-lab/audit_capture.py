"""Read-only audit of exact FFmpeg/libass fixture; not a general title approval."""
import hashlib,json,pathlib,sys,time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"title-contrast-lab"))
from title_contrast import Frame,Rect,Title,Layer,audit_title

W,H=1080,1920
SOURCE_SHA="b96a9ef691b9aeecfc96c49dbe0d325fed7209882668506df9fc4854fc87ae1b"
FONT_SHA="7fa93d7daa5c2f881a6727229c211782de6b76008fbd6346b3d7664e8fc83f43"
FFMPEG_SHA="51ed6e2755d9e0a99607670e0783784be02bde417c933e7fc41ec5693b450983"
# Conservative hand-declared bounds of original baked title/labels and actual oven hero. Not OCR.
CRITICAL=(Rect(240,90,840,180),Rect(800,30,1040,75),
          Rect(100,1195,490,1250),Rect(585,1195,1020,1250),
          Rect(20,390,530,940),Rect(550,410,1060,940))
WIDE_SAFE=Rect(80,220,1000,1620)
CAPTION_SAFE=Rect(80,1280,1000,1620)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path,size):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=size:raise ValueError("exact regular file size")
    return path.read_bytes()
def extract(rgba):
    if len(rgba)!=W*H*4:raise ValueError("RGBA size")
    a=rgba[3::4]
    act=[i for i,v in enumerate(a) if v]
    if not act:raise ValueError("empty renderer mask")
    xs=[i%W for i in act];ys=[i//W for i in act];r=Rect(min(xs),min(ys),max(xs)+1,max(ys)+1)
    # libass output over transparent black is premultiplied here: RGB precisely equals alpha.
    if any(rgba[i*4:i*4+3]!=bytes([a[i]])*3 for i in act):raise ValueError("unexpected foreground")
    mask=b"".join(a[y*W+r.x0:y*W+r.x1] for y in range(r.y0,r.y1))
    return r,mask,{"rgba_sha256":sha(rgba),"full_alpha_sha256":sha(a),"cropped_alpha_sha256":sha(mask),
                   "rect":[r.x0,r.y0,r.x1,r.y1],"active_pixels":len(act),"opaque_core_pixels":sum(v>=230 for v in mask),
                   "full_opaque_white_pixels":sum(v==255 for v in mask),"foreground_rgb":[255,255,255],
                   "active_fraction_full_frame":len(act)/(W*H),"mean_mask_alpha":sum(mask)/(255*len(mask))}
def audit(base):
    started=time.monotonic()
    bg=read(base/"background.rgb",W*H*3)
    # Source already contains its original CSS titles; this Frame is genuinely before *added test glyph only*.
    frame=Frame(W,H,bg,pretext=True)
    negative=extract(read(base/"negative.rgba",W*H*4))
    positive=extract(read(base/"corrected.rgba",W*H*4))
    if negative[1]!=positive[1] or positive[0].y0-negative[0].y0!=1210:raise ValueError("mask translation mismatch")
    neg=Title(negative[0],(255,255,255),glyph_mask=negative[1])
    pos=Title(positive[0],(255,255,255),glyph_mask=positive[1])
    results={"contrast_negative":audit_title(frame,neg,WIDE_SAFE,CRITICAL),
             "contrast_corrected":audit_title(frame,pos,WIDE_SAFE,CRITICAL),
             "negative_caption_contract":audit_title(frame,neg,CAPTION_SAFE,CRITICAL),
             "corrected_caption_contract":audit_title(frame,pos,CAPTION_SAFE,CRITICAL)}
    # Layer control: synthetic opaque later badge across the right half of the actual
    # corrected mask, not claimed as renderer-captured overlay.
    r=positive[0];mid=(r.x0+r.x1)//2
    cover=Layer(Rect(mid,r.y0,r.x1,r.y1),(22,22,22),1.)
    results["synthetic_above_layer_control"]=audit_title(frame,Title(r,(255,255,255),glyph_mask=positive[1],above=(cover,)),CAPTION_SAFE,CRITICAL)
    # Controlled relocation of exact renderer mask to overlap the existing baked title.
    # No new renderer invocation: this only tests the layer-exclusion gate geometry.
    relocated=Rect(r.x0,115,r.x1,115+r.height)
    results["synthetic_baked_layer_exclusion_control"]=audit_title(frame,Title(relocated,(255,255,255),glyph_mask=positive[1]),Rect(80,80,1000,1620),CRITICAL)
    results["original_title_full_pretext_unavailable"]=audit_title(Frame(W,H,bg,pretext=False),neg,WIDE_SAFE,CRITICAL)
    assert results["contrast_negative"]["status"]=="FAIL" and "LOW_TITLE_CONTRAST" in results["contrast_negative"]["issues"]
    assert results["contrast_corrected"]["status"]=="PASS_SAMPLED_GLYPH_CONTRAST"
    assert results["corrected_caption_contract"]["status"]=="PASS_SAMPLED_GLYPH_CONTRAST"
    assert "TITLE_SAFE_ZONE" in results["negative_caption_contract"]["issues"]
    assert "ABOVE_LAYER_HARD_OCCLUSION" in results["synthetic_above_layer_control"]["issues"]
    assert "CRITICAL_CONTENT_OVERLAP" in results["synthetic_baked_layer_exclusion_control"]["issues"]
    assert results["original_title_full_pretext_unavailable"]["status"]=="HOLD_PRETEXT_REQUIRED"
    # Different positions can use same exact glyph mask, but never generalize to unknown title.
    return {"scope":"ONE_EXISTING_REFERENCE_FRAME_BEFORE_ISOLATED_ADDED_GLYPH_ONLY",
      "source":{"commit":"5e78f51a8851f723c7ca23572a35cebc38cbac23","artifact":"oven-proof-A.mp4","expected_sha256":SOURCE_SHA,"frame":45,"seconds_nominal":1.5,"already_contains_original_baked_title":True},
      "font":{"name":"Montserrat Bold","sha256":FONT_SHA,"ass_size":94},"ffmpeg_sha256":FFMPEG_SHA,
      "frame_rgb_sha256":sha(bg),"resolution":[W,H],"glyph_text":"SAME OVEN",
      "negative_mask":negative[2],"corrected_mask":positive[2],"same_cropped_mask":True,
      "critical_regions":[[r.x0,r.y0,r.x1,r.y1] for r in CRITICAL],
      "diagnostic_safe_region":[80,220,1000,1620],"caption_safe_region":[80,1280,1000,1620],
      "results":results,"numeric_audit_wall_seconds":time.monotonic()-started,
      "capture_times":json.loads((base/"capture-times.json").read_text()),
      "contact_sheet_sha256":sha((base/"compare.jpg").read_bytes()),"contact_sheet_bytes":(base/"compare.jpg").stat().st_size,
      "status":"HOLD_FULL_PRETEXT_NOT_AVAILABLE","publication_ready":False,"full_motion_or_ocr_verified":False}
if __name__=="__main__":print(json.dumps(audit(pathlib.Path(sys.argv[1])),indent=2))
