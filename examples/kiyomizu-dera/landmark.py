"""Kiyomizu-dera, metres east/north of the main hall. See RESEARCH.md."""
import bmesh, math, random, bpy
import pf_core as pf
from mathutils import Matrix, Vector, noise

KEEP_OUT=[(-163,66,7),(-178,50,10),(-166,57,8),(0,0,22),(1,-18,12),(-105,24,9),(26,-46,10),(7,-52,6),(42,-62,11)]
WOOD, DARK, OAK, BARK, CAP, GOLD, LIGHT, RED, PLASTER, STONE, BARK2, LATTICE, BARKR, GREY, PLANK = range(15)

def palette():
    """Linear colours from the licensed photos (cc_01, cc_04, cc_05, cc_12): dark weathered timber, the silvered grey of
    the posts, rails and boards that stand in the weather, grey-brown cypress bark with rust patches, vermilion.
    Names with "wood" get the page's fine horizontal grain (pfTimber). The bark has no grain: its patches are in the faces."""
    spec=[('wood_timber',(.062,.046,.035)),('wood_dark',(.024,.019,.015)),('wood_weathered',(.235,.215,.185)),
          ('bark_hiwada',(.090,.068,.052)),('tile',(.050,.055,.064)),('gilt',(.62,.36,.07)),('lamp',(1,.53,.18)),
          ('vermilion',(.60,.060,.012)),('whitewash',(.66,.62,.52)),('footing',(.27,.245,.21)),
          ('bark_shade',(.076,.059,.047)),('lattice_green',(.030,.062,.045)),('bark_rust',(.108,.068,.045)),
          ('wood_post_grey',(.092,.078,.062)),('wood_plank',(.185,.165,.138))]
    mats=[]
    for i,(name,c) in enumerate(spec):
        m=bpy.data.materials.get('kyoto_'+name) or pf.simple_mat('kyoto_'+name,c,.82 if i!=GOLD else .32)
        mats.append(m)
    pf.viewer_emission(mats[LIGHT],(1,.37,.07),1.75)
    pf.viewer_emission(mats[GOLD],(1,.42,.04),.14)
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
    def roof(self,x,y,z,w,d,h,ridge,m=BARK,flare=.78,gable=False,seg=12,rows=26,thick=1.0):
        # One closed shell of shrinking rectangular rings. Corner lift fades towards the ridge. A bark roof (hiwada)
        # has a thick, rounded eave and courses in two tones; a tiled roof a thinner dark lip.
        def ring(t,offset,inset=0.0):
            a=(w*(1-t)+ridge*t)/2-inset
            b=max(.08,d*(1-t)/2-inset)
            pts=[]
            for side in range(4):
                for j in range(seg):
                    u=2*j/seg-1
                    X,Y=((u,-1),(1,u),(-u,1),(-1,-u))[side]
                    lift=flare*(abs(X*Y)**4)*(1-t)**2
                    pts.append(self.b.verts.new((x+a*X,y+b*Y,z+offset+h*(.48*t+.52*t*t)+lift)))
            return pts
        N=4*seg
        def patch(i,j):                          # old cypress bark: soft uneven patches, rustier toward the ridge, faint courses
            q=(out[i][j-1].co+out[i+1][j].co)*.5
            n=noise.noise(Vector((q.x*.21+7.3,q.y*.21,q.z*.33)))+.45*noise.noise(Vector((q.x*.8,q.y*.8+3.1,q.z*1.3)))
            if n>(.12 if i>len(out)-10 else .36):return BARKR
            return BARK2 if n<-.24 or i%5==0 else BARK
        bark=m==BARK
        deep=thick*(1.35 if bark else 1)       # a thicker bark edge, drawn down only: the bargeboards stay clear of it
        lip=[(-.86,.62),(-.80,.22),(-.62,.02),(-.34,0),(-.14,.01),(-.02,.05)] if bark else [(-.46,.45),(-.34,.04),(-.14,0),(-.02,.04)]
        out=[ring(0,o*deep,i*thick) for o,i in lip]
        out+=[ring(i/rows,.02) for i in range(rows+1)]
        def face(vs,c):
            self.b.faces.new(vs).material_index=c
        for i,(lo,hi) in enumerate(zip(out,out[1:])):
            if i<len(lip)-1:
                c=(DARK if i==0 else BARK2 if i<3 else BARK) if bark else (DARK if i==0 else m)
            elif bark:
                c=None
            else: c=m
            for j in range(N):
                face((lo[j-1],lo[j],hi[j],hi[j-1]),patch(i,j) if c is None else c)
        center=self.b.verts.new((x,y,z+lip[0][0]*deep))
        for j in range(N):face((center,out[0][j],out[0][j-1]),DARK)
        face(out[-1],m)
        # the ridge: stacked dark tiles with a row of round caps and an upturned end tile at each side
        big=min(1.0,max(.45,h/8))
        self.box(x,y,z+h+.18*big,ridge+.6*big,.62*big,.46*big,CAP)
        self.box(x,y,z+h+.47*big,ridge+.3*big,.40*big,.14*big,CAP)
        if seg>=8:
            n=max(2,int(ridge/.55))
            for i in range(n+1):
                self.box(x-ridge/2+ridge*i/n,y,z+h+.61*big,.2*big,.5*big,.17*big,CAP)
        for s in [-1,1]:
            e=x+s*(ridge/2+.3*big)
            self.box(e,y,z+h+.34*big,.3*big,.9*big,.82*big,CAP)
            self.box(e+s*.06*big,y,z+h+.88*big,.26*big,.34*big,.42*big,CAP)
        if m==CAP and seg>=8:                                   # hip ridges of a tiled roof
            for k in (0,seg,2*seg,3*seg):
                for i in range(len(lip),len(out)-1):
                    self.bar(out[i][k].co,out[i+1][k].co,.2*big,CAP)
        if gable:
            # Curved bargeboards, filled timber pediment and a small gilt pendant.
            front=y-d/2+.74
            for i in range(-18,19):
                u=abs(i)/18
                self.box(x+i*w/42,front,z+.5*h*(1-u)**2,w/41,.28,.32+h*(1-u)**2,DARK)
            for s in [-1,1]:
                def point(u):return (x+s*w*.48*u,front-.2,z+h*(1-u)**2+flare*u**5)
                for i in range(12):
                    p,q=point(i/12),point((i+1)/12)
                    self.bar(p,q,.30,WOOD)
                    self.bar((p[0],p[1],p[2]+.3),(q[0],q[1],q[2]+.3),.34,BARK2)
                self.bar((x,front-.21,z+h*.62),(x+s*.6,front-.21,z+h*.36),.09,GOLD)
            for k,(half,up) in enumerate(((1.7,.40),(1.25,.48),(.8,.56),(.4,.64))):      # the gilt carving under the peak
                for t in (-1,1):self.box(x+t*half*.5,front-.2,z+h*up,half*.9,.07,.13+.03*k,GOLD)
            self.box(x,front-.18,z+h*.66,.26,.24,h*.36,WOOD)
            self.box(x,front-.31,z+h*.66,.14,.06,.34,GOLD)
    def finish(self,name,xyz=(0,0,0),angle=0):
        self.b.transform(Matrix.Translation(xyz) @ Matrix.Rotation(angle,4,'Z'))
        return pf.mesh_obj(name,self.b,palette())

