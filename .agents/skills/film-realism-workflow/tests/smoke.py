"""Offline integration. Supply a new work directory after tests/smoke.py."""
from pathlib import Path
import sys,subprocess,shutil
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'tools')]
import bridge,film,storyboard as sb,assets

def call(*argv,ok=True):
    r=subprocess.run([str(v) for v in argv],cwd=ROOT)
    if (r.returncode==0)!=ok:raise ValueError("Unexpected status "+str(argv))

def main(path):
    path.mkdir(parents=True,exist_ok=False)
    py=sys.executable
    call('blender','-b','--factory-startup','-Y','--python-exit-code','1','-P','tests/blender_assets.py','--',path/'glb')
    assets.add(path/'library','model',path/'glb'/'rig.glb',1.14,'generated here','fixture',['演员'],{'thigh.L':'Bone'})
    call(py,'scripts/direct.py','森林里，演员向右走。','--out',path/'rig','--plan-only','--assets',path/'library','--fps','8','--seconds','1')
    build=[py,'scripts/studio.py','run']
    call(*build,path/'rig'/'original','--python-scene','--build-only','--out',path/'skin')
    cast=bridge.read(path/'skin/stage/continuity.json')['cast']['a00']
    parts=cast['start']['parts']
    bone=next(key for key in parts if '::' in key)
    assert parts[bone]['matrix']!=cast['end']['parts'][bone]['matrix']
    p=path/'still'
    shutil.copytree(ROOT/'examples/still',p)
    call(*build,p,'--build-only','--out',path/'base')
    for key in ('bottle','vase','tint'):
        q=path/key
        shutil.copytree(p,q)
        data=bridge.read(q/'world.json')
        if key=='tint':data['materials']['jade']['color']='ec4310'
        else:
            obj=next(row for row in data['objects'] if row['id']==key)
            params=obj.setdefault('params',{})
            params.setdefault('at',[0,0,0])[0]+=.1
        bridge.atomic(q/'world.json',data)
        target=path/('fail-'+key)
        call(*build,q,'--build-only','--previous',path/'base/stage/continuity.json','--out',target,ok=False)
        assert any(dict(bottle='relative pose jump',vase='location jump',tint='identity changed')[key] in s for s in bridge.read(target/'stage/continuity.json')['issues'])
    movie=path/'short'
    call(py,'scripts/direct.py','一颗白球滚动撞上红球。','--profile','preview','--out',movie,'--seconds','1','--fps','8','--size','320x180','--samples','2','--retries','0','--device','CPU')
    report=bridge.read(movie/'result.json')
    assert bridge.read(movie/'final/stage/continuity.json')['contacts'][0]['worst']<.0002
    dest=(movie/report['master']).parent
    qc=bridge.read(dest/'qc.json')
    assert all(v['full_decode'] and v['audio_tracks']==1 for v in (qc['master.mp4'],qc['preview.mp4']))
    assert len(film.load(dest)['shots'])==2 and int(qc['master.mp4']['video']['nb_read_frames'])==8
    (dest/'frames/frame_000003.png').write_bytes(b'broken')
    call(py,'scripts/direct.py','--out',movie,'--resume')
    prog=bridge.read(dest/'progress.json')
    assert prog['reused']==7 and prog['rendered']==1
    print('SMOKE_OK skin, transforms, colour, two shots, sound, decode, selective restore')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
