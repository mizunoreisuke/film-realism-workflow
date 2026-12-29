"""Story-only production with optional model and visual review."""
from pathlib import Path
import argparse,sys,subprocess,time,secrets,os
from fractions import Fraction
import storyboard as sb,bridge,director,film
HERE=Path(__file__).resolve().parent

def options():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('story',nargs='?')
    for k in ('file','out','assets','plan'):cli.add_argument('--'+k,type=Path)
    cli.add_argument('--profile',choices=['preview','final'],default='final')
    cli.add_argument('--director',choices=['local','codex','api'],default='local')
    cli.add_argument('--vision',choices=['local','codex','api','agent'],default='local')
    bridge.args(cli)
    for k in ('seconds','fps','size'):cli.add_argument('--'+k)
    cli.add_argument('--samples',type=int)
    cli.add_argument('--retries',type=int,choices=[0,1,2])
    for k in ('silent','skip-scout','plan-only'):cli.add_argument('--'+k,action='store_true')
    return cli

def render(root,folder,tag,conf):
    out=root/tag
    if (root/'STOP').exists():raise RuntimeError('Paused')
    if (folder/'scene.py').is_symlink() or (folder/'scene.py').read_text(encoding='utf8').strip()!='from cinema import compose':raise ValueError('Custom scenes require reviewed studio.py route')
    bridge.atomic(root/'status.json',dict(stage=tag))
    cmd=[sys.executable,'-B',HERE/'studio.py','run',folder,'--python-scene','--out',out,'--samples',str(conf['samples'] if tag=='final' else min(conf['samples'],4)),'--device',conf['device'],'--denoise',conf['denoise'],'--retries',str(conf['retries'] if tag=='final' else 0)]
    if out.exists():cmd.append('--resume')
    if tag!='final':cmd+=['--pilot','1',str(film.load(folder)['frames']+1)]
    subprocess.run(cmd,check=True)
    return out/bridge.read(out/'decision.json')['selected']

def scout(root,r,assets):
    d=r['direction'];c=r['settings'];opts=c['opts']
    if c['skip']:return dict(direction=d,selected='original',reason='scout disabled')
    w,h=film.size(opts['size']);factor=max(w/384,h/300,1)
    n=min(sb.spec(r['story'],d,**opts)['frames'],max(6,len(d['shots'])*3))
    small=dict(seconds=opts['seconds'],fps=str(Fraction(n)/Fraction(opts['seconds'])),size=f'{max(32,2*round(w/factor/2))}x{max(32,2*round(h/factor/2))}',audio='silent')
    def test(doc,tag):
        folder=root/(tag+'-source')
        if not folder.exists():sb.generate(folder,r['story'],doc,small,assets)
        if bridge.read(folder/'direction.json')!=doc:raise ValueError('Changed scout plan')
        cached=root/tag/'pass-00'
        if (cached/'visual.json').exists() and (root/tag/'decision.json').exists() and all((cached/f).is_file() for f in bridge.read(cached/'visual.json')['sheets']):return cached
        return render(root,folder,tag,c)
    def pending(stage,path):
        bridge.atomic(root/'status.json',dict(stage=stage,expected=path.name))
        print('等待当前代理看图并写入',path,'，再用 --out 目录 --resume 继续。')
    before=test(d,'scout')
    f=root/'notes.json'
    if not f.exists() and c['vision']=='agent':return pending('review_requested',f)
    if not f.exists():bridge.atomic(f,director.review(c['vision'],r['story'],d,before))
    reply=bridge.read(f)
    alt=director.apply(d,reply,sb.load_registry(assets))
    if alt==d:return dict(direction=d,selected='original',reason=reply['reason'])
    after=test(alt,'revision')
    if c['vision']=='agent' and not (root/'vote.json').exists():return pending('compare_requested',root/'vote.json')
    ok,why=director.decide(c['vision'],before,after,r['story'],reply['reason'],root/'vote.json')
    return dict(direction=alt if ok else d,selected='revision' if ok else 'original',reason=why)

