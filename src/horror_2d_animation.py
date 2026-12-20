"""Separate 10-second illustrated 2D horror animation test.
Drawn cel-art characters with animated poses, expressions, hair, cloth and camera.
This is a hand-drawn/vector-style 2D cartoon test, not AI-generated anime footage.
"""
import asyncio, math, os, subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 30
DURATION = 10
OUT = "output/horror-2d-animation-test.mp4"
WORK = "work/horror_2d_test"

def run(args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def font(size):
    for p in [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def line(d, pts, fill, width):
    d.line(pts, fill=fill, width=width, joint="curve")

def background(t):
    a = np.zeros((H, W, 3), dtype=np.uint8)
    for y in range(H):
        v = y / H
        a[y, :, 0] = int(8 + 13*v)
        a[y, :, 1] = int(9 + 12*v)
        a[y, :, 2] = int(22 + 20*v)
    im = Image.fromarray(a, "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    # Moon glow and moon
    d.ellipse((875, 28, 1165, 318), fill=(100, 125, 155, 24))
    d.ellipse((930, 68, 1110, 248), fill=(205, 213, 220, 245))
    d.ellipse((975, 96, 1010, 128), fill=(150, 165, 180, 75))
    d.ellipse((1040, 165, 1070, 190), fill=(150, 165, 180, 65))
    # Distant hills and trees
    d.polygon([(0,430),(150,300),(290,430),(430,310),(600,440),(790,300),(970,440),(1130,315),(1280,420),(1280,720),(0,720)], fill=(12,18,29,255))
    for x in range(-20, 1320, 115):
        h = 100 + (x*17 % 85)
        d.polygon([(x,500),(x+48,500-h),(x+96,500)], fill=(7,13,22,255))
        d.rectangle((x+42,490-h//2,x+53,585), fill=(8,13,20,255))
    # Haunted house, layered silhouette
    d.rectangle((655,300,1160,635), fill=(12,13,22,255))
    d.polygon([(610,315),(890,145),(1200,315)], fill=(9,11,19,255))
    d.polygon([(770,315),(955,205),(1135,315)], fill=(17,18,29,255))
    for x in (720,865,1010):
        d.rounded_rectangle((x,365,x+78,475), radius=8, fill=(30,45,62,255), outline=(85,94,112,180), width=4)
        d.line((x+39,365,x+39,475), fill=(105,115,130,150), width=3)
        d.line((x,420,x+78,420), fill=(105,115,130,150), width=3)
        d.rectangle((x+14,390,x+27,414), fill=(255,177,88,120))
    d.rectangle((0,590,W,H), fill=(5,7,13,255))
    # moving fog bands
    for j in range(6):
        x = int((j*250 + t*52) % (W+300))-150
        y = 535 + (j%3)*42
        d.ellipse((x,y,x+300,y+42), fill=(125,145,165,22))
    # foreground grass
    for x in range(0,W,19):
        h = 12 + (x*7 % 25)
        d.line((x,650,x-7,650-h), fill=(25,43,47,180), width=3)
    return im

def boy(d, x, foot, t, who, scared=False, speaking=False):
    # Fully illustrated character with a simple articulated walk cycle.
    phase = math.sin(t*7 + (0 if who=="rahul" else 1.1))
    bob = math.sin(t*14 + (0 if who=="rahul" else 1.1))*5
    skin=(232,184,151,255)
    hair=(20,18,25,255)
    jacket=(36,66,111,255) if who=="rahul" else (57,91,67,255)
    trim=(100,147,191,255) if who=="rahul" else (135,160,116,255)
    cx=x
    fy=foot+bob
    # legs with swinging gait
    hip=(cx,fy-112)
    for side,sgn in [("L",-1),("R",1)]:
        swing=phase*24*sgn
        knee=(cx+sgn*18+swing*.35, fy-55+abs(swing)*.12)
        ankle=(cx+sgn*18+swing, fy-5)
        line(d,[hip,knee,ankle],(24,29,42,255),22)
        d.ellipse((ankle[0]-19,ankle[1]-8,ankle[0]+20,ankle[1]+10), fill=(18,19,27,255))
    # jacket body and folds
    d.polygon([(cx-36,fy-224),(cx+36,fy-224),(cx+48,fy-112),(cx-48,fy-112)], fill=jacket, outline=(13,22,39,255))
    line(d,[(cx,fy-216),(cx+8,fy-120)],trim,4)
    line(d,[(cx-28,fy-180),(cx-12,fy-151),(cx-28,fy-127)],(120,145,168,160),3)
    # neck
    d.rectangle((cx-12,fy-248,cx+12,fy-215), fill=skin)
    # arms swing / raised when frightened
    if scared:
        left_el=(cx-62,fy-205); left_hand=(cx-73,fy-248)
        right_el=(cx+59,fy-205); right_hand=(cx+88,fy-235)
    else:
        left_el=(cx-52,fy-165+phase*13); left_hand=(cx-62,fy-124+phase*20)
        right_el=(cx+52,fy-165-phase*13); right_hand=(cx+62,fy-124-phase*20)
    line(d,[(cx-31,fy-208),left_el,left_hand],jacket,17)
    line(d,[(cx+31,fy-208),right_el,right_hand],jacket,17)
    d.ellipse((left_hand[0]-9,left_hand[1]-9,left_hand[0]+9,left_hand[1]+9),fill=skin)
    d.ellipse((right_hand[0]-9,right_hand[1]-9,right_hand[0]+9,right_hand[1]+9),fill=skin)
    # face
    head=(cx,fy-285)
    d.ellipse((cx-39,fy-335,cx+39,fy-240),fill=skin,outline=(48,32,35,255),width=3)
    # hair silhouette, fringe and side locks
    d.pieslice((cx-43,fy-347,cx+43,fy-255),180,360,fill=hair)
    d.polygon([(cx-40,fy-310),(cx-29,fy-350),(cx-7,fy-357),(cx+17,fy-347),(cx+41,fy-323),(cx+23,fy-318),(cx+7,fy-332),(cx-5,fy-316),(cx-20,fy-329)],fill=hair)
    d.polygon([(cx-38,fy-316),(cx-35,fy-276),(cx-26,fy-263),(cx-23,fy-305)],fill=hair)
    d.polygon([(cx+37,fy-315),(cx+35,fy-275),(cx+26,fy-263),(cx+24,fy-305)],fill=hair)
    # expressive eyes and brows
    eye_y=fy-293
    brow_y=fy-307
    for ex in (-15,15):
        line(d,[(cx+ex-8,brow_y),(cx+ex+7,brow_y-3 if scared else brow_y)],(45,27,30,255),4)
        d.ellipse((cx+ex-6,eye_y-7,cx+ex+6,eye_y+8),fill=(250,247,237,255))
        d.ellipse((cx+ex-3,eye_y-4,cx+ex+4,eye_y+6),fill=(31,35,43,255))
        d.ellipse((cx+ex-1,eye_y-3,cx+ex+1,eye_y-1),fill=(255,255,255,255))
    # nose and changing mouth
    line(d,[(cx,fy-290),(cx-3,fy-279),(cx+3,fy-277)],(160,105,91,255),2)
    mh=13 if scared else (7+int(5*abs(math.sin(t*12))) if speaking else 4)
    d.ellipse((cx-7,fy-268,cx+7,fy-268+mh),fill=(85,28,39,255))
    # shirt collar and highlights
    d.polygon([(cx-16,fy-224),(cx,fy-207),(cx+16,fy-224),(cx+7,fy-238),(cx-7,fy-238)],fill=(220,222,220,255))

def ghost(d, x, foot, t, angry=True):
    sway=math.sin(t*2.5)*17
    lift=math.sin(t*3.1)*13
    cx=x+sway; fy=foot+lift
    # long flowing hair behind the face
    d.polygon([(cx-38,fy-390),(cx+38,fy-390),(cx+74,fy-190),(cx+55,fy-80),(cx+28,fy-155),(cx+8,fy-70),(cx-12,fy-165),(cx-54,fy-85),(cx-65,fy-230)],fill=(8,8,15,255))
    # white saree flowing in wind
    d.polygon([(cx-32,fy-235),(cx+32,fy-235),(cx+68,fy-40),(cx+5,fy-15),(cx-70,fy-25),(cx-43,fy-125)],fill=(214,218,220,245),outline=(112,123,139,255))
    d.polygon([(cx-12,fy-220),(cx+10,fy-220),(cx+48,fy-30),(cx+12,fy-24)],fill=(245,245,239,235))
    # animated trailing sari edge
    d.polygon([(cx-45,fy-75),(cx-72,fy-38+math.sin(t*5)*13),(cx-120,fy-20+math.sin(t*4)*18),(cx-75,fy-7),(cx-25,fy-22)],fill=(205,211,218,220))
    # face
    d.ellipse((cx-34,fy-405,cx+34,fy-315),fill=(225,205,195,255),outline=(80,70,78,255),width=2)
    # hair cap and side curtains
    d.pieslice((cx-38,fy-416,cx+38,fy-328),180,360,fill=(5,5,11,255))
    d.polygon([(cx-35,fy-380),(cx-48,fy-285),(cx-29,fy-250),(cx-20,fy-355)],fill=(5,5,11,255))
    d.polygon([(cx+35,fy-380),(cx+49,fy-270),(cx+28,fy-245),(cx+20,fy-355)],fill=(5,5,11,255))
    # eerie eyes, red glint, mouth
    for ex in (-13,13):
        d.ellipse((cx+ex-7,fy-370,cx+ex+7,fy-354),fill=(24,5,12,255))
        d.ellipse((cx+ex-2,fy-367,cx+ex+3,fy-357),fill=(220,35,48,255))
    d.line((cx-21,fy-375,cx-5,fy-380),fill=(25,8,14,255),width=4)
    d.line((cx+5,fy-380,cx+21,fy-375),fill=(25,8,14,255),width=4)
    d.ellipse((cx-5,fy-345,cx+5,fy-328),fill=(48,12,22,255))
    # floating mist around lower body
    for k in range(4):
        xx=cx-85+k*48+math.sin(t*2+k)*8
        d.ellipse((xx,fy-8,xx+65,fy+13),fill=(190,205,220,35))

def caption(im, text):
    d=ImageDraw.Draw(im,"RGBA")
    f=font(30)
    box=d.textbbox((0,0),text,font=f)
    tw=box[2]-box[0]
    x=(W-tw)//2
    d.rounded_rectangle((x-24,625,x+tw+24,682),radius=14,fill=(2,4,10,205),outline=(180,190,205,80),width=1)
    d.text((x,631),text,font=f,fill=(255,255,255,255),stroke_width=1,stroke_fill=(0,0,0,255))

def render():
    os.makedirs("output",exist_ok=True)
    os.makedirs(WORK,exist_ok=True)
    silent=f"{WORK}/silent.mp4"
    writer=cv2.VideoWriter(silent,cv2.VideoWriter_fourcc(*"mp4v"),FPS,(W,H))
    for frame in range(DURATION*FPS):
        t=frame/FPS
        im=background(t)
        d=ImageDraw.Draw(im,"RGBA")
        # camera staging evolves through the three beats
        if t<3.25:
            boy(d,390+math.sin(t*1.3)*12,590,t,"rahul",False,True)
            boy(d,560-math.sin(t*1.1)*10,590,t,"sameer")
            text="समीर, इस पुराने घर में कोई रहता है क्या?"
        elif t<6.5:
            boy(d,380+math.sin(t*2)*20,590,t,"rahul",True)
            boy(d,570-math.sin(t*2)*18,590,t,"sameer",True,True)
            text="राहुल... खिड़की में कोई खड़ा है!"
            # window silhouette appears in the house
            d.ellipse((1030,370,1068,416),fill=(5,5,12,245))
        else:
            boy(d,260-math.sin(t*2)*18,590,t,"rahul",True)
            boy(d,440+math.sin(t*2)*18,590,t,"sameer",True)
            ghost(d,930,590,t,True)
            text="तुम दोनों... यहाँ से वापस नहीं जा पाओगे!"
        caption(im,text)
        # subtle camera push and handheld tremor in the scare beat
        arr=np.asarray(im)
        if t>=6.5:
            dx=int(math.sin(t*22)*3); dy=int(math.cos(t*19)*2)
            M=np.float32([[1.018,0,dx-11],[0,1.018,dy-6]])
        else:
            M=np.float32([[1.006,0,math.sin(t*.5)*2-4],[0,1.006,0-2]])
        arr=cv2.warpAffine(arr,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        # gentle animated film grain
        if frame%2==0:
            noise=np.random.default_rng(frame).normal(0,1.3,(H,W,1))
            arr=np.clip(arr.astype(np.float32)+noise,0,255).astype(np.uint8)
        writer.write(cv2.cvtColor(arr,cv2.COLOR_RGB2BGR))
    writer.release()
    run(["ffmpeg","-y","-i",silent,"-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-an",OUT])

async def make_audio():
    lines=[
      ("hi-IN-MadhurNeural","समीर, इस पुराने घर में कोई रहता है क्या?"),
      ("hi-IN-MadhurNeural","राहुल... खिड़की में कोई खड़ा है!"),
      ("hi-IN-SwaraNeural","तुम दोनों... यहाँ से वापस नहीं जा पाओगे!")
    ]
    files=[]
    for i,(voice,text) in enumerate(lines):
        p=f"{WORK}/voice_{i}.mp3"
        await __import__("edge_tts").Communicate(text,voice,rate="+4%").save(p)
        files.append(p)
    # Each dialogue occupies its matching 3.25-second scene.
    pieces=[]
    for i,p in enumerate(files):
        wav=f"{WORK}/line_{i}.wav"
        run(["ffmpeg","-y","-i",p,"-af","apad","-t","3.25","-ar","44100","-ac","2",wav])
        pieces.append(wav)
    silence=f"{WORK}/silence.wav"
    run(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=44100:cl=stereo","-t","0.25",silence])
    concat=f"{WORK}/audio-list.txt"
    with open(concat,"w",encoding="utf-8") as f:
        for p in pieces:
            f.write("file '"+os.path.abspath(p)+"'\n")
        f.write("file '"+os.path.abspath(silence)+"'\n")
    audio=f"{WORK}/dialogue.wav"
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",concat,"-c","copy",audio])
    final="output/horror-2d-animation-test-with-audio.mp4"
    run(["ffmpeg","-y","-i",OUT,"-i",audio,"-map","0:v:0","-map","1:a:0","-t","10","-c:v","copy","-c:a","aac","-b:a","160k","-shortest",final])
    print("Created:",final)

async def main():
    render()
    await make_audio()

if __name__=="__main__":
    asyncio.run(main())
