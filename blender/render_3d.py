"""Procedural 3D cinematic renderer for AI-Documentary-Maker.
Run with: blender -b -P blender/render_3d.py -- --script inputs/script.json --style animated_3d --out output/documentary.mp4
This builds original procedural scenes from text prompts; it does not generate bespoke AI character meshes.
"""
import bpy, sys, os, json, math, subprocess
from mathutils import Vector

def args_after_dashes():
    a = sys.argv
    return a[a.index("--")+1:] if "--" in a else []

def parse_args():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--script",default="inputs/script.json")
    p.add_argument("--style",choices=["animated_3d","historical_3d"],default="animated_3d")
    p.add_argument("--out",default="output/documentary.mp4")
    return p.parse_args(args_after_dashes())

def mat(name,color,metallic=0.0,rough=0.7):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Metallic"].default_value=metallic; bs.inputs["Roughness"].default_value=rough
    return m

def cube(name,loc,scale,material,bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Soft bevel","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

def ico(name,loc,scale,material,sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material); return o

def cylinder(name,loc,radius,depth,material,rotation=(0,0,0),vertices=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc,rotation=rotation)
    o=bpy.context.object; o.name=name; o.data.materials.append(material); return o

def text_obj(body,loc,size,material):
    cu=bpy.data.curves.new("Scene title","FONT"); cu.body=body[:110]; cu.size=size; cu.extrude=0.012
    ob=bpy.data.objects.new("Narration title",cu); bpy.context.collection.objects.link(ob); ob.location=loc
    ob.data.materials.append(material); return ob

def point_camera(cam,target):
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()

def clear_scene():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)

def make_character(x,y,body,accent,idx):
    # Original low-poly generic explorer/soldier silhouette, not a named real person.
    ico("Head",(x,y,2.05),(0.34,0.34,0.38),accent,2)
    cube("Torso",(x,y,1.35),(0.75,0.48,1.05),body,0.12)
    for dx in (-0.48,0.48):
        cylinder("Leg",(x+dx*0.55,y,0.55),0.15,0.9,body,vertices=8)
        arm=cylinder("Arm",(x+dx*0.9,y,1.45),0.12,0.82,accent,rotation=(0,dx*0.3,dx*0.55),vertices=8)
    ico("Shoulder",(x-0.43,y,1.68),(0.22,0.25,0.24),accent,1)
    return


def import_glb_asset(filename, location, scale=1.0, rotation_z=0.0):
    path=os.path.abspath(os.path.join("assets","3d",filename))
    if not os.path.isfile(path):
        return False
    before=set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
        imported=[o for o in bpy.data.objects if o not in before]
        if not imported:
            return False
        # Imported GLB scene objects are grouped by their original transforms.
        root=bpy.data.objects.new("AssetRoot_"+filename,None)
        bpy.context.collection.objects.link(root)
        for ob in imported:
            world=ob.matrix_world.copy()
            ob.parent=root
            ob.matrix_world=world
        root.location=location
        root.rotation_euler[2]=rotation_z
        root.scale=(scale,scale,scale)
        return True
    except Exception as exc:
        print("ASSET_IMPORT_WARNING",filename,str(exc))
        return False

def add_real_assets(spec, historical):
    words=" ".join(str(spec.get(k,"")) for k in ("narration","caption","title","query")).lower()
    # Place downloaded, textured GLB assets into the scene when the narration calls for them.
    if any(w in words for w in ("horse","cavalry","घोड़ा","घुड़","सवार")):
        import_glb_asset("horse.glb",(3.2,-0.8,0),0.9,math.radians(90))
    if any(w in words for w in ("village","गाँव","गांव","शहर","town")):
        import_glb_asset("village.glb",(-5.2,2.0,0),0.75)
    if any(w in words for w in ("castle","fort","fortress","किला","महल","दुर्ग","किले")) or historical:
        import_glb_asset("castle_fortress.glb",(0,3.2,0),1.25)
    if any(w in words for w in ("archer","तीरंदाज","धनुष")):
        import_glb_asset("archer.glb",(-2.4,-0.5,0),0.9)
    elif any(w in words for w in ("guard","soldier","warrior","army","battle","युद्ध","सैनिक","सेना","लड़ाई")):
        import_glb_asset("town_guard.glb",(-2.4,-0.5,0),0.9)
        import_glb_asset("knight.glb",(2.3,-0.8,0),0.9,math.radians(180))
    if "stone castle" in words:
        import_glb_asset("stone_castle.glb",(0,4.0,0),0.8)

