"""Kiyomizu-dera, metres east/north of the main hall. See RESEARCH.md."""
import bmesh, math, random
import pf_core as pf
from mathutils import Matrix

KEEP_OUT=[(0,0,22),(1,-18,12),(-105,24,9)]
WOOD, DARK, OAK, BARK, CAP, GOLD, LIGHT, RED, PLASTER, STONE = range(10)

def palette():
    colors=[(.205,.072,.026),(.065,.027,.016),(.59,.38,.19),(.285,.122,.069),
            (.075,.083,.095),(.89,.49,.067),(1,.53,.18),(.74,.066,.018),(.86,.73,.56),(.28,.25,.21)]
    mats=[pf.simple_mat('kyoto_'+str(i),c,.82 if i!=GOLD else .32) for i,c in enumerate(colors)]
    pf.viewer_emission(mats[LIGHT],(1,.37,.07),1.75)
    pf.viewer_emission(mats[GOLD],(1,.42,.04),.32)
    return mats

class Model:
    def __init__(self):
        self.b=bmesh.new()
    def box(self,x,y,z,w,d,h,m=WOOD):
        pf.cube(self.b,(x,y,z),(w,d,h),mat=m)
    def bar(self,p,q,w,m=WOOD):
        pf.beam(self.b,p,q,w,mat=m)
    def post(self,x,y,a,b,r,m):
        geo=bmesh.ops.create_cone(self.b,cap_ends=True,segments=12,radius1=r,radius2=r,depth=b-a,
            matrix=Matrix.Translation((x,y,(b+a)/2)))
        for v in geo['verts']:
            for f in v.link_faces:f.material_index=m
    def roof(self,x,y,z,w,d,h,ridge,m=BARK,flare=.78,gable=False):
        # One closed shell of shrinking rectangular rings. Corner lift fades towards the ridge.
        def ring(t,offset):
            a=(w*(1-t)+ridge*t)/2
            b=max(.08,d*(1-t)/2)
            pts=[]
            for side in range(4):
                for j in range(12):
                    u=j/6-1
                    X,Y=((u,-1),(1,u),(-u,1),(-1,-u))[side]
                    lift=flare*(abs(X*Y)**4)*(1-t)**2
                    pts.append(self.b.verts.new((x+a*X,y+b*Y,z+offset+h*(.48*t+.52*t*t)+lift)))
            return pts
        rows=[ring(0,-.39),ring(0,-.12)]+[ring(i/10,0) for i in range(11)]
        def face(vs,c):
            self.b.faces.new(vs).material_index=c
        for i,(lo,hi) in enumerate(zip(rows,rows[1:])):
            for j in range(48):
                face((lo[j-1],lo[j],hi[j],hi[j-1]),[DARK,OAK][i] if i<2 else m)
        # Flat soffit inside, closing the curved fascia with a fan.
        center=self.b.verts.new((x,y,z-.39))
        for j in range(48):face((center,rows[0][j],rows[0][j-1]),DARK)
        face(rows[-1],m)
        self.box(x,y,z+h+.11,ridge+.52,.54,.34,CAP)
        for s in [-1,1]:
            self.box(x+s*ridge/2,y,z+h+.29,.24,.62,.63,CAP)
            for i in range(1,11):
                a=rows[i+1][0 if s<0 else 12].co
                c=rows[i+2][0 if s<0 else 12].co
                self.bar(a,c,.12,CAP if m==CAP else DARK)
        if gable:
            # Curved bargeboards, filled timber pediment and central gilt pendant.
            front=y-d/2+.74
            for i in range(-18,19):
                u=abs(i)/18
                self.box(x+i*w/42,front,z+.5*h*(1-u)**2,w/41,.28,.32+h*(1-u)**2,DARK)
            for s in [-1,1]:
                def point(u):return (x+s*w*.48*u,front-.2,z+h*(1-u)**2+flare*u**5)
                for i in range(12):self.bar(point(i/12),point((i+1)/12),.23,OAK)
                self.bar((x,front-.21,z+h*.65),(x+s*.9,front-.21,z+.22),.16,GOLD)
            self.box(x,front-.18,z+h*.57,.38,.32,h*.62,GOLD)
    def finish(self,name,xyz=(0,0,0),angle=0):
        self.b.transform(Matrix.Translation(xyz) @ Matrix.Rotation(angle,4,'Z'))
        return pf.mesh_obj(name,self.b,palette())

