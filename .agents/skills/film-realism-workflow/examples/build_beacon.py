"""Independent two-shot example. Run from a factory-startup Blender background process.
Place in examples/ alongside the workflow's other examples. Uses no downloaded assets.
"""
import json
import sys
from math import sin, cos, pi, radians
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import film_studio as studio

if not bpy.app.background or bpy.data.filepath or "--" not in sys.argv:
    raise RuntimeError("Start Blender in background with --factory-startup and a new destination")
args=sys.argv[sys.argv.index("--")+1:]
if len(args) not in (1,2) or len(args)==2 and args[1]!="--smoke":
    raise RuntimeError("Expected -- NEW_DIRECTORY [--smoke]")
root=Path(args[0]).resolve()
root.mkdir(parents=True,exist_ok=False)
quick=len(args)==2
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name="Night watch"
s.render.engine="CYCLES"
s.unit_settings.system="METRIC"
s.render.fps=24
s.frame_start=1
s.frame_end=24 if quick else 72
switch=11 if quick else 31
s.render.resolution_x,s.render.resolution_y=(320,180) if quick else (1280,720)
s.render.resolution_percentage=100
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.35
s.cycles.samples=6 if quick else 384
s.cycles.max_bounces=9
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.012
s.cycles.use_denoising=False
s.view_settings.view_transform="AgX"
s.view_settings.look="AgX - Medium High Contrast"
s.world=bpy.data.worlds.new("Blue hour")
s.world.use_nodes=True
sky=s.world.node_tree.nodes.get("Background").inputs
sky["Color"].default_value=(.23,.33,.48,1)
sky["Strength"].default_value=.26
m={k:studio.material(k) for k in studio.STOCK}
m["ink"]=studio.material("ivory","Screen print",color=(.79,.72,.55),roughness=.53)
m["rim"]=studio.material("steel","Satin steel",roughness=.32)
m["desk"]=studio.material("rubber","Desk",color=(.027,.033,.037),scale=.54)
m["red"]=studio.material("blue_paint","Vermilion",color=(.56,.069,.025))
def finish(obj,name,mat,r=0):
    obj.name=name
    obj.data.materials.append(m[mat])
    if r:
        for f in obj.data.polygons:
            f.use_smooth=True
        studio.bevel(obj,r,14 if r>=.002 else 6)
    return obj
def box(name,loc,dims,mat,r=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object
    o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,mat,r)
def lathe(name,loc,r,h,mat,edge=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=studio.segments(max(22,r*16500)),radius=r,depth=h,location=loc)
    ob=bpy.context.object
    for f in ob.data.polygons:
        f.use_smooth=abs(f.normal.z)<.01
    return finish(ob,name,mat,edge)
def dome(name,loc,r,flat,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=112,ring_count=56,radius=r,location=loc)
    ob=bpy.context.object
    ob.scale.z=flat
    for f in ob.data.polygons:
        f.use_smooth=True
    return finish(ob,name,mat)
def label(name,x,y,z,mm,mat="ink"):
    data=bpy.data.curves.new(name,"FONT")
    data.body=name
    data.align_x="CENTER"
    data.align_y="CENTER"
    data.size=mm*.001
    data.space_character=1.13
    data.extrude=.000028
    ob=bpy.data.objects.new(name,data)
    s.collection.objects.link(ob)
    ob.location=(x,y,z)
    return finish(ob,name,mat)
def line(name,x,y,z,theta,r,length,width,mat):
    o=box(name,(x+sin(theta)*r,y+cos(theta)*r,z),(width,length,.00010),mat,.000032)
    o.rotation_euler.z=-theta
    return o
def socket(x,y,ang):
    lathe("Recess washer",(x,y,.05020),.0053,.0008,"oxide",.00027)
    lathe("Fastener",(x,y,.05094),.00395,.00162,"steel",.00048)
    trench=box("Slot",(x,y,.05175),(.0059,.00082,.00009),"oxide",.00003)
    trench.rotation_euler.z=ang

box("Desk",(0,0,-.041),(3,3,.08),"desk",.004)
box("Vibration isolator",(0,0,.003),(.271,.159,.008),"rubber",.0038)
box("Enamel case",(0,0,.0245),(.314,.197,.044),"ivory",.0095)
box("Panel gasket",(0,0,.0466),(.293,.175,.0027),"rubber",.0012)
box("Steel backing",(0,0,.048),(.290,.172,.0022),"rim",.00095)
box("Painted front",(0,0,.04915),(.289,.171,.0013),"blue_paint",.0006)
face=.04988
for i,x in enumerate((-.134,.134)):
    for j,y in enumerate((-.075,.075)):
        socket(x,y,.58+i*.42+j*1.05)
x,y=-.059,-.001
for r,z,h,mat in [(.039,.0506,.0016,"oxide"),(.036,.052,.002,"steel"),(.034,.0534,.0012,"brass"),
                   (.0328,.0541,.001,"rubber"),(.030,.056,.003,"oxide")]:
    lathe("Bearing",(x,y,z),r,h,mat,.00032)
