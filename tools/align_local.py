#!/usr/bin/env python3
"""Explicit local measured ASR; no download, fake timestamps, or replacement voice."""
import argparse, json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine_snapshot'))
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
from qa.review_asr import decode
from engine.caption_ass import normal,word_rows
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for field in ('audio','script','model','out'):p.add_argument('--'+field,required=True,type=Path)
    a=p.parse_args()
    if not a.model.is_dir() or not a.audio.is_file() or not a.script.is_file() or a.out.exists():raise ValueError('local inputs required; output must be new')
    rows=decode(a.audio,a.model)
    data=[{'words':rows}]
    checked=word_rows(data)
    if normal(' '.join(r['word'] for r in checked))!=normal(a.script.read_text()):raise ValueError('measured transcript differs from exact script')
    with a.out.open('x') as f:json.dump(data,f,indent=2);f.write('\n')
    print(json.dumps({'status':'MEASURED_WORDS_ONLY','words':len(checked),'release_ready':False}))
if __name__=='__main__':main()
