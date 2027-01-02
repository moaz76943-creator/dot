"""Synthetic timing/text only. No audio, ASR, user script or real clip."""
import json,hashlib,os,subprocess,re,sys
from pathlib import Path
from engine.caption_ass import build,measure_factory
p=Path(__file__).parent.resolve();o=p/'native-proof';font=Path(os.environ['APPROVED_FONT']).resolve();ff=Path(os.environ.get('FFMPEG','/usr/bin/ffmpeg')).resolve()
def sha(q):return hashlib.sha256(Path(q).read_bytes()).hexdigest()
assert sha(ff)=='51ed6e2755d9e0a99607670e0783784be02bde417c933e7fc41ec5693b450983'
script='Maker’s label reads 12.5. Next check.'
tokens=["Maker's","label","reads","12.5.","Next","check."]
asr=[{'words':[{'word':t,'start':i*.4,'end':i*.4+.31} for i,t in enumerate(tokens)]}]
ass,layout=build(asr,script,measure_factory(font))
assert layout['events']==6
assert r'{\c&H00C8FF&}Maker’s{\c&HFFFFFF&}' in ass
assert r'{\c&H00C8FF&}12.5.{\c&HFFFFFF&}' in ass
assert "12. 5" not in ass and "Maker's" not in ass
(o/'fixture.ass').write_text(ass);(o/'fixture.json').write_text(json.dumps({'script':script,'invented_positive_clocks':asr,'layout':layout},indent=2)+'\n')
frames=[4,28,40,52,75]
# Restrict invocation to synthetic local source and approved font directory.
# Render exact sample frames at their native 30Hz time; output only 5 small PNGs.
selection='+'.join(f'eq(n\\,{i})' for i in frames)
caption=f"ass=fixture.ass:fontsdir={font.parent}"
cmd=[str(ff),'-nostdin','-hide_banner','-loglevel','info','-filter_threads','1','-f','lavfi','-i','color=c=0x182732:s=540x960:r=30:d=2.6','-vf',caption+f',select={selection},format=rgb24','-frames:v',str(len(frames)),'-fps_mode','passthrough','-threads','1','-n','frame-%02d.png']
cp=subprocess.run(cmd,cwd=o,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','TZ':'UTC','HOME':str(o)},capture_output=True,timeout=30,check=True)
(o/'render.log').write_bytes(cp.stderr)
print('Frames',frames,'layout',layout)
print('Font select',[line for line in cp.stderr.decode(errors='replace').splitlines() if 'fontselect' in line])
