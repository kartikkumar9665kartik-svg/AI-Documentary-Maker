#!/usr/bin/env python3
"""Procedural 2D illustrated history documentary renderer.
Creates genuinely animated vector-style scenes (characters, vehicles, smoke, maps, papers),
not a still-image slideshow. Narration duration determines output duration.
"""
import asyncio, json, math, os, random, subprocess
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
import edge_tts

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
TMP = OUT / "world_wars_tmp"
W, H, FPS = 1280, 720, 12
random.seed(1945)

def font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for p in paths:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def wrap(draw, text, f, width):
    words, lines, line = text.split(), [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0,0), test, font=f)[2] <= width: line = test
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    return lines

def draw_scene(scene, t, total, chapter, background=None):
    if background is not None:
        if isinstance(background, np.ndarray):
            rgb = cv2.cvtColor(cv2.resize(background, (W,H)), cv2.COLOR_BGR2RGB)
            im = Image.fromarray(rgb).convert("RGB")
        else:
            im = Image.open(background).convert("RGB").resize((W,H))
        im = Image.blend(im, Image.new("RGB",(W,H),(12,18,22)), 0.38)
    else:
        im = Image.new("RGB", (W,H), (22,29,35))
        # muted parchment/war-film palette and animated atmospheric particles
        for y in range(H):
            shade = int(25 + 17*y/H)
            ImageDraw.Draw(im).line((0,y,W,y), fill=(shade, shade+2, shade+1))
    d = ImageDraw.Draw(im)
    phase = scene.get("type","battle")
    progress = min(1, t/max(total, .1))
    # distant hills and ground
    d.polygon([(0,460),(170,340),(360,455),(570,315),(820,450),(1030,350),(1280,440),(1280,720),(0,720)], fill=(48,58,48))
    d.rectangle((0,520,W,H), fill=(48,48,39))
    # animated clouds/smoke
    for i in range(10):
        x = int((i*151 + t*18) % (W+180))-90
        y = 170 + (i%4)*62 - int((t*7+i*11)%35)
        r = 24 + (i%3)*12
        d.ellipse((x-r,y-r,x+r,y+r), fill=(65,68,65))
        d.ellipse((x-r//2,y-r-15,x+r*1.4,y+r//2), fill=(71,72,68))
    if phase in ("map","front"):
        # animated map panel / moving front line
        d.rounded_rectangle((105,95,1175,615), radius=18, fill=(177,163,126), outline=(224,211,176), width=4)
        for x in range(145,1160,90): d.line((x,120,x-35,590), fill=(153,141,111), width=2)
        for y in range(150,590,75): d.line((125,y,1150,y+12), fill=(153,141,111), width=2)
        d.polygon([(160,210),(420,150),(640,245),(850,170),(1090,300),(980,520),(710,470),(520,560),(270,440)], fill=(116,132,105))
        fx = int(240 + 650*progress)
        d.line((fx,160,fx-70,560), fill=(139,35,29), width=12)
        for i in range(7):
            xx = int(230 + ((i*127+t*35)%780))
            yy = 220 + (i*47)%270
            d.ellipse((xx-8,yy-8,xx+8,yy+8), fill=(130,35,30))
    elif phase in ("paper","headline"):
        d.rectangle((170,75,1110,635), fill=(207,194,157), outline=(237,226,193), width=7)
        d.text((220,115), "THE WAR YEARS", font=font(52,True), fill=(40,36,30))
        d.line((220,190,1055,190), fill=(65,54,42), width=5)
        for j in range(11):
            yy=230+j*29
            d.line((220,yy,random.randint(760,1040),yy), fill=(90,79,62), width=4)
        d.rectangle((770,270,1030,485), fill=(93,92,79))
        d.polygon([(770,430),(850,330),(930,405),(1030,310),(1030,485),(770,485)], fill=(59,63,56))
    else:
        # Animated tank, tracks, cannon recoil and moving soldiers
        tx = int(-180 + (W+360)*progress)
        ty = 475
        d.ellipse((tx-30,ty+35,tx+245,ty+105), fill=(25,29,25), outline=(108,111,82), width=5)
        for k in range(7):
            xx=tx+5+k*29
            d.ellipse((xx,ty+50,xx+24,ty+78), fill=(92,98,73), outline=(26,31,26), width=2)
        d.polygon([(tx,ty+28),(tx+45,ty-15),(tx+180,ty-15),(tx+225,ty+28)], fill=(92,103,73), outline=(25,32,26))
        d.rectangle((tx+95,ty-45,tx+155,ty-12), fill=(100,111,79))
        d.rectangle((tx+140,ty-39,tx+260,ty-31), fill=(74,83,61))
        for i in range(6):
            sx = int((i*205 + t*72)%(W+150))-70
            sy = 465 + (i%2)*16
            # head/body/legs animated walk cycle
            d.ellipse((sx,sy-42,sx+19,sy-23), fill=(37,39,33))
            d.line((sx+9,sy-22,sx+8,sy+17), fill=(36,41,34), width=9)
            swing = int(math.sin(t*8+i)*13)
            d.line((sx+8,sy+17,sx-7+swing,sy+42), fill=(31,35,30), width=7)
            d.line((sx+8,sy+17,sx+22-swing,sy+41), fill=(31,35,30), width=7)
            d.line((sx+8,sy-10,sx+30,sy+4), fill=(36,40,32), width=6)
        # brief stylized muzzle flash pulse, no graphic injury
        if int(t*2)%7 == 0:
            d.polygon([(tx+250,ty-47),(tx+300,ty-60),(tx+275,ty-30),(tx+310,ty-15),(tx+250,ty-17)], fill=(235,166,65))
    # Cinematic battlefield FX: aircraft fly-bys, falling bombs and blast rings.
    if phase not in ("map", "front", "paper", "headline"):
        plane_x = int((t * 145 + 180) % (W + 260)) - 130
        plane_y = 125 + int(16 * math.sin(t * 1.7))
        d.polygon([(plane_x-62,plane_y),(plane_x-12,plane_y-10),
                   (plane_x+12,plane_y-42),(plane_x+23,plane_y-42),
                   (plane_x+18,plane_y-8),(plane_x+66,plane_y+2),
                   (plane_x+70,plane_y+12),(plane_x+15,plane_y+10),
                   (plane_x+4,plane_y+30),(plane_x-7,plane_y+30),
                   (plane_x-4,plane_y+8),(plane_x-62,plane_y+8)],
                  fill=(27,31,30))
        cycle = (t % 8.0)
        bomb_x = int((t * 145 + 510) % (W + 180)) - 90
        bomb_y = int(185 + min(1.0, cycle / 3.0) * 300)
        d.ellipse((bomb_x-4,bomb_y-10,bomb_x+4,bomb_y+10), fill=(18,20,18))
        if cycle > 2.6:
            blast_age = cycle - 2.6
            radius = int(18 + blast_age * 42)
            cx, cy = bomb_x, 505
            d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),
                      outline=(224,133,54), width=max(2,12-int(blast_age*2)))
            if blast_age < 1.0:
                d.ellipse((cx-18,cy-22,cx+18,cy+22), fill=(236,153,57))
                d.ellipse((cx-9,cy-16,cx+9,cy+16), fill=(255,211,112))
        if int(t * 3) % 29 == 0:
            d.rectangle((0,0,W,H), fill=(115,74,39))
    # title / chapter card
    d.rectangle((0,0,W,78), fill=(10,14,18))
    d.text((48,18), chapter[:80], font=font(30,True), fill=(235,224,194))
    # bottom narration caption
    caption = scene.get("caption", "")
    if caption:
        d.rectangle((35,625,1245,700), fill=(8,11,13))
        lines = wrap(d, caption, font(23), 1150)[:2]
        for i,line in enumerate(lines): d.text((65,635+i*29), line, font=font(23), fill=(246,241,224))
    frame = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    # Cinematic camera shake, subtle motion blur, film grain and vignette.
    if phase not in ("map", "front", "paper", "headline"):
        shake = 2 if int(t * 12) % 11 < 3 else 0
        if shake:
            matrix = np.float32([[1,0,shake],[0,1,-shake]])
            frame = cv2.warpAffine(frame, matrix, (W,H), borderMode=cv2.BORDER_REFLECT)
        if int(t * 12) % 5 == 0:
            frame = cv2.GaussianBlur(frame, (3,3), 0.45)
    noise = np.random.default_rng(int(t * 12) + 1945).normal(0, 2.0, (H,W,1))
    frame = np.clip(frame.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    yy, xx = np.ogrid[:H,:W]
    vignette = np.clip(1.0 - 0.22 * (((xx-W/2)/(W*0.72))**2 + ((yy-H/2)/(H*0.72))**2), 0.72, 1.0)
    frame = np.clip(frame.astype(np.float32) * vignette[...,None], 0, 255).astype(np.uint8)
    return frame

async def make_voice(text, path, voice):
    await edge_tts.Communicate(text=text, voice=voice, rate="-4%", volume="+0%").save(str(path))

def probe_duration(path):
    p=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],capture_output=True,text=True,check=True)
    return float(p.stdout.strip())

