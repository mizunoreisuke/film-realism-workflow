"""Locate project dependencies without changing the user's global Python or PATH."""
import os,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RUNTIME=ROOT/'.runtime'
SKILL=ROOT/'.agents'/'skills'/'film-realism-workflow'
def prepare():
    folders=[RUNTIME/'bin',*sorted(RUNTIME.glob('blender-*/'),reverse=True)]
    if sys.platform.startswith('win'):
        local=Path(os.getenv('LOCALAPPDATA',str(Path.home()/'AppData'/'Local')))
        folders += [local/'Microsoft'/'WinGet'/'Links',*sorted((local/'Microsoft'/'WinGet'/'Packages').glob("Gyan.FFmpeg*/ffmpeg*/bin"))]
        folders += sorted((Path(os.getenv('ProgramFiles','C:/Program Files'))/'Blender Foundation').glob('Blender *'),reverse=True)
    if sys.platform=='darwin':folders += list(map(Path,['/opt/homebrew/bin','/usr/local/bin','/Applications/Blender.app/Contents/MacOS']))
    os.environ['PATH']=os.pathsep.join([str(d) for d in folders if d.is_dir()]+[os.environ.get('PATH','')])
    os.environ['PYTHONUTF8']='1'
    os.environ['PYTHONDONTWRITEBYTECODE']='1'
    env=RUNTIME/'env'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    return env if env.is_file() else Path(sys.executable)
def enter():
    exe=prepare()
    if Path(sys.prefix).resolve()!=(RUNTIME/'env').resolve() and exe!=Path(sys.executable):
        raise SystemExit(subprocess.call([str(exe),'-B',*sys.argv]))
