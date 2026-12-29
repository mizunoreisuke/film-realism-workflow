"""Offline bilingual parser and bounded shot format, shared with model adapters."""
import sys,math,re,json,shutil,struct
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'tools'))
import film,bridge
from materials import STOCK

MODELS={}
for line in """camera .113 enamel ead6b1 相机|摄影机|光圈|camera|iris|aperture
lamp .32 brass bea069 煤油灯|提灯|灯笼|油灯|台灯|航标灯|lantern|lamp
lighthouse 3.1 plaster efe4cc 灯塔|lighthouse
cabin 2.45 walnut 805337 木屋|小屋|屋子|房屋|房子|cabin|cottage|house|hut
tree 2.8 leaf 315541 松树|云杉|圣诞树|pine tree|fir tree
snowman 1.42 plaster e9f2ff 雪人|snowman
boat 1.1 oak bb6f42 帆船|小船|小舟|木船|渔船|sailboat|boat
vase .24 porcelain 659589 瓷瓶|花瓶|青瓷|陶瓶|vase
teacup .078 porcelain f7e7c9 茶杯|茶盏|咖啡杯|陶杯|瓷杯|teacup|tea cup|cup
cherry .034 lacquer ab1b15 樱桃|红果|cherry
top .098 brass cf8c45 陀螺|spinning top
watch .113 brass ca9856 怀表|钟表|座钟|pocket watch|clock
urn .15 glass b3d5df 香水瓶|玻璃瓶|perfume|bottle
crate .38 oak 945e36 宝箱|箱子|木箱|木盒|box|chest|crate
ball .057 enamel efede0 台球|白球|红球|弹珠|玻璃珠|小球|圆球|球体|white ball|red ball|marble|ball
planet 2.7 basalt ac7350 行星|星球|火星|地球|月球|月亮|planet|mars|earth|moon
satellite .63 aluminium ded6c3 卫星|探测器|飞船|satellite|probe|spaceship
windmill 2.2 enamel e4d5bd 风车|风力机|风速计|windmill|anemometer
bird .27 porcelain e9ddcb 飞鸟|小鸟|海鸥|燕子|鸟儿|seagull|swallow|bird
walker 1.72 wool dfbf81 宇航员|行人|旅人|登山者|astronaut|traveler|walker
railcar 2.8 car_paint 972b22 电车|列车|火车|tram|streetcar|train
pot .27 porcelain 9a5133 盆栽|绿植|嫩芽|小草|幼苗|种子|树苗|seedling|sprout|potted plant
robot .47 enamel f7dfae 机器人|robot|rover""".splitlines():
    key,h,stock,color,aliases=line.split(' ',4)
    MODELS[key]=(aliases,float(h),stock,color)
WORLDS={'snow':'雪|冰原|snow|winter','orbit':'太空|星际|宇宙|行星|轨道|星球|space|orbit|planet','coast':'海|港|湖|水面|岸|船|coast|ocean|lake|sea|harbor','street':'街|城|铁轨|车站|rail|station|street|city','forest':'森林|松林|林间|forest|woods','dune':'沙漠|荒漠|戈壁|沙丘|desert|dune','room':'房间|窗|室内|书房|interior|room|window','table':'桌|工作台|台面|table|studio'}
MOODS={'moon':'深夜|夜晚|雪夜|黑夜|月光|night|dark','rain':'雨|湿|rain|wet','dusk':'黄昏|斜阳|晚霞|日落|落日|暮|sunset|dusk','forest':'清晨|日出|黎明|晨|dawn|morning','overcast':'阴天|雾|fog|cloud','gallery':'展厅|产品|gallery','window':'窗|window','workshop':'工厂|车间|factory'}
LENSES='table spatial portrait long wide interior macro vista hand detail contact release'.split()
MOVES='still turn spin glide walk roll bounce sway fly open orbit fall grow'.split()
CUES='off on steady ignite dim'.split()
COLORS={'红|red':'b51e17','黑|black':'24262b','白|white':'eee7d4','绿|green':'1f765b','蓝|blue':'2c5887','黄|yellow':'deb247','金色|gold':'caa25d','银色|silver':'babdc1'}
def load_registry(folder):
    if not folder:return {}
    f=Path(folder)/'catalog.json'
    if not f.is_file():return {}
    data=bridge.read(f)
    for key,row in data.items():
        asset=(f.parent/row['file']).resolve()
        if key in MODELS or key=='custom' or not re.fullmatch('[a-z][a-z0-9_]{0,31}',key):raise ValueError('Invalid asset id')
        if not asset.is_relative_to(f.parent.resolve()) or asset.suffix.lower()!='.glb' or not row.get('rights') or not row.get('source') or bridge.sha(asset)!=row['sha256']:raise ValueError('Check asset and permissions '+key)
    return data

