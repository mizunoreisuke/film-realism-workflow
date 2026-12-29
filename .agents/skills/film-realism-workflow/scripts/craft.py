"""Original parametric props. One unit per actor height. The camera faces -Y."""
from math import pi,sin,cos,sqrt,tau
import bpy
from mathutils import Vector
import geometry as g
from materials import STOCK

class Kit:
    def __init__(self,a,rec):
        self.a=a;self.rec=rec;self.H=rec['height']
        self.root=g.group(rec['id']);self.root.scale=(self.H,)*3
        self.mats={}
        self.skin=self.mat(rec['stock'],color=rec['color'],rough=rec.get('rough',STOCK[rec['stock']][1]))
        self.brass=self.mat('brass',rough=.31)
        self.dark=self.mat('black_oxide',color='191e21',rough=.37)
        self.wood=self.mat('walnut')
        self.glass=self.mat('glass',rough=.045)
        self.white=self.mat('porcelain')
        self.red=self.mat('lacquer',color='b83518')
    def mat(self,stock,**kw):
        kw.setdefault("footprint",.00018/self.H)
        kw.setdefault("mm",STOCK[stock][4]/self.H)
        key=stock+str(kw)
        if key not in self.mats:self.mats[key]=self.a.mat(stock,**kw)
        return self.mats[key]
    def box(self,p,d,m=None,b=.006,parent=None):
        return g.box("Panel",p,d,m or self.skin,min(b,min(d)*.42),parent or self.root,steps=10 if b>.02 else 4)
    def oval(self,p,d,m=None,parent=None,pixels=120):
        return g.ellipsoid("Form",p,d,m or self.skin,pixels=pixels,parent=parent or self.root)
    def disk(self,p,r,h,m=None,edge=.004,parent=None):
        return g.disc("Turned",p,r,h,m or self.skin,min(edge,r*.44,h*.38),pixels=max(18,r*1270),parent=parent or self.root)
    def path(self,points,r,m=None,parent=None):
        return g.tube("Tube",points,r,m or self.skin,parent=parent or self.root,pixels=22)
    def turn(self,p,profile,m=None,parent=None,closed=False):
        return g.lathe("Profile",p,profile,m or self.skin,pixels=730,parent=parent or self.root,closed=closed)
    def ring(self,o,z,r,w,h,m):
        t=r-w;d=min(h*.19,w*.22)
        return self.turn((0,0,0),[(t+d,z),(r-d,z),(r-.23*d,z+.25*d),(r,z+d),(r,z+h-d),(r-.23*d,z+h-.25*d),(r-d,z+h),(t+d,z+h),(t+.23*d,z+h-.25*d),(t,z+h-d),(t,z+d),(t+.23*d,z+.25*d)],m,o,True)
    def light(self,p,r=.1,parent=None,power=1):
        m=self.mat('porcelain',color='ffc581',emission='ffb65d',power=1)
        o=self.oval(p,(r,r,r*1.25),m,parent)
        d=bpy.data.lights.new('Tungsten','POINT')
        d.color=(1,.40,.106);d.shadow_soft_size=r*self.H*1.7
        g.place(bpy.data.objects.new("Filament",d),p,parent=parent or self.root)
        o.visible_shadow=False
        sock=m.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']
        mode=self.rec['light']
        for t,k in [(0,0),(.29,0),(.36,.13),(.39,.95),(.46,1),(1,1)]:
            v=1-k if mode=='dim' else k if mode=='ignite' else 0 if mode=='off' else 1
            sock.default_value=v*8*power;sock.keyframe_insert(data_path='default_value',frame=self.a.t(t))
            d.energy=v*power*self.H**2*6;d.keyframe_insert(data_path='energy',frame=self.a.t(t))
    def optical(self,root):
        dark=self.dark
        steel=self.mat('aluminium',rough=.22)
        tint=self.mat('glass',color='e4f4ff',rough=.022)
        plate=self.mat("black_oxide",color="29323b")
        rear=self.mat("enamel",color="071120",rough=.108)
        self.disk((0,0,.03),.366,.067,dark,.007,root)
        self.disk((0,0,.075),.30,.007,rear,.002,root)
        for z,r,d,h,m in [(.035,.365,.041,.055,steel),(.05,.357,.045,.103,dark),(.093,.363,.019,.035,dark),(.153,.345,.049,.028,steel),(.165,.339,.062,.034,dark),(.199,.337,.052,.009,steel),(.18,.299,.035,.038,dark),(.214,.291,.025,.007,plate),(.193,.268,.012,.012,self.brass)]:
            self.ring(root,z,r,d,h,m)
        for j in range(128):
            t=j*tau/128
            self.box((.358*cos(t),.358*sin(t),.137),(.009,.008,.039),plate,.002,root).rotation_euler.z=t
        for j in range(8):
            t=j*tau/8+.17
            self.disk((.31*cos(t),.31*sin(t),.209),.007,.003,dark,.0007,root)
            self.box((.31*cos(t),.31*sin(t),.211),(.009,.0016,.0012),steel,.0002,root).rotation_euler.z=t+.64
        for n in range(5):self.ring(root,.082+n*.005,.284,.034,.0028,plate)
        leaves=[self.mat("steel",color=c,rough=r,mm=108,grain=.22) for c,r in [('738494',.41),('95a0b3',.48),('627184',.45),('8494a6',.39)]]
        # Fixed topology rolled perimeter preserves motion blur at all intermediate radii.
        m,n=48,18
        front=[(u/m,v/n) for v in range(n+1) for u in range(m+1)]
        N=len(front)
        edge=[*range(m),*[j*(m+1)+m for j in range(n)],*range(N-1,N-m-1,-1),*[j*(m+1) for j in range(n,0,-1)]]
        faces=[]
        for j in range(n):
            for k in range(m):
                f=j*(m+1)+k
                quad=(f,f+1,f+m+2,f+m+1)
                faces.extend((quad,tuple(N+q for q in reversed(quad))))
        loops=[edge]+[[2*N+l*len(edge)+j for j in range(len(edge))] for l in range(4)]+[[q+N for q in edge]]
        for old,new in zip(loops,loops[1:]):
            for j in range(len(edge)):faces.append((old[j],old[j-1],new[j-1],new[j]))
        for i in range(11):
            def vertex_list(inner):
                out=[]
                def put(u,v,z,margin):
                    u+=margin*(1-2*u)*.002;v+=margin*(1-2*v)*.0035
                    r=inner+(.277-inner)*u
                    phi=tau*i/11+(v-.5)*(.605+.076*u)+.83*u+.077*sin(u*pi)
                    out.append((r*cos(phi),r*sin(phi),.123+i*.00138+u*.009+.00063*v-z))
                for depth in (0,.00106):
                    for u,v in front:put(u,v,depth,1)
                for depth,margin in ((.000079,.36),(.000265,0),(.000795,0),(.000981,.36)):
                    for j in edge:put(*front[j],depth,margin)
                return out
            blade=g.surface("Iris %02d"%i,vertex_list(.076),faces,mat=leaves[i%4],parent=root)
            blade.shape_key_add(name="Stopped down")
            key=blade.shape_key_add(name="Wide")
            for point,p in zip(key.data,vertex_list(.167)):point.co=p
            for t,v in [(0,0),(.24,0),(.67,1),(.79,.94),(1,.94)]:
                key.value=v if self.rec['motion']=='open' else .16
                key.keyframe_insert(data_path="value",frame=self.a.t(t))
        self.oval((0,0,.101),(.224,.224,.012),tint,root,530)
        for j in range(96):
            t=tau*j/96
            if sin(t)>.39:self.box((.315*cos(t),.315*sin(t),.2083),(.016 if j%4==0 else .009,.0018,.0012),dark,.0001,root).rotation_euler.z=t
        self.turn((0,0,0),[(0,.176),(.11,.175),(.2,.17),(.25,.165),(.26,.164),(.261,.174),(.25,.178),(.22,.188),(.18,.198),(.14,.205),(.09,.211),(.05,.214),(0,.215)],tint,root)
    def camera(self):
        self.box((0,0,.456),(1.455,.52,.893),self.skin,.148)
        self.box((0,.201,.456),(1.46,.228,.897),self.dark,.1)
        self.box((0,.10,.456),(1.39,.048,.818),self.brass,.018)
        self.box((.581,-.18,.44),(.284,.265,.772),self.mat("leather",color="312b29"),.085)
        for j in (-1,1):
            for z in (.146,.758):
                self.disk((j*.578,-.263 if j<0 else -.314,z),.016,.009,self.dark,.002).rotation_euler.x=pi/2
                self.disk((j*.578,-.268 if j<0 else -.319,z),.009,.006,self.brass,.001).rotation_euler.x=pi/2
        for j,x in enumerate((-.42,.415)):
            self.disk((x,.01,.916),.131,.047,self.dark,.004)
            self.disk((x,.01,.96),.124,.045,self.brass if not j else self.dark,.008)
            self.disk((x,.01,.987),.093,.012,self.skin,.003)
            for i in range(36):
                t=i*tau/36
                self.disk((x+.122*cos(t),.01+.122*sin(t),.959),.006,.037,self.dark,.002)
        for j in range(9):self.box((.586,-.313,.242+.048*j),(.143,.006,.012),self.dark,.002)
        self.box((-.552,-.261,.464),(.047,.013,.167),self.dark,.006)
        self.box((-.552,-.27,.464),(.027,.012,.131),self.mat('amber',emission='ff750c',power=1.35),.005)
        for i in (-1,1):self.box((.377+i*.015,-.265,.56),(.02,.012,.078),self.red,.003).rotation_euler.y=.4
        for x in (-.49,.49):self.disk((x,0,.012),.08,.024,self.dark,.004)
        optical=g.group("Optics",(-.058,-.249,.462),self.root)
        optical.rotation_euler.x=pi/2
        self.optical(optical)
    def build(self):
        k=self.rec['kind']
        if k=='camera':self.camera()
        elif k=='custom':self.custom()
        elif k in ['bird','walker']:self.character(k)
        elif k in ['lighthouse','boat','cabin','satellite','railcar','robot']:self.transport(k)
        else:self.props(k)
        return self.root
    def props(self,k):
        if k in ('ball','cherry','planet'):
            r=.32 if k=='cherry' else .5
            o=self.oval((0,0,r),(r,)*3,pixels=500)
            if k=='planet':
                texture=bpy.data.textures.new('Strata',type='CLOUDS')
                texture.noise_scale=.094
                mod=o.modifiers.new('Topography','DISPLACE');mod.texture=texture;mod.strength=.018
            if k=='cherry':
                self.path([(0,0,.595),(.038,0,.781),(.123,0,.942)],[.024,.017,.012],self.wood)
                g.leaf('Leaf',(.12,0,.94),.4,.206,self.mat('leaf'),parent=self.root)
        elif k=='lamp':
            self.turn((0,0,0),[(0,0),(.19,0),(.225,.012),(.228,.033),(.21,.052),(.171,.072),(.142,.15),(.13,.165),(.11,.172),(0,.172)])
            self.disk((0,0,.162),.16,.022,self.dark)
            self.disk((0,0,.19),.095,.038)
            self.light((0,0,.375),.087,power=.43)
            o=self.turn((0,0,0),[(.103,.179),(.147,.22),(.17,.266),(.181,.315),(.18,.361),(.16,.415),(.127,.47),(.109,.56),(.103,.676)],self.glass)
            o.modifiers.new('Glass wall','SOLIDIFY').thickness=.005
            for j in range(5):self.disk((0,0,.677+j*.026),.155-j*.016,.018)
            for s in [-1,1]:self.path([(s*.14,0,.11),(s*.238,0,.21),(s*.238,0,.62),(s*.141,0,.74)],.024)
            self.path([(.221*cos(i*pi/32),0,.746+.25*sin(i*pi/32)) for i in range(33)],.009,self.dark)
            for j in range(20):self.disk((.139*cos(tau*j/20),.139*sin(tau*j/20),.695),.009,.019,self.dark)
        elif k=='vase':
            self.turn((0,0,0),[(0,0),(.18,0),(.19,.017),(.18,.04),(.231,.08),(.298,.171),(.33,.27),(.336,.37),(.319,.45),(.26,.56),(.169,.674),(.13,.747),(.12,.842),(.137,.973),(.15,.988),(.145,1),(.121,1),(.113,.97),(.1,.848),(.11,.744),(.155,.65),(.232,.54),(.303,.391),(.298,.252),(.2,.1),(0,.08)])
            self.ring(self.root,.979,.147,.01,.012,self.brass)
            self.disk((0,0,.014),.192,.025,self.mat('limestone'))
        elif k=='teacup':
            self.turn((0,0,0),[(0,0),(.41,0),(.434,.022),(.44,.09),(.56,.143),(.628,.32),(.687,.941),(.684,.99),(.66,1),(.644,.992),(.636,.95),(.57,.33),(.48,.222),(0,.184)])
            self.ring(self.root,.967,.69,.013,.016,self.brass)
            self.path([(.61+.395*sin(i*pi/36),0,.566+.306*cos(i*pi/36)) for i in range(37)],.062)
            self.disk((0,0,.83),.631,.011,self.mat('car_paint',color='5e240f',rough=.102))
        elif k=='urn':
            self.turn((0,0,0),[(0,0),(.32,0),(.355,.035),(.357,.652),(.32,.71),(.12,.784),(.11,.899),(.077,.899),(.077,.753),(.285,.67),(.308,.101),(0,.089)])
            self.disk((0,0,.913),.136,.169,self.brass,.02)
            self.disk((0,0,.33),.302,.434,self.mat('amber'))
        elif k=='tree':
            self.disk((0,0,.29),.044,.58,self.wood)
            for i in range(8):
                r=.289-.026*i
                self.turn((0,0,.119+.102*i),[(0,0),(r,.01),(.74*r,.05),(.37*r,.14),(0,.174)])
        elif k=='snowman':
            for z,r in [(.242,.263),(.544,.19),(.803,.144)]:self.oval((0,0,z),(r,)*3)
            for z in (.469,.54,.608):self.oval((0,-.181,z),(.018,)*3,self.dark)
            for i in (-1,1):
                self.oval((.048*i,-.13,.829),(.013,)*3,self.dark)
                self.path([(.164*i,0,.59),(.328*i,0,.73),(.412*i,.017,.76)],[.015,.012,.007],self.wood)
            self.path([(0,-.139,.79),(.015,-.25,.782)],[.032,.002],self.mat("lacquer",color='ff7026'))
            self.disk((0,0,.694),.165,.084,self.red,.03);self.box((.066,-.187,.601),(.073,.026,.218),self.red)
            self.disk((0,0,.904),.185,.023,self.dark);self.disk((0,0,.959),.113,.108,self.dark)
        elif k=='pot':
            self.turn((0,0,0),[(0,0),(.143,0),(.151,.012),(.212,.362),(.224,.37),(.223,.422),(.185,.422),(.124,.07),(0,.07)])
            self.disk((0,0,.371),.187,.041,self.mat('earth'))
            shoot=g.group('Shoot',(0,0,.387),self.root)
            self.path([(0,0,0),(-.03,0,.16),(.022,.02,.345),(.04,0,.557)],[.018,.015,.011,.004],self.mat('leaf'),shoot)
            for i in range(8):
                s=.344-.021*i
                o=g.leaf('Bud',(.026*sin(i-.8),0,.13+.059*i),s,s*.49,self.mat('leaf',color=('557737','728335')[i%2]),curl=.073,parent=shoot)
                o.rotation_euler=(.21,-.12-.038*i,2.4*i)
            for i in range(9):
                t=i/8
                g.key(shoot,self.a.t(t),scale=((.05+.95*t) if self.rec['motion']=='grow' else 1,)*3,rotation=(0,.087*sin(t*tau),0))
        elif k=='top':
            self.turn((0,0,0),[(0,0),(.019,.004),(.036,.02),(.108,.188),(.32,.29),(.441,.41),(.462,.463),(.459,.486),(.41,.51),(.19,.56),(.05,.602),(.036,.68),(.043,.939),(.071,.966),(.066,1),(0,1)])
            for z,r in [(.461,.465),(.486,.459),(.925,.047)]:self.ring(self.root,z,r,.009,.009,self.dark)
            for j in range(18):self.oval((.32*cos(j*tau/18),.32*sin(j*tau/18),.531),(.012,)*3,self.red)
        elif k=='crate':
            self.box((0,0,.392),(1.32,.86,.784),self.wood,.021)
            hinge=g.group('Lid',(0,.425,.784),self.root)
            self.box((0,-.425,.106),(1.34,.87,.212),self.skin,.021,hinge)
            for i in [-1,1]:
                self.box((.46*i,0,.397),(.079,.89,.793),self.brass)
                self.box((.46*i,-.43,.106),(.079,.894,.233),self.brass,parent=hinge)
            self.box((0,-.44,.675),(.16,.06,.186),self.brass)
            if self.rec['motion']=='open':
                for t,v in [(0,0),(.31,0),(.8,-1.42),(1,-1.38)]:g.key(hinge,self.a.t(t),rotation=(v,0,0))
        elif k=='watch':
            dial=g.group('Dial',(0,0,.451),self.root);dial.rotation_euler.x=pi/2
            self.disk((0,0,0),.45,.137,self.skin,.033,dial)
            self.disk((0,0,.074),.397,.026,self.white,.009,dial)
            self.ring(dial,.068,.426,.031,.059,self.brass)
            for j in range(60):
                angle=j*tau/60
                self.box((.346*cos(angle),.346*sin(angle),.089),(.071 if j%5==0 else .029,.009,.005),self.dark,.001,dial).rotation_euler.z=angle
            for i in range(2):
                joint=g.group('Hand',(0,0,.096+.012*i),dial)
                self.box((0,.12,0),(.015,.27+.066*i,.009),self.dark if i==0 else self.red,parent=joint)
                for t in [0,1]:g.key(joint,self.a.t(t),rotation=(0,0,1 if not i else -.5-t*2.2))
            self.disk((0,0,.933),.061,.127,self.brass)
        elif k=='windmill':
            self.path([(0,0,0),(0,0,.622)],[.043,.021])
            self.box((0,0,.633),(.082,.186,.081),self.skin,.018)
            rotor=g.group("Rotor",(0,-.093,.63),self.root)
            for j in range(3):
                axis=g.group('Blade axis',(0,0,0),rotor)
                axis.rotation_euler.y=tau*j/3
                self.path([(0,0,.028),(.015,0,.087),(-.005,0,.246),(-.03,0,.365)],[.014,.026,.016,.004],parent=axis)
            self.oval((0,-.013,0),(.047,.069,.047),self.red,rotor)
            for t,ang in [(0,0),(.62,3.06),(.92,3.14),(1,3.14)]:g.key(rotor,self.a.t(t),rotation=(0,ang,0))
        else:raise ValueError(k)
    def transport(self,k):
        metal=self.mat('aluminium')
        if k=='boat':
            def hull(u,v):
                w=sin(u*pi)**.55
                return ((u-.5)*1.106,(v-.5)*.39*w,.071+.101*abs(2*v-1)**2-.096*w+.104*(u-.52)**2)
            o=g.grid('Lapstrake',(0,0,0),(1,1),(74,30),self.skin,hull,self.root)
            o.modifiers.new("Planking","SOLIDIFY").thickness=.013
            for v in [0,1]:self.path([hull(j/62,v) for j in range(63)],.013,self.white)
            self.path([(0,0,0),(0,0,.992)],[.013,.008],self.wood)
            for direction in (1,-1):
                def sail(u,v):return (direction*(.017+u*(1-v)*.415),-.087*sin(u*pi)*(1-v),.19+(.749 if direction<0 else .612)*v+.027*u)
                o=g.grid('Canvas',(0,0,0),(1,1),(26,27),self.mat("linen",color="ffedc6"),sail,self.root)
                o.modifiers.new("Hem","SOLIDIFY").thickness=.002
                self.path([sail(1,0),sail(1,1)],.002,self.wood)
        elif k=='satellite':
            self.box((0,0,.46),(.72,.75,.81),self.skin,.056)
            self.box((0,-.39,.49),(.609,.089,.536),self.brass,.026)
            panel=self.mat('car_paint',color="152750")
            for side in [-1,1]:
                self.box((side*.726,0,.49),(1.08,.062,.074),metal)
                for j in range(3):
                    x=side*(.853+.561*j)
                    self.box((x,0,.48),(.543,.058,.845),metal)
                    self.box((x,-.032,.48),(.516,.035,.81),panel)
                    for n in range(6):self.box((x,-.054,.19+n*.11),(.52,.006,.008),metal)
            self.turn((0,0,.85),[(0,0),(.04,-.006),(.18,.018),(.31,.095)],self.white)
            self.disk((0,0,.941),.014,.18,self.brass)
        elif k=='railcar':
            self.box((0,0,.342),(3.66,.884,.441),self.skin,.076)
            self.box((0,0,.666),(3.65,.862,.509),self.white,.056)
            self.box((0,0,.937),(3.71,.926,.125),self.dark,.044)
            glow=self.mat('enamel',emission='ffa65b',power=1.9)
            for side in [-1,1]:
                for j in range(8):
                    x=(j-3.5)*.434
                    self.box((x,side*.432,.663),(.38,.028,.362),self.dark,.018)
                    self.box((x,side*.45,.663),(.346,.012,.319),glow,.006)
                    self.box((x,side*.464,.736),(.36,.012,.011),self.dark)
                for x in (-1.39,-1.06,1.06,1.39):
                    wheel=self.disk((x,side*.313,.137),.137,.073,self.dark)
                    wheel.rotation_euler.x=pi/2
                    self.disk((0,0,.039*side),.061,.01,metal,parent=wheel)
                self.box((side*1.832,0,.662),(.034,.73,.316),self.dark)
                for y in (-.237,.237):self.light((1.834*side,y,.307),.04,power=.22)
        elif k=='robot':
            self.box((0,0,.319),(.866,.585,.306),self.dark,.078)
            for x in [-.38,.38]:
                for y in [-.23,.23]:
                    wheel=self.disk((x,y,.139),.139,.164,self.dark,edge=.028)
                    wheel.rotation_euler.y=pi/2
                    self.disk((0,0,.084 if x>0 else -.084),.078,.016,metal,parent=wheel)
                self.box((x,0,.599),(.087,.136,.481),self.skin,.038)
            head=g.group("Head",(0,0,.758),self.root)
            self.box((0,0,0),(.662,.428,.485),self.skin,.105,head)
            mount=g.group("Optical cell",(0,-.184,0),head)
            mount.scale=(.568,)*3;mount.rotation_euler.x=pi/2
            self.optical(mount)
            for t,h in [(0,0),(.48,.032),(.74,.185),(1,.141)]:g.key(head,self.a.t(t),rotation=(h,0,-h))
            self.light((-.36,-.076,.425),.021,power=.23)
        elif k=='lighthouse':
            stone=self.mat('basalt',color='46433d')
            if self.a.p.get('world')=='coast':
                for j in range(19):
                    angle=tau*j/19;rad=.206+.023*sin(j*27)
                    self.oval((rad*cos(angle),rad*sin(angle),-.036),(.082,.059,.066+.019*cos(j*6.82)),stone,pixels=30).rotation_euler=(.28,.42,angle)
            self.turn((0,0,0),[(0,0),(.182,0),(.183,.061),(.162,.092),(.099,.74),(.11,.77),(0,.77)])
            for z in [.24,.54]:
                r=.162-(z-.092)*.0972
                self.turn((0,0,0),[(r+.002,z),(r-.008,z+.1)],self.red)
            for j in range(3):self.box((0,-.147+j*.018,.135+j*.21),(.038,.028,.062),self.dark)
            self.disk((0,0,.74),.157,.044,self.dark)
            self.ring(self.root,.795,.157,.008,.011,self.dark)
            for j in range(12):
                t=tau*j/12
                self.disk((.15*cos(t),.15*sin(t),.776),.003,.067,self.dark)
                self.disk((.117*cos(t),.117*sin(t),.833),.005,.172,self.dark)
            self.light((0,0,.83),.068,power=.84)
            self.turn((0,0,0),[(0,.903),(.153,.903),(.15,.925),(.022,.989),(0,1)],self.red)
        elif k=='cabin':
            self.box((0,0,.312),(1.14,.86,.624),self.skin,.016)
            for j in range(15):self.box((0,-.438,.021+j*.042),(1.14,.019,.04),self.skin,.004)
            g.surface("Gable",[(-.57,y,.614) for y in [-.43,.43]]+[(.57,y,.614) for y in [-.43,.43]]+[(0,y,.96) for y in [-.43,.43]],[(0,2,4),(1,5,3),(1,0,4,5),(2,3,5,4)],mat=self.skin,parent=self.root,smooth=False)
            for s in [-1,1]:
                self.box((.316*s,0,.783),(.777,1.09,.076),self.white if self.a.p.get("world")=="snow" else self.dark,.022).rotation_euler.y=.523*s
            self.box((.283,-.466,.246),(.221,.037,.48),self.dark)
            self.oval((.21,-.492,.21),(.012,)*3,self.brass)
            self.box((-.161,-.466,.337),(.449,.038,.353),self.dark)
            glow=self.mat('enamel',color="fff2ce",emission="ffbc68",power=3)
            sock=glow.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']
            mode=self.rec['light']
            for t,v in [(0,0),(.32,0),(.39,1),(1,1)]:
                sock.default_value=4*(v if mode=='ignite' else 1-v if mode=='dim' else 0 if mode=='off' else 1)
                sock.keyframe_insert(data_path='default_value',frame=self.a.t(t))
            self.box((-.161,-.489,.337),(.405,.015,.306),glow)
            for x in [-.23,-.093]:self.box((x,-.5,.337),(.014,.018,.324),self.dark)
            self.box((-.161,-.50,.344),(.418,.018,.012),self.dark)
            self.light((-.161,-.525,.34),.015,power=.49)
    def custom(self):
        nodes=[]
        for i,p in enumerate(self.rec['parts']):
            root=self.root if p.get('parent',-1)==-1 else nodes[p['parent']]
            o=g.group('Pivot %03d'%i,p['at'],root);nodes.append(o)
            k=p['shape'];at=(0,0,0)
            mat=self.mat(p.get('stock',self.rec['stock']),**{v:p[v] for v in ('color','rough') if v in p}) if 'stock' in p or 'color' in p or 'rough' in p else self.skin
            size=p.get('size')
            if k=='box':self.box(at,size,mat,p.get('edge',.006),o)
            elif k=='cylinder':self.disk(at,size[0]/2,size[2],mat,p.get('edge',.004),o)
            elif k=='ellipsoid':self.oval(at,[s/2 for s in size],mat,o,260)
            elif k=='tube':self.path(p['points'],p['radius'],mat,o)
            elif k=='lathe':self.turn(at,p['points'],mat,o)
            elif k=='leaf':g.leaf('Blade',at,size[0],size[1],mat,thickness=size[2],parent=o)
            elif k=='light':self.light(at,p['radius'],o)
            angle=p.get('angle',[0,0,0]);o.rotation_euler=tuple(v*pi/180 for v in angle)
            if 'end_angle' in p:
                for t,pose in [(0,angle),(self.rec['begin'],angle),(self.rec['finish'],p['end_angle']),(1,p['end_angle'])]:g.key(o,self.a.t(t),rotation=tuple(v*pi/180 for v in pose))
    def character(self,k):
        import motion
        if k=='bird':
            self.oval((0,0,.43),(.468,.137,.155));self.oval((.408,0,.542),(.128,.109,.133))
            self.path([(.502,0,.538),(.716,0,.504)],[.044,.005],self.brass)
            for sign in (-1,1):
                self.oval((.455,.094*sign,.566),(.019,)*3,self.dark)
                wing=g.group('Wing',(0,.086*sign,.48),self.root)
                for i in range(11):self.oval((.067-.032*i,sign*(.172+.05*i),0),(.21,.174,.024),self.skin if i<8 else self.dark,wing)
                for f,t in motion.schedule(self.a):
                    g.key(wing,f,rotation=(sign*.64*sin(tau*2.3*t*(self.a.end-self.a.first)/float(self.a.fps)),.052,0))
        else:
            rig=motion.biped(self.a,self.root)
            def attach(o,bone):
                bpy.context.view_layer.update()
                m=o.matrix_world.copy();o.parent=rig;o.parent_type='BONE';o.parent_bone=bone;o.matrix_world=m
            self.box((0,0,.647),(.271,.2,.345),self.skin,.078)
            self.box((-.116,0,.66),(.132,.259,.295),self.dark,.039)
            self.oval((0,0,.89),(.119,.117,.119),self.white)
            self.oval((.067,0,.9),(.079,.114,.085),self.mat('bronze',rough=.128))
            for s,sign in [('L',-1),('R',1)]:
                y=.082*sign
                attach(self.box((0,y,.385),(.104,.106,.231),self.skin,.04),'thigh.'+s)
                attach(self.box((0,y,.155),(.097,.107,.229),self.white,.026),'shin.'+s)
                attach(self.box((.026,y,.043),(.169,.12,.086),self.dark,.019),'foot.'+s)
                attach(self.box((0,sign*.156,.61),(.095,.088,.307),self.skin,.04),'arm.'+s)
            motion.walk(self.a,self.rec,rig,{b.name:b.name for b in rig.pose.bones})
