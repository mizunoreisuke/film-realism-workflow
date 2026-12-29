"""Trusted agent-authored scene builder, invoked by studio.py in factory-startup Blender."""
import argparse
import importlib.util
import json
import random
import sys
from fractions import Fraction
from pathlib import Path
# Every run builds cleanly without writing bytecode next to the templates.
import bpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"tools")]
import film,geometry,materials,optics
from match import Registry

class Stage:
    def __init__(self,p,folder):
        self.p=p
        self.folder=folder
        self.scene=s=bpy.context.scene
        self.first=s.frame_start=p["first"]
        self.end=s.frame_end=p["first"]+p["frames"]-1
        self.fps=Fraction(p["fps"])
        self.g=geometry
        self.lens=optics
        self.mat=materials.finish
        self.ids=Registry(p)
        self.shots={sh["id"]:sh for sh in p["shots"]}
        s.name=p["title"][:52]
        s.unit_settings.system="METRIC"
        s.unit_settings.scale_length=1
        r=s.render
        r.engine="CYCLES"
        r.resolution_x,r.resolution_y=film.size(p["size"])
        r.resolution_percentage=100
        r.fps=round(self.fps)
        r.fps_base=r.fps/float(self.fps)
        r.use_motion_blur=True
        r.motion_blur_shutter=.4
        r.use_stamp=False
        r.film_transparent=False
        s.view_settings.view_transform="AgX"
        s.view_settings.look="AgX - Medium High Contrast"
        s.cycles.samples=256
        s.cycles.use_denoising=False
        s.cycles.use_adaptive_sampling=True
        s.cycles.adaptive_threshold=.009
        s.cycles.max_bounces=10
        s.cycles.sample_clamp_indirect=8
        s.cycles.seed=17
        optics.sky()
    def cut(self,sid,eye,look,**kw):
        return optics.move(self.shots[sid],eye,look,**kw)
    def t(self,u):
        if not 0<=u<=1:raise ValueError("Normalised time must be 0 to 1")
        return round(self.first+(self.end-self.first)*u)
    def local(self,filename):
        p=(self.folder/"assets"/filename).resolve(strict=True)
        if not p.is_relative_to((self.folder/"assets").resolve()):raise ValueError("Place assets under project/assets")
        return p
    def asset(self,filename,**kwargs):
        return self.g.asset(self.local(filename),**kwargs)

def from_plan(api,plan):
    """Declarative alternative for primitives and local GLB. No eval or source execution."""
    scene=api.scene
    scene.view_settings.exposure=float(plan.get("exposure",0))
    api.lens.rig(**plan["light"])
    if plan.get("sun"):api.lens.sun(**plan["sun"])
    mats={}
    for n,spec in plan["materials"].items():
        spec=dict(spec)
        if spec.get("maps"):
            spec["maps"]={k:api.local(path) for k,path in spec["maps"].items()}
        mats[n]=api.mat(name=n,**spec)
    nodes={}
    for item in plan["objects"]:
        kind=item["kind"]
        key=item["id"]
        if key in nodes:raise ValueError("Repeated object "+key)
        kw=dict(item.get("params",{}))
        if "parent" in item:kw["parent"]=nodes[item["parent"]]
        if "mat" in item:kw["mat"]=mats[item["mat"]]
        if kind=="glb":o=api.asset(item["file"],name=key,**kw)
        elif kind in ("box","ellipsoid","tube","group","leaf","disc","lathe"):
            o=getattr(api.g,kind)(key,**kw)
        else:raise ValueError("Unknown primitive "+kind)
        nodes[key]=o
        if "rotation" in item:o.rotation_euler=item["rotation"]
        for k in item.get("keys",[]):api.g.key(o,**k)
        if "identity" in item:api.ids.keep(key,o,**item["identity"])
    for t in plan.get("travel",[]):api.ids.travel(**t)
    for t in plan.get("contacts",[]):
        kw=dict(t)
        api.ids.touch(nodes[kw.pop("left")],nodes[kw.pop("right")],**kw)
    for shot in plan["cameras"]:
        kw=dict(shot)
        if isinstance(kw.get("focus"),str):kw["focus"]=nodes[kw["focus"]]
        api.cut(**kw)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--previous",type=Path)
    parser.add_argument("--python-scene",action="store_true")
    a=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    folder=a.folder.resolve()
    p=film.load(folder)
    random.seed(17)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx=Stage(p,folder)
    if a.python_scene:
        mod=importlib.util.spec_from_file_location("story_scene",folder/"scene.py")
        scene=importlib.util.module_from_spec(mod)
        mod.loader.exec_module(scene)
        scene.compose(ctx)
    else:
        from_plan(ctx,json.loads((folder/"world.json").read_text(encoding="utf-8-sig")))
    previous=json.loads(a.previous.read_text(encoding="utf-8")) if a.previous else None
    if hasattr(ctx,"framing"):film.write(a.output/"framing.json",json.dumps(ctx.framing,indent=2))
    result=ctx.ids.scan(ctx.scene,previous)
    film.write(a.output/"continuity.json",json.dumps(result,ensure_ascii=False,indent=2))
    if result["issues"]: raise ValueError("Check continuity.json: "+str(result["issues"][:3]))
    ctx.scene.frame_set(ctx.first)
    bpy.context.preferences.filepaths.save_version=0
    target=a.output/"scene.blend"
    if target.exists(): raise FileExistsError(target)
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    print("SCENE_READY",len(ctx.scene.objects),len(ctx.shots),flush=True)

if __name__=="__main__":main()
