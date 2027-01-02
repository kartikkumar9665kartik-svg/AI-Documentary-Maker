#!/usr/bin/env python3
"""Turn a plain-text script into scene JSON for AI-Documentary-Maker.
No API key required. Hindi and English punctuation are supported.
"""
import argparse, json, re
from pathlib import Path

def split_sentences(text):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?।])\s+", text)
    return [p.strip() for p in parts if p.strip()]

def make_scenes(text, max_words=34):
    sentences = split_sentences(text)
    scenes, buf, count = [], [], 0
    for sentence in sentences:
        words = sentence.split()
        if buf and count + len(words) > max_words:
            body = " ".join(buf)
            scenes.append({"kind":"photo","caption":body[:72].strip(),"narration":body,
                           "query":body[:180]})
            buf, count = [], 0
        buf.append(sentence)
        count += len(words)
    if buf:
        body = " ".join(buf)
        scenes.append({"kind":"photo","caption":body[:72].strip(),"narration":body,
                       "query":body[:180]})
    # Avoid excessive tiny scenes; each scene is a natural narration beat.
    return scenes

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="inputs/script.txt")
    ap.add_argument("--output",default="inputs/script.json")
    ap.add_argument("--max-words",type=int,default=34)
    args=ap.parse_args()
    raw=Path(args.input).read_text(encoding="utf-8-sig")
    scenes=make_scenes(raw,args.max_words)
    if not scenes:
        raise SystemExit("inputs/script.txt is empty. Paste your script into it first.")
    cfg={"language":"hi" if re.search(r"[\u0900-\u097f]",raw) else "en",
         "subtitles":True,"scenes":scenes,
         "music":{"mood":"documentary","volume":0.16}}
    Path(args.output).parent.mkdir(parents=True,exist_ok=True)
    Path(args.output).write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"AUTO_SCRIPT_READY scenes={len(scenes)} language={cfg['language']}")
if __name__=="__main__": main()
