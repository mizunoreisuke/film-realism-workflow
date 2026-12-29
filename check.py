#!/usr/bin/env python3
"""Run local project tests, optionally checking the rendering toolchain."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import shoot

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--doctor",action="store_true",help="Also require the renderer and video encoders")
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
    if a.doctor:subprocess.run([sys.executable,"-B",s/"scripts/studio.py","doctor"],cwd=s,check=True)
    print("Local checks complete.")

if __name__=="__main__":main()
