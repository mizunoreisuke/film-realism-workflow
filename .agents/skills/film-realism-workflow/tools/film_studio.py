"""Film Studio | Blender 4.3 scene helpers, render and inspect.
Rendering backend for the film-realism-workflow skill.
Import in a Blender builder for materials, props, lights and shots.
Run with system Python for the renderer CLI. Only use trusted inputs.
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge
VERSION = "3.0.0-beta.1"
# Linear RGB reflectance, metalness, roughness, coat, transmission, IOR.
STOCK = {
    "ivory": ((.66,.54,.38),0,.37,.22,0,1.47),
    "blue_paint": ((.045,.078,.111),0,.42,.18,0,1.48),
    "oxide": ((.021,.025,.031),.63,.38,0,0,1.54),
    "steel": ((.50,.52,.53),1,.30,0,0,1.52),
    "brass": ((.79,.49,.20),1,.29,0,0,1.5),
    "rubber": ((.012,.014,.017),0,.62,0,0,1.51),
    "ceramic": ((.54,.50,.42),0,.30,.35,0,1.48),
    "glass": ((.985,.994,.998),0,.028,0,1,1.51),
    "amber": ((.88,.23,.028),0,.17,.17,.70,1.48),
}

def need(cond, why):
    if not cond:
        raise ValueError(why)

def material(stock, name=None, color=None, roughness=None, scale=.11, variation=.038, grain=.009):
    """One material per finish. Use metres, applied object scale. No normal noise."""
    import bpy
    rgb,metal,rough,coat,trans,ior=STOCK[stock]
    rgb=color if color is not None else rgb
    rough=rough if roughness is None else roughness
    need(scale>0 and 0<=variation<=.25 and 0<=grain<=.05 and 0<=rough<=1, "Check the material scale or strength")
    mat=bpy.data.materials.new(name or stock)
    mat.use_nodes=True
    tree=mat.node_tree
    surf=tree.nodes.get("Principled BSDF")
    def node(kind,x,y):
        a=tree.nodes.new(kind)
        a.location=(x,y)
        return a
    def link(a,b):
        tree.links.new(a,b)
    s=surf.inputs
    for key,val in {"Base Color":(*rgb,1),"Metallic":metal,"Roughness":rough,"IOR":ior,
                    "Coat Weight":coat,"Coat Roughness":.19,"Transmission Weight":trans}.items():
        s[key].default_value=val
    if stock in ("brass","steel"):
        s["Anisotropic"].default_value=.22
    mat.diffuse_color=(*rgb,1)
    if trans or not (variation or grain):
        return mat
    pos=node("ShaderNodeTexCoord",-1080,120).outputs["Object"]
    def field(freq,y):
        n=node("ShaderNodeTexNoise",-855,y)
        n.inputs["Scale"].default_value=freq
        n.inputs["Detail"].default_value=1.1
        n.inputs["Roughness"].default_value=.32
        n.inputs["Distortion"].default_value=0
        link(pos,n.inputs["Vector"])
        return n.outputs["Fac"]
    macro=field(1/scale,350)
    fleck=field(1/max(.00085,scale*.015),-110)
    mix=node("ShaderNodeMixRGB",-500,500)
    for i,m in [(1,1-variation),(2,1+variation)]:
        mix.inputs[i].default_value=(*(min(1,c*m) for c in rgb),1)
    link(macro,mix.inputs[0])
    link(mix.outputs[0],s["Base Color"])
    def affine(signal,amount,base,y):
        n=node("ShaderNodeMath",-555,y)
        n.operation="MULTIPLY_ADD"
        n.inputs[1].default_value=2*amount
        n.inputs[2].default_value=base-amount
        link(signal,n.inputs[0])
        return n.outputs[0]
    total=node("ShaderNodeMath",-300,40)
    total.operation="ADD"
    total.use_clamp=True
    link(affine(macro,variation*.65,rough,140),total.inputs[0])
    link(affine(fleck,grain,0,-130),total.inputs[1])
    link(total.outputs[0],s["Roughness"])
    return mat

def segments(radius_px, error_px=.12):
    """Starting point for a circular silhouette. Inspect the closest actual shot."""
    need(math.isfinite(radius_px) and radius_px>0 and .00001<=error_px<1, "Invalid screen-space curve budget")
    half=2*math.asin(math.sqrt(min(.5,error_px/(2*radius_px))))
    return max(32,8*math.ceil(math.pi/half/8))

def bevel(obj, width, steps=5):
    """Small physical edge breaks on applied-scale solid meshes. Width in metres."""
    need(width>0 and steps>=2,"Use a positive bevel and at least two steps")
    need(all(abs(abs(x)-1)<1e-4 for x in obj.scale),"Apply mesh scale before bevel")
    b=obj.modifiers.new("Machined edge","BEVEL")
    b.width=width
    b.segments=steps
    b.limit_method="ANGLE"
    b.angle_limit=math.radians(30)
    b.harden_normals=True
    b.use_clamp_overlap=True
    obj.modifiers.new("Surface normals","WEIGHTED_NORMAL").keep_sharp=True
    return obj

def aim(obj, point):
    """Aim an unparented camera or area light."""
    from mathutils import Vector
    d=Vector(point)-obj.location
    need(d.length>1e-6,"Target overlaps the lens or light")
    obj.rotation_euler=d.to_track_quat("-Z","Y").to_euler()

def panel(name, position, target, size, watts, color=(1,1,1), scene=None):
    import bpy
    scene=scene or bpy.context.scene
    d=bpy.data.lights.new(name,"AREA")
    d.shape="RECTANGLE"
    d.size,d.size_y=size
    d.energy=watts
    d.color=color
    o=bpy.data.objects.new(name,d)
    scene.collection.objects.link(o)
    o.location=position
    aim(o,target)
    return o

def shot(name, frame, position, target, mm, fstop, focus=None, scene=None):
    """Bind a camera to a timeline marker. Use a focus object or distance in metres."""
    import bpy
    scene=scene or bpy.context.scene
    need(mm>0 and fstop>0 and scene.frame_start<=frame<=scene.frame_end,"Check frame and lens")
    need(not any(m.camera and m.frame==frame for m in scene.timeline_markers),"Duplicate camera cut")
    d=bpy.data.cameras.new(name)
    d.lens=mm
    d.sensor_width=36
    d.sensor_fit="HORIZONTAL"
    d.clip_start=.001
    d.clip_end=2000
    o=bpy.data.objects.new(name,d)
    scene.collection.objects.link(o)
    camera_pose(o,position,target,focus=focus,mm=mm)
    d.dof.use_dof=True
    d.dof.aperture_fstop=fstop
    d.dof.aperture_blades=9
    marker=scene.timeline_markers.new(name,frame=frame)
    marker.camera=o
    if not scene.camera or frame==scene.frame_start:
        scene.camera=o
    return o

def camera_pose(camera,position,target,frame=None,focus=None,mm=None):
    """Call at start and end of a move. Key the intended distance along the optical axis."""
    from mathutils import Vector
    d=camera.data
    camera.location=position
    old=camera.rotation_euler.copy()
    aim(camera,target)
    camera.rotation_euler.make_compatible(old)
    if mm is not None:
        d.lens=mm
    if focus is None or isinstance(focus,(float,int)):
        d.dof.focus_object=None
        d.dof.focus_distance=(Vector(target)-camera.location).length if focus is None else focus
    else:
        d.dof.focus_object=focus
    if frame is not None:
        for path in ("location","rotation_euler"):
            camera.keyframe_insert(data_path=path,frame=frame)
        d.keyframe_insert(data_path="lens",frame=frame)
        if d.dof.focus_object is None:
            d.dof.keyframe_insert(data_path="focus_distance",frame=frame)
    return camera

def write(path, data):
    with path.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2,ensure_ascii=False)
        f.write("\n")

def render_inside(jobfile):
    """Run only in a background Blender process. Do not save over the supplied scene."""
    import bpy
    job=json.loads(Path(jobfile).read_text(encoding="utf-8"))
    root=Path(jobfile).parent
    p=job["spec"]
    need(bpy.app.background,"Requires background Blender")
    need(job["scene"] or len(bpy.data.scenes)==1,"Choose one timeline with --scene")
    s=bpy.data.scenes.get(job["scene"]) if job["scene"] else bpy.context.scene
    need(s is not None,"Scene not found")
    r=s.render
    w,h=map(int,p["size"].split("x"))
    start=p["first"]
    end=start+p["frames"]
    need(s.frame_start<=start<end<=s.frame_end+1,"Scene does not cover requested frames")
    need(abs(r.fps/r.fps_base-float(Fraction(p["fps"])))<1e-5,"Scene FPS differs from project")
    need(r.resolution_x*h==r.resolution_y*w and r.pixel_aspect_x==r.pixel_aspect_y,"Recompose for target aspect")
    need(r.engine=="CYCLES" and not r.film_transparent and not r.use_border and not r.use_multiview,
         "This backend needs opaque Cycles SDR, no border or multiview")
    need(s.display_settings.display_device=="sRGB","Use an sRGB display transform on the PNG output")
    if r.use_sequencer and s.sequence_editor:
        strips=getattr(s.sequence_editor,"strips",getattr(s.sequence_editor,"sequences",[]))
        need(not strips,"Use camera animation, not an existing video timeline")
    def file_outputs(tree):
        return any(n.type=="OUTPUT_FILE" or (n.type=="GROUP" and n.node_tree and file_outputs(n.node_tree)) for n in tree.nodes)
    if getattr(s,'use_nodes',False) and getattr(s,'node_tree',None) and getattr(r,'use_compositing',True):
        need(not file_outputs(s.node_tree),"Use a copy without compositor File Output nodes")
    for obj in bpy.data.libraries:
        need(obj.packed_file or Path(bpy.path.abspath(obj.filepath)).is_file(),"Missing library "+obj.name)
    for im in bpy.data.images:
        if im.source in ("FILE","MOVIE") and im.filepath and not im.packed_file:
            need(Path(bpy.path.abspath(im.filepath,library=im.library)).is_file(),"Missing image "+im.name)
    r.resolution_percentage=100
    r.resolution_x=w
    r.resolution_y=h
    r.use_file_extension=True
    r.use_overwrite=False
    r.use_stamp=False
    r.image_settings.file_format="PNG"
    r.image_settings.color_depth="16"
    r.image_settings.color_mode="RGB"
    if job["samples"]:
        s.cycles.samples=job["samples"]
    folder=root/"frames"
    folder.mkdir(exist_ok=True)
    audit={"hardware":bridge.device(s,job["device"],job["denoise"]),"blender":bpy.app.version_string,"scene":s.name,"samples_max":s.cycles.samples,
           "mesh_objects":sum(o.type=="MESH" for o in s.objects),
           "view":s.view_settings.view_transform,"look":s.view_settings.look,
           "motion_blur":r.use_motion_blur,"denoise":s.cycles.use_denoising,"shots":[]}
    need(audit["mesh_objects"] or any(o.type in ("CURVE","VOLUME","SURFACE","POINTCLOUD","META") for o in s.objects),
         "No 3D subject found")
    for item in p["shots"]:
        s.frame_set(item["in"])
        cam=s.camera
        need(cam and cam.type=="CAMERA","Missing camera on "+item["id"])
        audit["shots"].append({"id":item["id"],"camera":cam.name,"frame":item["in"],
            "lens_mm":cam.data.lens,"dof":cam.data.dof.use_dof,"f_stop":cam.data.dof.aperture_fstop})
    bridge.atomic(root/"scene_audit.json",audit)
    bridge.frames(s,job,root)

def tool(argv, **opts):
    return subprocess.run([str(x) for x in argv],check=True,**opts)

def output(argv):
    return tool(argv,stdout=subprocess.PIPE,encoding="utf-8",errors="replace").stdout

def doctor(film):
    versions={}
    for name,flag in [("blender","--version"),("ffmpeg","-version"),("ffprobe","-version")]:
        exe=film.binary(name)
        versions[name]=output([exe,flag]).splitlines()[0]
    encoders=output(["ffmpeg","-hide_banner","-encoders"])
    filters=output(["ffmpeg","-hide_banner","-filters"])
    for tag in ["libx265","libx264"," aac "]:
        need(tag in encoders,"Required FFmpeg encoder missing "+tag)
    need(" zscale " in filters,"FFmpeg needs zscale")
    need(film.MODULES,"Keep film.py next to its original modules and templates")
    return versions

def time_check(path, p):
    rows=json.loads(output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
                           "stream=time_base,start_time:packet=pts","-of","json",path]))
    clock=Fraction(rows["streams"][0]["time_base"])
    pts=sorted(int(e["pts"]) for e in rows["packets"])
    need(len(pts)==p["frames"] and all(t*clock*Fraction(p["fps"])==i for i,t in enumerate(pts)),
         "Non-uniform or shifted presentation timestamps")

def check_audio(path, p):
    need(path.suffix.lower() in (".wav",".flac") and path.is_file(),"Expected local WAV or FLAC mix")
    report=json.loads(output(["ffprobe","-v","error","-protocol_whitelist","file","-show_streams","-of","json",path]))
    streams=report["streams"]
    need(len(streams)==1 and streams[0]["codec_type"]=="audio","One audio track expected")
    need(abs(Fraction(streams[0].get("duration","0"))-p["frames"]/Fraction(p["fps"]))<=Fraction(1,1000),
         "Match the audio length to the final timeline before rendering")

def encode(film,job,out):
    p=job["spec"]
    pilot=job["pilot"]
    fps=Fraction(p["fps"])
    png=out/"frames"
    print(film.frame_check(p,png,"png"),flush=True)
    for path in png.glob("*.png"):
        with path.open("rb") as fd:
            need(fd.read(26)[24:26]==bytes([16,2]),"Expected 16-bit RGB PNG")
    final=out/("pilot.mp4" if pilot else "master.mp4")
    w,h=film.size(p["size"])
    tags=["-color_range","tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
          "-video_track_timescale",fps.numerator*1000 if fps.numerator<=1000000 else fps.numerator,
          "-movflags","+faststart","-map_metadata","-1"]
    core=["ffmpeg","-hide_banner","-nostdin","-nostats","-v","error","-xerror","-n"]
    cmd=core+["-framerate",str(fps),"-start_number",p["first"],"-i",str(png).replace("%","%%")+"/frame_%06d.png"]
    if job["mix"]:
        cmd+=["-i",job["mix"],"-map","0:v:0","-map","1:a:0","-c:a","aac","-ar","48000","-ac","2","-b:a","288k"]
    else:
        cmd+=["-map","0:v:0","-an"]
    x264=["-c:v","libx264","-crf","16","-preset","veryfast"]
    x265=["-c:v","libx265","-crf","13","-preset","fast","-tag:v","hvc1",
          "-x265-params","pools=none:frame-threads=3:log-level=error:colorprim=bt709:transfer=bt709:colormatrix=bt709"]
    pix="yuv420p" if pilot else "yuv420p10le"
    vf=("format=gbrp16le,zscale=matrixin=gbr:matrix=709:transferin=iec61966-2-1:transfer=709:"
        "primariesin=709:primaries=709:rangein=full:range=limited:dither=ordered,format="+pix)
    tool(cmd+["-vf",vf]+(x264 if pilot else x265)+tags+[final])
    checks={}
    def verify(path, spec, pixel):
        status=film.probe(spec,path,decode=True)
        v=status["video"]
        need(v["pix_fmt"]==pixel and v["color_range"]=="tv" and
             all(v[k]=="bt709" for k in ("color_space","color_transfer","color_primaries")),"Check color tags")
        need(not status["warnings"],str(status["warnings"]))
        time_check(path,spec)
        status["time_base_checked"]=True
        checks[path.name]=status
    verify(final,p,pix)
    if not pilot:
        factor=min(1,1920/max(w,h),1080/min(w,h))
        tw,th=[max(2,2*round(k*factor/2)) for k in (w,h)]
        preview=out/"preview.mp4"
        tool(core+["-i",final,"-map","0:v:0","-map","0:a?","-c:a","copy",
             "-vf",f"scale={tw}:{th}:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1"]+x264+tags+[preview])
        verify(preview,{**p,"size":f"{tw}x{th}"},"yuv420p")
    checks["scope"]="Stream parameters, decode and timing. Inspect image quality, motion, sound and story separately."
    write(out/"qc.json",checks)
    print("Checked:",final,flush=True)

def main():
    import film
    cli=argparse.ArgumentParser(description="Render an authored film-realism timeline with Blender Cycles. Use new output directories.")
    cli.add_argument("--doctor",action="store_true",help="Check tools only")
    cli.add_argument("--project",type=Path,help="project.json or its directory")
    cli.add_argument("--blend",type=Path,help="Trusted animated Blender file")
    cli.add_argument("--out",type=Path,help="New directory")
    cli.add_argument("--scene",help="Scene name, required for multi-scene files")
    cli.add_argument("--pilot",nargs=2,type=int,metavar=("IN","OUT"),help="Silent test, exclusive out point")
    cli.add_argument("--size",help="Pilot size, same aspect ratio")
    cli.add_argument("--samples",type=int,help="Cycles sample limit, defaults to the authored scene")
    cli.add_argument("--ev",type=float,default=0,help="Constant exposure correction per shot sequence")
    cli.add_argument("--mix",type=Path,help="Full, aligned WAV or FLAC for the master")
    bridge.args(cli)
    a=cli.parse_args()
    need(-3 <= a.ev <= 3, "Exposure shift out of bounds")
    versions=doctor(film)
    if a.doctor:
        print(json.dumps(versions,ensure_ascii=False,indent=2))
        return
    need(a.project and a.blend and a.out,"Supply --project, --blend and --out")
    need(a.blend.suffix.lower()==".blend" and a.blend.is_file(),"Expected an authored .blend")
    p=film.load(a.project)
    need(a.samples is None or 1<=a.samples<=65536,"Invalid sample limit")
    need(str(p["fps"]) and Fraction(p["fps"]).numerator<=2147483647,"Unsupported frame rate")
    p["fps"]=str(p["fps"])
    if a.pilot:
        need(not a.mix,"Test clips are silent. Only use --mix for full renders")
        lo,hi=a.pilot
        need(p["first"]<=lo<hi<=p["first"]+p["frames"],"Check the pilot interval")
        p["shots"]=[{**item,"in":max(lo,item["in"]),"out":min(hi,item["out"])}
                    for item in p["shots"] if lo<item["out"] and hi>item["in"]]
        p.update(first=lo,frames=hi-lo,target="pilot",audio="silent")
        if a.size:
            w,h=film.size(p["size"])
            tw,th=film.size(a.size)
            need(w*th==tw*h and tw<=w,"Pilot must keep the frame and cannot enlarge it")
            p["size"]=a.size
    else:
        need(not a.size,"Master size comes from the project")
        need(p["target"]!="plan","This project asks for a plan only")
        need(p["audio"]!="required" or a.mix,"Provide the required audio mix")
        need(not a.mix or p["audio"]!="silent","This timeline is silent")
        if a.mix:
            check_audio(a.mix,p)
    film.validate(p)
    need(all(k>=16 and k%2==0 for k in film.size(p["size"])),"Video dimensions must be even and at least 16 px")
    out=a.out.resolve()
    if out.exists() and not (a.resume and (out/"job.json").is_file()):raise FileExistsError(out)
    out.mkdir(parents=True,exist_ok=a.resume)
    job=dict(version=VERSION,blend_sha=bridge.sha(a.blend),mix_sha=bridge.sha(a.mix) if a.mix else None,device=a.device,denoise=a.denoise,tools=versions,spec=p,blend=a.blend.name,scene=a.scene,
             samples=a.samples,ev=a.ev,pilot=bool(a.pilot),mix=str(a.mix.resolve()) if a.mix else None)
    saved={**job,"mix":a.mix.name if a.mix else None}
    if (out/"job.json").exists():
        need(saved==bridge.read(out/"job.json") and p==bridge.read(out/"project.json"),"Changed inputs, settings or tool versions. Use a new directory.")
    else:
        write(out/"project.json",p)
        write(out/"job.json",saved)
    print(film.summary(p),flush=True)
    with (out/"blender.log").open("a",encoding="utf-8") as log:
        tool(["blender","-b","-Y",a.blend.resolve(),"--python-exit-code","1",
            "-P",Path(__file__).resolve(),"--","_inside",out/"job.json"],stdout=log,stderr=subprocess.STDOUT)
    for name in ('qc.json','pilot.mp4','master.mp4','preview.mp4'):
        file=out/name
        if file.is_file():file.replace(out/("previous-"+name))
    encode(film,job,out)
    for name in ('qc.json','pilot.mp4','master.mp4','preview.mp4'):
        if (out/name).is_file():(out/("previous-"+name)).unlink(missing_ok=True)
    bridge.atomic(out/'progress.json',{**bridge.read(out/'progress.json'),'state':'encoded'})

if __name__=="__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--")+1:][:1]==["_inside"]:
        render_inside(sys.argv[-1])
    else:
        try:
            main()
        except (ValueError,FileNotFoundError,FileExistsError,subprocess.CalledProcessError,ImportError) as e:
            sys.exit(f"Stopped: {e}. See blender.log if a render started.")