def build(mp):
    a=Model()
    B=a.box
    # Deck datum +2.25. The valley falls to -10.75.
    B(0,1.5,1.92,35.8,27,.66)
    B(0,-18.25,1.95,16,12.5,.6,OAK)
    for i in range(41): B(0,-12.2-i*.3,2.254,16,.016,.012,DARK)
    for x in (-13,13):B(x,-15.8,1.94,10,8,.62)
    def ground(x,y):
        return pf.gz(.9877*x-.1564*y,.1564*x+.9877*y)-.34
    for x in range(-15,16,3):
        for y in (-10,-5,0,6,12):
            a.post(x,y,ground(x,y),1.72,.36,DARK)
    for x in (-7.5,-4.5,-1.5,1.5,4.5,7.5):
        for y in (-23,-18.5,-14):
            f=ground(x,y)
            B(x,y,f+.26,1.18,1.18,.6,STONE)
            a.post(x,y,f+.35,1.72,.43,WOOD)
            B(x,y,1.32,1.45,.98,.48,DARK)
        for z in (-8.1,-5.45,-2.8,-.15,1.08):
            for y in (-20.75,-16.25,-12):B(x,y,z,.31,3.78,.38)
    for y in (-23,-18.5,-14):
        for z in (-8.4,-5.75,-3.1,-.45,1.35):
            for x in (-6,-3,0,3,6):B(x,y,z,2.26,.39,.4)
    for s in (-1,1):
        for x in (9.4,13,16.55):
            for y in (-18.5,-14):
                a.post(x*s,y,ground(x*s,y),1.7,.38,WOOD)
        for y in (-18.5,-14):
            for z in (-5.75,-3.1,-.45,1.3):
                for left,right in [(7.5,9.4),(9.4,13),(13,16.55)]:
                    B(s*(left+right)/2,y,z,right-left-.64,.35,.37)
    # Railing with through rails, turned end caps and narrow intermediate slats.
    uprights=set()
    def rail(x,y,X,Y,n):
        for z in (2.47,2.95,3.36):a.bar((x,y,z),(X,Y,z),.125,OAK)
        for j in range(n*4+1):
            u=j/(4*n); cx=x+(X-x)*u; cy=y+(Y-y)*u
            if j%4==0:
                if (cx,cy) in uprights:continue
                uprights.add((cx,cy))
                B(cx,cy,2.87,.16,.16,1.32,OAK)
                a.post(cx,cy,3.48,3.68,.125,CAP)
                a.post(cx,cy,3.67,3.78,.06,GOLD)
            else:B(cx,cy,2.7,.055,.055,.55,OAK)
    rail(-7.9,-24.36,7.9,-24.36,9)
    for s in (-1,1):
        rail(s*7.9,-24.36,s*7.9,-19.6,3)
        rail(s*8,-19.6,s*17.85,-19.6,6)
        rail(s*17.85,-19.6,s*17.85,13,18)
    B(0,3,5.65,28,17.3,6.8,DARK)
    for i in range(-4,5):
        x=i*3.12
        B(x,-5.7,4.58,2.86,.14,3.96,WOOD)
        for j in range(-6,7):B(x+j*.208,-5.8,4.66,.063,.08,3.57,OAK)
        B(x,-5.9,6.95,2.47,.17,.68,PLASTER)
        for j in range(-4,5):B(x+j*.27,-6,6.95,.063,.08,.71,DARK)
    for y in (-11.5,-6,12):
        for i in range(10):
            x=(i-4.5)*3.4
            a.post(x,y,2.23,6.25,.34,WOOD)
            a.post(x,y,6.57,6.93,.34,WOOD)
            for j in range(3):B(x,y,7.39+j*.30,1.06+j*.56,.87+j*.43,.275,DARK if j==1 else WOOD)
        for z in (6.41,7.08,8.23):B(0,y,z,32,.38,.34)
    for i in range(-36,37):B(i*.47,-12.6,8.43,.15,4.46,.19,OAK)
    for x in (-13.6,-10.2,-6.8,-3.4,0,3.4,6.8,10.2,13.6):
        a.post(x,-11.55,5.6,6.4,.034,DARK)
        a.post(x,-11.55,4.91,5.67,.24,LIGHT)
        for z in (4.9,5.67):a.post(x,-11.55,z,z+.08,.26,DARK)
    a.roof(0,.6,8.88,38,31,9.55,15)
    for x in (-13,13):
        for dx in (-3.8,0,3.8):
            a.post(x+dx,-17.65,2.22,6.26,.32,WOOD)
            a.post(x+dx,-17.65,6.64,7.06,.32,WOOD)
            B(x+dx,-17.65,7.23,1.5,1.4,.5)
        B(x,-17.65,6.45,9,.38,.41)
        B(x,-17.65,7.67,9.55,.75,.46)
        a.roof(x,-14.3,8,11.8,11,3.4,2.5,gable=True)
    a.finish('Kiyomizu',angle=math.radians(9))
    rng=random.Random(1633)
    extra=[]
    for _ in range(40000):
        x,y=rng.uniform(-340,340),rng.uniform(-340,340)
        if abs(x)<24 and -27<y<23 or abs(x+105)<10 and abs(y-24)<10:continue
        if x<-161 or mp.in_building(x,y) or mp.in_water(x,y):continue
        road=mp.road_near(x,y)
        if road and road[0]<1.6:continue
        if abs(x)<16 and -53<y<-25:continue
        extra.append((x,y,0,rng.uniform(.51,1.03),rng.choice((0,0,1,2)),rng.random()*6.28))
    mp.extra_trees=extra
    return {'height':19}