def models(lib):
    return {**MODELS,**{k:('|'.join(map(re.escape,[k,*r.get('aliases',[])])),r['height'],'enamel','ffffff') for k,r in lib.items()}}

def actor(k,i,m,x=0):
    _,h,stock,color=m[k]
    return dict(id='a%02d'%i,kind=k,height=h,stock=stock,color=color,at=[x,0,0],to=[x,0,0],motion='still',begin=.12,finish=.87,light='steady')

def shot(sub,lens,weight,angle,scale,arc,action):
    return dict(subject=sub,preset=lens,weight=weight,angle=angle,framing=scale,arc=arc,action=action)

def parse_local(text,catalog=None):
    m=models(catalog or {})
    def hit(p):return re.search(p,text,re.I)
    def choose(table,default):return next((k for k,p in table.items() if hit(p)),default)
    words=[]
    for k,row in m.items():
        for r in re.finditer(row[0],text,re.I):
            if r[0].isascii() and (re.search('[a-z]$',text[:r.start()],re.I) or re.match('[a-z]',text[r.end():],re.I)):continue
            words.append((r.start(),-len(r[0]),k,r[0]))
    found=[]
    for j,l,k,w in sorted(words):
        if any(a<=j<b or (k==z and (k!='ball' or w==v)) for a,b,z,v in found):continue
        found.append((j,j-l,k,w))
    if sum(k=='ball' for _,_,k,w in found)>2:found=[x for x in found if x[-1]!='台球']
    if not found:raise ValueError('本地没有识别出主体。可选择模型导演、导入授权 GLB 或由当前代理自由建模。')
    kinds=[x[2] for x in found]
    fallback='coast' if 'lighthouse' in kinds or 'boat' in kinds else 'snow' if 'snowman' in kinds else 'street' if 'railcar' in kinds else 'table'
    world=choose(WORLDS,fallback)
    if world=='room' and 'cabin' in kinds:world='forest'
    mood=choose(MOODS,dict(snow='moon',orbit='moon',coast='dusk',street='rain',forest='forest',dune='dusk').get(world,'window'))
    H=max(m[k][1] for k in kinds)
    spans=[m[k][1]*dict(boat=1.35,cabin=1.38,lighthouse=.55,camera=1.48,walker=.55,railcar=3.8,teacup=1.63,satellite=4.5).get(k,1.02) for k in kinds]
    cur=-(sum(spans)+.24*H*(len(found)-1))/2
    cast=[]
    for i,(j,end,k,label) in enumerate(found):
        a=actor(k,i,m,cur+.5*spans[i])
        cur+=spans[i]+.24*H
        h=a['height']
        near=re.split('[，、和上。]',text[max(0,j-7):end])[-1]
        a['color']=next((v for z,v in COLORS.items() if re.search(z,near,re.I)),a['color'])
        if k in ('lamp','lighthouse','cabin','robot','railcar'):
            a['light']='dim' if hit('熄|关灯|goes out|fade out') else 'ignite' if hit('亮|点燃|点灯|lights up|glow') else 'steady'
        if k in ('bird','satellite','planet') or world=='orbit':a['at'][2]=a['to'][2]=H*(1.03 if k!='planet' else .23)
        if k in ('walker','bird','boat','railcar') or k not in MODELS and hit('走|walk'):
            if not hit('停在|停靠|静止|still|at rest'):
                a['motion']=dict(boat='glide',bird='fly',railcar='glide').get(k,'walk')
                travel=H*dict(boat=.64,bird=1.5,railcar=2.2).get(k,1.15)*(-1 if hit('向左|left') else 1)
                a['at'][0]-=travel;a['to'][0]+=travel
                if len(found)>1:a['at'][1]=a['to'][1]=-.6*H
        if k in ('top','windmill','watch','planet','satellite'):a['motion']='spin' if k=='top' else 'orbit' if k=='satellite' and len(kinds)>1 else 'turn'
        if k=='camera' and hit('光圈|iris|aperture') or k=='crate' and hit('打开|开启|open'):a['motion']='open'
        if k=='pot':a['motion']='grow' if hit('长|发芽|grow|sprout') else 'sway'
        if k in ('ball','cherry'):
            if hit('弹|bounce|落|坠|drop|fall'):
                a['motion']='bounce' if hit('弹|bounce') else 'fall';a['at'][2]=h*3.4
            elif hit('滚|roll'):
                a['motion']='roll';a['at'][0]-=.74*H;a['to'][0]+=.62*H
        if a['motion']=='still' and hit('旋转|转动|rotate|spin') and k not in ('cabin','tree'):a['motion']='turn'
        cast.append(a)
    focus=next((x for x in cast if x['motion']=='open' or x['light'] in ('dim','ignite')),cast[0])
    macro=H<.5
    lens='table' if macro else 'spatial'
    shots=[shot('*',lens,.36,-21,1.42 if len(cast)==1 else 1.2,8,'交代空间与初始关系'),
           shot(focus['id'],'macro' if macro else 'portrait',.4,10,1.14,-15,'观察'+focus['kind']+'的受光和变化'),
           shot('*',lens,.24,16,1.19,-6,'回到改变后的全景')]
    if kinds==['ball','ball'] and hit('撞|碰|hit|strik|collid'):
        a,b=cast
        a.update(at=[-4*H,0,0],to=[-H,0,0],begin=0,finish=.38,motion='roll')
        b.update(at=[0,0,0],to=[3*H*.62/.76,0,0],begin=.38,finish=1,motion='roll',color='b72115')
        shots=[shot('*','table',.4,-9,1.08,3,'靠近与碰撞'),shot('*','contact',.6,14,1.1,-5,'传递动量')]
    moving=[x for x in cast if x['motion'] in ('walk','fly','glide')]
    if len(cast)==2 and len(moving)==1 and hit('驶过|路过|飞过|经过|穿过|划过|走过|越过|pass|past'):
        a=moving[0];b=next(y for y in cast if y!=a)
        b['at'][0]=b['to'][0]=0
        dx=max(.78*H,sum(spans)*.7)*(-1 if a['at'][0]>a['to'][0] else 1)
        a['at'][0]=-dx;a['to'][0]=dx;a.update(begin=0,finish=1)
        shots=[shot('*','spatial',1,-6,1.14,9,'让运动主体从参照物一侧经过到另一侧，保持同框')]
    notes=['本地识别 '+'、'.join(x[-1] for x in found)+'。请核对未识别的情节与动作。']
    if set(kinds)&{'walker','bird'}:notes.append('人物或飞鸟为预演模型。')
    return check(dict(world=world,mood=mood,cast=cast,shots=shots,notes=notes,exposure=0),catalog)

