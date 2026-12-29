"""Cycles device management, 4/5 action access, transactional checkpoints."""
import os,json,time,hashlib
from pathlib import Path

def curves(o):
    ad=getattr(o,'animation_data',None)
    if not ad or not ad.action:return ()
    slot=getattr(ad,'action_slot',None)
    if slot and hasattr(ad.action,'layers'):
        return tuple(fc for layer in ad.action.layers for st in layer.strips for bag in getattr(st,'channelbags',()) if bag.slot_handle==slot.handle for fc in bag.fcurves)
    return getattr(ad.action,'fcurves',())

def sha(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def atomic(p,obj):
    p=Path(p)
    tmp=p.with_name(p.name+str(os.getpid())+'.tmp')
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
    tmp.replace(p)

DEVICES=['AUTO','CPU','OPTIX','CUDA','METAL','HIP','ONEAPI']
def args(cli):
    cli.add_argument('--device',choices=DEVICES,default='AUTO')
    cli.add_argument('--denoise',choices=['on','off','auto','scene'],default='auto')
    cli.add_argument('--resume',action='store_true')

def device(scene,request='AUTO',denoise='auto'):
    import bpy,_cycles
    prefs=bpy.context.preferences.addons['cycles'].preferences
    support=bool(getattr(_cycles,'with_openimagedenoise',False))
    selected="CPU"
    names=[]
    for k in DEVICES[2:] if request=='AUTO' else [request]:
        if k=='CPU':break
        try:
            prefs.compute_device_type=k
            prefs.refresh_devices()
            names=[d.name for d in prefs.devices if d.type==k]
            if not names:continue
            for d in prefs.devices:d.use=d.type==k
            selected=k
            break
        except (ValueError,RuntimeError,TypeError):continue
    if request not in ['AUTO',selected]:raise ValueError('Unavailable device '+request)
    scene.cycles.device='CPU' if selected=='CPU' else 'GPU'
    if denoise=='on' and not support:raise ValueError("OpenImageDenoise unavailable")
    if denoise!='scene':
        scene.cycles.use_denoising=support and denoise!='off'
        if scene.cycles.use_denoising:scene.cycles.denoiser='OPENIMAGEDENOISE'
    return dict(actual=selected,requested=request,devices=names,oidn=support,denoising=bool(scene.cycles.use_denoising))

def verified(p,r):
    return bool(r and p.is_file() and not p.is_symlink() and p.stat().st_size==r.get('bytes') and sha(p)==r.get('digest'))

def frames(s,job,root):
    import bpy
    p=job['spec']
    start=p['first']
    count=p['frames']
    receipts=root/'receipts';receipts.mkdir(exist_ok=True)
    n=used=0
    tic=time.monotonic()
    def save(status):
        atomic(root/'progress.json',dict(state=status,done=n+used,total=count,rendered=n,reused=used,seconds=round(time.monotonic()-tic,2)))
    ev=s.view_settings.exposure
    if job['ev'] and any('exposure' in c.data_path for c in curves(s)):raise ValueError('Animated exposure')
    save('started')
    for i in range(start,start+count):
        final=root/'frames'/f'frame_{i:06d}.png'
        stamp=receipts/f'{i:06d}.json'
        try:row=read(stamp)
        except (ValueError,OSError):row={}
        if verified(final,row):used+=1;save('rendering');continue
        if (root.parent/'STOP').exists() or ((root.parent.parent/'recipe.json').is_file() and (root.parent.parent/'STOP').exists()):
            save('paused')
            raise RuntimeError('Paused at frame boundary')
        s.frame_set(i)
        if job['ev']:s.view_settings.exposure=ev+job['ev']
        temp=receipts/f'pending_{i:06d}.png'
        temp.unlink(missing_ok=True)
        s.render.filepath=str(temp)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True,scene=s.name) or not temp.is_file():raise ValueError('Render failed')
        temp.replace(final)
        atomic(stamp,dict(bytes=final.stat().st_size,digest=sha(final)))
        n+=1
        save('rendering')
    save('frames_ready')
