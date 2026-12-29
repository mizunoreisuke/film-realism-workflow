"""Generate the original optics test scene with Blender 4.3.2, in background only."""
import sys
from math import pi, sin, cos, radians
from pathlib import Path
import bpy
from mathutils import Vector

if not bpy.app.background or "--" not in sys.argv:
    raise RuntimeError("Use a separate Blender background process, see docs/TOOLS.md")
dest = Path(sys.argv[sys.argv.index("--") + 1]).absolute()
if dest.exists() or dest.suffix != ".blend" or bpy.data.filepath:
    raise RuntimeError("Start from factory defaults, choose a new .blend filename")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Optics"
scene.render.engine = "CYCLES"
scene.unit_settings.system = "METRIC"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.frame_start, scene.frame_end, scene.render.fps = 1, 96, 24
scene.render.image_settings.file_format = "PNG"
scene.render.use_stamp = False
scene.render.use_stamp_filename = False
scene.render.filepath = "//preview/frame_"
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = .5
scene.cycles.samples = 96
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = .015
scene.cycles.max_bounces = 10
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.12,.16,.22,1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .22

def group(name):
    g=bpy.data.collections.new(name)
    scene.collection.children.link(g)
    return g

def link(obj):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    current.objects.link(obj)
    return obj

def mat(name,color,metal=0,rough=.4,grain=0,coat=0,transmit=0,glow=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tree=m.node_tree
    surf=tree.nodes.get("Principled BSDF")
    k=surf.inputs
    k["Base Color"].default_value=(*color,1)
    k["Metallic"].default_value=metal
    k["Roughness"].default_value=rough
    k["Coat Weight"].default_value=coat
    k["Coat Roughness"].default_value=.14
    k["Transmission Weight"].default_value=transmit
    k["IOR"].default_value=1.48
    k["Emission Color"].default_value=(*color,1)
    k["Emission Strength"].default_value=glow
    m.diffuse_color=(*color,1)
    if grain:
        coord=tree.nodes.new("ShaderNodeTexCoord")
        coord.location=(-1000,260)
        for slot,scale in enumerate((19,1360)):
            noise=tree.nodes.new("ShaderNodeTexNoise")
            noise.location=(-740,340-440*slot)
            noise.inputs["Scale"].default_value=scale
            noise.inputs["Detail"].default_value=2
            tree.links.new(coord.outputs["Object"],noise.inputs["Vector"])
            if slot==0:
                mix=tree.nodes.new("ShaderNodeMapRange")
                mix.location=(-430,300)
                mix.inputs["To Min"].default_value=max(.02,rough-grain)
                mix.inputs["To Max"].default_value=min(1,rough+grain)
                tree.links.new(noise.outputs["Fac"],mix.inputs["Value"])
                tree.links.new(mix.outputs["Result"],k["Roughness"])
            else:
                bump=tree.nodes.new("ShaderNodeBump")
                bump.location=(-405,-230)
                bump.inputs["Strength"].default_value=.13
                bump.inputs["Distance"].default_value=.00009
                tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
                tree.links.new(bump.outputs["Normal"],k["Normal"])
    return m

paint=mat("01 Porcelain powder coat",(.61,.60,.51),rough=.38,grain=.12,coat=.17)
body=mat("02 Anodized graphite",(.058,.074,.09),.78,.31,.11)
seal=mat("03 Elastomer",(.009,.012,.014),0,.59,.12)
nickel=mat("04 Satin nickel",(.47,.52,.55),.94,.25,.10)
copper=mat("05 Bronze trim",(.60,.265,.075),.85,.29,.08)
safety=mat("06 Amber enamel",(.79,.16,.019),0,.32,.08,.2)
glass=mat("07 Optical glass",(.74,.92,.97),0,.045,transmit=1)
blue=mat("08 Coated internal element",(.018,.092,.16),.65,.17,coat=.44)
black=mat("09 Absorber",(.001,.003,.006),0,.48)
status=mat("10 Indicator",(.03,.78,.50),rough=.24,glow=3.3)
floor=mat("11 Milled desk",(.058,.073,.081),.48,.43,.15)
wall=mat("12 Sound panels",(.043,.065,.084),.25,.54,.12)
strip=mat("13 Back strip",(.42,.77,1),glow=3.7)
warm=mat("14 Practical",(.85,.30,.060),glow=3.1)
Y=(pi/2,0,0)
X=(0,pi/2,0)
Z=(0,0,0)
root=None

def finish(obj,name,material,bev=0,weight=True):
    link(obj)
    obj.name=name
    obj.data.materials.append(material)
    if root is not None:
        obj.parent=root
    if bev:
        mod=obj.modifiers.new("Machined edge","BEVEL")
        mod.width=bev
        mod.segments=5
        mod.harden_normals=True
    if weight:
        obj.modifiers.new("Normals","WEIGHTED_NORMAL")
    return obj

def box(name,xyz,dims,m,b=.002):
    bpy.ops.mesh.primitive_cube_add(size=1,location=xyz)
    obj=bpy.context.object
    obj.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(obj,name,m,b)

def cylinder(name,xyz,r,depth,m,rot=Z,b=.001,n=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r,depth=depth,location=xyz,rotation=rot)
    obj=bpy.context.object
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices)==4
    return finish(obj,name,m,b)

