"""Build one coherent scene for the entire timeline."""
import bpy
from mathutils import Vector
from math import sin,cos,pi,radians
from random import Random
import geometry as g,bridge,storyboard,motion
from craft import Kit

def stage(a,d,h):
    world=d['world'];rng=Random(19)
    a.lens.rig(d['mood'],center=(0,0,h*.44),radius=h*1.3,strength=.82*d.get('light_scale',1),yaw=d.get('key_yaw',0))
    a.scene.view_settings.exposure=d['exposure']
    a.scene.render.use_persistent_data=True
    unit=g.group('Location');unit.scale=(h,)*3
    def box(p,size,m,b=.02):return g.box("Set",p,size,m,min(b,min(size)*.35),unit,steps=3)
    def oval(p,size,m):return g.ellipsoid("Distant",p,size,m,pixels=22,parent=unit)
    amber=a.mat('wax',emission='ffad57',power=4)
    ink=a.mat('black_oxide',color='21262c')
    if world in ('room','table'):
        table=a.mat('walnut',color='69432f',rough=.38,mm=1200,grain=.38)
        for i in range(-6,7):box((0,.97*i,-.103),(32,.969,.206),table,.004)
        box((0,6.83,2),(46,.17,16),a.mat("plaster",color='23313c'))
        brass=a.mat("bronze",rough=.42)
        blue=a.mat("glass",emission="b9dbff",power=1.3)
        for i in range(-7,8):
            x=i*1.12
            if -6<=i<=-3:
                box((x,5.65,1.8),(1.05,.058,3.56),blue)
                for z in (.42,1.96,3.05):box((x,5.52,z),(1.16,.15,.063),ink)
            else:
                box((x,5.95,1.93),(.095,.114,4.26),brass if i%4==3 else ink)
                for z in (.11,1.72):
                    box((x,5.79,z),(1.13,.69,.077),ink)
                    for j in range(3):
                        g.disc('Canister',(x+.28*j-.32,5.62,z+.28),.132,.51+rng.random()*.44,brass if j==0 else ink,.012,pixels=18,parent=unit)
                    if rng.random()<.47:oval((x-.31,5.41,z+.16),(.038,)*3,amber)
        a.lens.panel("Bounce",(-.73*h,-2.55*h,1.68*h),(0,0,.46*h),(h*2.51,h*.235),h*h*27,(1,.78,.59))
    else:outside(a,d,unit,box,oval,amber,ink,rng)

def bounds(a,roots,block):
    start,end=block["in"],block["out"]-1
    points=[]
    for f in sorted({round(start+(end-start)*t/4) for t in range(5)}):
        a.scene.frame_set(f)
        for o in roots:
            for obj in o.children_recursive:
                if obj.type=='MESH':
                    m=obj.matrix_world.copy()
                    points.extend(m @ Vector(c) for c in obj.bound_box)
    return [Vector([op(v[i] for v in points) for i in range(3)]) for op in (min,max)]

def frame(a,d,roots):
    a.framing=[]
    ratio=a.scene.render.resolution_x/a.scene.render.resolution_y
    for block,s in zip(a.p['shots'],d['shots']):
        chosen=[x for x in d['cast'] if s['subject'] in ('*',x['id'])]
        lo,hi=bounds(a,[roots[x['id']] for x in chosen],block)
        center=(lo+hi)*.5
        size=hi-lo
        x=chosen[0]
        optical=len(chosen)==1 and x['kind']=='camera'
        macro=s['preset']=='macro'
        if optical and macro:
            center=Vector(x['at'])+Vector((-.058,-.386,.462))*x['height']
            size=Vector((.73,.15,.52))*x['height']
        lens=a.lens.LENSES[s["preset"]][0]
        raw=max(size.x,size.z*ratio)*lens/36*s['framing']
        limit=0
        for step in range(13):
            yaw=radians(s['angle']+s['arc']*step/12)
            eye=Vector((sin(yaw),-cos(yaw),.092 if macro else .159)).normalized()
            if not step:first=eye
            right=Vector((cos(yaw),sin(yaw),0));up=eye.cross(right)
            for i in range(8):
                v=Vector([size[j]*(.5 if i&(1<<j) else -.5) for j in range(3)])
                limit=max(limit,v.dot(eye)+max(abs(v.dot(right)),ratio*abs(v.dot(up)))*2*lens/36*1.055)
        dist=raw if macro else max(raw,limit)
        target=dist+s.get('focus_shift',0)*x['height']
        if optical and not macro:target-=.369*x['height']
        if not macro and not optical:target-=min(size.y*.2,dist*.08)
        a.framing.append(dict(shot=block['id'],initial_m=raw,corrected_m=dist,action='widen' if dist>raw else 'intentional crop' if macro else 'keep',focus_m=target))
        a.cut(block['id'],center+first*dist,center,preset=s['preset'],lens=lens,arc=s['arc'],focus=target,stop=14 if macro else (11 if max(size)<.6 else 5.6))

