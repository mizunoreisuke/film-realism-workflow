"""Meter-based motivated light rigs, camera blocking and physically timed motion."""
import math
import bpy
from mathutils import Vector
from film_studio import panel,shot,camera_pose
from materials import linear
from geometry import key
# Lens endpoints in mm and f-stop on a horizontal 36 mm sensor.
LENSES={
    "detail":(100,103,5.25),"spatial":(44,44,3.8),"contact":(71,56,5.85),"release":(35,56,4),
    "portrait":(82,82,3.2),"long":(135,135,7.1),"wide":(28,28,8),"interior":(23,23,5.6),
    "macro":(95,95,11),"table":(62,62,8),"vista":(45,45,11),"hand":(55,55,5.6)
}
# World colour and intensity, then rectangular sources (local location, size, power, sRGB).
RIGS={
    "window":("a0c5fc",.29,[((-2,-1,2.1),(2.3,2.85),155,"fff1d6"),((.6,1,1.7),(.34,1.9),62,"d0e7ff")]),
    "workshop":("98b4d0",.19,[((-1.5,-1.2,2),(2.3,.9),129,"ffe0bc"),((.6,1.5,1.3),(2,.19),110,"aecfff"),((2,-.7,.3),(.24,1),30,"c8e4ff")]),
    "gallery":("d4d7e0",.37,[((-1.2,.6,2.4),(1.7,1.9),155,"fff9f1"),((1,-2,1.1),(2.5,1.2),85,"ffefd9")]),
    "dusk":("6785b2",.33,[((-2,2,.6),(.9,.5),156,"ffb46e"),((1,-1,2.3),(1.7,2.2),60,"b0cefc")]),
    "overcast":("cfdef3",.52,[((-.8,.3,2.7),(4.3,4.2),124,"e8f1ff")]),
    "moon":("687fa7",.14,[((1.8,1.7,2),(.7,.9),80,"abc9ff"),((-2,-1,1),(2,1.8),20,"ffd6a2")]),
    "rain":("647994",.19,[((-1.6,.3,1.7),(1,.32),47,"79caff"),((1.9,1.5,1.3),(.9,.56),124,"ffb06d")]),
    "forest":("95b4c9",.40,[((-.8,1,1),(1.12,.61),50,"ffe4aa"),((.7,-.8,.35),(.86,1.6),13,"c4dafe")])
}

def sky(color="d2e0ed",power=.3):
    s=bpy.context.scene
    if not s.world:s.world=bpy.data.worlds.new("Sky")
    s.world.use_nodes=True
    b=s.world.node_tree.nodes.get("Background")
    b.inputs["Color"].default_value=(*linear(color),1)
    b.inputs["Strength"].default_value=power
    return b

def sun(direction=(-1,1,1), *, strength=2, color="ffe2b3", angle=.53):
    d=bpy.data.lights.new("Daylight","SUN")
    d.energy=strength
    d.color=linear(color)
    d.angle=math.radians(angle)
    o=bpy.data.objects.new("Daylight",d)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler=(-Vector(direction)).to_track_quat("-Z","Y").to_euler()
    return o

def rig(preset, *, center=(0,0,0), radius=1, yaw=0, strength=1):
    if radius<=0 or strength<0:raise ValueError("Check rig scale and strength")
    color,ambient,lamps=RIGS[preset]
    sky(color,ambient*strength)
    items=[]
    for i,(p,wh,watts,col) in enumerate(lamps):
        v=Vector(p)
        v.rotate(__import__("mathutils").Matrix.Rotation(math.radians(yaw),3,"Z"))
        items.append(panel(preset+str(i),Vector(center)+radius*v,center,tuple(j*radius for j in wh),
                           watts*radius**2*strength,linear(col)))
    return items

def move(item, eye, look, *, preset="spatial", end_eye=None, end_look=None, lens=None,
         stop=None, focus=None, end_focus=None, arc=0, shift=0, roll=0, easing="soft"):
    """Compose a shot, including markers, focus pulls and an optional orbital move in degrees."""
    start,end=item["in"],item["out"]-1
    a,b,ap=LENSES[preset]
    if lens is not None:
        a,b=lens if isinstance(lens,(tuple,list)) else (lens,lens)
    cam=shot(item["id"],start,eye,look,a,stop or ap,focus)
    cam.data.shift_y=shift
    cam.data.dof.aperture_blades=11
    cam.data.clip_start=.0003 if (Vector(eye)-Vector(look)).length<.7 else .01
    cam.data.clip_end=50000
    if arc and end_eye is not None:raise ValueError("Use an arc or a translated endpoint")
    if (end_eye is not None or end_look is not None or arc or end_focus is not None or a!=b or roll) and end>start:
        anchor=Vector(look)
        for f in range(start,end+1):
            u=(f-start)/(end-start)
            if easing=="soft":u=u*u*(3-2*u)
            target=anchor.lerp(Vector(end_look if end_look is not None else look),u)
            if arc:
                r=Vector(eye)-anchor
                r.rotate(__import__("mathutils").Matrix.Rotation(math.radians(arc*u),3,"Z"))
                pt=target+r
            else:
                pt=Vector(eye).lerp(Vector(end_eye if end_eye is not None else eye),u)
            d=focus
            if end_focus is not None:
                if not isinstance(focus,(int,float)):raise ValueError("Specify focus distances in metres")
                d=focus*(1-u)+end_focus*u
            camera_pose(cam,pt,target,frame=f,focus=d,mm=a*(1-u)+b*u)
            if roll:
                cam.rotation_euler.rotate_axis("Z",math.radians(roll*u))
                cam.keyframe_insert(data_path="rotation_euler",frame=f)
    return cam

def follow(o, positions, *, linear_move=False):
    """Place reusable local-space animation keys, optionally preserving constant speed."""
    for frame,p in positions: key(o,frame,at=p)
    if linear_move:
        for c in o.animation_data.action.fcurves:
            if c.data_path=="location":
                for k in c.keyframe_points:k.interpolation="LINEAR"
    return o