def build(mp):
    a=Model()
    B=a.box
    # Deck datum +2.25. The valley falls to -10.75.
    B(0,1.5,1.92,35.8,27,.66)
    B(0,-18.25,1.93,16,12.5,.6,DARK)
    for i in range(25): B(0,-12.25-i*.5,2.245,16,.485,.03,PLANK if i%3 else OAK)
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
            a.post(x,y,f+.35,1.72,.43,GREY)
            B(x,y,1.32,1.45,.98,.48,DARK)
        for z in (-8.1,-5.45,-2.8,-.15,1.08):
            for y in (-20.75,-16.25,-12):B(x,y,z,.31,3.78,.38,GREY)
            B(x,-23.62,z,.28,.5,.34,GREY)                      # the tie beams run through the posts, each end under its own little board
            B(x,-23.66,z+.25,.62,.62,.07,OAK)
    for y in (-23,-18.5,-14):
        for z in (-8.4,-5.75,-3.1,-.45,1.35):
            for x in (-6,-3,0,3,6):B(x,y,z,2.26,.39,.4,GREY)
            for s in (-1,1):B(s*8.1,y,z,.5,.34,.34,GREY); B(s*8.15,y,z+.25,.62,.62,.07,OAK)
    for s in (-1,1):
        for x in (9.4,13,16.55):
            for y in (-18.5,-14):
                a.post(x*s,y,ground(x*s,y),1.7,.38,GREY)
        for y in (-18.5,-14):
            for z in (-5.75,-3.1,-.45,1.3):
                for left,right in [(7.5,9.4),(9.4,13),(13,16.55)]:
                    B(s*(left+right)/2,y,z,right-left-.64,.35,.37,GREY)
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
    mp.extra_trees=slope(mp)
    autumn_colours()
    rng=random.Random(1633)
    for _ in range(40000):
        x,y=rng.uniform(-340,340),rng.uniform(-340,340)
        if abs(x)<24 and -27<y<23 or abs(x+105)<10 and abs(y-24)<10:continue
        if in_slope(x,y):continue
        if math.hypot(x-42,y+62)<18:continue            # the first view's camera
        if 15<x<36 and -56<y<-37:continue                 # the Otowa falls
        if math.hypot(x+150,y-65)<13 or -190<x<-148 and 40<y<76 or math.hypot(x+126,y-33)<10:continue   # the two vermilion gates
        if x<-161 or mp.in_building(x,y) or mp.in_water(x,y):continue
        road=mp.road_near(x,y)
        if road and road[0]<1.6:continue
        mp.extra_trees.append((x,y,0,rng.uniform(.51,1.03),rng.choice((0,0,1,1,1,1,1,2,4,4)),rng.random()*6.28))
    return {'height':19}


