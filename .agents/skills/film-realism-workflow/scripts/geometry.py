"""Parametric, metre-scale meshes. Author a shape once and instance its mesh as needed."""
import math
from math import sin, cos, pi, tau
from mathutils import Vector, Matrix
import bpy
from film_studio import segments, bevel

def place(o, xyz=(0,0,0), mat=None, parent=None):
    if o.name not in bpy.context.scene.objects:
        bpy.context.scene.collection.objects.link(o)
    o.parent=parent
    o.location=xyz
    if mat is not None: o.data.materials.append(mat)
    return o

def group(name, at=(0,0,0), parent=None):
    return place(bpy.data.objects.new(name,None),at,None,parent)

def surface(name, verts, faces, at=(0,0,0), mat=None, parent=None, smooth=True):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    if mesh.validate(verbose=False): raise ValueError("Invalid mesh "+name)
    mesh.update()
    if smooth: mesh.polygons.foreach_set("use_smooth",[True]*len(mesh.polygons))
    return place(bpy.data.objects.new(name,mesh),at,mat,parent)

def box(name, at, size, mat, edge=0, parent=None, steps=None):
    if min(size)<=0 or edge<0 or 2*edge>=min(size): raise ValueError("Invalid solid or fillet "+name)
    x,y,z=(k/2 for k in size)
    v=[(a*x,b*y,c*z) for c in (-1,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
    o=surface(name,v,f,at,mat,parent,bool(edge))
    if edge: bevel(o,edge,steps or (12 if edge>=.002 else 6))
    return o

def lathe(name,at,profile,mat,*,pixels=300,steps=None,closed=False,parent=None,smooth=True):
    """Revolve (radius,z) from bottom to top. Use a closed profile for hollow shoulders."""
    n=steps or segments(pixels)
    if n<3 or n>8192 or len(profile)<2 or min(r for r,z in profile)<0: raise ValueError("Bad profile")
    verts=[]
    rows=[]
    for r,z in profile:
        rows.append(list(range(len(verts),len(verts)+(n if r else 1))))
        verts.extend([(r*cos(tau*i/n),r*sin(tau*i/n),z) for i in range(n if r else 1)])
    faces=[]
    for a,b in zip(rows,rows[1:]+(rows[:1] if closed else [])):
        if len(a)==len(b)==1: continue
        for i in range(n):
            j=(i+1)%n
            if len(a)==1: faces.append((a[0],b[j],b[i]))
            elif len(b)==1: faces.append((a[i],a[j],b[0]))
            else: faces.append((a[i],a[j],b[j],b[i]))
    return surface(name,verts,faces,at,mat,parent,smooth)

def disc(name,at,radius,height,mat,edge=0,*,pixels=300,parent=None):
    if not 0<=edge<min(radius,height*.5): raise ValueError("Check radius, height, edge")
    r,h=radius,height*.5
    if edge:
        e=edge
        q=max(4,min(24,math.ceil(segments(max(1,pixels*e/r))/4)))
        profile=[(0,-h),((r-e)*.96,-h)]
        profile.extend([(r-e+e*cos(a),-h+e+e*sin(a)) for a in [-pi/2+j*pi/(2*q) for j in range(q+1)]])
        profile.extend([(r-e+e*cos(a),h-e+e*sin(a)) for a in [j*pi/(2*q) for j in range(q+1)]])
        profile.extend([((r-e)*.96,h),(0,h)])
    else: profile=[(0,-h),(r,-h),(r,h),(0,h)]
    return lathe(name,at,profile,mat,pixels=pixels,parent=parent,smooth=bool(edge))

def ellipsoid(name,at,radii,mat,*,pixels=120,parent=None):
    rx,ry,rz=radii
    if min(radii)<=0:raise ValueError("Need three positive radii")
    n=segments(pixels)
    prof=[(0,-rz)]+[(rx*sin(pi*i/(n//2)),-rz*cos(pi*i/(n//2))) for i in range(1,n//2)]+[(0,rz)]
    o=lathe(name,at,prof,mat,steps=n,parent=parent)
    o.data.transform(Matrix.Diagonal((1,ry/rx,1,1)))
    o.data.update()
    return o

def tube(name, points, radius, mat, *, parent=None, pixels=25, caps=True):
    """Sweep through local 3D samples using parallel transport. Radius may taper per sample."""
    pts=[Vector(x) for x in points]
    if len(pts)<2: raise ValueError("Sweep needs a path")
    rs=[radius]*len(pts) if isinstance(radius,(int,float)) else radius
    if len(rs)!=len(pts) or min(rs)<=0: raise ValueError("Check tube radii")
    n=segments(pixels)
    verts=[]
    faces=[]
    last=None
    for j,p in enumerate(pts):
        v=pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]
        if v.length<1e-7 or (j and (p-pts[j-1]).length<1e-7): raise ValueError("Duplicate point or reversing tangent")
        t=v.normalized()
        a=t.orthogonal().normalized() if last is None else last.rotation_difference(t)@a
        a=(a-a.dot(t)*t).normalized()
        b=t.cross(a)
        last=t
        start=len(verts)
        for i in range(n):
            ang=tau*i/n
            verts.append(tuple(p+rs[j]*(cos(ang)*a+sin(ang)*b)))
            if j:
                x=start+i
                y=start+(i+1)%n
                faces.append((x-n,y-n,y,x))
    if caps: faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    o=surface(name,verts,faces,mat=mat,parent=parent)
    if caps:
        for f in list(o.data.polygons)[-2:]: f.use_smooth=False
    return o

def grid(name,at,size,steps,mat,fn,parent=None):
    """Rectangular UV mesh, fn(u,v) returns height or an (x,y,z) point, u/v in [0,1]."""
    nx,ny=steps
    if not(1<=nx and 1<=ny and nx*ny<=4000000): raise ValueError("Invalid grid")
    verts=[]
    uv=[]
    faces=[]
    for j in range(ny+1):
        for i in range(nx+1):
            u,v=i/nx,j/ny
            uv.append((u,v))
            xyz=fn(u,v)
            verts.append(((u-.5)*size[0],(v-.5)*size[1],xyz) if isinstance(xyz,(float,int)) else xyz)
            q=j*(nx+1)+i
            if i and j: faces.append((q-nx-2,q-nx-1,q,q-1))
    o=surface(name,verts,faces,at,mat,parent)
    layer=o.data.uv_layers.new()
    layer.data.foreach_set("uv",[c for loop in o.data.loops for c in uv[loop.vertex_index]])
    return o

def leaf(name,at,length,width,mat,*,curl=.14,camber=.12,thickness=.00015,parent=None):
    def pos(u,v):
        w=width*.5*(.012+sin(pi*u)**.76)*((v-.5)*2)
        return length*u,w,length*curl*sin(pi*u)-abs(w)*camber+.03*w*sin(7*u)
    o=grid(name,at,(length,width),(54,14),mat,pos,parent)
    if thickness>0:
        mod=o.modifiers.new("Leaf thickness","SOLIDIFY")
        mod.thickness=thickness
    return o

def instance(source,name,at,*,parent=None,rotation=(0,0,0),scale=(1,1,1)):
    o=source.copy()
    o.name=name
    o.animation_data_clear()
    if "fr_id" in o: del o["fr_id"]
    place(o,at,parent=parent)
    o.rotation_euler=rotation
    o.scale=scale
    return o

def key(o,frame,*,at=None,rotation=None,scale=None):
    for attr,value in [("location",at),("rotation_euler",rotation),("scale",scale)]:
        if value is not None:
            setattr(o,attr,value)
            o.keyframe_insert(data_path=attr,frame=frame)
    return o

def asset(path, *, name, at=(0,0,0), parent=None):
    """Import an authorised GLB with embedded textures. Keep hierarchy and any armature."""
    from pathlib import Path
    path=Path(path).resolve(strict=True)
    if path.suffix.lower()!=".glb": raise ValueError("Expected a local GLB")
    import json,struct
    with path.open("rb") as src:
        magic,version,total,length,kind=struct.unpack("<4sIII4s",src.read(20))
        if (magic,version,kind)!=(b"glTF",2,b"JSON") or total!=path.stat().st_size or length>total-20:
            raise ValueError("Broken GLB header")
        data=json.loads(src.read(length))
        for item in data.get("buffers",[])+data.get("images",[]):
            if "uri" in item and not item["uri"].startswith("data:"):
                raise ValueError("Embed all resources in the GLB")
    root=group(name,at,parent)
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported=set(bpy.data.objects)-before
    if not imported: raise ValueError("Empty GLB")
    for o in imported:
        if o.parent not in imported: o.parent=root
    for im in bpy.data.images:
        if im.source=="FILE" and not im.packed_file and im.filepath: im.pack()
    return root
