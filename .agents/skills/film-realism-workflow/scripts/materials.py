"""PBR materials for Blender 4.3+ in metres. Colours in this catalogue are sRGB."""
from pathlib import Path
import math

# Base reflectance, gloss controls, scale in mm, structure, variation, relief in microns.
STOCK = {
 #                sRGB     rough  metal coat   mm  pattern      tint   relief
 "porcelain":    ("ebe2cf",.22,   0,   .42,  120, "satin",     .025,    2),
 "enamel":       ("dbd4bf",.35,   0,   .24,  135, "satin",     .045,    5),
 "powder":       ("354452",.46,   0,   .08,  210, "paint",     .055,   12),
 "lacquer":      ("833522",.29,   0,   .56,  180, "satin",     .040,    3),
 "car_paint":    ("15485b",.26,  .25,  .82,  420, "satin",     .028,    3),
 "brass":        ("e0ac65",.31,   1,    0,   74, "brushed",   .065,    3),
 "bronze":       ("a87646",.39,   1,    0,  110, "brushed",   .078,    4),
 "copper":       ("e9a78a",.33,   1,    0,  160, "brushed",   .060,    4),
 "aluminium":    ("d7dcdd",.36,   1,    0,  115, "brushed",   .046,    4),
 "steel":        ("b2b6b9",.30,   1,    0,  180, "brushed",   .038,    3),
 "chrome":       ("c4cbce",.11,   1,    0,  170, "polished",  .025,    0),
 "black_oxide":  ("333b40",.46, .63,    0,   84, "paint",     .073,    7),
 "rubber":       ("212429",.62,   0,    0,  110, "satin",     .060,   10),
 "leather":      ("58331f",.54,   0,  .11,   65, "hide",      .088,   22),
 "wool":         ("615647",.89,   0,    0,   85, "textile",   .076,   45),
 "linen":        ("afa387",.79,   0,    0,   92, "textile",   .053,   24),
 "velvet":       ("4a2532",.86,   0,    0,  110, "textile",   .055,   12),
 "skin":         ("b67851",.48,   0,    0,   46, "skin",      .040,    4),
 "wax":          ("efe3c3",.44,   0,    0,   58, "wax",       .044,    3),
 "leaf":         ("506922",.45,   0,  .13,   42, "leaf",      .180,    5),
 "bark":         ("523e30",.87,   0,    0,  155, "bark",      .245,  380),
 "oak":          ("9f7245",.52,   0,  .14,  280, "wood",      .120,   18),
 "walnut":       ("593428",.48,   0,  .19,  245, "wood",      .130,   16),
 "pulp":         ("eee6d0",.81,   0,    0,   98, "paper",     .031,    7),
 "plaster":      ("c2b9a6",.86,   0,    0,  700, "rock",      .075,   90),
 "concrete":     ("83837d",.79,   0,    0,  580, "rock",      .145,  200),
 "limestone":    ("b3a186",.75,   0,    0,  335, "rock",      .154,  240),
 "basalt":       ("393c3e",.63,   0,    0,  320, "rock",      .175,  290),
 "asphalt":      ("31333a",.77,   0,    0, 1400, "rock",      .152,  330),
 "earth":        ("665032",.91,   0,    0,  730, "rock",      .221,  420),
 "glass":        ("fcfeff",.029,  0,    0,  100, "glass",     .000,    0),
 "amber":        ("ffb149",.125,  0,  .11,   55, "glass",     .000,    0),
 "water":        ("fcfeff",.048,  0,    0, 2800, "water",     .000,    0),
 "ice":          ("e2f2fa",.22,   0,    0,  220, "ice",       .033,   12)
}

def linear(color):
    if not isinstance(color,str):
        if len(color)!=3 or not all(math.isfinite(c) and c>=0 for c in color):
            raise ValueError("Pass three linear RGB components or an sRGB hex string")
        return tuple(color)
    h=color.lstrip("#")
    if len(h)!=6: raise ValueError("Expected a six-digit sRGB colour")
    def f(a): return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
    return tuple(f(int(h[i:i+2],16)/255) for i in (0,2,4))

