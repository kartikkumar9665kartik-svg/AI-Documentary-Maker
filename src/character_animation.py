"""Procedural 2D character-acting layer.

This is a lightweight, deterministic fallback rig for scene blocking: it adds
continuous body motion, pose changes, blinking and mouth shapes. It is NOT a
text-to-video model and should not be described as studio-quality anime.
"""
import math
import hashlib
import cv2
from . import config as C

PALETTES = [
    ((205, 190, 238), (25, 31, 48), (78, 112, 170)),
    ((190, 205, 232), (35, 29, 25), (80, 132, 105)),
    ((180, 190, 220), (30, 35, 42), (125, 95, 70)),
    ((195, 180, 225), (22, 27, 39), (90, 90, 145)),
]

def _palette(name):
    idx = int(hashlib.md5(str(name).encode("utf-8")).hexdigest()[:4], 16) % len(PALETTES)
    return PALETTES[idx]

def _pt(x, y, dx, dy, s):
    return (int(x + dx*s), int(y + dy*s))

def _line(im, a, b, color, thick):
    cv2.line(im, a, b, color, max(1, int(thick)), cv2.LINE_AA)

def _character(im, name, x, y, s, t, emotion, action, idx, speaking=False):
    skin, hair, shirt = _palette(name)
    dark = (35, 31, 42)
    phase = t * (7.0 if action in ("walk", "run") else 2.2) + idx * 1.7
    stride = math.sin(phase) * (30 if action == "run" else 18 if action == "walk" else 3)
    bob = abs(math.sin(phase)) * (13 if action == "run" else 7 if action == "walk" else 2)
    sway = math.sin(t * 1.4 + idx) * 5
    x += int(sway*s)
    y -= int(bob*s)
    th = max(2, int(5*s))
    # Rear arm and legs; articulated at shoulder/hip, not a static silhouette.
    hip = _pt(x,y,0,205,s)
    leg_spread = stride
    _line(im, _pt(x,y,-24,205,s), _pt(x,y,-34+leg_spread,300,s), dark, th*2)
    _line(im, _pt(x,y,24,205,s), _pt(x,y,34-leg_spread,300,s), dark, th*2)
    _line(im, _pt(x,y,-34+leg_spread,300,s), _pt(x,y,-55+leg_spread,305,s), dark, th*2)
    _line(im, _pt(x,y,34-leg_spread,300,s), _pt(x,y,55-leg_spread,305,s), dark, th*2)
    # Torso and neck.
    cv2.ellipse(im, _pt(x,y,0,145,s), (int(63*s),int(82*s)), 0, 0, 360, shirt, -1, cv2.LINE_AA)
    cv2.ellipse(im, _pt(x,y,0,145,s), (int(63*s),int(82*s)), 0, 0, 360, dark, th, cv2.LINE_AA)
    cv2.rectangle(im, _pt(x,y,-15,58,s), _pt(x,y,15,100,s), skin, -1)
    # Arm swing / gesture.
    arm_swing = math.sin(phase + math.pi) * (34 if action in ("walk","run") else 8)
    if action in ("point", "gesture") and idx == 0:
        left_elbow, left_hand = _pt(x,y,-92,100,s), _pt(x,y,-135,70,s)
        right_elbow, right_hand = _pt(x,y,72,135,s), _pt(x,y,95,185,s)
    elif action == "raise_hands":
        left_elbow, left_hand = _pt(x,y,-90,35,s), _pt(x,y,-110,-20,s)
        right_elbow, right_hand = _pt(x,y,90,35,s), _pt(x,y,110,-20,s)
    else:
        left_elbow, left_hand = _pt(x,y,-78,115+arm_swing,s), _pt(x,y,-90,185+arm_swing,s)
        right_elbow, right_hand = _pt(x,y,78,115-arm_swing,s), _pt(x,y,90,185-arm_swing,s)
    _line(im, _pt(x,y,-48,105,s), left_elbow, shirt, th*5)
    _line(im, left_elbow, left_hand, skin, th*4)
    _line(im, _pt(x,y,48,105,s), right_elbow, shirt, th*5)
    _line(im, right_elbow, right_hand, skin, th*4)
    # Face with cheek shading and layered hair.
    head = _pt(x,y,0,0,s)
    cv2.ellipse(im, head, (int(65*s),int(80*s)), 0, 0, 360, skin, -1, cv2.LINE_AA)
    cv2.ellipse(im, head, (int(65*s),int(80*s)), 0, 0, 360, dark, th, cv2.LINE_AA)
    cv2.ellipse(im, _pt(x,y,0,-39,s), (int(69*s),int(43*s)), 0, 180, 360, hair, -1, cv2.LINE_AA)
    # Anime-inspired fringe locks.
    for dx in (-42,-20,4,27,48):
        cv2.fillPoly(im, [__import__("numpy").array([
            _pt(x,y,dx-13,-40,s), _pt(x,y,dx+10,-62,s),
            _pt(x,y,dx+8,-8,s)], dtype="int32")], hair, cv2.LINE_AA)
    fear = any(k in emotion for k in ("fear","shock","surpris","terror","panic"))
    angry = "angry" in emotion
    blink = (t + idx*0.73) % 3.9 < 0.13
    eye_y = y - int(7*s)
    for ex in (-int(24*s), int(24*s)):
        brow_y = eye_y - int((18 if fear or angry else 13)*s)
        slope = -1 if angry and ex < 0 else 1 if angry else 0
        _line(im, (x+ex-int(12*s),brow_y+slope*th),(x+ex+int(12*s),brow_y-slope*th),hair,th*2)
        if blink:
            _line(im,(x+ex-int(10*s),eye_y),(x+ex+int(10*s),eye_y),dark,th*2)
        else:
            cv2.ellipse(im,(x+ex,eye_y),(int(11*s),int((14 if fear else 10)*s)),0,0,360,(250,250,246),-1,cv2.LINE_AA)
            cv2.ellipse(im,(x+ex,eye_y+int(2*s)),(int(6*s),int(8*s)),0,0,360,(55,75,110),-1,cv2.LINE_AA)
            cv2.circle(im,(x+ex-int(2*s),eye_y-int(2*s)),max(1,int(2*s)),(255,255,255),-1,cv2.LINE_AA)
    # Mouth shapes change while speaking; this is rhythmic scene animation, not phoneme-accurate lip-sync.
    my = y + int(30*s)
    open_mouth = speaking and (math.sin(t*13.5 + idx) > -0.15)
    if fear or open_mouth:
        cv2.ellipse(im,(x,my),(int(10*s),int((13 if fear else 8)*s)),0,0,360,(55,28,42),-1,cv2.LINE_AA)
        if open_mouth and not fear:
            cv2.ellipse(im,(x,my+int(5*s)),(int(5*s),int(2*s)),0,0,180,(180,105,115),-1,cv2.LINE_AA)
    elif angry:
        _line(im,_pt(x,y,-14,31,s),_pt(x,y,14,27,s),dark,th*2)
    else:
        cv2.ellipse(im,(x,my),(int(13*s),int(6*s)),0,10,170,dark,th,cv2.LINE_AA)

def draw(frame, spec, t):
    # Disabled by default: this fallback is only for rough blocking, not anime-quality output.
    if not spec.get("procedural_character_overlay", False):
        return frame
    names = spec.get("characters") or []
    if not names:
        return frame
    # Do not draw more than three foreground characters; retain stable left-to-right order.
    names = names[:3]
    emotion = str(spec.get("emotion", "neutral")).lower()
    action = str(spec.get("action", spec.get("character_action", "idle"))).lower()
    if action not in ("idle","walk","run","point","gesture","raise_hands"):
        action = "idle"
    count = len(names)
    scale = (0.49 if count == 1 else 0.40 if count == 2 else 0.32) * C.S
    positions = [0.50] if count == 1 else ([0.34,0.66] if count == 2 else [0.23,0.50,0.77])
    for i, name in enumerate(names):
        x, y = int(C.W*positions[i]), int(C.H*0.48)
        # Deterministic per-scene speaker fallback: first named character gets dialogue mouth motion.
        _character(frame, name, x, y, scale, t, emotion, action, i, speaking=(i == 0))
    return frame