for n in range(41):
    a=radians(-120+6*n)
    major=n%5==0
    line("Calibrated tick",x,y,face,a,.045,.006 if major else .0028,.00105 if major else .00049,"ink")
    if major:
        label(str(n//5),x+sin(a)*.055,y+cos(a)*.055,face,6.5)
label("CHANNEL",x,-.057,face,5.3)
dial=bpy.data.objects.new("Motor axis",None)
s.collection.objects.link(dial)
dial.location=(x,y,.057)
def attach(obj):
    obj.parent=dial
    return obj
attach(lathe("Knurled rim",(0,0,.011),.029,.022,"oxide",.0014))
for j in range(76):
    a=j*(2*pi/76)
    o=attach(box("Grip",(sin(a)*.029,cos(a)*.029,.011),(.00125,.00134,.0182),"oxide",.00045))
    o.rotation_euler.z=-a
attach(lathe("Chamfer",(0,0,.022),.026,.0022,"steel",.0007))
attach(lathe("Insert",(0,0,.023),.024,.002,"rubber",.00084))
attach(box("Pointer",(0,.0153,.02413),(.00245,.016,.00032),"ink",.00014))
attach(lathe("Bearing cover",(0,0,.0244),.0042,.0016,"brass",.0005))
for t,angle in [(0,60),(.15,60),(.54,-63),(.59,-59),(.65,-60),(1,-60)]:
    dial.rotation_euler.z=radians(angle)
    dial.keyframe_insert(data_path="rotation_euler",frame=round(1+t*(s.frame_end-1)))

x,y=.066,.009
for radius,z,h,mat in [(.031,.0508,.002,"oxide"),(.028,.0524,.002,"brass"),(.0264,.055,.004,"steel"),
                        (.025,.057,.003,"oxide"),(.0228,.058,.003,"brass"),(.0207,.059,.002,"rubber")]:
    lathe("Lamp bezel",(x,y,z),radius,h,mat,min(.0007,h*.3))
dome("Amber lens",(x,y,.0594),.019,.63,"amber")
label("LINK",x,-.035,face,7)
label("COASTAL   RADIO",x,.064,face,6)
label("RX   /   08",x,.052,face,3.9)
for i in range(6):
    box("Louvre",(x-.031+.0125*i,-.060,.0502),(.0061,.013,.001),"oxide",.00047)
for i in range(2):
    box("Separator",(.009+i*.004,0,face),(.00048,.128,.00008),"ink",.00003)
m["emitter"]=studio.material("ceramic","Diffuser",color=(.18,.04,.004))
lit=m["emitter"].node_tree.nodes.get("Principled BSDF").inputs
lit["Emission Color"].default_value=(1,.185,.018,1)
lathe("Diffuser",(x,y,.061),.0178,.002,"emitter",.00048)
for t,power in [(0,0),(.64,0),(.70,7),(.81,3),(.91,5),(1,5)]:
    lit["Emission Strength"].default_value=power
    lit["Emission Strength"].keyframe_insert(data_path="default_value",frame=round(1+t*(s.frame_end-1)))

studio.panel("Window",(-.27,-.25,.45),(0,0,.02),(.43,.32),3.1,(1,.84,.67))
studio.panel("Horizon",(.16,.38,.25),(.04,0,.03),(.49,.042),3.4,(.48,.69,1))
studio.panel("Port edge",(-.55,.14,.1),(-.05,0,.03),(.08,.31),2.5,(1,.58,.31))
studio.panel("Return",(.45,-.27,.16),(0,0,0),(.07,.24),.85,(.71,.82,1))
target=(-.059,.006,.069)
for name,start,end,loc,dest,look,lens,fstop in [
    ("01 | Seek",1,switch-1,(-.151,-.169,.279),(-.113,-.180,.273),target,74,10),
    ("02 | Reply",switch,s.frame_end,(.109,-.399,.585),(.080,-.389,.568),(.002,-.012,.028),49,11)]:
    cam=studio.shot(name,start,loc,look,lens,fstop)
    studio.camera_pose(cam,loc,look,frame=start)
    studio.camera_pose(cam,dest,look,frame=end)
s.frame_set(1)
spec=dict(schema=1,title="Night watch",story="An unattended receiver seeks the last station. The amber link light answers.",
          target="film",size=f"{s.render.resolution_x}x{s.render.resolution_y}",fps="24",first=1,frames=s.frame_end,
          modules=["industrial"],audio="silent",shots=[
              {"id":"S010","in":1,"out":switch,"action":"A motor turns the selector.","camera":"74 mm slider","end":"Moving",
               "test":"Finger grooves remain attached. The pointer moves toward channel six."},
              {"id":"S020","in":switch,"out":s.frame_end+1,"action":"Selector settles, then the beacon wakes.",
               "camera":"49 mm reveal","end":"Lamp lit","test":"The lamp glows only after the selector settles."}])
studio.write(root/"project.json",spec)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/"receiver.blend"),compress=True)
