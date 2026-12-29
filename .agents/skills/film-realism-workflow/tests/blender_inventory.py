"""Exercise physical models, pose channels, custom assemblies and iris topology."""
import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import assemble,storyboard as sb,craft,motion,bridge
for kind in [*sb.MODELS,'custom']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    x=sb.actor(kind if kind!='custom' else 'lamp',0,sb.MODELS)
    if kind=='custom':
        x.update(kind=kind,parts=[dict(shape='joint',at=[0,0,.5],end_angle=[0,45,0]),dict(shape='box',size=[.2,.3,1],at=[0,0,0],parent=0)])
    x['motion']={'walker':'walk','camera':'open','robot':'turn','ball':'bounce','pot':'grow'}.get(kind,'still')
    x['to'][0]=.51
    d=dict(cast=[x],shots=[sb.shot('*','table',1,0,1,0,kind)],world='table',mood='window',exposure=0)
    sb.check(d)
    ctx=assemble.Stage(sb.spec(kind,d,seconds='1',fps='9',size='320x180',audio='silent'),Path('.'))
    ctx.p['world']='table'
    obj=craft.Kit(ctx,x).build()
    motion.animate(ctx,x,obj)
    ctx.scene.frame_set(5)
    assert obj.children_recursive,kind
    if kind=='walker':
        rig=next(o for o in obj.children_recursive if o.type=='ARMATURE')
        assert len(rig.data.bones)==8 and len(bridge.curves(rig))>=8
    if kind=='camera':
        blades=[o for o in obj.children_recursive if o.name.startswith("Iris")]
        assert len(blades)==11 and all(o.data.shape_keys.key_blocks['Wide'].value>0 for o in blades)
        assert all(len(o.data.shape_keys.key_blocks['Wide'].data)==len(o.data.vertices) for o in blades)
    print("BUILT",kind,len(obj.children_recursive),flush=True)
print("INVENTORY_OK",len(sb.MODELS),"plus custom")