def in_slope(x,y):
    return -46<x<38 and -76<y<-22 or 18<abs(x)<30 and -24<y<8


# height, crown radius at scale 1 of the engine's tree kinds (round: the maples and cherries; broad; tall; conifer)
SHAPE={0:(10.3,4.7),1:(8.0,3.3),2:(11.2,2.5),4:(14.0,3.1)}
CAMERAS=[(42,-62,13),(7,-52,0),(4,-72,9),(19,-47,10),(76,-155,94)]
# what has to stay in sight: the Otowa falls and their line, and the front edge of the stage
TARGETS=[((24,-46,-4.5),CAMERAS),((27,-46,-4),CAMERAS),((20,-50,-6),CAMERAS[:3]),
         ((-6,-25,1.6),CAMERAS),((0,-25,1.6),CAMERAS),((6,-25,1.6),CAMERAS),((-5,-24,-3.5),[(7,-52,0)]),((3,-24,-3.5),[(7,-52,0)]),
         ((-150,65,-5),[(-178,50,0)]),((-150,60,-9),[(-178,50,0)]),((-155,65,-10),[(-178,50,0)])]


def slope(mp):
    """The dense maples (with cherries) of the valley below the stage, their tops just under the stage floor (cc_05,
    cc_01, cc_04): real tree sizes, so the lower posts are hidden. The mapped path, the falls terrace and the lines of
    sight to the falls and the stage edge stay open. Places and sizes are art direction from the photos."""
    rng=random.Random(807)
    c,s=math.cos(math.radians(9)),math.sin(math.radians(9))
    def hall_gap(x,y):                       # distance from the hall's posts and stage (its own turned frame)
        lx,ly=c*x+s*y,-s*x+c*y
        best=1e9
        for x0,y0,x1,y1 in ((-7.9,-24.4,7.9,-12),(-17.9,-19.6,17.9,13)):
            best=min(best,math.hypot(max(x0-lx,0,lx-x1),max(y0-ly,0,ly-y1)))
        return best
    out,taken=[],[]
    def hides(x,y,r,top):
        for t,cams in TARGETS:
            for cam in cams:
                dx,dy,dz=(cam[i]-t[i] for i in range(3))
                L2=dx*dx+dy*dy
                u=max(0.0,min(1.0,((x-t[0])*dx+(y-t[1])*dy)/L2))
                if math.hypot(t[0]+dx*u-x,t[1]+dy*u-y)<r*.8 and t[2]+dz*u<top:return True
        return False
    for tries in range(9000):
        x,y=rng.uniform(-46,38),rng.uniform(-76,8)
        if not in_slope(x,y):continue
        if 17<x<35 and -55<y<-38:continue                        # the falls terrace
        if math.hypot(x-7,y+52)<7.5 or math.hypot(x-6,y+39)<4.5:continue      # the stage and approach cameras
        if mp.in_building(x,y) or mp.in_water(x,y):continue
        kind=rng.choice((1,1,1,1,1,1,0,0,2,4) if tries%4 else (1,1,1,0))
        H,R=SHAPE[kind]
        g=pf.gz(x,y)
        gap=hall_gap(x,y)
        top=1.1-rng.uniform(0,2.6)-max(0.0,gap-8)*.11            # the stage floor is at 2.25
        sc=min(1.1,max(.42,(top-g)/H))*rng.uniform(.9,1.04)
        r=R*sc
        if gap<r*.75:
            sc=gap/.75/R
            r=R*sc
            if sc<.3:continue
        road=mp.road_near(x,y)
        if road and road[0]<.7+r*.45:continue
        if any(math.hypot(x-a,y-b)<(r+q)*.52 for a,b,q in taken):continue
        if hides(x,y,r,g+H*sc):
            sc*=.5
            r=R*sc
            if hides(x,y,r,g+H*sc):continue
        taken.append((x,y,r))
        out.append((x,y,0,sc,kind,rng.random()*6.28))
    # the dark cedars that stand in front of the lattice (cc_04)
    for lx,ly,sc in ((2.0,-31.5,.86),(4.6,-29.5,1.0),(7.4,-32.0,.80),(-13.5,-28.5,.92),(-16.0,-31.0,.80)):
        x,y=c*lx-s*ly,s*lx+c*ly
        road=mp.road_near(x,y)
        if not (road and road[0]<1.2):out.append((x,y,0,sc,4,rng.random()*6.28))
    n=len(out)
    # low maples and shrubs between the posts and round the footings, so no lawn shows under the stage
    for i in range(-18,19,1):
        for j in range(20):
            lx,ly=i*1.0+rng.uniform(-.6,.6),-24.0+j*.9+rng.uniform(-.5,.5)
            if abs(lx)>17.5 or ly>-8 or rng.random()<.45:continue
            x,y=c*lx-s*ly,s*lx+c*ly
            road=mp.road_near(x,y)
            if road and road[0]<.8 or mp.in_water(x,y):continue
            out.append((x,y,0,rng.uniform(.18,.36) if ly>-20 else rng.uniform(.25,.46),1,rng.random()*6.28))
    pf.log('kyoto: slope planted with %d trees and %d shrubs'%(n,len(out)-n))
    return out


