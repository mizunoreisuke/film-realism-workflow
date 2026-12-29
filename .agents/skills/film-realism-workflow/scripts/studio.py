#!/usr/bin/env python3
"""Local production driver. The skill authors a new world or scene before calling run."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent/"tools"
sys.path[:0]=[str(HERE),str(TOOLS)]
import film,bridge
import film_studio as engine

def invoke(cmd,log=None):
    args=list(map(str,cmd))
    if log:
        with log.open("x",encoding="utf-8") as f:
            status=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
        if status.returncode:
            print(log.read_text(encoding="utf-8",errors="replace")[-1800:],file=sys.stderr)
            raise ValueError("See "+str(log))
    else:subprocess.run(args,check=True)

def dump(path,data):
    film.write(path,json.dumps(data,ensure_ascii=False,indent=2))

def preflight():
    import numpy
    info=engine.doctor(film)
    info.update(python=sys.version.split()[0],numpy=numpy.__version__,studio=engine.VERSION)
    return info

def start(a):
    if a.story_file:a.story=film.read(a.story_file)
    if not a.title:a.title=" ".join(a.story.split())[:36]
    film.initialize(a)
    (a.folder/"assets").mkdir()

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for buf in iter(lambda:f.read(1024*1024),b""):h.update(buf)
    return h.hexdigest()

def run(a):
    import quality
    folder=a.project.resolve(strict=True)
    spec=film.load(folder)
    source=folder/("scene.py" if a.python_scene else "world.json")
    film.require(source.is_file(),"Author "+source.name+" in the project using the story. See references/API.md")
    film.require(not a.size or a.pilot,"--size is only for pilot renders")
    film.require(not (a.mix and a.pilot),"Pilots are silent")
    film.require(not (spec["target"]=="pilot" and not (a.pilot or a.build_only)),"Use --pilot IN OUT for a pilot project")
    if a.previous:a.previous=a.previous.resolve(strict=True)
    if a.mix:a.mix=a.mix.resolve(strict=True)
    if a.pilot:
        lo,hi=a.pilot
        film.require(spec["first"]<=lo<hi<=spec["first"]+spec["frames"],"Pilot outside timeline")
    if a.samples is not None:film.require(1<=a.samples<=65536,"Bad sample budget")
    info=preflight()
    out=a.out.resolve()
    stage=out/"stage"
    resume=out.exists()
    if resume and not (a.resume and (stage/"build.json").is_file()):raise FileExistsError(out)
    stage.mkdir(parents=True,exist_ok=resume)
    for src in (() if resume else (source,folder/"project.json")):
        shutil.copyfile(src,stage/src.name)
    sources={p.name:sha(p) for p in (source,folder/"project.json")}
    if a.previous:sources["previous"]=sha(a.previous)
    if a.mix:sources["mix"]=sha(a.mix)
    for item in [*folder.glob("*.py"),*(folder/"assets").rglob("*"),folder/"direction.json",folder/"foley.json"]:
        if item.is_file():sources[item.relative_to(folder).as_posix()]=sha(item)
    fingerprint=dict(versions=info,input_sha256=sources,python=a.python_scene)
    if resume:film.require(bridge.read(stage/"build.json")==fingerprint and sha(stage/'project.json')==sources['project.json'],"Project changed. Use a new directory.")
    else:dump(stage/"build.json",fingerprint)
    build=["blender","-b","--factory-startup","-Y","--python-exit-code",1,"-P",HERE/"assemble.py",
           "--",folder,stage]
    if a.python_scene:build+=["--python-scene"]
    if a.previous:build+=["--previous",a.previous]
    if (stage/'scene.blend').exists():
        film.require(bridge.read(stage/'source.json')['sha']==sha(stage/'scene.blend'),"Modified scene")
    else:
        if resume:
            for f in (out/'build.log',stage/'continuity.json',stage/'framing.json'):
                if f.exists():f.replace(f.with_suffix('.previous'))
        invoke(build,out/"build.log")
        bridge.atomic(stage/'source.json',dict(sha=sha(stage/'scene.blend')))
    if a.build_only:
        print("Built",stage/"scene.blend")
        return
    if not a.pilot and not a.mix and spec["audio"]!="silent" and (folder/"foley.json").is_file():
        import foley
        shutil.copyfile(folder/"foley.json",stage/"foley.json")
        a.mix=stage/"effects.wav"
        if (stage/'audio.json').is_file():film.require(sha(a.mix)==bridge.read(stage/'audio.json')['sha256'],'Audio changed')
        else:
            a.mix.unlink(missing_ok=True)
            audio=foley.render(spec,json.loads(film.read(stage/"foley.json")),a.mix)
            dump(stage/"audio.json",{**audio,"sha256":sha(a.mix)})
    base=[sys.executable,TOOLS/"film_studio.py","--project",stage,"--blend",stage/"scene.blend"]
    base+=['--device',a.device,'--denoise',a.denoise]
    if a.resume:base+=['--resume']
    if a.pilot:base+=["--pilot",*a.pilot]
    if a.size:base+=["--size",a.size]
    if a.mix:base+=["--mix",a.mix]
    ev=0
    samples=a.samples
    best=None
    attempts=[]
    for n in range(a.retries+1):
        dest=out/f"pass-{n:02d}"
        invoke(base+["--out",dest,"--ev",ev]+(["--samples",samples] if samples else []))
        samples=json.loads(film.read(dest/"scene_audit.json"))["samples_max"]
        if a.resume:
            for old in [dest/"visual.json",dest/"luma.csv",*dest.glob("review-*.jpg")]:old.unlink(missing_ok=True)
        report=quality.audit(dest,film.load(dest),a.intent)
        selected=best is None or quality.improved(best,report)
        attempts.append(dict(directory=dest.name,samples=samples,ev=ev,flags=report["flags"],accepted_at_time=selected))
        if selected:
            best=report
            choice=dest
        decision=dict(selected=choice.name,movie=best["source"],status=best["status"],flags=best["flags"],history=attempts)
        # Keep a valid decision after every fully decoded pass, even if a later job is interrupted.
        tmp=out/"decision.new"
        dump(tmp,decision)
        tmp.replace(out/"decision.json")
        opt=quality.proposal(best,ev,samples) if selected else None
        if not opt or n==a.retries:break
        ev,samples=opt["ev"],opt["samples"]
        print("Retest",opt,flush=True)
    print(json.dumps(decision,ensure_ascii=False,indent=2))
    print("Review original frames, shots and audio:",choice/best["source"])
    if "blank" in best["flags"]:raise ValueError("Blank image warning. Check lighting, lens and story in visual.json")

def parser():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="cmd",required=True)
    sub.add_parser("doctor").add_argument("--director",default="local",choices=["local","codex","api"])
    i=sub.add_parser("start",help="Create a private project for the agent to author")
    i.add_argument("--out",dest="folder",required=True,type=Path)
    what=i.add_mutually_exclusive_group(required=True)
    what.add_argument("--story")
    what.add_argument("--story-file",type=Path)
    i.add_argument("--title")
    i.add_argument("--fps",default="60")
    i.add_argument("--seconds",default="15")
    i.add_argument("--size",default="3840x2160")
    i.add_argument("--first",type=int,default=1)
    i.add_argument("--target",choices=film.TARGETS,default="source")
    i.add_argument("--audio",choices=film.AUDIO,default="optional")
    i.add_argument("--module",choices=film.MODULES,action="append",default=[])
    r=sub.add_parser("run",help="Build an authored project, check continuity, render and evaluate")
    r.add_argument("project",type=Path)
    r.add_argument("--out",type=Path,required=True,help="New version directory")
    r.add_argument("--build-only",action="store_true")
    r.add_argument("--python-scene",action="store_true",help="Execute reviewed project/scene.py instead of world.json")
    r.add_argument("--previous",type=Path,help="Prior continuity.json for an adjacent segment")
    r.add_argument("--mix",type=Path)
    r.add_argument("--pilot",nargs=2,type=int,metavar=("IN","OUT"))
    r.add_argument("--size",help="Pilot size, same aspect ratio")
    bridge.args(r)
    r.add_argument("--samples",type=int,help="Initial Cycles sample budget")
    r.add_argument("--retries",type=int,choices=[0,1,2],default=1,help="Bounded automatic retests")
    r.add_argument("--intent",choices=["normal","dark","bright","ungraded"],default="normal")
    return cli

if __name__=="__main__":
    a=parser().parse_args()
    try:
        if a.cmd=="doctor":
            import health
            print(json.dumps(health.inspect(a.director),ensure_ascii=False,indent=2))
        elif a.cmd=="start":start(a)
        else:run(a)
    except (ValueError,KeyError,ZeroDivisionError,OSError,subprocess.CalledProcessError,ImportError) as e:
        sys.exit("Stopped: "+str(e))
