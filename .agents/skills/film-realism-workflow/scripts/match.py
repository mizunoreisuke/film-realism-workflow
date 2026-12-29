"""Continuity checks use deterministic identity hashes, timeline state and actual Blender transforms."""
import hashlib
import json
import math
from array import array

def stable(v):
    if v is None or isinstance(v,(str,int,bool)): return v
    if isinstance(v,float): return round(v,6)
    if isinstance(v,dict):return {k:stable(x) for k,x in v.items()}
    try:return [stable(x) for x in v]
    except TypeError:return getattr(v,"name",str(v))

def digest(data):
    return hashlib.sha256(json.dumps(stable(data),sort_keys=True,ensure_ascii=False,
                        allow_nan=False,separators=(',',':')).encode()).hexdigest()

def signature(root):
    """Rest meshes and their linked materials. Pose, shot exposure and lighting can vary."""
    from pathlib import Path
    import bpy
    mat_cache={}
    def mat_id(m):
        if not m:return None
        if m in mat_cache:return mat_cache[m]
        if not m.use_nodes: return digest(m.diffuse_color)
        n=m.node_tree
        nodes=[]
        for item in n.nodes:
            image=getattr(item,'image',None)
            img=None
            if image:
                if image.packed_file: img=hashlib.sha256(image.packed_file.data).hexdigest()
                elif image.filepath:
                    path=Path(bpy.path.abspath(image.filepath))
                    if path.is_file():img=hashlib.sha256(path.read_bytes()).hexdigest()
            slots=[(i.identifier,stable(i.default_value)) for i in item.inputs
                   if not i.is_linked and hasattr(i,"default_value")]
            nodes.append((item.name,item.bl_idname,getattr(item,"operation",""),slots,img))
        links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in n.links)
        mat_cache[m]=digest([nodes,links])
        return mat_cache[m]
    desc=[]
    for obj in sorted([root,*root.children_recursive],key=lambda x:x.name):
        mesh=None
        if obj.type=="MESH":
            me=obj.data
            coords=array('f',[0])*(3*len(me.vertices))
            me.vertices.foreach_get("co",coords)
            indices=array('i',[0])*len(me.loops)
            me.loops.foreach_get("vertex_index",indices)
            faces=array('i',[0])*len(me.polygons)
            me.polygons.foreach_get("material_index",faces)
            mesh=hashlib.sha256(coords.tobytes()+indices.tobytes()+faces.tobytes()).hexdigest()
            uv=hashlib.sha256()
            for layer in me.uv_layers:
                values=array("f",[0.])*(2*len(layer.data))
                layer.data.foreach_get("uv",values)
                uv.update(values.tobytes())
            mesh=digest([mesh,uv.hexdigest()])
        if obj.type=="ARMATURE":mesh=digest([(b.name,b.parent.name if b.parent else "",stable(b.matrix_local)) for b in obj.data.bones])
        mods=[(q.type,getattr(q,"width",0),getattr(q,"segments",0),getattr(q,"thickness",0)) for q in obj.modifiers]
        desc.append([obj.name,obj.parent.name if obj.parent else None,obj.type,mesh,
                     [mat_id(x.material) for x in obj.material_slots],mods,getattr(obj.data,"body","")])
    return digest(desc)

def parts(root):
    table={}
    for o in (root,*root.children_recursive):
        if o!=root:table[o.name]=dict(parent=o.parent.name,hidden=o.hide_render,matrix=stable([v for row in o.matrix_local for v in row]))
        if o.type=='ARMATURE' and o.pose:
            for b in o.pose.bones:
                table[o.name+'::'+b.name]=dict(parent=b.parent.name if b.parent else '',hidden=False,matrix=stable([v for row in b.matrix for v in row]))
        if o.type=='MESH' and o.data.shape_keys:
            for b in o.data.shape_keys.key_blocks:table[o.name+'::'+b.name]=dict(parent=o.name,hidden=False,matrix=[b.value])
    return table

def part_issues(key,old,new,tol,permitted=()):
    problems=[]
    for name in sorted(set(old)|set(new)):
        if name in permitted:continue
        a,b=old.get(name),new.get(name)
        if not a or not b or a['parent']!=b['parent'] or a['hidden']!=b['hidden'] or math.dist(a['matrix'],b['matrix'])>tol:
            problems.append(key+'/'+name+': relative pose jump')
    return problems

def compare(previous,current):
    """Return breaking changes. Actors may explicitly leave, change costume or skip time."""
    failures=[]
    for key,old in previous.get("cast",{}).items():
        if key not in current["cast"]:
            if key not in current.get("exits",{}):failures.append(key+": actor missing")
            continue
        new=current["cast"][key]
        if not new.get("change") and (old["fingerprint"]!=new["fingerprint"] or old["traits"]!=new["traits"]):
            failures.append(key+": identity changed")
        if not new.get("jump"):
            if old["end"]["state"]!=new["start"]["state"]: failures.append(key+": state jump")
            if old["end"].get("hidden")!=new["start"].get("hidden"):failures.append(key+": visibility jump")
            if 'parts' in old['end'] and not new.get('change'):
                failures+=part_issues(key,old['end']['parts'],new['start'].get('parts',{}),new['tolerance'],new.get('release',{}))
            for field in ["location","scale","direction"]:
                if math.dist(old["end"][field],new["start"][field])>new["tolerance"]:
                    failures.append(key+": boundary "+field+" jump")
    return failures

