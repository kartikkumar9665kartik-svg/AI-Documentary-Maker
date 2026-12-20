#!/usr/bin/env python3
"""Long-form procedural 2D horror animation with Hindi narration."""
import asyncio, json, math, os, subprocess, random
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import edge_tts
from src import horror_2d_animation as art

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output"; WORK=ROOT/"work/horror_long_2d"
W,H,FPS=1280,720,15

def run(args):
    subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def duration(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(p)],text=True).strip())

def draw_frame(scene,t,local,caption):
    im=art.background(t+scene*13)
    d=ImageDraw.Draw(im,"RGBA")
    # Establish a distinct composition for each story beat.
    if scene in (0,1,2):
        art.boy(d,390+math.sin(t*1.2)*12,590,t,"rahul",False,scene==1)
        art.boy(d,565-math.sin(t)*10,590,t,"sameer",False,False)
    elif scene in (3,4,5):
        art.boy(d,360+math.sin(t*2)*18,590,t,"rahul",True,False)
        art.boy(d,545-math.sin(t*2)*15,590,t,"sameer",True,scene==4)
        if scene>=4: art.ghost(d,960,590,t,True)
    elif scene in (6,7,8):
        art.boy(d,330-math.sin(t*2)*20,590,t,"rahul",True,False)
        art.boy(d,520+math.sin(t*2)*18,590,t,"sameer",True,False)
        art.ghost(d,880+math.sin(t*1.5)*22,590,t,True)
    else:
        art.boy(d,350+math.sin(t)*10,590,t,"rahul",True,False)
        art.boy(d,570,590,t,"sameer",False,True)
        art.ghost(d,940,590,t,True)
    # Scene-specific atmospheric overlays and motion.
    if scene in (2,3,8):
        for k in range(5):
            x=int((k*270+t*95)%(W+100))-50
            d.ellipse((x,480+k*18,x+90,500+k*18),fill=(175,190,205,28))
    if scene in (5,6,9,10,11):
        # floating dust / supernatural glimmers
        for k in range(18):
            x=(k*71+int(t*23))%W; y=(k*43+int(math.sin(t+k)*18))%590
            d.ellipse((x,y,x+3,y+3),fill=(210,220,235,115))
    art.caption(im,caption[:95])
    arr=np.asarray(im)
    zoom=1.0+0.012*(1+math.sin(t*.35+scene))
    dx=int(math.sin(t*.23+scene)*3); dy=int(math.cos(t*.19)*2)
    mat=np.float32([[zoom,0,dx- W*(zoom-1)/2],[0,zoom,dy-H*(zoom-1)/2]])
    arr=cv2.warpAffine(arr,mat,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    return cv2.cvtColor(arr,cv2.COLOR_RGB2BGR)

async def main():
    cfg=json.loads((ROOT/"inputs/horror_long_story.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True); WORK.mkdir(parents=True,exist_ok=True)
    narration=WORK/"narration.mp3"
    print("Generating full Hindi narrator track...")
    await edge_tts.Communicate(cfg["narration"],voice=cfg["voice"],rate="-15%",volume="+0%").save(str(narration))
    total=duration(narration)
    if total<590:
        raise RuntimeError(f"Narration is only {total/60:.1f} minutes; need 10-12 minutes. Expand story before rendering.")
    if total>725:
        raise RuntimeError(f"Narration is {total/60:.1f} minutes; shorten story to 10-12 minutes.")
    words=[len(x.split()) for x in cfg["narration"].split("\n\n")]
    # 12 narrative beats with captions and continuous animated character motion.
    paras=cfg["narration"].split("\n\n")
    if len(paras)<10: raise RuntimeError(f"Need at least 10 story beats, got {len(paras)}")
    weights=np.array([max(1,len(p.split())) for p in paras],dtype=float); weights/=weights.sum()
    bounds=[]; cur=0.0
    for w in weights:
        end=cur+total*float(w); bounds.append((cur,end)); cur=end
    silent=WORK/"picture.mp4"
    writer=cv2.VideoWriter(str(silent),cv2.VideoWriter_fourcc(*"mp4v"),FPS,(W,H))
    if not writer.isOpened(): raise RuntimeError("Could not open video writer")
    frame_count=math.ceil(total*FPS)
    for f in range(frame_count):
        t=f/FPS
        scene=next((i for i,(a,b) in enumerate(bounds) if a<=t<b),11)
        local=t-bounds[scene][0]
        cap=paras[scene].split("।")[0].strip()+"।"
        writer.write(draw_frame(scene,t,local,cap))
        if f%900==0: print(f"Rendered {f}/{frame_count} frames ({t/60:.1f} min)")
    writer.release()
    # Atmospheric low-volume drone under the narrator.
    mixed=WORK/"mixed_audio.m4a"
    run(["ffmpeg","-y","-i",str(narration),"-f","lavfi","-i","sine=frequency=55:sample_rate=44100","-filter_complex",
         "[1:a]lowpass=f=120,volume=0.035,afade=t=in:d=4,afade=t=out:st="+str(max(0,total-8))+":d=8[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=3[a]",
         "-map","[a]","-c:a","aac","-b:a","160k",str(mixed)])
    final=OUT/"horror-anime-10-12-minute.mp4"
    run(["ffmpeg","-y","-i",str(silent),"-i",str(mixed),"-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p","-c:a","copy","-movflags","+faststart",str(final)])
    actual=duration(final)
    print(f"RENDERED={final}")
    print(f"DURATION_SECONDS={actual:.2f}")
    print(f"DURATION_MINUTES={actual/60:.2f}")

if __name__=="__main__": asyncio.run(main())
