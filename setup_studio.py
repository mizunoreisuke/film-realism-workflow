"""Prepare an isolated project environment. System packages are opt-in."""
from pathlib import Path
import argparse,hashlib,os,platform,shutil,subprocess,sys,tarfile,tempfile,urllib.request,venv,zipfile
from runtime_paths import ROOT,RUNTIME,SKILL,prepare
HASHES={
    'windows-x64.zip':'921d77f6c505a35b2c2f6e67d4ad1c10b72418338ba0e0d3ea7f582a5e5fe46e',
    'windows-arm64.zip':'e95eae5d9f629fec8b9da3c96e6e22d9bff9f89424a566b841c5d8adeeb01e51',
    'linux-x64.tar.xz':'8019580ee1b7262e505f4196a00237ccf743c88d205b38d34201510676e60b09'}
def package(*args):
    if sys.platform=='win32':argv=['winget','install','--exact','--id',args[0]]
    elif sys.platform=='darwin':argv=['brew','install',*args]
    elif shutil.which('apt-get'):argv=(['sudo'] if os.geteuid() else [])+['apt-get','install',*args]
    else:raise ValueError('Install '+', '.join(args)+' using your distribution, then run setup again.')
    if not shutil.which(argv[0]):raise ValueError('Install '+argv[0]+' or install the missing tools manually')
    subprocess.run(argv,check=True)
    prepare()
def blender(offline=None):
    if sys.platform=='darwin':return package('--cask','blender')
    machine=platform.machine().lower()
    key=('windows-' if os.name=='nt' else 'linux-')+('arm64' if machine in ('arm64','aarch64') else 'x64' if machine in ('amd64','x86_64') else machine)+('.zip' if os.name=='nt' else '.tar.xz')
    if key not in HASHES:raise ValueError('Install Blender 4.3+ manually for '+key)
    name='blender-5.0.1-'+key
    url='https://download.blender.org/release/Blender5.0/'+name
    with tempfile.TemporaryDirectory(dir=RUNTIME) as t:
        f=Path(offline).resolve() if offline else Path(t)/name
        if not offline:
            print("Downloading",url,flush=True)
            with urllib.request.urlopen(url,timeout=180) as resp,f.open('xb') as out:shutil.copyfileobj(resp,out)
        h=hashlib.sha256()
        with f.open('rb') as stream:
            for block in iter(lambda:stream.read(1<<20),b''):h.update(block)
        if h.hexdigest()!=HASHES[key]:raise ValueError("Blender archive checksum failed")
        if key.endswith('.zip'):
            with zipfile.ZipFile(f) as z:z.extractall(t)
        else:
            with tarfile.open(f) as z:z.extractall(t,**({'filter':'data'} if hasattr(tarfile,'data_filter') else {}))
        src=next(x for x in Path(t).glob('blender-*') if x.is_dir())
        src.rename(RUNTIME/src.name)
    prepare()
def setup():
    if sys.version_info<(3,10):raise ValueError("Python 3.10+ required")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--install-tools',action='store_true')
    p.add_argument('--archive',type=Path,help="Official Blender 5.0.1 ZIP or tar.xz")
    p.add_argument('--open',action='store_true')
    p.add_argument('--system',action='store_true',help="Use existing Python with NumPy")
    a=p.parse_args()
    RUNTIME.mkdir(exist_ok=True)
    prepare();py=Path(sys.executable)
    if not a.system:
        if not (RUNTIME/'env/pyvenv.cfg').exists():venv.create(RUNTIME/'env',with_pip=True)
        py=prepare()
        if py==Path(sys.executable) and Path(sys.prefix).resolve()!=(RUNTIME/'env').resolve():raise ValueError("Incomplete virtual environment")
        subprocess.run([py,'-m','pip','install','--disable-pip-version-check','-r',ROOT/'requirements.txt'],check=True)
    if a.archive:blender(a.archive)
    if a.install_tools:
        if not all(shutil.which(k) for k in ['ffmpeg','ffprobe']):package('Gyan.FFmpeg' if os.name=='nt' else 'ffmpeg')
        need=not shutil.which('blender')
        if not need:
            import re
            match=re.search(r'Blender (\d+)\.(\d+)',subprocess.check_output(['blender','--version'],text=True))
            need=not match or tuple(map(int,match.groups()))<(4,3)
        if need:blender()
    subprocess.run([py,'-B',SKILL/'scripts/health.py'],check=True,cwd=ROOT)
    print('Ready. Run python console.py',flush=True)
    if a.open:subprocess.run([py,'-B',ROOT/'console.py'],check=True,cwd=ROOT)
if __name__=='__main__':
    try:setup()
    except (ValueError,OSError,subprocess.SubprocessError) as e:sys.exit('安装未完成 · '+str(e))