def pose(o):
    m=o.matrix_world
    return dict(location=stable(m.translation),scale=stable(m.to_scale()),
        direction=stable(m.to_quaternion().to_matrix().col[1])+stable(m.to_quaternion().to_matrix().col[2]),
        hidden=bool(o.hide_render))

class Registry:
    def __init__(self,spec):
        self.spec=spec
        self.cast={}
        self.limits=[]
        self.contacts=[]
        self.exits={}
    def keep(self,key,obj,*,traits=None,initial="present",final="present",change="",jump="",tolerance=.001,release=None,rigid=False):
        if release and (not isinstance(release,dict) or not all(release.values())):raise ValueError("Document released joints")
        if not key or key in self.cast or any(v[0]==obj for v in self.cast.values()):
            raise ValueError("Repeated identity "+key)
        self.cast[key]=(obj,dict(name=obj.name,traits=traits or {},initial=initial,final=final,
                                 change=change,jump=jump,tolerance=tolerance,release=release or {},rigid=rigid))
        obj["fr_id"]=key
        return obj
    def leave(self,key,reason):
        if not reason:raise ValueError("Explain departure")
        self.exits[key]=reason
    def travel(self,key,*,step,rotation=180,frames=None):
        """Maximum center travel in metres and maximum angular change in degrees per frame."""
        self.limits.append((key,step,rotation,frames))
    def touch(self,left,right,start,stop,*,distance=.001):
        """left/right are objects or local marker empties. Range is half open."""
        self.contacts.append((left,right,start,stop,distance))
    def scan(self,s,previous=None):
        if not self.cast:raise ValueError("Register the lead character, object or location via keep()")
        lo=self.spec["first"]
        hi=lo+self.spec["frames"]
        s.frame_set(lo)
        marks={m.frame:m.camera.name for m in s.timeline_markers if m.camera}
        blocks=self.spec["shots"]
        if marks!={x["in"]:x["id"] for x in blocks}:
            raise ValueError("Every shot requires exactly one matching camera marker and object name")
        cuts=sorted(marks)
        boundaries=set(cuts+[x-1 for x in cuts[1:]]+[hi-1])
        report=dict(schema=1,cast={},cuts={},contacts=[],travel=[],exits=self.exits,issues=[])
        for k,(o,c) in self.cast.items():
            report["cast"][k]=dict(**c,fingerprint=signature(o),start=dict(**pose(o),parts=parts(o),state=c["initial"]))
        for a,b,i,j,e in self.contacts:
            if not lo<=i<j<=hi or e<0: raise ValueError("Invalid contact window")
            report["contacts"].append(dict(pair=[a.name,b.name],frames=[i,j],limit=e,worst=0,at=i))
        for k,d,ang,window in self.limits:
            i,j=window or (lo,hi)
            if k not in self.cast or not lo<=i<j<=hi:raise ValueError("Unknown actor or bad window")
            report["travel"].append(dict(id=k,frames=[i,j],limit=d,angle_limit=ang,worst=0,max_angle=0))
        old={}
        for f in (range(lo,hi) if self.contacts or self.limits or any(c["rigid"] for o,c in self.cast.values()) else sorted(boundaries)):
            s.frame_set(f)
            for k,(o,c) in self.cast.items():
                if c['rigid']:
                    issues=part_issues(k,report['cast'][k]['start']['parts'],parts(o),c['tolerance'],c['release'])
                    if issues and not any(item.startswith(k+' F') for item in report['issues']):report['issues'].append(k+' F'+str(f)+' '+issues[0])
            if f in boundaries:
                report["cuts"][str(f)]=dict(camera=s.camera.name,cast={k:pose(o) for k,(o,c) in self.cast.items()})
            for i,(a,b,start,stop,limit) in enumerate(self.contacts):
                if start<=f<stop:
                    gap=(a.matrix_world.translation-b.matrix_world.translation).length
                    check=report["contacts"][i]
                    if gap>check["worst"]:check.update(worst=gap,at=f)
            for i,rule in enumerate(report["travel"]):
                if rule["frames"][0]<=f<rule["frames"][1]:
                    m=self.cast[rule["id"]][0].matrix_world.copy()
                    if i in old:
                        gap=(m.translation-old[i].translation).length
                        rot=math.degrees(m.to_quaternion().rotation_difference(old[i].to_quaternion()).angle)
                        rot=min(rot,360-rot)
                        if gap>rule["worst"]:rule.update(worst=gap,at=f)
                        if rot>rule["max_angle"]:rule.update(max_angle=rot,angle_at=f)
                    old[i]=m
        for k,(o,c) in self.cast.items():
            report["cast"][k]["end"]=dict(**pose(o),parts=parts(o),state=c["final"])
        for rule in report["contacts"]+report["travel"]:
            if rule["worst"]>rule["limit"]+1e-7 or rule.get("max_angle",0)>rule.get("angle_limit",0)+1e-4:
                report["issues"].append(str(rule.get("pair",rule.get("id")))+": tolerance exceeded")
        if previous:report["issues"].extend(compare(previous,report))
        s.frame_set(lo)
        return report