def make_emergency_scene(index, spec):
    clear_scene()
    floor=mat("Warm studio floor",(0.16,0.20,0.24))
    dark=mat("Deep blue",(0.035,0.075,0.13))
    paper=mat("Aged newspaper",(0.88,0.80,0.61))
    ink=mat("Ink",(0.055,0.065,0.075))
    brass=mat("Radio brass",(0.52,0.31,0.12),0.55,0.3)
    red=mat("Headline red",(0.68,0.08,0.055))
    cream=mat("Cream",(0.93,0.85,0.68))
    cube("Stage",(0,0,-0.5),(24,18,0.8),floor)
    words=" ".join(str(spec.get(k,"")) for k in ("caption","title","narration","query")).lower()
    # Build a period-appropriate object for each chapter; no medieval assets.
    if any(w in words for w in ("अखबार","press","censor","headline","खबर","newspaper")):
        cube("Newspaper",(0,0,1.1),(7.2,4.8,0.16),paper,0.08)
        cube("Headline band",(0,1.35,1.2),(6.6,0.85,0.06),red,0.02)
        text_obj("AAPATKAL LAGU",( -2.9,1.16,1.27),0.48,cream)
        for j in range(5): cube("Printed column",( -2.5+j*1.2,-0.15,1.22),(0.75,1.6,0.04),ink,0.01)
    elif any(w in words for w in ("रेडियो","radio","रात","25 जून","आधी रात")):
        cube("Vintage radio body",(0,0,1.6),(4.8,2.0,2.3),brass,0.22)
        cube("Radio front",(0,-1.03,1.6),(4.2,0.08,1.8),dark,0.08)
        for j in range(7): cylinder("Radio grille",( -1.5+j*0.48,-1.10,1.65),0.11,0.08,cream,rotation=(math.pi/2,0,0),vertices=16)
        cylinder("Radio tuning dial",(1.45,-1.13,1.65),0.42,0.1,cream,rotation=(math.pi/2,0,0),vertices=32)
    elif any(w in words for w in ("अदालत","हाई कोर्ट","court","इलाहाबाद","चुनाव")):
        for j in range(5):
            cube("Court pillar",( -4+j*2,-0.1,2.2),(0.65,1.0,4.4),cream,0.08)
        cube("Court roof",(0,0,4.6),(11,2,0.6),brass,0.1)
        cube("Court steps",(0,-2,0.3),(8,2,0.6),paper,0.08)
    elif any(w in words for w in ("गिरफ्तारी","जेल","leaders","arrest","पाबंदी","आज़ादी","स्वतंत्रता")):
        for x in (-2.4,-1.2,0,1.2,2.4):
            cylinder("Prison bar",(x,0,2.2),0.07,4.8,brass,vertices=12)
        cube("Prison crossbar",(0,0,2.2),(5.2,0.18,0.18),brass)
    elif any(w in words for w in ("राष्ट्रपति","भवन","संसद","parliament","सरकार","प्रधानमंत्री","इंदिरा")):
        cube("Government building",(0,0,1.8),(8,3.0,3.6),cream,0.1)
        for x in (-3,-1.5,0,1.5,3):
            cylinder("Building column",(x,-1.6,2.0),0.22,3.5,brass,vertices=20)
        cylinder("Dome",(0,0,3.9),1.5,1.1,brass,vertices=32)
    elif any(w in words for w in ("रैली","विरोध","आंदोलन","protest","जनता","चुनाव")):
        for j in range(9):
            x=-5+j*1.25
            ico("Crowd head",(x,-0.4+(j%2)*0.5,2.4),(0.28,0.28,0.3),cream,2)
            cube("Crowd body",(x,-0.4+(j%2)*0.5,1.45),(0.55,0.4,1.5),dark,0.08)
        for j in range(3): cube("Placard",( -3+j*3,-0.8,3.5),(1.8,0.12,1.0),paper,0.04)
    else:
        # Neutral 1970s archive desk / calendar for transition chapters.
        cube("Archive desk",(0,0,0.8),(7,3.2,0.35),brass,0.1)
        cube("Archive folder",(0,0,1.05),(4.2,2.4,0.12),paper,0.05)
        for j in range(4): cube("Document line",(-1.3,-0.6+j*0.38,1.14),(2.6,0.035,0.02),ink)
    title=(spec.get("caption") or spec.get("title") or spec.get("narration") or "EMERGENCY 1975")
    title=" ".join(str(title).split())[:65].upper()
    text_obj(title,(-7.0,-3.6,5.0),0.48,cream)
    bpy.ops.object.light_add(type="AREA",location=(-5,-7,11)); key=bpy.context.object; key.data.energy=1800; key.data.shape="DISK"; key.data.size=8
    bpy.ops.object.light_add(type="AREA",location=(7,2,7)); fill=bpy.context.object; fill.data.energy=900; fill.data.color=(0.45,0.62,1.0); fill.data.size=7
    bpy.ops.object.camera_add(location=(0,-16,7)); cam=bpy.context.object; point_camera(cam,(0,0,1.8)); bpy.context.scene.camera=cam
    cam.data.lens=42
    cam.location=(-1.0,-17,7.5); point_camera(cam,(0,0,1.8)); cam.keyframe_insert(data_path="location",frame=1)
    cam.location=(1.0,-13,6.8); point_camera(cam,(0,0,1.8)); cam.keyframe_insert(data_path="location",frame=90)
    sc=bpy.context.scene
    sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.cycles.samples=8
    sc.render.use_file_extension=True
    sc.render.resolution_x=1920; sc.render.resolution_y=1080; sc.render.resolution_percentage=100
    sc.render.fps=30; sc.world.color=(0.025,0.025,0.025)
    sc.view_settings.view_transform="AgX"
    sc.frame_start=1; sc.frame_end=90
    return sc

