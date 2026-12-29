"""Local rendering and model readiness are separate checks."""
import sys,os,shutil,json,subprocess
from pathlib import Path
import studio,director
def inspect(mode='local',device='AUTO',denoise='auto',probe=True):
    if sys.version_info<(3,10):raise ValueError("Python 3.10+ required")
    info=studio.preflight()
    if probe:
        script=("import bpy,sys,json;sys.path.insert(0,"+repr(str(studio.TOOLS))+");import bridge;"
                "assert bpy.app.version>=(4,3,0),'Blender 4.3+ required';"
                "print('DEVICE_CHECK '+json.dumps(bridge.device(bpy.context.scene,"+repr(device)+","+repr(denoise)+")))")
        result=subprocess.run(["blender","-b","--factory-startup","-Y","--python-exit-code","1","--python-expr",script],capture_output=True,timeout=180)
        out=result.stdout.decode('utf8',errors="replace")
        rows=[s[13:] for s in out.splitlines() if s.startswith('DEVICE_CHECK ')]
        if result.returncode or not rows:raise ValueError('Blender/Cycles device probe failed. '+out[-750:])
        info['cycles']=json.loads(rows[-1])
    info.update(local='ready',codex=director.codex_status(),api='configured_not_contacted' if os.getenv('FILM_MODEL') else 'unset',free_gib=round(shutil.disk_usage(Path.cwd()).free/(1<<30),1))
    if mode=='codex' and info['codex']!='ready':raise ValueError("Codex CLI: "+info['codex']+". Check installation and login status. Local rendering remains available.")
    if mode=='api' and info['api']=='unset':raise ValueError('FILM_MODEL is unset. Local rendering remains available.')
    return info
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--director',choices=['local','api','codex'],default='local')
    p.add_argument('--device',default='AUTO',choices=studio.bridge.DEVICES)
    p.add_argument('--denoise',default='auto',choices=['auto','on','off'])
    a=p.parse_args()
    try:print(json.dumps(inspect(a.director,a.device,a.denoise),ensure_ascii=False,indent=2))
    except (OSError,ValueError,ImportError,subprocess.SubprocessError) as exc:sys.exit('环境检查失败 · '+str(exc))