def limit(v,lo,hi):
    if type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError('Numeric parameter outside limits')
def check(d,catalog=None):
    def need(ok):
        if not ok:raise ValueError('Invalid storyboard data')
    need(d['world'] in WORLDS and d['mood'] in MOODS and 1<=len(d['cast'])<=16 and 1<=len(d['shots'])<=16)
    limit(d['exposure'],-3,3);limit(d.get('key_yaw',0),-60,60);limit(d.get('light_scale',1),.3,2)
    need(isinstance(d.get('notes',[]),list) and all(isinstance(note,str) for note in d.get('notes',[])))
    ids=set();count=0
    for a in d['cast']:
        need(re.fullmatch('[a-z][a-z0-9_]{0,24}',a['id']) and a['id'] not in ids and a['id']!='scene')
        ids.add(a['id'])
        need((a['kind'] in models(catalog or {}) or a['kind']=='custom') and a['stock'] in STOCK and a['motion'] in MOVES and a['light'] in CUES)
        need(re.fullmatch('[a-fA-F0-9]{6}',a['color']))
        limit(a['height'],.005,50);limit(a['begin'],0,.99);limit(a['finish'],a['begin']+.00999,1);limit(a.get('rough',.4),.025,.98)
        for v in [a['at'],a['to']]:
            need(len(v)==3)
            for n in v:limit(n,-200,200)
        if a['kind']=='custom':
            need(1<=len(a['parts'])<=120)
            count+=len(a['parts']);need(count<=300)
            for i,p in enumerate(a['parts']):
                need(p['shape'] in ['box','cylinder','ellipsoid','joint','leaf','light','tube','lathe'])
                need(type(p.get('parent',-1))==int and -1<=p.get('parent',-1)<i)
                need(p.get('stock','enamel') in STOCK and re.fullmatch('[a-fA-F0-9]{6}',p.get('color','ffffff')))
                if 'edge' in p:limit(p['edge'],0,1)
                if 'rough' in p:limit(p['rough'],.025,.98)
                for prop in ['at','angle','end_angle','size']:
                    if prop in p or prop=='at' or (prop=='size' and p['shape'] in ['box','ellipsoid','leaf','cylinder']):
                        need(len(p[prop])==3)
                        for n in p[prop]:limit(n,*((.0001,8) if prop=='size' else (-8,8) if prop=='at' else (-1440,1440)))
                if p['shape'] in ['tube','light']:limit(p['radius'],.0001,.7)
                if p['shape'] in ['lathe','tube']:
                    need(2<=len(p['points'])<=96)
                    if p['shape']=='lathe':need(any(row[0]>0 for row in p['points']) and all(row[0]>=0 for row in p['points']))
                    for point in p['points']:
                        need(len(point)==(2 if p['shape']=='lathe' else 3))
                        for n in point:limit(n,-8,8)
    for s in d['shots']:
        need(s['subject'] in ids|{'*'} and s['preset'] in LENSES and isinstance(s['action'],str) and 0<len(s['action'])<=400)
        for k,l,h in [('angle',-150,150),('arc',-65,65),('framing',.55,4),('weight',.001,100),('focus_shift',-.2,.2)]:limit(s.get(k,0) if k=='focus_shift' else s[k],l,h)
    return d