def new(a,root):
    if a.file and a.story is not None:raise ValueError('只提供一种故事输入')
    text=(film.read(a.file) if a.file else a.story if a.story is not None else input("这次想拍什么？\n") if sys.stdin.isatty() else sys.stdin.read()).strip()
    if not text or len(text)>20000:raise ValueError('请输入 1–20000 字的故事')
    catalog=sb.load_registry(a.assets)
    if a.assets and not catalog:raise ValueError("No catalog at --assets")
    if root.exists():raise FileExistsError("请选择新目录，继续原任务请加 --resume")
    if a.vision=='api' and not os.getenv('FILM_MODEL'):raise ValueError('视觉审片需要设置 FILM_MODEL')
    if a.vision=='codex' and director.codex_status()!='ready':raise ValueError('视觉审片需要支持图像并已登录的 Codex CLI')
    if a.skip_scout and a.vision!='local':raise ValueError('启用审片需要试拍')
    if not a.plan_only:
        import studio
        studio.preflight()
    d=sb.check(bridge.read(a.plan),catalog) if a.plan else director.plan(a.director,text,catalog)
    quick=a.profile=='preview'
    opts=dict(seconds=a.seconds or ('3' if quick else '15'),fps=a.fps or ('12' if quick else '60'),size=a.size or ('640x360' if quick else '3840x2160'),audio='silent' if a.silent else 'optional')
    c=dict(opts=opts,profile=a.profile,samples=a.samples if a.samples is not None else (8 if quick else 256),director=a.director,vision=a.vision,device=a.device,denoise=a.denoise,retries=a.retries if a.retries is not None else (0 if quick else 1),skip=a.skip_scout or (quick and a.vision=='local'))
    if not 1<=c['samples']<=65536:raise ValueError('检查采样数')
    sb.spec(text,d,**opts)
    root.mkdir(mode=0o700,parents=True)
    r=dict(version=3,story=text,direction=d,settings=c)
    sb.generate(root/'original',text,d,opts,a.assets)
    bridge.atomic(root/'recipe.json',r)
    return r

def run(argv=None):
    a=options().parse_args(argv)
    root=(a.out or Path('projects')/(time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3))).resolve()
    print('工程',root,flush=True)
    if a.resume:
        if not a.out or a.story is not None or any([a.file,a.plan,a.assets,a.size,a.seconds,a.fps,a.samples is not None]):raise ValueError('恢复沿用原设置，只使用 --out 目录 --resume')
        r=bridge.read(root/'recipe.json');(root/'STOP').unlink(missing_ok=True)
    else:r=new(a,root)
    print(' / '.join(r['direction'].get('notes',[])),flush=True)
    if a.plan_only:
        bridge.atomic(root/'status.json',dict(stage='planned'))
        return root
    c=r['settings'];opts=c['opts'];assets=root/'original'/'assets'
    if bridge.read(root/'original'/'direction.json')!=r['direction']:raise ValueError('Use --plan with a new folder after edits')
    selection=root/'selection.json'
    if not selection.exists():
        chosen=scout(root,r,assets)
        if chosen is None:return root
        bridge.atomic(selection,chosen)
    chosen=bridge.read(selection)
    source=root/'source'
    if not source.exists():sb.generate(source,r['story'],chosen['direction'],opts,assets)
    if bridge.read(source/'direction.json')!=chosen['direction'] or film.load(source)!=sb.spec(r['story'],chosen['direction'],**opts):raise ValueError('Modified plan')
    dest=render(root,source,'final',c)
    result=bridge.read(root/'final'/'decision.json')
    result.update(master=(dest/'master.mp4').relative_to(root).as_posix(),preview=(dest/'preview.mp4').relative_to(root).as_posix(),scene='final/stage/scene.blend',review=chosen['selected'],profile=c['profile'],delivery=opts,artistic_status='pending_review')
    bridge.atomic(root/'result.json',result);bridge.atomic(root/'status.json',dict(stage='done'))
    print('试拍母版' if c['profile']=='preview' else '成片母版',root/result['master'],'\n预览',root/result['preview'])
    if result['flags']:print('仍需检查',', '.join(result['flags']))
    return root

if __name__=='__main__':
    try:run()
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,subprocess.SubprocessError,ImportError) as ex:sys.exit('停止 · '+str(ex))
