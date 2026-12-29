"""Single active local renderer. Never expose a shell or arbitrary path to the browser."""
from pathlib import Path
import json,threading,sys,subprocess,webbrowser,secrets,time,re,shutil
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import storyboard,bridge
HERE=Path(__file__).resolve().parent
def maybe(p):
    try:return bridge.read(p)
    except (OSError,ValueError):return {}

def server(base,port=0):
    base=Path(base)
    if base.is_symlink():raise ValueError('Use a local projects folder')
    base.mkdir(exist_ok=True,parents=True)
    token=secrets.token_urlsafe(28)
    lock=threading.Lock()
    job={'proc':None,'key':''}
    def paths():
        return sorted([f.name for f in base.glob("studio-*") if f.is_dir() and not f.is_symlink() and re.fullmatch('studio-[0-9]{8}-[0-9]{6}-[a-f0-9]{6}',f.name)],reverse=True)
    def busy():return job['proc'] is not None and job['proc'].poll() is None
    def status():
        items=paths()
        k=job['key'] or next((n for n in items if (base/n/'recipe.json').exists()),'')
        root=base/k
        s=maybe(root/'status.json').get('stage','')
        data=maybe(root/'recipe.json')
        passes=sorted((root/s).glob('pass-*/progress.json')) if s in ['scout','revision','final'] else []
        prog=maybe(passes[-1]) if passes else {}
        result=maybe(root/'result.json')
        logs=base/(k+'.log')
        err=''
        if k and not busy() and not result and logs.is_file() and not (root/'STOP').exists():
            with logs.open('rb') as f:
                f.seek(max(0,logs.stat().st_size-1700))
                err=f.read().decode('utf8','replace')[-650:]
        return dict(current=k,busy=busy(),paused=bool(k and (root/'STOP').exists()),stage=s,
                    story=data.get('story',''),notes=data.get('direction',{}).get('notes',[]),progress=prog,
                    projects=items[:50],ready=bool(result),profile=result.get('profile',''),error=err,flags=result.get('flags',[]))
    def launch(req):
        if req.get('action')=='pause':
            root=base/job['key']
            if not job['key'] or not busy() or not (root/'recipe.json').is_file():raise ValueError("请在工程建立后暂停")
            (root/'STOP').touch()
            return
        if busy():raise ValueError('已有任务在执行')
        key=req.get('key')
        if req.get('action') in ('select','resume'):
            if key not in paths():raise ValueError("旧任务不可用")
            if req['action']=='select':job.update(key=key,proc=None);return
            cmd=['--resume']
        elif req.get('action')=='promote':
            if key not in paths():raise ValueError('请先完成试拍')
            prior=base/key
            result=maybe(prior/'result.json')
            if result.get('profile')!='preview':raise ValueError('需要完整的试拍工程')
            source=prior/'source'
            if source.is_symlink() or not (source/'direction.json').is_file():raise ValueError('找不到已拍分镜')
            opts=bridge.read(prior/'recipe.json')
            title=opts['story']
            seconds=req.get('seconds') or '15'
            device=req.get('device') or 'AUTO'
            if seconds not in ['1','3','5','10','15','30'] or device not in bridge.DEVICES:raise ValueError('检查时长与设备')
            key='studio-'+time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3)
            story=base/(key+'.txt')
            with story.open('x',encoding='utf8') as out:out.write(title)
            cmd=['--profile','final','--director','local','--vision','local','--device',device,'--seconds',seconds,'--file',story,'--plan',source/'direction.json']
            if result['delivery']['audio']=='silent':cmd+=['--silent']
            if (source/'assets/catalog.json').is_file():cmd+=['--assets',source/'assets']
        elif req.get('action')=='start':
            key='studio-'+time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3)
            text=req.get('story','')
            if not isinstance(text,str) or not 1<=len(text.strip())<=6000:raise ValueError('请先输入故事')
            profile=req.get('profile','preview')
            if profile not in ('preview','final'):raise ValueError('未知模式')
            story=base/(key+'.txt')
            cmd=['--profile',profile,'--file',story]
            for tag,allowed in dict(device=bridge.DEVICES,director=['local','codex','api'],vision=['local','codex','api'],seconds=['1','3','5','10','15','30']).items():
                value=req.get(tag,'')
                if not value:continue
                if value not in allowed:raise ValueError('未知设置 '+tag)
                cmd+=['--'+tag,value]
            if req.get('silent') is True:cmd+=['--silent']
            if (base.parent/'assets/catalog.json').is_file():cmd+=['--assets',base.parent/'assets']
            with story.open("x",encoding='utf8') as out:out.write(text.strip())
        else:raise ValueError('Unknown action')
        with (base/(key+".log")).open('ab') as log:
            proc=subprocess.Popen([sys.executable,'-B','-u',HERE/'direct.py','--out',base/key,*cmd],stderr=subprocess.STDOUT,stdout=log,stdin=subprocess.DEVNULL)
        job.update(proc=proc,key=key)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def respond(self,data,code=200,kind='application/json; charset=utf-8'):
            if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode('utf8')
            self.send_response(code);self.send_header("Content-Type",kind);self.send_header("X-Frame-Options","DENY")
            self.send_header("Cache-Control","no-store");self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        def host(self):return self.headers.get('Host')==self.server.address
        def do_GET(self):
            if not self.host():return self.send_error(403)
            if self.path=='/':
                page=(HERE/'panel.html').read_text(encoding='utf8').replace('__TOKEN__',token)
                return self.respond(page.encode(),kind='text/html; charset=utf-8')
            if self.path.startswith(('/play/','/master/')):
                download=self.path.startswith('/master/')
                k=self.path.split('/',2)[2]
                if k not in paths():return self.send_error(404)
                root=base/k
                clip='master' if download else 'preview'
                name=maybe(root/'result.json').get(clip,'')
                if not re.fullmatch(r'final/pass-0[012]/'+clip+r'\.mp4',name):return self.send_error(404)
                f=(root/name).resolve()
                if not f.is_relative_to(root.resolve()) or not f.is_file():return self.send_error(404)
                self.send_response(200);self.send_header('Content-Type','video/mp4')
                if download:self.send_header('Content-Disposition','attachment; filename="'+k+'-master.mp4"')
                self.send_header('Content-Length',str(f.stat().st_size));self.end_headers()
                with f.open('rb') as src:shutil.copyfileobj(src,self.wfile)
                return
            if self.path!='/status' or self.headers.get('X-Studio')!=token:return self.send_error(403)
            with lock:self.respond(status())
        def do_POST(self):
            if not self.host() or self.headers.get('Origin')!='http://'+self.server.address or self.headers.get('X-Studio')!=token or self.path!='/control':return self.send_error(403)
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 1<=length<=32768:raise ValueError('输入过长')
                req=json.loads(self.rfile.read(length))
                if not isinstance(req,dict):raise ValueError('Bad input')
                with lock:launch(req)
                self.respond(dict(ok=True))
            except (ValueError,OSError,TypeError) as exc:self.respond(dict(error=str(exc)),400)
    srv=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    srv.address='127.0.0.1:'+str(srv.server_port)
    return srv
def serve(folder,port=0,open_browser=True):
    with server(folder,port) as srv:
        url='http://'+srv.address+'/'
        print(url,flush=True)
        if open_browser:webbrowser.open(url)
        try:srv.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':serve(Path.cwd()/'projects')