def spec(text,d,seconds,fps,size,audio):
    n=round(Fraction(str(seconds))*film.rate(fps))
    w,h=film.size(size)
    if not 1<=n<=72000 or w%2 or h%2 or min(w,h)<32:raise ValueError('Check duration and even dimensions')
    ss=d['shots'][:n];total=sum(x['weight'] for x in ss)
    cursor=1;shots=[]
    for i,s in enumerate(ss):
        start=cursor;cursor=i+2+round((n-len(ss))*sum(x['weight'] for x in ss[:i+1])/total)
        shots.append(dict(id='S%02d'%(i+1),action=s['action'],camera=s['preset']+' / '+s['subject'],end='记录末帧和动作状态',test='对焦、遮挡和接触连续',**{'in':start,'out':cursor}))
    mod=dict(orbit='space',coast='nature',street='city',snow='nature',dune='nature',forest='nature',table='industrial',room='period')[d['world']]
    return film.validate(dict(schema=1,title=' '.join(text.split())[:32],story=text,first=1,frames=n,fps=str(fps),size=size,modules=[mod],target='source',audio=audio,shots=shots))
def generate(folder,text,d,opts,assets=None):
    folder=Path(folder);lib=load_registry(assets)
    check(d,lib);p=spec(text,d,**opts)
    folder.mkdir(parents=True)
    used={}
    for k in {x['kind'] for x in d['cast']} & set(lib):
        dest=folder/'assets';dest.mkdir(exist_ok=True)
        used[k]={**lib[k],'file':k+'.glb'}
        shutil.copyfile(Path(assets)/lib[k]['file'],dest/(k+'.glb'))
    if used:bridge.atomic(dest/'catalog.json',used)
    bridge.atomic(folder/'project.json',p);bridge.atomic(folder/'direction.json',d)
    film.write(folder/'scene.py','from cinema import compose')
    if opts['audio']!='silent':
        n=p['frames'];fps=float(Fraction(p['fps']))
        events=[dict(frame=1,kind='rain' if d['mood']=='rain' else 'air',peak_db=-34)]
        for x in d['cast']:
            k=x['motion'];u=x['begin']
            fx=dict(open='tap',roll='roll',fly='cloth',walk='cloth',glide='roll',spin='roll',bounce='tap',fall='tap').get(k)
            if k in ('bounce','fall'):u=min(1,u+math.sqrt(max(0,2*(x['at'][2]-x['to'][2])/9.81))*fps/max(1,n-1))
            if x['light'] in ('ignite','dim'):fx='tap';u=.37
            if fx:
                i=round(u*(n-1))
                events.append(dict(frame=i+1,kind=fx,peak_db=-18,seconds=min(.16 if fx=='tap' else .6,(n-i)/fps)))
        if len(d['cast'])==2 and all(x['kind']=='ball' for x in d['cast']):
            i=round(d['cast'][0]['finish']*(n-1))
            events.append(dict(frame=i+1,kind='tap',peak_db=-9,seconds=min(.1,(n-i)/fps)))
        bridge.atomic(folder/'foley.json',dict(seed=19,events=events))
    return p
