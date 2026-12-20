"""Standalone procedural 2D horror cartoon sample renderer.
Creates a short animated puppet-style film, not a still-photo slideshow.
"""
import asyncio, json, math, os, subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import edge_tts

W, H, FPS = 1280, 720, 30
OUT = "output/horror-video.mp4"
WORK = "work/horror_video"

def cmd(args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def probe(path):
    s = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",path], text=True)
    return float(s.strip())

def get_font(size):
    paths = [
      "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
      "/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Regular.ttf",
      "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

async def synthesize(lines):
    os.makedirs(WORK, exist_ok=True)
    paths=[]
    for i, item in enumerate(lines):
        p=f"{WORK}/voice_{i:02d}.mp3"
        voice = "hi-IN-MadhurNeural" if item.get("speaker") != "भूत" else "hi-IN-SwaraNeural"
        await edge_tts.Communicate(item["text"], voice, rate="+2%").save(p)
        paths.append(p)
    return paths

def background(t, scene):
    img=np.zeros((H,W,3),np.uint8)
    for y in range(H):
        v=y/H
        img[y,:,0]=int(19+18*v); img[y,:,1]=int(12+10*v); img[y,:,2]=int(7+9*v)
    # distant moon, haunted house silhouette and windows
    cv2.circle(img,(1010,145),76,(145,150,155),-1,cv2.LINE_AA)
    cv2.rectangle(img,(690,270),(1180,690),(9,9,15),-1)
    roof=np.array([[650,290],[920,135],[1210,290]],np.int32)
    cv2.fillPoly(img,[roof],(8,8,13))
    for x in (780,930,1080):
        cv2.rectangle(img,(x,360),(x+62,455),(15,38,52),-1)
        cv2.rectangle(img,(x+10,370),(x+52,445),(30,75,92),2)
    # fog drifts continuously
    overlay=img.copy()
    for i in range(8):
        x=int((i*190 + t*34)%(W+250))-125
        y=510+(i%3)*48
        cv2.ellipse(overlay,(x,y),(170,23),0,0,360,(45,48,53),-1)
    img=cv2.addWeighted(overlay,.22,img,.78,0)
    # foreground floor
    cv2.rectangle(img,(0,625),(W,H),(8,8,12),-1)
    return img

def character(img, x, y, scale, t, kind="boy", speaking=False, scared=False):
    # simple articulated 2D puppet with animated limbs and mouth
    skin=(170,190,210) if kind=="ghost" else (170,178,190)
    cloth=(210,215,225) if kind=="ghost" else ((40,75,125) if kind=="rahul" else (80,95,55))
    phase=math.sin(t*5)
    head=(int(x),int(y-125*scale))
    r=int(43*scale)
    if kind=="ghost":
        cv2.ellipse(img,head,(int(49*scale),int(58*scale)),0,0,360,(185,195,205),-1,cv2.LINE_AA)
        cv2.ellipse(img,(head[0],head[1]+int(38*scale)),(int(49*scale),int(65*scale)),0,0,180,(185,195,205),-1,cv2.LINE_AA)
        for j in range(3):
            px=int(x-32*scale+j*32*scale)
            cv2.circle(img,(px,int(y+90*scale)),int(18*scale),(185,195,205),-1)
    else:
        cv2.circle(img,head,r,skin,-1,cv2.LINE_AA)
        cv2.ellipse(img,(head[0],head[1]-int(18*scale)),(int(44*scale),int(31*scale)),0,180,360,(25,24,27),-1)
        cv2.rectangle(img,(int(x-38*scale),int(y-85*scale)),(int(x+38*scale),int(y+30*scale)),cloth,-1)
        # neck
        cv2.rectangle(img,(int(x-12*scale),int(y-88*scale)),(int(x+12*scale),int(y-68*scale)),skin,-1)
    # eyes
    ey=int(head[1]-2*scale)
    for ex in (-15,15):
        cv2.circle(img,(int(x+ex*scale),ey),max(3,int(5*scale)),(15,15,18),-1)
    # mouth changes while speaking / fear
    mouth_h=int((8+8*abs(math.sin(t*11)))*scale) if speaking else (13*scale if scared else 4*scale)
    cv2.ellipse(img,(int(x),int(y-98*scale)),(int(9*scale),max(2,int(mouth_h))),0,0,360,(35,12,18),-1)
    # animated arms and legs
    arm=int(phase*18*scale)
    cv2.line(img,(int(x-30*scale),int(y-55*scale)),(int(x-65*scale),int(y+arm*scale)),(skin if kind=="ghost" else cloth),max(5,int(13*scale)),cv2.LINE_AA)
    cv2.line(img,(int(x+30*scale),int(y-55*scale)),(int(x+65*scale),int(y-arm*scale)),(skin if kind=="ghost" else cloth),max(5,int(13*scale)),cv2.LINE_AA)
    cv2.line(img,(int(x-15*scale),int(y+28*scale)),(int(x-22*scale+phase*12*scale),int(y+100*scale)),cloth,max(6,int(16*scale)),cv2.LINE_AA)
    cv2.line(img,(int(x+15*scale),int(y+28*scale)),(int(x+22*scale-phase*12*scale),int(y+100*scale)),cloth,max(6,int(16*scale)),cv2.LINE_AA)

def caption(img, text):
    pil=Image.fromarray(cv2.cvtColor(img,cv2.COLOR_BGR2RGB))
    d=ImageDraw.Draw(pil); f=get_font(31)
    box=d.textbbox((0,0),text,font=f)
    tw=box[2]-box[0]; x=(W-tw)//2; y=H-76
    d.rounded_rectangle((x-24,y-8,x+tw+24,y+box[3]-box[1]+14),radius=13,fill=(7,7,12))
    d.text((x,y),text,font=f,fill=(255,255,255),stroke_width=1,stroke_fill=(0,0,0))
    return cv2.cvtColor(np.array(pil),cv2.COLOR_RGB2BGR)

def render(lines, voice_paths):
    os.makedirs("output",exist_ok=True)
    durations=[max(7.5,probe(p)+2.0) for p in voice_paths]
    # Intro and final sting bring the first prototype close to one minute.
    intro=4.0; outro=5.0
    total=intro+sum(durations)+outro
    silent=f"{WORK}/picture.mp4"
    writer=cv2.VideoWriter(silent,cv2.VideoWriter_fourcc(*"mp4v"),FPS,(W,H))
    timeline=[]
    t0=intro
    for i,d in enumerate(durations):
        timeline.append((t0,t0+d,i)); t0+=d
    frames=int(total*FPS)
    for fi in range(frames):
        t=fi/FPS
        if t<intro:
            img=background(t,0)
            pil=Image.fromarray(cv2.cvtColor(img,cv2.COLOR_BGR2RGB)); dr=ImageDraw.Draw(pil)
            f=get_font(62); title="आधी रात का आख़िरी दरवाज़ा"
            bb=dr.textbbox((0,0),title,font=f); dr.text(((W-(bb[2]-bb[0]))//2,300),title,font=f,fill=(235,235,240))
            img=cv2.cvtColor(np.array(pil),cv2.COLOR_RGB2BGR)
        elif t>=intro+sum(durations):
            img=background(t,99)
            character(img,640,490,1.35,t,"ghost",False,True)
            img=caption(img,"लेकिन... घर अभी भी जाग रहा है।")
        else:
            start,end,i=next(v for v in timeline if v[0]<=t<v[1])
            local=t-start; item=lines[i]
            img=background(t,i)
            # slow camera drift and two character placements
            shift=math.sin(t*.35)*18
            character(img,390+shift,500,1.18,t,"rahul",item.get("speaker")=="राहुल",i in (3,5))
            character(img,590-shift,500,1.10,t,"samir",item.get("speaker")=="समीर",i in (1,3,5))
            if i>=3:
                character(img,930+math.sin(local*1.5)*10,460-math.sin(local*1.8)*8,1.32,t,"ghost",item.get("speaker")=="भूत",True)
            img=caption(img,item["text"])
        # Smooth, continuous camera push-in with a tiny horizontal drift.
        zoom=1.0+0.012*(1.0+math.sin(t*0.42))
        tx=math.sin(t*0.28)*3.0
        matrix=cv2.getRotationMatrix2D((W/2,H/2),0,zoom)
        matrix[0,2]+=tx
        img=cv2.warpAffine(img,matrix,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        writer.write(img)
    writer.release()
    # Join dialogue audio with pauses to match the rendered scene timing.
    pieces=[]
    for i,(p,d) in enumerate(zip(voice_paths,durations)):
        outp=f"{WORK}/piece_{i:02d}.wav"
        cmd(["ffmpeg","-y","-i",p,"-af",f"apad=pad_dur={max(0,d-probe(p))}", "-t",str(d),"-ar","44100","-ac","2",outp])
        pieces.append(outp)
    silence=f"{WORK}/silence.wav"
    cmd(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-t",str(intro),silence])
    tail=f"{WORK}/tail.wav"
    cmd(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-t",str(outro),tail])
    listing=f"{WORK}/concat.txt"
    with open(listing,"w") as f:
        for p in [silence]+pieces+[tail]:
            f.write("file '"+os.path.abspath(p)+"'\n")
    audio=f"{WORK}/dialogue.wav"
    cmd(["ffmpeg","-y","-f","concat","-safe","0","-i",listing,"-c","copy",audio])
    cmd(["ffmpeg","-y","-i",silent,"-i",audio,"-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest",OUT])
    print(f"Rendered {OUT} ({total:.1f}s)")

async def main():
    with open("inputs/horror_video.json",encoding="utf-8") as f:
        cfg=json.load(f)
    voices=await synthesize(cfg["dialogues"])
    render(cfg["dialogues"],voices)

if __name__=="__main__":
    asyncio.run(main())