def make_scene(index, spec, style, total_scenes):
    clear_scene()
    historical=style=="historical_3d"
    if historical:
        return make_emergency_scene(index,spec)
    # Warm, colorful stylized palette; historical scenes use stone/bronze, not monochrome.
    ground=mat("Ground",(0.12,0.19,0.22) if historical else (0.10,0.28,0.24))
    stone=mat("Stone",(0.38,0.34,0.27) if historical else (0.34,0.25,0.42))
    trim=mat("Gold",(0.78,0.43,0.12),0.55,0.35)
    cloth=mat("Cloth",(0.12,0.24,0.55) if historical else (0.85,0.25,0.12))
    skin=mat("Warm character",(0.72,0.48,0.30))
    sky=mat("Backdrop",(0.055,0.09,0.17) if historical else (0.12,0.19,0.34))
    cube("Landscape",(0,0,-0.45),(28,22,0.8),ground)
    # Layered mountains / hills for depth.
    for j in range(7):
        x=-12+j*4
        ico("Distant hill",(x,7,1.2+(j%3)*0.4),(3.0,2.2,2.0+(j%2)),sky,1)
    # A large landmark silhouette: castle/fortress for history, whimsical towers for animation.
    for j in range(5):
        x=-6+j*3
        h=4.0+(j%3)*1.2
        cube("Fortress wall",(x,4,h/2),(2.6,1.1,h),stone,0.12)
        cube("Battlement",(x,4,h+0.35),(2.8,1.3,0.65),trim,0.08)
        for k in (-0.8,0,0.8):
            cube("Merlon",(x+k,3.98,h+0.85),(0.42,1.1,0.8),stone,0.05)
        cube("Gate",(x,3.35,1.0),(0.9,0.12,2.0),trim,0.06)
    # Foreground cast: small generic figures animate gently.
    for j in range(4):
        x=-4.5+j*3
        make_character(x,0.5,cloth,skin,j)
        ob=bpy.data.objects.get("Torso")
        if ob:
            ob.location.z += j*0.03
            ob.keyframe_insert(data_path="location",frame=1)
            ob.location.z += 0.16
            ob.keyframe_insert(data_path="location",frame=90)
    add_real_assets(spec,historical)
    # Spears/flags and environmental details.
    for j in range(3):
        x=-3+j*3
        cylinder("Banner pole",(x,-0.2,3.1),0.055,5.8,trim,vertices=8)
        flag=cube("Banner",(x+0.48,-0.2,4.6),(0.95,0.08,0.65),cloth,0.03)
    # Scene-specific keyword as an embossed 3D title; no fabricated factual imagery.
    title=(spec.get("caption") or spec.get("title") or spec.get("narration") or spec.get("query") or f"SCENE {index+1}")
    title=" ".join(str(title).split())[:70].upper()
    txt=text_obj(title,(-7.2,-2.4,5.5),0.52,trim)
    txt.rotation_euler[0]=math.radians(72)
    # Lighting
    bpy.ops.object.light_add(type="AREA",location=(-5,-7,12)); key=bpy.context.object; key.data.energy=2200; key.data.shape="DISK"; key.data.size=9
    bpy.ops.object.light_add(type="AREA",location=(8,2,8)); fill=bpy.context.object; fill.data.energy=1200; fill.data.color=(0.35,0.55,1.0); fill.data.size=8
    bpy.ops.object.camera_add(location=(0,-17,8)); cam=bpy.context.object; point_camera(cam,(0,2,2.5)); bpy.context.scene.camera=cam
    cam.data.lens=42
    # Smooth cinematic push-in and lateral drift.
    cam.location=(-1.0,-18,8.2); point_camera(cam,(0,2,2.5)); cam.keyframe_insert(data_path="location",frame=1)
    cam.location=(1.0,-14,7.2); point_camera(cam,(0,2.5,2.4)); cam.keyframe_insert(data_path="location",frame=90)
    sc=bpy.context.scene
    # Use CPU Cycles in headless GitHub runners. Eevee may require an EGL/GPU
    # context that is not available on hosted Linux runners.
    sc.render.engine="CYCLES"
    sc.cycles.device="CPU"
    sc.cycles.samples=16
    sc.render.use_file_extension=True
    sc.render.resolution_x=1920; sc.render.resolution_y=1080; sc.render.resolution_percentage=100
    sc.render.fps=30; sc.world.color=(0.025,0.025,0.025)
    sc.view_settings.view_transform="AgX"
    sc.frame_start=1; sc.frame_end=90
    return sc