def optic(name,y,r,d,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=48,radius=1,location=(0,y,.355))
    obj=bpy.context.object
    obj.scale=(r,d,r)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for p in obj.data.polygons:
        p.use_smooth=True
    return finish(obj,name,m,weight=False)

def ring(name,y,outer,inner,depth,m,b=.0007):
    n=128
    v=[]; f=[]
    for i in range(n):
        a=i*2*pi/n
        for r,t in [(outer,depth/2),(outer,-depth/2),(inner,-depth/2),(inner,depth/2)]:
            v.append((cos(a)*r,y+t,.355+sin(a)*r))
    for i in range(n):
        for j in range(4):
            p=i*4+j
            q=4*i+(j+1)%4
            f.append((p,(p+4)%(4*n),(q+4)%(4*n),q))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],f)
    mesh.update()
    for i,face in enumerate(mesh.polygons):
        face.use_smooth=i%2==0
    obj=bpy.data.objects.new(name,mesh)
    return finish(obj,name,m,b)

current=group("01  Bearing")
for z,r,d,m in [(.008,.209,.016,seal),(.028,.215,.03,body),(.047,.204,.008,nickel),
                (.058,.199,.016,body),(.078,.168,.032,seal),(.09,.17,.012,copper),(.121,.156,.05,body)]:
    cylinder("Bearing",(0,0,z),r,d,m,b=.002)
for i in range(8):
    a=2*pi*i/8
    cylinder("Base bolt",(.185*cos(a),.185*sin(a),.067),.007,.005,nickel,n=6)
current=group("02  Yaw head")
root=bpy.data.objects.new("YAW  |  4 s at 24 fps",None)
current.objects.link(root)
root.empty_display_size=.1
for frame,angle in [(1,-13),(13,-13),(56,20),(78,16),(96,16)]:
    root.rotation_euler.z=radians(angle)
    root.keyframe_insert(data_path="rotation_euler",index=2,frame=frame)
box("Inner spine",(0,.025,.338),(.492,.296,.377),body,.064)
box("Rear housing",(0,.166,.35),(.51,.136,.389),paint,.046)
box("Dust seal",(0,.082,.35),(.522,.06,.40),seal,.029)
box("Face shell",(0,-.032,.35),(.55,.215,.422),paint,.049)
box("Base mount",(0,0,.157),(.35,.24,.064),body,.025)
for sign in (-1,1):
    x=.273*sign
    box("Side vent",(x,-.018,.345),(.012,.134,.202),body,.006)
    for i in range(9):
        box("Radiator fin",(x+sign*.006,-.018,.268+i*.019),(.012,.112,.008),nickel,.002)
    box("Inspection mark",(x,-.018,.482),(.006,.105,.021),safety,.002)
    for z in [.215,.495]:
        xi=.211*sign
        cylinder("Socket",(xi,-.140,z),.014,.004,body,Y)
        cylinder("Fastener",(xi,-.142,z),.010,.004,nickel,Y)
        cylinder("Hex",(xi,-.145,z),.0048,.002,seal,Y,.0002,6)
box("Indicator mask",(-.211,-.140,.356),(.026,.006,.092),body,.003)
for i in range(4):
    box("Power level",(-.211,-.144,.331+.017*i),(.011,.003,.008),status if i<3 else seal,.001)
for i in range(3):
    box("Index",(.21,-.141,.302+.016*i),(.031 if i==0 else .018,.004,.006),safety if i==0 else body,.001)