def finish(stock, *, name=None, color=None, rough=None, tint=None, grain=1, mm=None,
           wet=0, footprint=.0004, seed=0, emission=None, power=0, maps=None):
    """footprint in m/px in the closest intended view. Set grain=0 to bypass relief."""
    import bpy
    code,r,metal,coat,scale,pattern,t,um=STOCK[stock]
    rgb=linear(color if color is not None else code)
    r=r if rough is None else rough
    t=t if tint is None else tint
    scale=(mm if mm is not None else scale)/1000
    if not(0<=wet<=1 and 0<=grain<=2 and 0<=r<=1 and 0<=t<=.5 and scale>0 and footprint>0):
        raise ValueError("Material parameter outside supported interval")
    m=bpy.data.materials.new(name or stock)
    m['stock']=stock
    m.use_nodes=True
    tree=m.node_tree
    surf=tree.nodes.get("Principled BSDF")
    surf.location=(600,100)
    tree.nodes.get("Material Output").location=(930,100)
    s=surf.inputs
    def node(kind,x,y):
        a=tree.nodes.new(kind)
        a.location=(x,y)
        return a
    wire=tree.links.new
    def put(k,v):
        if k in s: s[k].default_value=v
    rgb=tuple(min(1,v*(1-wet*.26*(1-metal))) for v in rgb)
    m.diffuse_color=(*rgb,1)
    put("Base Color",(*rgb,1))
    put("Metallic",metal)
    put("Coat Weight",coat+(1-coat)*wet*.80)
    put("Coat Roughness",.17*(1-wet)+.065*wet)
    r=max(.012,r*(1-wet*.31))
    put("Roughness",r)
    if pattern=="brushed":
        put("Anisotropic",.31)
        put("Anisotropic IOR Level",.31)
    if pattern=="textile":
        put("Sheen Weight",.55 if stock=="velvet" else .26)
        put("Sheen Roughness",.7)
    if pattern in ("glass","ice","water"):
        put("IOR",dict(glass=1.51,ice=1.31,water=1.333)[pattern])
        put("Transmission Weight",.88 if pattern=="ice" else 1)
    if pattern in ("skin","leaf","wax"):
        put("Subsurface Weight",{"skin":.27,"leaf":.13,"wax":.43}[pattern])
        put("Subsurface Scale",{"skin":.0012,"leaf":.00016,"wax":.006}[pattern])
    if emission is not None:
        put("Emission Color",(*linear(emission),1))
        put("Emission Strength",power)
    uv=node("ShaderNodeTexCoord",-1330,120)
    # Object-space fields follow the part, including when it turns. Use UV maps on deforming objects.
    coord=uv.outputs["Object"]
    def field(freq,stretch,y):
        v=node("ShaderNodeVectorMath",-1090,y)
        v.operation="MULTIPLY"
        v.inputs[1].default_value=stretch
        wire(coord,v.inputs[0])
        n=node("ShaderNodeTexNoise",-860,y)
        n.noise_dimensions="4D"
        n.inputs["W"].default_value=seed*.173
        n.inputs["Scale"].default_value=freq
        n.inputs["Detail"].default_value=1.35
        n.inputs["Roughness"].default_value=.34
        n.inputs["Distortion"].default_value=0
        wire(v.outputs[0],n.inputs["Vector"])
        return n.outputs["Fac"]
    def linear_field(signal,amount,base,x,y):
        mathnode=node("ShaderNodeMath",x,y)
        mathnode.operation="MULTIPLY_ADD"
        mathnode.inputs[1].default_value=amount*2
        mathnode.inputs[2].default_value=base-amount
        wire(signal,mathnode.inputs[0])
        return mathnode.outputs[0]
    if t or um:
        stretch={"wood":(.34,6,4),"bark":(3,4,.32),"leaf":(.87,1.92,1),"brushed":(.62,1.2,1)}.get(pattern,(1,1,1))
        stretch=tuple(min(v,scale/(3.5*footprint)) for v in stretch)
        big=field(1/scale,stretch,520)
        mix=node("ShaderNodeMixRGB",-350,580)
        for i,mult in [(1,1-t),(2,1+t)]: mix.inputs[i].default_value=(*(min(1,v*mult) for v in rgb),1)
        wire(big,mix.inputs[0])
        wire(mix.outputs[0],s["Base Color"])
        base=linear_field(big,min(.07,t*.5),r,-300,215)
        nominal=max(.0006,min(.012,scale*.023))
        amp=min(1,nominal/(4*footprint))*grain
        if amp>.015 and um:
            direction={"wood":(.14,1,.75),"bark":(1,1,.2),"brushed":(.07,1,.7),"textile":(.37,1,1)}.get(pattern,(1,1,1))
            micro=field(1/max(footprint*4,nominal),direction,5)
            delta=linear_field(micro,.016*amp,0,-290,-40)
            add=node("ShaderNodeMath",55,180)
            add.use_clamp=True
            add.operation="ADD"
            wire(base,add.inputs[0])
            wire(delta,add.inputs[1])
            base=add.outputs[0]
            b=node("ShaderNodeBump",180,-230)
            b.inputs["Distance"].default_value=um*1e-6
            b.inputs["Strength"].default_value=min(.75,.28*amp)
            wire(micro,b.inputs["Height"])
            wire(b.outputs["Normal"],s["Normal"])
        wire(base,s["Roughness"])
    # UV maps are artist-supplied and take precedence over the procedural slot.
    for i,(mode,path) in enumerate((maps or {}).items()):
        if mode not in ("color","roughness","metallic","normal"): raise ValueError("Unknown map "+mode)
        p=Path(path).resolve(strict=True)
        img=bpy.data.images.load(str(p),check_existing=False)
        img.colorspace_settings.name="sRGB" if mode=="color" else "Non-Color"
        img.pack()
        n=node("ShaderNodeTexImage",-710,-490-i*340)
        n.image=img
        wire(uv.outputs["UV"],n.inputs["Vector"])
        port=n.outputs["Color"]
        if mode=="normal":
            z=node("ShaderNodeNormalMap",-60,-540)
            wire(port,z.inputs["Color"])
            port=z.outputs["Normal"]
        wire(port,s[{"color":"Base Color","normal":"Normal","metallic":"Metallic","roughness":"Roughness"}[mode]])
    return m
