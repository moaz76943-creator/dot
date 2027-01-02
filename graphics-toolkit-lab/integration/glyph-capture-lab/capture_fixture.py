"""Fixed, local 1-frame/2-mask/1-contact proof recipe. No network or browser.
Run only after authorization with already verified source/FFmpeg/font inputs.
"""
import hashlib,json,os,pathlib,shutil,subprocess,sys,time
from xml.sax.saxutils import escape
from audit_capture import SOURCE_SHA,FONT_SHA,FFMPEG_SHA
FFMPEG=pathlib.Path("/usr/bin/ffmpeg")
ASSETS={"evidence/oven-proof-A.mp4":(2243522,SOURCE_SHA),
        "engine_snapshot/assets/fonts/Montserrat_700Bold.ttf":(335788,FONT_SHA)}
def verify(path,size,sha):
    if path.is_symlink() or path.resolve(strict=True)!=path or not path.is_file() or path.stat().st_size!=size:raise ValueError("input identity or size")
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError("pinned input drift")
def run(root,source,out):
    source=source.absolute();out=out.absolute()
    if out.exists() or out.parent.resolve(strict=True)!=out.parent:raise ValueError("need fresh output dir")
    for rel,(size,sha) in ASSETS.items():verify(source/rel,size,sha)
    # ffmpeg path pinned; cap bytes before hash. No alternate binary or self-downloaded tool.
    if FFMPEG.stat().st_size>2**26:raise ValueError("ffmpeg cap")
    verify(FFMPEG,FFMPEG.stat().st_size,FFMPEG_SHA)
    out.mkdir(mode=0o700);(out/"fonts").mkdir()
    shutil.copyfile(source/list(ASSETS)[1],out/"fonts/Montserrat_700Bold.ttf")
    for name in ("negative.ass","corrected.ass"):shutil.copyfile(root/name,out/name)
    cfg=out/"fonts.conf"
    cfg.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>'+escape(str(out/"fonts"))+'</dir><cachedir>'+escape(str(out/"fontcache"))+'</cachedir></fontconfig>')
    env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","FONTCONFIG_FILE":str(cfg),"TZ":"Asia/Amman"}
    base=[str(FFMPEG),"-nostdin","-hide_banner","-loglevel","verbose","-threads","1"]
    timings={}
    def capture(label,args):
        st=time.monotonic()
        p=subprocess.run(base+args,cwd=out,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=30,check=True)
        timings[label+"_wall_s"]=time.monotonic()-st
        (out/(label+".log")).write_bytes(p.stderr)
        if "ass" in str(args):
            if b"Montserrat-Bold" not in p.stderr:raise ValueError("unexpected font selection")
    capture("background",["-i",str(source/list(ASSETS)[0]),"-vf","select=eq(n\\,45)","-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","background.rgb"])
    for label in ("negative","corrected"):
        capture(label,["-filter_threads","1","-f","lavfi","-i","color=color=black@0.0:s=1080x1920:r=1,format=rgba","-vf",f"ass={label}.ass:fontsdir=fonts:alpha=1","-frames:v","1","-f","rawvideo","-pix_fmt","rgba",label+".rgba"])
    capture("compare",["-filter_complex_threads","1","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-i","background.rgb","-filter_complex","[0:v]split[a][b];[a]ass=negative.ass:fontsdir=fonts,scale=540:960[l];[b]ass=corrected.ass:fontsdir=fonts,scale=540:960[r];[l][r]hstack=inputs=2[out]","-map","[out]","-frames:v","1","-q:v","4","compare.jpg"])
    timings["qualification"]="one cold command per still or mask; not throughput"
    (out/"capture-times.json").write_text(json.dumps(timings,indent=2))
if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit("source starter directory and new temp directory required")
    run(pathlib.Path(__file__).resolve().parent,pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