def main():
    cfg=json.loads((ROOT/"inputs/world_wars_documentary.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True); TMP.mkdir(exist_ok=True)
    voice=cfg.get("voice","hi-IN-MadhurNeural")
    clips=[]; narrations=[]
    for idx, ch in enumerate(cfg["chapters"],1):
        text=ch["narration"].strip()
        if len(text.split()) < 100:
            raise ValueError(f"Chapter {idx} narration is too short; add substantial narration rather than padding the video.")
        audio=TMP/f"chapter_{idx:02d}.mp3"
        asyncio.run(make_voice(text,audio,voice))
        duration=probe_duration(audio)
        # Use chapter-matched downloaded historical media as the moving scene background.
        scene=ch.get("scene",{"type":"battle"})
        asset_folder=ROOT/"assets/world_wars"/f"chapter_{idx:02d}_"+__import__("re").sub(r"[^a-zA-Z0-9_-]+","_",ch["title"]).strip("_")[:48]
        image_files=sorted([*asset_folder.glob("*.jpg"),*asset_folder.glob("*.jpeg"),*asset_folder.glob("*.png"),*asset_folder.glob("*.webp")]) if asset_folder.exists() else []
        clip_files=sorted([*asset_folder.glob("*.mp4"),*asset_folder.glob("*.webm")]) if asset_folder.exists() else []
        still=cv2.imread(str(image_files[0])) if image_files else None
        media_cap=cv2.VideoCapture(str(clip_files[0])) if clip_files else None
        if media_cap is not None and not media_cap.isOpened():
            media_cap.release(); media_cap=None
        video=TMP/f"chapter_{idx:02d}.mp4"
        writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*"mp4v"),FPS,(W,H))
        frame_count=math.ceil(duration*FPS)
        for f in range(frame_count):
            t=f/FPS
            media_frame=None
            if media_cap is not None:
                ok, media_frame=media_cap.read()
                if not ok:
                    media_cap.set(cv2.CAP_PROP_POS_FRAMES,0)
                    ok, media_frame=media_cap.read()
                if not ok: media_frame=None
            frame=draw_scene(scene,t,duration,ch["title"],media_frame if media_frame is not None else still)
            writer.write(frame)
        writer.release()
        if media_cap is not None: media_cap.release()
        mux=TMP/f"mux_{idx:02d}.mp4"
        subprocess.run(["ffmpeg","-y","-i",str(video),"-i",str(audio),"-c:v","libx264","-preset","veryfast","-crf","25","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest",str(mux)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        clips.append(mux)
    listing=TMP/"concat.txt"
    listing.write_text("\n".join("file '"+str(p)+"'" for p in clips),encoding="utf-8")
    final=OUT/"world-wars-ww1-ww2-2d-documentary.mp4"
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(final)],check=True)
    print(f"RENDERED={final}")
    print(f"DURATION_SECONDS={probe_duration(final):.1f}")

if __name__=="__main__": main()