current=group("03  Optical assembly")
cylinder("Camera block",(0,-.153,.355),.177,.038,seal,Y,.004,128)
ring("Nickel flange",-.173,.174,.142,.016,nickel,.002)
ring("Barrel",-.2,.152,.115,.067,body,.003)
for i in range(10):
    a=i*pi/5
    cylinder("Retainer",(.163*cos(a),-.182,.355+.163*sin(a)),.005,.004,body,Y,.0007,6)
for i in range(7):
    ring("Grip",-.187-.0057*i,.154,.149,.0028,seal)
ring("Orange trim",-.229,.155,.15,.006,safety)
ring("Lock ring",-.239,.153,.128,.012,body)
ring("Bronze collar",-.246,.15,.138,.003,copper)
ring("Front lip",-.248,.14,.122,.008,body)
for i in range(36):
    a=i*pi/18
    r=.131
    obj=box("Scale",(r*cos(a),-.252,.355+r*sin(a)),(.008 if i%3==0 else .004,.001,.0015),nickel,.0003)
    obj.rotation_euler.y=-a
cylinder("Cavity",(0,-.179,.355),.121,.009,black,Y)
for i in range(6):
    ring("Baffle",-.186-i*.005,.119,.064+i*.009,.0042,body,.0005)
ring("Iris trim",-.191,.061,.056,.006,copper)
cylinder("Aperture",(0,-.192,.355),.048,.006,black,Y)
optic("Inner lens",-.197,.057,.012,blue)
cylinder("Stop",(0,-.211,.355),.035,.002,black,Y)
ring("Inner rim",-.212,.036,.034,.001,blue,.0002)
optic("Front element",-.230,.124,.014,glass)

root=None
current=group("04  Set")
box("Desk",(0,0,-.052),(6,6,.103),floor,.01)
for idx in range(-6,7):
    x=idx*.405
    box("Panel",(x,1.2,.75),(.40,.1,2.4),wall,.016)
    if idx%3==0:
        box("Lighting rail",(x+.038,1.139,.88),(.038,.024,1.65),strip if idx<1 else warm,.009)
    for y in [-.39,.405]:
        box("Desk channel",(x,y,.0001),(.399,.004,.0018),seal,.0004)
    box("Desk joint",(x-.2,.005,.0002),(.003,.78,.0018),seal,.0004)

def point(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

current=group("05  Lighting and camera")
def area(name,loc,aim,watts,width,height,rgb):
    data=bpy.data.lights.new(name,"AREA")
    data.energy=watts
    data.shape="RECTANGLE"
    data.size=width
    data.size_y=height
    data.color=rgb
    obj=bpy.data.objects.new(name,data)
    current.objects.link(obj)
    obj.location=loc
    point(obj,aim)
    return obj
aim=(0,-.025,.288)
area("01 Window",(-.66,-.73,1.24),aim,30,.95,.58,(1,.87,.72))
area("02 Edge",(.39,.68,.87),aim,28,.64,.11,(.48,.73,1))
area("03 Fill",(.91,-.83,.42),aim,4,.31,.79,(.64,.84,1))
area("04 Warm edge",(-.75,.34,.49),aim,9,.07,.76,(1,.41,.13))
area("05 Strip reflection",(-.18,-1.0,.58),aim,2,.47,.031,(.81,.97,1))
for i in range(3):
    area("06 Low window",(-.92,-.98,.081+.10*i),(0,-.2,.36),1.1,.43,.060,(1,.88,.63))
area("07 Door light",(-.23,-.98,.37),(0,-.2,.34),1.9,.048,.32,(.54,.86,1))
cam=bpy.data.objects.new("CAM Optics",bpy.data.cameras.new("Studio lens"))
current.objects.link(cam)
cam.location=(.74,-1.67,.72)
point(cam,aim)
cam.data.lens=49
cam.data.dof.use_dof=True
cam.data.dof.focus_distance=(cam.location-Vector((0,-.175,.355))).length
cam.data.dof.aperture_fstop=8.0
cam.data.dof.aperture_blades=9
scene.camera=cam
for f,title in [(1,"REST"),(13,"BEGIN"),(34,"REFLECTION"),(56,"SETTLE"),(78,"STOP")]:
    scene.timeline_markers.new(title,frame=f)
scene.frame_set(18)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"
            area.spaces.active.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
