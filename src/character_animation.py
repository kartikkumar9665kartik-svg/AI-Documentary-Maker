"""Lightweight procedural 2D character acting for scenes with a character list."""
import math
import cv2
from . import config as C

def draw(frame, spec, t):
    names = spec.get("characters") or []
    if not names:
        return frame
    emotion = str(spec.get("emotion", "neutral")).lower()
    count = min(2, len(names))
    scale = 0.72 if count == 1 else 0.58
    for i in range(count):
        x = int(C.W * (0.5 if count == 1 else (0.30 if i == 0 else 0.70)))
        y = int(C.H * 0.49)
        s = scale * C.S
        bob = int(math.sin(t * 3.0 + i * 1.4) * 7 * s)
        sway = int(math.sin(t * 1.8 + i) * 8 * s)
        x += sway
        y += bob
        skin, hair = (190, 190, 238), (28, 35, 48)
        shirt = ((90, 115, 185), (65, 105, 135))[i % 2]
        th = max(2, int(5*s))
        # Breathing torso and swinging arms
        arm = int(math.sin(t*3.2+i)*20*s)
        cv2.ellipse(frame,(x,y+int(145*s)),(int(65*s),int(92*s)),0,0,360,shirt,-1,cv2.LINE_AA)
        cv2.line(frame,(x-int(50*s),y+int(105*s)),(x-int(90*s),y+int(175*s)+arm),shirt,th*4,cv2.LINE_AA)
        cv2.line(frame,(x+int(50*s),y+int(105*s)),(x+int(90*s),y+int(175*s)-arm),shirt,th*4,cv2.LINE_AA)
        cv2.line(frame,(x-int(25*s),y+int(210*s)),(x-int(38*s),y+int(300*s)),(35,42,55),th*2,cv2.LINE_AA)
        cv2.line(frame,(x+int(25*s),y+int(210*s)),(x+int(40*s),y+int(300*s)),(35,42,55),th*2,cv2.LINE_AA)
        cv2.rectangle(frame,(x-int(17*s),y+int(48*s)),(x+int(17*s),y+int(92*s)),skin,-1)
        cv2.ellipse(frame,(x,y),(int(65*s),int(82*s)),0,0,360,skin,-1,cv2.LINE_AA)
        cv2.ellipse(frame,(x,y-int(42*s)),(int(68*s),int(42*s)),0,180,360,hair,-1,cv2.LINE_AA)
        blink = (int((t+i*.61)%3.7*10)==0)
        ey = y-int(7*s)
        for ex in (-int(24*s),int(24*s)):
            brow = int(-8*s) if emotion in ("fear","shocked","surprised") else 0
            cv2.line(frame,(x+ex-int(10*s),ey-int(17*s)+brow),(x+ex+int(10*s),ey-int(14*s)+brow),hair,th,cv2.LINE_AA)
            if blink:
                cv2.line(frame,(x+ex-int(9*s),ey),(x+ex+int(9*s),ey),(35,35,45),th,cv2.LINE_AA)
            else:
                cv2.ellipse(frame,(x+ex,ey),(int(9*s),int(12*s)),0,0,360,(248,248,245),-1,cv2.LINE_AA)
                cv2.circle(frame,(x+ex,ey+int(2*s)),max(2,int(5*s)),(45,65,90),-1,cv2.LINE_AA)
        my = y+int(30*s)
        if emotion in ("fear","shocked","surprised"):
            cv2.ellipse(frame,(x,my),(int(10*s),int(15*s)),0,0,360,(55,35,65),-1,cv2.LINE_AA)
        elif emotion in ("angry","determined"):
            cv2.line(frame,(x-int(14*s),my),(x+int(14*s),my-int(4*s)),(70,35,45),th,cv2.LINE_AA)
        elif i == 0 and math.sin(t*12) > -0.25:
            cv2.ellipse(frame,(x,my),(int(12*s),int((7+5*abs(math.sin(t*12)))*s)),0,0,360,(65,30,45),-1,cv2.LINE_AA)
        else:
            cv2.line(frame,(x-int(12*s),my),(x+int(12*s),my),(75,35,45),th,cv2.LINE_AA)
    return frame
