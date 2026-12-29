"""Run with factory-startup Blender, with an empty directory after --. No downloaded content."""
import sys
from pathlib import Path
import bpy
base=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(base/"scripts"),str(base/"tools")]
import geometry as g
import materials as m
from match import signature
out=Path(sys.argv[sys.argv.index("--")+1])
out.mkdir(exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
for stock in m.STOCK:
    mat=m.finish(stock)
    assert mat.use_nodes and mat["stock"]==stock
print("FINISHES",len(m.STOCK),flush=True)
bpy.ops.object.armature_add()
arm=bpy.context.object
o=g.box("Rigged part",(0,0,.45),(.1,.12,.5),m.finish("walnut"),parent=arm)
w=o.vertex_groups.new(name=arm.data.bones[0].name)
w.add(list(range(8)),1,"REPLACE")
o.modifiers.new(name="Deform",type="ARMATURE").object=arm
f=out/"rig.glb"
bpy.ops.export_scene.gltf(filepath=str(f),export_format="GLB",export_animations=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
root=g.asset(f,name="Actor")
assert any(o.type=="ARMATURE" for o in root.children_recursive)
assert any(o.type=="MESH" and any(q.type=="ARMATURE" for q in o.modifiers) for o in root.children_recursive)
before=signature(root)
root.location.x+=3
assert signature(root)==before
me=next(o for o in root.children_recursive if o.type=="MESH")
me.data.materials[0]=m.finish("brass")
assert signature(root)!=before
print("SKINNED_GLB_AND_MATERIAL_CHANGE_OK",flush=True)