def compose(a):
    d=bridge.read(a.folder/'direction.json')
    catalog=storyboard.load_registry(a.folder/'assets')
    storyboard.check(d,catalog)
    a.p["world"]=d["world"]
    stage(a,d,max(x['height'] for x in d["cast"]))
    roots={}
    collision=len(d['cast'])==2 and all(x['kind']=='ball' and x['motion']=='roll' for x in d['cast']) and d['cast'][0]['finish']==d['cast'][1]['begin'] and a.end-a.first>=3
    if collision:
        left,right=d['cast']
        impact=a.t(left['finish']);tick=(impact-a.first)/(a.end-a.first)
        if 0<tick<1:
            left['finish']=right['begin']=tick
            right['to'][0]=(left['to'][0]-left['at'][0])*(1-tick)/(2*tick)+right['at'][0]
        else:collision=False
    for x in d["cast"]:
        k=x['kind']
        obj=motion.external(a,x,catalog[k]) if k in catalog else Kit(a,x).build()
        roots[x['id']]=obj
        a.ids.keep(x['id'],obj,traits=dict(kind=k,height=x['height'],color=x['color']))
        motion.animate(a,x,obj)
    if collision:
        pins=[]
        for x,sign in [(left,1),(right,-1)]:
            pin=g.group('Impact marker',parent=roots[x['id']])
            a.scene.frame_set(impact)
            pin.location=roots[x['id']].matrix_world.inverted() @ Vector((x['to' if sign==1 else 'at'][0]+sign*x['height']/2,0,x['height']/2))
            pins.append(pin)
        a.ids.touch(*pins,impact,impact+1,distance=.0002)
    frame(a,d,roots)
    a.scene.frame_set(a.first)
def outside(a,d,unit,box,oval,amber,ink,rng):
    world=d['world']
    if world=='orbit':
        a.lens.sky("070c1a",.25)
        star=a.mat("wax",emission="daebff",power=4)
        for i in range(166):oval((rng.uniform(-21,21),19,rng.uniform(-9,12)),(rng.uniform(.002,.026),)*3,star)
        return
    if world in ('coast','dune','snow','forest'):
        nodes=a.scene.world.node_tree.nodes;link=a.scene.world.node_tree.links.new
        tc=nodes.new("ShaderNodeTexCoord");sep=nodes.new("ShaderNodeSeparateXYZ")
        link(tc.outputs["Normal"],sep.inputs[0])
        height=nodes.new("ShaderNodeMath");height.operation="MULTIPLY";height.inputs[1].default_value=-3.25
        link(sep.outputs['Z'],height.inputs[0])
        ramp=nodes.new("ShaderNodeValToRGB");ramp.color_ramp.interpolation='EASE'
        palette={'moon':((.14,.24,.42),(.015,.045,.12)),'dusk':((2.6,1.21,.52),(.11,.25,.58)),'forest':((2.15,1.57,1.06),(.22,.56,1.32))}
        near,far=palette.get(d['mood'],((1.16,1.33,1.5),(.42,.56,.72)))
        ramp.color_ramp.elements[0].color=(*near,1);ramp.color_ramp.elements[1].color=(*far,1)
        link(height.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],nodes.get('Background').inputs[0])
    if world=='coast':
        water=a.mat("car_paint",color="2a5267",rough=.21,grain=.1)
        g.grid("Harbour",(0,3,0),(26,22),(414,390),water,lambda u,v:.004*sin(560*v+sin(91*u))+.003*sin(287*v+56*u)+.004*sin(126*v-36*u),unit)
    else:
        mat={'street':'asphalt','forest':'earth','snow':'plaster','dune':'limestone'}[world]
        floor=a.mat(mat,color={'snow':'dfecff','dune':'ce9054'}.get(world),wet=.82 if world=='street' else 0)
        box((0,0,-.1),(48,45,.2),floor)
        if world=='street':
            for y in (-.313,.313):box((0,y,-.011),(32,.046,.023),a.mat('steel'))
    if world in ('coast','dune'):
        if d['mood']!='moon':
            a.lens.sun((-1.2,2,.56),strength=1.25,color='ffd397',angle=2)
            oval((-3.5,16,3.3),(.73,)*3,a.mat("wax",emission="ffcc88",power=3))
        for layer in range(3):
            def ridge(u,v):
                x=(u-.5)*42;t=x+layer*6
                y=7+layer*3+v*4+.32*sin(t*2.3+v)
                amp=.51+.34*sin(1.1*t)+.17*sin(2.37*t)+.058*sin(10*t+v)+.029*sin(34*t+v)
                z=(.4+.46*layer+amp)*max(0,1-abs(2*v-1)**1.18)-.38+.075*sin(t*5+v*3)*sin(v*11)
                return (x,y,z)
            haze=a.mat("basalt",color=['304355','4a5761','69787d'][layer],grain=.1,emission='89959e',power=.056+layer*.134)
            g.grid('Ridge',(0,0,0),(1,1),(385,19),haze,ridge,unit)
    for i in range(-22,23):
        x=i*.8;y=rng.uniform(5.1,10)
        if world=='street':
            box((x,y,.69),(.794,1.3,3.11+rng.random()*4),ink)
            for j in range(5):
                if rng.random()<.56:box((x,y-.668,.4+.47*j),(.48,.041,.265),amber)
        elif world in ('snow','forest'):
            ht=rng.uniform(.59,3.3)
            g.lathe("Grove",(x,y,0),[(0,0),(.22*ht,.07),(.12*ht,.42*ht),(.164*ht,.39*ht),(0,ht)],ink,pixels=63,parent=unit)