def autumn_colours():
    """The page gives each tree its autumn colour from its place in the tree list. Kiyomizu's maples under the stage are
    crimson and the wooded hill behind is mostly still green (cc_04), so the list is put in an order that does that: the
    same trees, the same places, no extra bytes. If the page's rule ever changes, the colours only fall back to mixed."""
    import pf_export
    if getattr(pf_export.export,'kyoto',False):return
    plain=pf_export.export
    def colour(i):
        r=math.sin(i*12.9898)*43758.5453
        pk=((r-math.floor(r))*7.31+.13)%1
        return 'yellow' if pk<.22 else 'orange' if pk<.45 else 'red' if pk<.65 else 'tan' if pk<.82 else 'green'
    def export(mp,B,trees,H,life=None):
        free={}
        def light(i):                                     # the page's own brightness for tree i: the dark ones go to the maples near the hall
            r=math.sin(i*12.9898)*43758.5453
            return r-math.floor(r)
        for i in sorted(range(len(trees)),key=light,reverse=True):free.setdefault(colour(i),[]).append(i)
        out=[None]*len(trees)
        rng=random.Random(11)
        near=(('red',.64),('orange',.20),('yellow',.08),('green',.08))
        far=(('green',.50),('tan',.20),('red',.12),('orange',.10),('yellow',.08))
        rest=[]
        for t in sorted(trees,key=lambda t:(t[4]>2,math.hypot(t[0],t[1]))):
            if t[4]>2:rest.append(t);continue
            u,acc=rng.random(),0
            for want,share in (near if math.hypot(t[0],t[1]+25)<120 else far):
                acc+=share
                if u<acc:break
            if free.get(want):out[free[want].pop()]=t
            else:rest.append(t)
        holes=(i for i,t in enumerate(out) if t is None)
        for t in rest:out[next(holes)]=t
        return plain(mp,B,out,H,life)
    export.kyoto=True
    pf_export.export=export
