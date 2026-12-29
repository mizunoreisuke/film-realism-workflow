"""A leaf, a release and the pool below. SI units. Small ripples use an animated mesh."""
from math import sin,cos,pi,exp,sqrt,hypot
from random import Random

def compose(a):
    g,m=a.g,a.mat
    rng=Random(93)
    a.scene.render.motion_blur_shutter=.32
    a.scene.cycles.sample_clamp_indirect=1.8
    a.scene.cycles.sample_clamp_direct=3.5
    a.lens.rig("forest",center=(0,0,.045),radius=.19,strength=.75)
    a.lens.sun((-.65,1,.48),strength=4.3,color="ffe2a0",angle=3.4)
    a.scene.view_settings.exposure=-.14
    moss=m("leaf",color="769626",footprint=.000018,wet=.18)
    vein=m("leaf",color="adbb56",footprint=.000018)
    water=m("water",rough=.035)
    pool=m("water",rough=.097)
    rock=m("basalt",wet=.85,mm=70)
    sand=m("earth",color="676644",mm=74)
    back=m("leaf",color="273c24")
    pale=m("leaf",color="7b8434")
    dark=m("bark")
    leaf=g.group("Canopy",(-.103,0,.081))
    a.ids.keep("linden",leaf,traits={"veins":15,"side":"left"},initial="loaded",final="released")
    def p(u,v):
        side=(2*v-1)*(1+.019*sin(124*u)**3)*(.00034+.033*sin(pi*u)**.87*(1.11-.3*u))
        height=.012*sin(pi*u)-.023*u-.005*u**4-.33*abs(side)+side*(.07+.135*u)+.00055*sin(u*11*pi)*abs(2*v-1)
        return .103*u,side,height
    blade=g.grid("Lamina",(0,0,0),(1,1),(108,42),moss,p,leaf)
    blade.modifiers.new("Cuticle","SOLIDIFY").thickness=.00014
    g.tube("Petiole",[(-.055,.003,-.012),(-.03,.0002,-.008),(0,0,0)],(.0015,.0012,.00087),vein,parent=leaf)
    g.tube("Midrib",[p(i/60,.5) for i in range(61)],[.00068*(1-i/66) for i in range(61)],vein,parent=leaf)
    for j in range(1,16):
        for sign in (-1,1):
            u0=.052*j
            path=[p(u0+.176*(i/8)*(1-u0*.42),.5+sign*(i/8)*.477) for i in range(9)]
            g.tube("Branch vein",path,[.000132*(1-i/10) for i in range(9)],vein,parent=leaf)
    for j in range(20):
        u=rng.uniform(.2,.905)
        x,y,z=p(u,rng.uniform(.13,.8))
        r=rng.uniform(.0002,.00108)
        g.ellipsoid("Condensation",(x,y,z+r*.19),(r,r,r*.67),water,pixels=9,parent=leaf)
    tip=g.group("Tip",p(1,.5),leaf)
    for f,ang in [(1,0),(14,.016),(28,.012),(34,.015),(36,-.027),(40,.005),(49,-.01),(72,-.013)]:
        g.key(leaf,f,rotation=(0,ang,0))
    a.scene.frame_set(34)
    a.scene.view_layers[0].update()
    q=tip.matrix_world.translation.copy()
    drop=g.ellipsoid("Pearl",(0,0,0),(.00315,.00315,.00315),water,pixels=210)
    a.ids.keep("bead",drop,initial="attached",final="merged")
    neck=g.group("Contact point",(0,0,.00315),drop)
    a.ids.touch(tip,neck,1,35,distance=.00025)
    for f in range(1,35):
        a.scene.frame_set(f)
        a.scene.view_layers[0].update()
        x,y,z=tip.matrix_world.translation
        k=1.05+.19*((f-1)/33)**3
        g.key(drop,f,at=(x,y,z-.00315*k),scale=(k**-.5,k**-.5,k))
    initial=q.z-.00315*1.24
    hit=34+sqrt(2*(initial-.00315)/9.81)*24
    for f in range(35,39):
        h=initial-.5*9.81*((f-34)/24)**2
        g.key(drop,f,at=(q.x,q.y,h),scale=(1,1,1))
    for f,v in [(1,False),(37,False),(38,True)]:
        drop.hide_render=v
        drop.keyframe_insert(data_path="hide_render",frame=f)
    g.box("Silt",(0,0,-.033),(1.8,2,.025),sand)
    def pond(u,v):return .00019*sin(32*u+12*v)*cos(15*u-8*v)
    waves=g.grid("Water",(0,0,0),(.83,.92),(160,160),pool,pond)
    base=waves.shape_key_add(name="Flat")
    import numpy as np
    xyz=np.empty(len(base.data)*3,dtype=np.float32)
    base.data.foreach_get("co",xyz)
    ref=xyz.reshape(-1,3)
    radius=np.hypot(ref[:,0]-q.x,ref[:,1]-q.y)
    for f in range(37,73):
        t=max(0,(f-hit)/24)
        k=waves.shape_key_add(name="Wave %02d"%f)
        p0=ref.copy()
        d=radius-.213*t
        p0[:,2]+=.00215*np.sin(210*d)*np.exp(-(d/.038)**2)*np.exp(-2*t)*min(1,18*t)
        k.data.foreach_set("co",p0.reshape(-1))
        for j,val in [(f-1,0),(f,1),(f+1,0)]:
            k.value=val
            k.keyframe_insert(data_path="value",frame=j)
    for i in range(34):
        x=rng.uniform(-.4,.4)
        y=rng.uniform(.086,.4)
        r=rng.uniform(.010,.049)
        stone=g.ellipsoid("Stone",(x,y,-.005),(r,r*.83,r*.63),rock,pixels=34)
        stone.rotation_euler=(rng.uniform(-.6,.6),rng.uniform(-.4,.4),rng.uniform(-1.5,1.5))
        for vert in stone.data.vertices:
            xx,yy,zz=vert.co
            vert.co*=1+.048*sin(134*xx+123*yy+63*zz)+.04*cos(215*zz-93*xx)
        stone.data.update()
    for i in range(95):
        x,y=rng.uniform(-.65,.65),rng.uniform(.18,.72)
        if i%6==0:g.tube("Distant trunk",[(x,y,-.025),(x+.03,y,.63)],(.014,.006),dark)
        obj=g.leaf("Shade",(x,y,rng.uniform(0,.19)),.146,.047,back if i%4 else pale,thickness=0)
        obj.rotation_euler=(rng.uniform(-1,1),rng.uniform(-1.28,-.21),rng.uniform(-2.4,2.4))
    # Small backlit gaps become natural out-of-focus highlights through the lens.
    sparkle=m("wax",emission="ffdf99",power=5)
    for j in range(15):
        g.ellipsoid("Glint",(rng.uniform(-.34,.34),rng.uniform(.3,.55),rng.uniform(.016,.18)),(.006,.006,.006),sparkle,pixels=5)
    a.cut("A",(.041,-.17,.117),(-.014,0,.0565),preset="macro",lens=84,stop=8.5,arc=-7,focus=drop)
    a.cut("B",(.096,-.318,.155),(-.008,0,.031),preset="table",lens=74,stop=10,
          end_eye=(.091,-.303,.15),end_look=(.002,0,.019),focus=.362,end_focus=.369)
