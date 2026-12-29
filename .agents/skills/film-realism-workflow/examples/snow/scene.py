import bpy
from math import sin,cos,atan,pi,sqrt
from mathutils import Vector
from random import Random

def compose(a):
    g, l, s = a.g, a.lens, a.scene
    s.cycles.samples = 64
    s.cycles.max_bounces = 2
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 1
    s.render.motion_blur_shutter = .25
    s.view_settings.exposure = .25
    def mat(stock,color,**kw):
        return a.mat(stock,color=color,grain=0,footprint=.008,**kw)
    snow=mat('plaster','edf5fb',mm=75,tint=.07)
    bark=mat('bark','6e442c')
    wood=mat('oak','945033')
    dark=mat('walnut','492721')
    trim=mat('oak','d79b61')
    felt=mat('wool','24314b')
    red=mat('wool','d42221')
    coal=mat('basalt','110c16',rough=.26)
    carrot=mat('powder','fe6a16')
    pine=mat('plaster','16423f')
    lantern=mat('powder','0a1829',emission='ff932c',power=0)
    def animate(obj,attr,seq):
        for frame,val in seq:
            setattr(obj,attr,val)
            obj.keyframe_insert(data_path=attr,frame=frame)
    ground=g.box('Snow blanket',(0,0,-.15),(70,70,.30),snow)
    anch=g.group('Ground mark',(1.30,-.72,.15),ground)
    h=g.group('Cabin',(-1.43,.45,0))
    h.rotation_euler.z=.35
    def plank(n,p,b,m,r=.012):
        return g.box(n,p,b,m,r,h,steps=3)
    plank('Interior', (0,1.52,1),(2.88,2.97,2.05),dark)
    for i in range(15):
        z=.071+i*.143
        plank('Cladding',(0,0,z),(2.95,.12,.141),wood,.009)
    g.surface('Gable',[(-1.48,0,2.13),(1.48,0,2.13),(0,0,3.13)],[(0,1,2)],mat=wood,parent=h,smooth=False)
    for j in [-1,1]:
        plank('Corner',(j*1.435,-.07,1.04),(.12,.16,2.12),dark)
        for lift,matr,height in [(0,dark,.16),(.14,snow,.165)]:
            roof=plank('Pitched roof',(j*.847,1.31,2.62+lift),(2.15,3.28,height),matr,.052)
            roof.rotation_euler.y=j*atan(.675)
    plank('Chimney',(-.82,1.04,2.95),(.35,.4,1.22),dark)
    plank('Crown',(-.82,1.04,3.57),(.43,.48,.115),snow,.05)
    for j in [-1,1]:
        plank('Jamb',(.25+.64*j,-.122,1.22),(.095,.23,1.32),trim)
        plank('Cross frame',(.25,-.122,1.22+.62*j),(1.44,.23,.096),trim)
        plank('Shutter',(.25+.87*j,-.107,1.22),(.35,.09,1.28),dark)
        for z in [.74,1.68]:
            plank('Brace',(.25+.87*j,-.165,z),(.35,.04,.072),wood)
    plank('Glowing pane',(.25,-.091,1.22),(1.28,.025,1.24),lantern,.005)
    plank('Crossbar',(.25,-.155,1.22),(1.28,.12,.053),dark)
    plank('Mullion',(.25,-.155,1.22),(.053,.12,1.24),dark)
    plank('Sill',(.25,-.18,.57),(1.54,.4,.105),dark)
    plank('Sill snow',(.25,-.25,.649),(1.47,.27,.085),snow,.04)
    plank('Header snow',(.25,-.165,1.925),(1.46,.225,.093),snow,.045)
    a.ids.keep('cottage',h,traits={'timber':'cedar'},initial='dark',final='lit')
    a.ids.travel('cottage',step=.0001)
    snowman=g.group('Snowman',(1.30,-.72,0))
    snowman.rotation_euler.z=-.53
    a.ids.keep('snowman',snowman,traits={'scarf':'red','hat':'navy'},initial='moonlit',final='warm rim')
    a.ids.travel('snowman',step=.0001)
    def ball(name,p,r,material):
        return g.ellipsoid(name,p,r,material,parent=snowman,pixels=64)
    def stick(name,p,r,material):
        return g.tube(name,p,r,material,parent=snowman,pixels=7)
    foot=ball('Packed base',(0,0,.33),(.48,.465,.43),snow)
    a.ids.touch(g.group('Foot mark',(0,0,-.33),foot),anch,1,9)
    ball('Chest',(0,0,.88),(.37,.36,.39),snow)
    ball('Head',(0,-.015,1.392),(.29,.287,.289),snow)
    for i in [-1,1]:
        eye=ball('Coal eye',(.107*i,-.278,1.456),(.031,.026,.034),coal)
        stick('Arm',[(i*.255,.035,.92),(i*.49,.02,1.031),(i*.645,-.037,1.19),(i*.79,-.052,1.25)],[.036,.025,.019,.012],bark)
        stick('Twig',[(i*.611,-.028,1.16),(i*.634,-.02,1.326)],[.014,.008],bark)
    for j in [-2,-1,0,1,2]:
        x=.052*j
        z=1.289+j*j*.012
        y=-.015-sqrt(.287**2-x*x-(z-1.392)**2)
        ball('Smile',(x,y,z),(.014,.013,.015),coal)
    stick('Carrot',[(0,-.274,1.397),(-.003,-.338,1.387),(-.019,-.48,1.388),(-.026,-.53,1.404)],[.048,.051,.023,.007],carrot)
    for z in (.765,.93,1.065):
        y=-.36*sqrt(1-((z-.88)/.39)**2)
        ball('Coal button',(0,y,z),(.037,.021,.037),coal)
    for r,z,ht,m in [(.335,1.614,.039,felt),(.253,1.731,.228,felt),(.259,1.666,.058,red),(.246,1.845,.028,snow)]:
        g.disc('Hat',(0,-.015,z),r,ht,m,.011,pixels=50,parent=snowman)
    g.lathe('Woven scarf',(0,0,0),[(.21,1.07),(.296,1.083),(.305,1.104),(.301,1.155),(.277,1.186),(.203,1.194),(.18,1.16)],red,closed=True,pixels=58,parent=snowman)
    stick('Scarf fringe',[(.136,-.215,1.137),(.163,-.265,1.079),(.162,-.32,.95),(.168,-.334,.841)],[.069,.065,.059,.062],red)
    rng=Random(23)
    for i in range(25):
        x=rng.uniform(-11,11)
        y=rng.uniform(4,11)
        height=rng.uniform(2.4,5.4)
        tree=g.group('Fir',(x,y,0))
        g.disc('Trunk',(0,0,.4),.09,.84,bark,pixels=10,parent=tree)
        for j in range(3):
            r=(.228-.044*j)*height
            z=(.166+.219*j)*height
            for m,lift,ratio in ((pine,0,1),(snow,.054*height,.94)):
                g.lathe('Snow laden boughs',(0,0,z+lift),[(0,0),(ratio*r,0),(.84*r,.061*height),(.53*r,.14*height),(.26*r,.25*height),(0,.4*height)],m,steps=16,parent=tree)
    for i in range(15):
        x=rng.uniform(-8,9)
        y=rng.uniform(2.2,6)
        g.ellipsoid('Snowdrift',(x,y,-.18),(2.3,1.5,rng.uniform(.38,.81)),snow,pixels=22)
    flake=mat('plaster','e6f8ff',emission='c9dfff',power=.61)
    for layer in range(3):
        vs=[]; fs=[]
        for _ in range(176):
            x,y,z=rng.uniform(-4.9,4.6),rng.uniform(-4.8,3.3),rng.uniform(.18,4.4)
            q=rng.uniform(.005,.016)*(.84+.08*layer)
            n=len(vs)
            vs.extend([(x+q,y,z),(x,y+q,z),(x-q,y,z),(x,y-q,z),(x,y,z+q*1.16),(x,y,z-q*1.16)])
            for i in range(4):
                fs.extend([(n+i,n+(i+1)%4,n+4),(n+(i+1)%4,n+i,n+5)])
        flakes=g.surface('Drift',vs,fs,mat=flake)
        flakes.visible_shadow=False
        flakes.visible_diffuse=False
        l.follow(flakes,[(0,(0,0,0)),(9,(.24+layer*.07,0,-.67-layer*.14))],linear_move=True)
    l.sky('688edb',.29)
    l.sun((1,1.2,1.7),color='accbff',strength=1.15,angle=8)
    l.panel('Sky fill',(-1.3,-4,3.7),(0,0,1),(4.5,4.5),88,(.42,.62,1))
    pane=lantern.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    animate(pane,'default_value',[(1,0),(2,.045),(3,2.9),(4,5.1),(8,5.1)])
    bpy.context.view_layer.update()
    w=h.matrix_world@Vector((.25,-.253,1.22))
    glow=l.panel('Warm window',w,w+Vector((.35,-1,-.35)),(.98,.98),1,(1,.245,.04))
    animate(glow.data,'energy',[(1,0),(2,0),(3,5),(4,13),(8,13)])
    d=bpy.data.lights.new('Curtain gap','SPOT')
    d.color=(1,.245,.037)
    d.spot_size=.42
    d.spot_blend=.48
    d.shadow_soft_size=.085
    beam=bpy.data.objects.new('Window shaft',d)
    s.collection.objects.link(beam)
    beam.location=h.matrix_world@Vector((.46,-.25,1.38))
    beam.rotation_euler=(Vector((1.135,-.885,1.243))-beam.location).to_track_quat('-Z','Y').to_euler()
    animate(d,'energy',[(1,0),(5,0),(6,48),(7,247),(8,320)])
    a.cut('S010',(.60,-8.9,1.95),(-.183,.10,1.47),lens=44,stop=5.6)
    a.cut('S020',(.245,-5.18,1.46),(1.186,-.74,1.225),lens=65,stop=3.6,focus=eye)
