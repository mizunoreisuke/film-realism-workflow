"""Metric tracks. Ball centres stay at radius even between shutter samples."""
import math
from math import sin,cos,tau,pi
def drop(z,t,e=.51):
    if z<=0 or t<0:return max(0,z)
    span=math.sqrt(2*z/9.81)
    if t<=span:return max(0,z-4.905*t*t)
    t-=span
    while span>.0003:
        span*=e
        if t<2*span:return max(0,4.905*t*(2*span-t))
        t-=2*span
    return 0

def phase(x,t):return max(0,min(1,(t-x['begin'])/(x['finish']-x['begin'])))
def pose(x,t,duration):
    u=phase(x,t)
    k=x['motion'];h=x['height']
    q=u*u*(3-2*u)
    if k in ('walk','orbit','fly','glide'):q=u
    if k=='roll':q=u if x['begin']==0 else u*(2-u)
    at,to=x['at'],x['to']
    p=[a+q*(b-a) for a,b in zip(at,to)]
    r=[0,0,0]
    if k in ('bounce','fall'):p[2]=to[2]+drop(at[2]-to[2],duration*(t-x['begin']),.61 if k=='bounce' else .12)
    if k=='roll':
        radius=h*(.32 if x['kind']=='cherry' else .5)
        r[1]=(p[0]-at[0])/radius
        p[2]+=radius
    if k=='fly':p[2]+=sin(u*tau)*h*.31
    if k=='glide' and x['kind']=='boat':r[0]=.047*sin(t*tau*1.5);r[1]=.028*sin(t*tau*1.8)
    if k=='walk' and to[0]<at[0]:r[2]=pi
    if k=='spin':r[2]=tau*min(4*duration,12)*(1.4*t-.4*t*t);r[0]=.06*sin(t*3*tau)
    if k=='turn' and x['kind'] not in ('windmill','watch'):r[2]=q*1.52-.39
    if k=='orbit':p[0]+=h*2*(1-cos(pi*u));p[1]-=h*2.3*sin(pi*u);r[2]=.85*q-.39
    return p,r
def schedule(a):
    for f in range(a.first,a.end+1):yield f,(f-a.first)/max(1,a.end-a.first)
def animate(a,x,o):
    import geometry
    from bridge import curves
    if x['motion']=='roll':
        for child in o.children:child.location.z-=.32 if x['kind']=='cherry' else .5
    if x['motion'] in ('still','grow','open','sway'):o.location=x['at'];return
    for f,t in schedule(a):
        p,r=pose(x,t,(a.end-a.first)/float(a.fps))
        geometry.key(o,f,at=p,rotation=r)
    for fc in curves(o):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
def biped(a,parent):
    import bpy,geometry
    rig=bpy.data.objects.new('Field suit',bpy.data.armatures.new('Metric biped'))
    geometry.place(rig,parent=parent)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for s,sign in [('L',-1),('R',1)]:
        for role,x,z,X,Z,y,base in [('thigh',0,.505,0,.274,.082,''),('shin',0,.274,0,.057,.082,'thigh'),('foot',0,.057,.108,.057,.082,'shin'),('arm',0,.76,0,.46,.156,'')]:
            b=rig.data.edit_bones.new(role+'.'+s);b.head=(x,y*sign,z);b.tail=(X,y*sign,Z)
            if base:b.parent=rig.data.edit_bones[base+'.'+s];b.use_connect=True
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig
def walk(a,x,rig,mapping):
    from mathutils import Matrix
    if x["motion"]!='walk':return
    poses=rig.pose.bones
    if not mapping or any(name not in poses for name in mapping.values()):raise ValueError("Check bone map")
    for f,t in schedule(a):
        travel=abs(x['to'][0]-x['at'][0])/x['height']
        v=phase(x,t)*travel/.74
        for s,shift in [('L',0),('R',.5)]:
            u=(v+shift)%1;swing=max(0,-sin(u*tau))
            thigh=-.4*cos(u*tau)-.23*swing;shin=.74*swing
            for role,angle in [('thigh',thigh),('shin',shin),('foot',-thigh-shin),('arm',-.78*thigh)]:
                key=role+'.'+s
                if key in mapping:
                    b=poses[mapping[key]]
                    basis=b.bone.matrix_local.to_3x3()
                    b.rotation_mode='QUATERNION'
                    b.rotation_quaternion=(basis.inverted() @ Matrix.Rotation(angle,3,'Y') @ basis).to_quaternion()
                    b.keyframe_insert(data_path='rotation_quaternion',frame=f)
def external(a,x,row):
    import bpy,geometry
    from mathutils import Vector
    root=geometry.group(x['id'])
    data=a.asset(row['file'],name='Imported',parent=root)
    bpy.context.view_layer.update()
    pts=[o.matrix_world @ Vector(p) for o in data.children_recursive if o.type=='MESH' for p in o.bound_box]
    if not pts:raise ValueError("No visible mesh in GLB")
    lo,hi=[[op(v[i] for v in pts) for i in range(3)] for op in [min,max]]
    if hi[2]-lo[2]<.00001:raise ValueError("GLB needs non-zero height")
    data.location=(-(hi[0]+lo[0])*.5,-(hi[1]+lo[1])*.5,-lo[2])
    root.scale=(x["height"]/(hi[2]-lo[2]),)*3
    if x['motion']=='walk':
        rig=next((o for o in data.children_recursive if o.type=='ARMATURE'),None)
        if rig is None:raise ValueError('Walking requires an armature')
        if row.get('bones'):walk(a,x,rig,row['bones'])
        elif not rig.animation_data or not rig.animation_data.action:raise ValueError("No bone map or walk animation")
    return root
