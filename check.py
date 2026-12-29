#!/usr/bin/env python3
"""Run local project tests, optionally checking the rendering toolchain."""
import argparse
from pathlib import Path
import subprocess
import sys
import runtime_paths
if __name__=="__main__":runtime_paths.enter()
import tempfile
import shoot

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--doctor",action="store_true",help="Also require the renderer and video encoders")
    p.add_argument("--director",choices=["local","codex","api"],default="local")
    p.add_argument("--device",default="AUTO")
    a=p.parse_args()
    s=(shoot.ROOT/shoot.ENTRY).resolve(strict=True).parent
    for rel in ["scripts/studio.py","tools/film.py","agents/openai.yaml","blender/Optics.blend","BRIEF.html"]:
        if not (s/rel).is_file():raise FileNotFoundError(s/rel)
    with tempfile.TemporaryDirectory() as name:
        # The launcher only receives the generated path. Story text stays out of the shell.
        original=shoot.ENTRY
        try:
            shoot.ENTRY=s/"SKILL.md"
            story='海风把信吹到了灯塔。 "$" && echo 123'
            project,prompt=shoot.stage(story,Path(name))
            if (project/"story.txt").read_text(encoding="utf8").strip()!=story or story in prompt:
                raise ValueError("Story transfer failed")
        finally:shoot.ENTRY=original
    subprocess.run([sys.executable,"-B","-m","unittest","discover","-s","tests","-v"],cwd=s,check=True)
    if a.doctor or a.director!="local":
        status=subprocess.run([sys.executable,"-B",s/"scripts/health.py","--director",a.director,"--device",a.device])
        if status.returncode:sys.exit(status.returncode)
    print("Local checks complete.")

if __name__=="__main__":main()