def main():
    a=parse_args()
    with open(a.script,encoding="utf-8") as f: cfg=json.load(f)
    specs=cfg.get("scenes") or [{"narration":"A cinematic journey begins","caption":"THE STORY BEGINS"}]
    os.makedirs(os.path.dirname(a.out) or ".",exist_ok=True)
    tmp=os.path.join("work","blender_segments"); os.makedirs(tmp,exist_ok=True)
    segments=[]
    for i,sp in enumerate(specs):
        # Keep a useful, testable 3-second scene per script entry.
        sc=make_scene(i,sp,a.style,len(specs))
        # Blender 5 does not expose FFMPEG as an image file format; render PNGs and encode with ffmpeg.
        frame_dir=os.path.abspath(os.path.join(tmp,f"scene_{i:03d}"))
        os.makedirs(frame_dir,exist_ok=True)
        sc.render.image_settings.file_format="PNG"
        sc.render.image_settings.color_mode="RGB"
        sc.render.filepath=os.path.join(frame_dir,"frame_")
        bpy.ops.render.render(animation=True)
        clip=os.path.abspath(os.path.join(tmp,f"scene_{i:03d}.mp4"))
        subprocess.run(["ffmpeg","-y","-framerate","30","-i",os.path.join(frame_dir,"frame_%04d.png"),"-c:v","libx264","-pix_fmt","yuv420p","-crf","20","-preset","veryfast","-movflags","+faststart",clip],check=True)
        segments.append(clip)
    concat=os.path.abspath(os.path.join(tmp,"concat.txt"))
    with open(concat,"w",encoding="utf-8") as f:
        for p in segments: f.write("file '"+p.replace("'","'\\''")+"'\n")
    voice="inputs/voiceover.mp3"
    cmd=["ffmpeg","-y","-f","concat","-safe","0","-i",concat]
    if os.path.exists(voice): cmd += ["-i",voice,"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-shortest"]
    else: cmd += ["-c:v","copy","-an"]
    cmd += ["-movflags","+faststart",a.out]
    subprocess.run(cmd,check=True)
    print("3D_RENDER_COMPLETE",a.out)

if __name__=="__main__": main()
