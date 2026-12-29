"""A commuter car passes a wet riverside halt. Motion in SI units, no external assets."""
from math import pi,sin,cos
from random import Random

def compose(a):
    g,m=a.g,a.mat
    R=Random(178)
    a.scene.render.motion_blur_shutter=.31
    a.scene.view_settings.exposure=.16
    a.scene.cycles.sample_clamp_indirect=2.5
    a.scene.cycles.sample_clamp_direct=7
    a.lens.rig("rain",center=(-2,0,1.9),radius=10,strength=.76)
    a.lens.sky("687ca2",.52)
    a.lens.sun((-1,.75,.2),strength=.95,angle=7,color="ffad7d")
    def paint(kind,c,**kw):return m(kind,color=c,**kw)
    def glow(color,p):return m("porcelain",color=color,emission=color,power=p)
    red=paint("car_paint","a03b22",wet=.26)
    cream=paint("enamel","ded2b4",wet=.15)
    rubber=m("rubber")
    metal=m("steel")
    brass=m("brass")
    railmat=m("black_oxide",wet=.24)
    platform=m("concrete",wet=.55)
    warm=glow("ffc782",3.6)
    lamp=glow("ffe7b8",6)
    tail=glow("ff3011",4)
    window=paint("glass","9fb9c0",rough=.1)
    road=paint("asphalt","293340",wet=.96,mm=830)
    wood=m("walnut",wet=.45)
    box=g.box
    box("Tarmac",(0,-4,-.24),(100,30,.4),road)
    for i in range(-6,7):
        box("Road paint",(i*3.8,-3.1,-.033),(2.3,.069,.011),cream)
    for y in [-.76,.76]:
        box("Recess",(0,y,-.041),(80,.23,.02),rubber)
        box("Rail",(0,y,-.015),(80,.088,.03),metal,.006)
    box("Platform",(0,3.14,.12),(34,2.56,.31),platform,.028)
    box("Curb",(0,1.9,.28),(34,.10,.04),cream,.008)
    for i in range(-11,12):
        box("Paver joint",(i*1.47,3.15,.275),(.012,2.42,.003),railmat)
    for x in (-13,-3.0,7.0,17.0):
        g.tube("Mast",[(x,2.15,.27),(x,2.15,5.75)],[.095,.069],railmat)
        g.tube("Catenary arm",[(x,2.16,5.7),(x,-.47,5.7)],.031,metal)
        g.tube("Stay",[(x,2.16,4.76),(x,.53,5.7)],.019,metal)
    for h in [5.64,6.02]:
        g.tube("Contact cable",[(x,0,h+.045*cos((x+3)*.628)) for x in range(-40,41)],.011,railmat)
    # Waiting light and bench, behind the vehicle.
    for z in (.72,1.044,1.20):
        box("Bench slat",(-5.17,3.15 if z>.9 else 2.95,z),(2.22,.084 if z>.9 else .48,.113),wood,.019)
    for x in [-6.02,-4.33]:box("Bench foot",(x,3.07,.636),(.109,.29,.72),railmat,.028)
    g.tube("Beacon post",[(-3,2.16,.26),(-3,2.16,3.40)],.06,railmat)
    box("Lantern housing",(-3,2.04,2.46),(.79,.28,1.11),railmat,.072)
    box("Lantern glass",(-3,1.875,2.46),(.65,.108,.965),warm,.048)
    for z in [2.19,2.255,2.71]:
        box("Stop marks",(-3,1.81,z),(.49,.023,.035),red,.006)
    a.lens.panel("Shelter",(-3,1.78,2.92),(-4.25,2.85,.28),(.59,.49),49,(1,.50,.19))
    wall=[paint("concrete",k) for k in ["4b525c","545557","353e4d","48434b"]]
    panes=[glow(c,v) for c,v in [("ffbd75",2.5),("fff1bf",1.7),("9cd3ff",1.1),("db9458",.85)]]
    for row,y in enumerate((10,23)):
        for j in range(12):
            x=(j-6)*4.45+(row*1.34)
            h=R.randint(2,4+row*2)
            box("Tenement",(x,y,h*1.41),(4.21,5,h*2.82),R.choice(wall),.036)
            box("Eave",(x,y,h*2.82),(4.43,5.41,.13),rubber)
            if row==0:box("Awning",(x,y-2.94,2.86),(4.25,.91,.14),red if j%4==0 else railmat,.019)
            for floor in range(h):
                for k in (-1,1):
                    xx=x+k*.97
                    z=1.46+floor*2.82
                    box("Frame",(xx,y-2.53,z),(1.41,.13,1.49),railmat)
                    box("Pane",(xx,y-2.603,z),(1.24,.02,1.30),R.choice(panes) if R.random()>.53 else rubber)
                    box("Transom",(xx,y-2.62,z),(.043,.024,1.34),railmat)
    body=g.group("Car")
    a.ids.keep("railcar",body,traits={"livery":"vermilion and enamel","gauge":1.52},initial="approaching",final="leaving")
    a.ids.travel("railcar",step=.36)
    def piece(n,p,s,material,b=0):return box(n,p,s,material,b,body)
    piece("Floor",(0,0,.80),(11.6,2.42,.19),railmat,.076)
    piece("Skirt",(0,0,1.242),(11.77,2.53,.84),red,.126)
    piece("Interior",(0,.39,2.24),(11.49,.078,1.41),glow("ffce88",1.45))
    piece("Lintel",(0,0,3.17),(11.78,2.52,.40),cream,.105)
    piece("Roof",(0,0,3.445),(11.77,2.56,.22),railmat,.096)
    for x in (-5.768,5.768):
        piece("End cap",(x,0,2.315),(.18,2.422,1.42),cream,.065)
        piece("Driver pane",(x*1.019,0,2.35),(.078,2.0,1.04),rubber,.028)
        for y in (-.85,.85):piece("Marker",(x*1.022,y,1.38),(.091,.23,.156),tail if x<0 else lamp,.04)
    for side in [-1,1]:
        y=1.243*side
        piece("Sill",(0,y,1.661),(11.56,.087,.098),metal,.018)
        piece("Cream line",(0,y*1.018,1.444),(11.46,.014,.058),cream)
        for j in range(10):
            x=-5.238+j*1.164
            piece("Sash",(x,y,2.328),(1.162,.073,1.33),cream,.021)
            piece("Seal",(x,y+side*.049,2.331),(1.013,.047,1.163),rubber,.021)
            piece("Inner",(x,y+side*.075,2.331),(.909,.010,1.039),R.choice([warm,panes[1],panes[3],panes[3]]))
            piece("Wet glass",(x,y+side*.092,2.331),(.94,.018,1.066),window,.008)
            piece("Transom",(x,y+side*.124,2.543),(.972,.035,.038),railmat,.009)
            if j in [1,8]:
                piece("Door",(x,side*1.281,1.231),(1.155,.074,.88),cream,.019)
                piece("Split",(x,side*1.387,1.931),(.039,.027,2.32),rubber,.007)
            elif side==-1:
                piece("Shade",(x,-1.331,2.824),(.899,.017,.21),railmat)
    piece("Headboard",(0,-1.292,3.156),(1.32,.1,.34),rubber,.038)
    piece("Sign",(0,-1.354,3.156),(1.108,.035,.205),lamp,.016)
    for x in [-4.21,-2.88,2.88,4.21]:
        for y in [-.76,.76]:
            o=g.disc("Wheel",(x,y,.368),.368,.104,railmat,.026,pixels=96,parent=body)
            o.rotation_euler.x=pi/2
            g.disc("Hub",(0,0,.068),.179,.052,metal,.019,pixels=41,parent=o)
            box("Painted notch",(.256,0,.06),(.092,.03,.01),cream,.004,o)
            for f in (1,72):g.key(o,f,rotation=(pi/2,(f-1)*8/24/.368,0))
            for c in o.animation_data.action.fcurves:
                for k in c.keyframe_points:k.interpolation="LINEAR"
    for x in (-1.5,1.5):
        piece("Roof cooler",(x,0,3.67),(1.95,1.67,.28),metal,.09)
    for sign in (-1,1):
        g.tube("Pantograph",[(.3,.25*sign,3.62),(1.26,.25*sign,4.55),(.17,.25*sign,5.62)],.035,railmat,parent=body)
    piece("Shoe",(.17,0,5.62),(.32,1.15,.068),metal,.022)
    a.lens.follow(body,[(1,(-10,0,0)),(72,(-10+71*8/24,0,0))],linear_move=True)
    a.cut("A",(-1.65,-7.8,1.28),(-6.2,-1.2,1.87),end_eye=(1.5,-7.7,1.58),
          end_look=(-2.2,-1.20,2.28),preset="spatial",lens=43,stop=4)
    a.cut("B",(-8.5,-14.8,1.37),(-2,1.88,1.92),end_eye=(-7.5,-14,1.45),
          end_look=(-3.33,2.1,1.85),preset="table",lens=(45,54),stop=3.4)
