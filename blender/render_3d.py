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

def make_scene(index, spec, style, total_scenes):
    clear_scene()
    historical=style=="historical_3d"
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
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation="BEZIER"
    sc=bpy.context.scene
    engine_ids=[item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engine_ids else "BLENDER_EEVEE"
    # Keep defaults for Eevee sampling so the script works across Blender 3.x and 4.x.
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
        sc.render.image_settings.file_format="FFMPEG"
        sc.render.ffmpeg.format="MPEG4"; sc.render.ffmpeg.codec="H264"; sc.render.ffmpeg.constant_rate_factor="MEDIUM"
        sc.render.filepath=os.path.abspath(os.path.join(tmp,f"scene_{i:03d}.mp4"))
        bpy.ops.render.render(animation=True)
        segments.append(sc.render.filepath)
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
