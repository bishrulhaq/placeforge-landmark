"""Temple precinct, centred on OSM footprints."""
import runpy,os,math,random
import bmesh
import pf_core as pf
_L=runpy.run_path(os.path.join(os.path.dirname(__file__),'landmark.py'))
Model,BARK,CAP=_L['Model'],_L['BARK'],_L['CAP']

def build(mp):
    otowa()
    visitors(mp)
    a=Model()
    x,y=-105,24
    base=pf.gz(x,y)
    a.box(0,0,-.52,13,13,1.6,9)
    for i in range(3):
        z=.22+6.55*i
        w=10-1.2*i
        a.box(0,0,z+2.13,w-.2,w-.2,4.3,1)
        for s in (-1,1):                      # each face: a vermilion door in the middle bay, green lattice windows beside it
            for turn in (0,1):
                def on(u,o,h,wu,wo,hh,m):
                    X,Y,A,B=(u,s*o,wu,wo) if turn==0 else (s*o,u,wo,wu)
                    a.box(X,Y,z+h,A,B,hh,m)
                e=w/2-.1
                on(0,e+.04,1.6,w*.23,.08,2.5,7)
                on(0,e+.1,1.6,.07,.05,2.5,1)
                for u in (-w*.355,w*.355):
                    on(u,e+.03,1.75,w*.19,.06,1.9,11)
                    for k in range(7):
                        on(u+(k-3)*w*.19/7.3,e+.09,1.75,.07,.07,1.9,1)
                    for h in (.76,2.74):
                        on(u,e+.11,h,w*.2,.1,.14,7)
                    on(u,e+.03,.36,w*.19,.06,.6,7)
                on(0,e+.03,3.38,w*.96,.06,.3,8)
        for s in (-1,1):
            for j in range(5):
                u=(j-2)*w/4
                for X,Y in ([(s*w/2,u),(u,s*w/2)] if 0<j<4 else [(s*w/2,u)]):
                    a.box(X,Y,z+1.64,.43,.43,2.39,7)
                    a.box(X,Y,z+3.53,.43,.43,.82,7)
            for h in (.32,2.97,4.06):
                a.box(0,s*w/2,z+h,w+1,.58,.32,7)
                a.box(s*w/2,0,z+h,.58,w+1,.32,7)
        a.box(0,0,z+4.32,w+2,w+2,.48,7)
        a.roof(0,0,z+4.92,w+5,w+5,3.38,.55,4,1.17,seg=12,rows=9,thick=.8)
    a.post(0,0,21.82,22.72,.16,4)
    for i in range(8):a.post(0,0,22.90+i*.68,23.4+i*.68,.16,4)
    a.post(0,0,28.34,30.8,.16,4)
    for i in range(9):a.post(0,0,22.7+i*.68,22.91+i*.68,1-i*.072,4)
    a.post(0,0,30.7,31.05,.28,5)
    a.finish('Sanjunoto',(x,y,base),.34)
    halls(mp)

def otowa():
    """Otowa-no-taki: three thin streams from stone spouts into a pool below an open stone pavilion.
    Place: the mapped pool at about (22, -46), which matches the Commons photo points (34.99437, 135.78517).
    Layout from Commons photos of the falls; every size is estimated."""
    zw,zp=-7.3,-6.1                                  # pool surface and the platform people stand on
    a=Model()
    B=a.box
    # raised basin with a dark water surface and flat stepping stones
    for x,y,w,d in [(19.8,-46,.4,6.4),(22.1,-49,4.6,.4),(22.1,-43,4.6,.4)]:
        B(x,y,(zw+.12-9.6)/2,w,d,zw+.12+9.6,9)
    B(22.3,-46,(zw-9.6-.06)/2,4.6,5.6,zw+9.6-.06,9)
    water=bmesh.new()
    pf.cube(water,(22.3,-46,zw-.03),(4.6,5.6,.06))
    pf.mesh_obj('Otowa basin',water,[pf.simple_mat('kyoto_otowa_basin',(.02,.055,.045),.12)])
    for y in (-47.4,-46,-44.6):
        for dx,dy,r in [(0,0,.34),(.62,-.36,.24),(.62,.36,.24)]:
            a.post(22.75+dx,y+dy,zw-.04,zw+.035,r,9)
    # platform, stone posts and rail along the pool side
    B(26.55,-46,(zp-9.6)/2,3.9,7.0,zp+9.6,9)
    for j in range(11):
        y=-49.3+j*.66
        B(24.75,y,zp+.3,.2,.2,.6,9)
    B(24.75,-46,zp+.66,.24,6.9,.14,9)
    for x in (25.35,28.0):                          # clear of the low rail on the pool side
        for y in (-48.2,-43.8):
            a.post(x,y,zp,zp+2.75,.22,9)
        B(x,-46,zp+2.9,.42,5.2,.32,9)
    for y in (-47.4,-46,-44.6):
        B(26.0,y,zp+3.14,4.6,.3,.22,9)
        B(23.75,y,zp+3.02,.55,.2,.14,9)                # the spout
    # gabled roof, the gable toward the pool
    def face(pts,m):
        a.b.faces.new([a.b.verts.new(p) for p in pts]).material_index=m
    for s in (-1,1):
        face([(23.9,-46+s*3.0,zp+3.22),(28.8,-46+s*3.0,zp+3.22),(28.8,-46,zp+4.25),(23.9,-46,zp+4.25)][::s],4)
        face([(23.9,-46+s*3.0,zp+3.34),(23.9,-46,zp+4.37),(28.8,-46,zp+4.37),(28.8,-46+s*3.0,zp+3.34)][::s],4)
        a.bar((23.9,-46+s*3.0,zp+3.26),(23.9,-46,zp+4.3),.17,9)
    B(26.35,-46,zp+4.37,5.0,.28,.2,9)
    # retaining wall behind, and the small vermilion shrine on top of it
    B(29.5,-46,(-2.6-9.6)/2,1.1,14,7.0,9)
    B(32.0,-46,(-2.6-9.6)/2,3.9,8,7.0,9)
    for j in range(9):
        for k in range(14):
            B(28.93,-52.5+k+.5*(j%2),-8.4+j*.68,.06+.05*((j*5+k*3)%3),.9,.6,9)
    B(31.6,-46,-1.5,2.4,3.0,2.2,7)
    for y in (-47.3,-46,-44.7):
        B(30.36,y,-1.5,.12,.22,2.2,8)
    a.roof(31.6,-46,-.45,4.2,4.8,1.5,1.4,4,.3,seg=6,rows=6,thick=.5)
    a.finish('Otowa')
    if hasattr(pf,'fall'):
        for i,y in enumerate((-47.4,-46,-44.6)):
            pf.fall([(23.47,y,zp+3.0),(23.25,y,zp+2.7),(23.02,y,zp+1.4),(22.86,y,zw+.03)],.09,name='Otowa stream %d'%(i+1))
    if hasattr(pf,'stand'):
        for y,t in [(-47.45,-6),(-46.6,5),(-45.95,-3),(-45.2,7),(-44.55,-5)]:     # reaching for the water
            pf.stand(25.2,y,zp,270+t)
        for i in range(5):                                                         # waiting behind them
            pf.stand(26.4+.25*(i%2),-48.4+i*1.15,zp,270+40*math.sin(2.7*i))
        for i in range(9):                                                         # the line on the path below
            x,y=24.0-.85*i,-50.4-.12*i
            pf.stand(x,y,pf.gz(x,y)+.1,(0 if i==0 else 82)+9*math.sin(3.1*i))


def visitors(mp):
    """People on the great stage and on the mapped paths (walks of the engine: pf.walk, pf.stand)."""
    if not hasattr(pf,'walk'):
        return
    c,s=math.cos(math.radians(9)),math.sin(math.radians(9))
    def at(x,y,z=2.26):                              # stage coordinates (the hall is turned 9 degrees) to the world
        return (c*x-s*y,s*x+c*y,z)
    def stage(x0,x1,y,n,w):
        pf.walk([at(x0+(x1-x0)*k/6,y) for k in range(7)],people=n,width=w)
    stage(-16.6,16.6,-13.4,8,1.0)                   # across both wings, between the two rows of posts
    stage(-16.4,16.4,-8.8,10,2.0)                   # in front of the hall
    # the great stage is packed (cc_01, cc_05): standing groups, thickest along the rail, looking out over the valley
    rng=random.Random(1633)
    posts=[(sx*13+dx,-17.65) for sx in (-1,1) for dx in (-3.8,0,3.8)]
    def crowd(x0,x1,y0,y1,fill,look=171):
        ny,nx=int((y1-y0)/.72)+1,int((x1-x0)/.68)+1
        for j in range(ny):
            for i in range(nx):
                x,y=x0+i*.68+rng.uniform(-.18,.18),y0+j*.72+rng.uniform(-.16,.16)
                if rng.random()>fill*(1 if j<2 else .62) or any(math.dist((x,y),q)<.75 for q in posts):continue
                x2,y2,z=at(x,y)
                pf.stand(x2,y2,z,look+rng.uniform(-14,14) if j<2 else rng.uniform(0,360))
    crowd(-7.4,7.4,-23.95,-16.6,.72)                 # the projecting stage
    for side in (-1,1):crowd(*sorted((side*8.6,side*17.3)),-19.15,-15.2,.66)
    # mapped paths and stairs, cut wherever they meet something this scene builds
    def free(x,y):
        lx,ly=c*x+s*y,-s*x+c*y
        if abs(lx)<19.5 and -26<ly<17: return False              # hall, stage and its posts
        if math.hypot(x+105,y-24)<8.5: return False             # pagoda
        if 18.5<x<34.5 and -54<y<-38: return False              # the falls
        if any(mp.in_building(x+i,y+j) for i in (-1.2,1.2) for j in (-1.2,1.2)): return False
        if math.hypot(x+150,y-65)<9 or math.hypot(x+126,y-33)<8: return False
        return not (mp.in_building(x,y) or mp.in_water(x,y))
    total=0
    for r in mp.roads:
        if not r['foot']: continue
        run=[]
        pts=[]
        for p,q in zip(r['p'],r['p'][1:]):
            n=max(1,int(math.dist(p,q)/1.5))
            pts+=[(p[0]+(q[0]-p[0])*k/n,p[1]+(q[1]-p[1])*k/n) for k in range(n)]
        pts.append(tuple(r['p'][-1]))
        for p in pts+[None]:
            if p is not None and math.hypot(*p)<150 and free(*p):
                run.append(p)
                continue
            L=sum(math.dist(a,b) for a,b in zip(run,run[1:]))
            if L>7:
                near=math.hypot(*run[len(run)//2])<75
                n=max(1,round(L/(7.5 if near else 15)))
                pf.walk([(x,y,pf.gz(x,y)+.08) for x,y in run],people=n,width=1.3)
                total+=n
            run=[]
    pf.log('kyoto: %d visitors on the mapped paths'%total)


def halls(mp):
    """Every mapped building that place.json drops inside the radius, rebuilt on its own footprint as the Japanese
    hall, gate or house it is: pitched tiled or cypress-bark roofs, timber and plaster walls. Footprints and heights are
    the map's (PLATEAU); roof form, material and colour are judged from the photos or estimated (see RESEARCH.md)."""
    drops=[r['at'] for r in (pf.cfg('neighbours',[]) or []) if r.get('drop') and r.get('at')]
    done=set()
    houses=[]
    del ROOFS[:]
    for at in drops:
        best=min(mp.buildings,key=lambda b:math.dist(centre(b['p']),at))
        if math.dist(centre(best['p']),at)>2 or id(best) in done:continue
        done.add(id(best))
        cx,cy=centre(best['p'])
        if mp.kept_out(cx,cy):continue                 # the hall, stage, pagoda and falls are modelled on their own
        name=(best.get('name_en') or '')
        if name=='Nio Gate':gate(mp,best,two=True)
        elif name=='West Gate':gate(mp,best,two=False)
        else:houses.append(best)
    for b in sorted(houses,key=lambda b:-math.prod(frame(b['p'])[3:])):house(mp,b)      # the large halls take their room first
    pf.log('kyoto: %d mapped buildings rebuilt as halls and houses'%len(done))


ROOFS=[]                                              # (corners in plan, floor) of every house roof laid so far


def corners(x,y,w,d,a):
    c,s=math.cos(a),math.sin(a)
    return [(x+i*w/2*c-j*d/2*s,y+i*w/2*s+j*d/2*c) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]


def depth(p,q):
    """How far two rectangles reach into each other in plan (separating axes); 0 when they are apart."""
    least=1e9
    for r in (p,q):
        for (x0,y0),(x1,y1) in zip(r,r[1:3]):
            n=math.hypot(x1-x0,y1-y0) or 1
            ax,ay=(x1-x0)/n,(y1-y0)/n
            a=[u*ax+v*ay for u,v in p]; b=[u*ax+v*ay for u,v in q]
            least=min(least,min(max(a),max(b))-max(min(a),min(b)))
            if least<=0:return 0
    return least


def fit(x,y,w,d,a):
    """A wing or a neighbour whose eaves would run through a roof already laid is drawn in, edge by edge, until the two
    only meet. None when less than a small house is left."""
    floor=pf.gz(x,y)
    for _ in range(80):
        def clash(x,y,w,d):
            over=min(2.0,.5+min(w,d)*.13)
            box=corners(x,y,w+2*over,d+2*over,a)
            return sum(depth(box,q) for q,f in ROOFS if abs(f-floor)<6 and depth(box,q)>.25)
        if not clash(x,y,w,d):break
        c,s=math.cos(a),math.sin(a)
        cuts=[(x+i*.25*c-j*.25*s,y+i*.25*s+j*.25*c,w-.5*abs(i),d-.5*abs(j)) for i,j in ((1,0),(-1,0),(0,1),(0,-1))]
        x,y,w,d=min(cuts,key=lambda r:(clash(*r),-r[2]*r[3]))
        if min(w,d)<3.5:return None
    else:return None
    if d>w:w,d,a=d,w,a+math.pi/2
    over=min(2.0,.5+d*.13)
    ROOFS.append((corners(x,y,w+2*over,d+2*over,a),floor))
    return x,y,w,d,a


def centre(p):
    return (sum(q[0] for q in p)/len(p),sum(q[1] for q in p)/len(p))


def frame(p):
    """The smallest rectangle round a footprint, its long side along local x: centre, width, depth, angle."""
    best=None
    for i in range(len(p)):
        (x0,y0),(x1,y1)=p[i],p[(i+1)%len(p)]
        if math.dist(p[i],p[(i+1)%len(p)])<.5:continue
        a=math.atan2(y1-y0,x1-x0)
        c,s=math.cos(a),math.sin(a)
        us=[x*c+y*s for x,y in p]; vs=[-x*s+y*c for x,y in p]
        w,d=max(us)-min(us),max(vs)-min(vs)
        if best is None or w*d<best[0]:best=(w*d,a,min(us),min(vs),w,d)
    _,a,u0,v0,w,d=best
    return a,u0,v0,w,d


def wings(p):
    """An L or T footprint as up to three rectangles (greedy on a 1 m raster of the outline), each to get its own roof."""
    a,u0,v0,w,d=frame(p)
    c,s=math.cos(a),math.sin(a)
    q=[(x*c+y*s-u0,-x*s+y*c-v0) for x,y in p]
    def inside(x,y):
        n=False
        for (x0,y0),(x1,y1) in zip(q,q[1:]+q[:1]):
            if (y0>y)!=(y1>y) and x<x0+(x1-x0)*(y-y0)/(y1-y0):n=not n
        return n
    nx,ny=max(1,round(w)),max(1,round(d))
    sx,sy=w/nx,d/ny
    cell={(i,j) for i in range(nx) for j in range(ny) if inside((i+.5)*sx,(j+.5)*sy)}
    total=len(cell) or 1
    left=set(cell); rects=[]
    while left and len(rects)<3 and len(left)>total*.1:
        best=None
        for j0 in range(ny):
            col=[True]*nx
            for j1 in range(j0,ny):
                col=[col[i] and (i,j1) in cell for i in range(nx)]
                i=0
                while i<nx:
                    if not col[i]:i+=1;continue
                    k=i
                    while k<nx and col[k]:k+=1
                    gain=sum((u,v) in left for u in range(i,k) for v in range(j0,j1+1))
                    if not best or gain>best[0]:best=(gain,i,j0,k,j1+1)
                    i=k
        if not best or best[0]<4:break
        _,i,j0,k,j1=best
        left-={(u,v) for u in range(i,k) for v in range(j0,j1)}
        U,V=u0+(i+k)/2*sx,v0+(j0+j1)/2*sy
        W,D,A=(k-i)*sx,(j1-j0)*sy,a
        if D>W:W,D,A=D,W,a+math.pi/2
        rects.append((U*c-V*s,U*s+V*c,W,D,A))
    if not rects:
        U,V=u0+w/2,v0+d/2
        W,D,A=(w,d,a) if w>=d else (d,w,a+math.pi/2)
        rects=[(U*c-V*s,U*s+V*c,W,D,A)]
    return rects


def house(mp,b):
    name=(b.get('name_en') or '')+' '+(b.get('name') or '')
    cx,cy=centre(b['p'])
    height=float(b.get('h') or 5.0)
    temple=b.get('k')=='shrine' or any(k in name for k in ('Hall','堂','Temple','院','Shrine','Gate','門','閣','Tower'))
    precinct=cx>-200
    red=any(k in name for k in ('Sutra Hall','Kurimitsu'))
    bark=temple and -90<cx<120 and -90<cy<70
    opened=b.get('k')=='roof' or 'Trellis' in name or 'Bell' in name
    plaster=0 if bark and not red else 8      # the halls beside the main hall are bare dark timber (cc_05), not white plaster
    for n,rect in enumerate(sorted(wings(b['p']),key=lambda r:-r[2]*r[3])):
        rect=fit(*rect)
        if rect is None:continue
        x,y,w,d,ang=rect
        a=Model()
        floor=pf.gz(x,y)
        c,s=math.cos(ang),math.sin(ang)
        low=min(pf.gz(x+(i*w*c-j*d*s)*.5,y+(i*w*s+j*d*c)*.5) for i in (-1,1) for j in (-1,1))-floor-.4
        a.box(0,0,(low+.35)/2,w+.5,d+.5,.35-low,9)
        eave=min(6.4,max(2.6,height*.52))-.03*n
        rise=max(1.1,min(height-eave,min(d*.34,5.6) if temple else min(d*.28,3.0)))
        post=7 if red else 0
        if opened:
            for i in (-1,0,1):
                for j in (-1,1):a.post(i*(w/2-.3),j*(d/2-.3),.3,eave+.3,.16,post)
            a.box(0,0,eave,w,d,.3,post)
        else:
            a.box(0,0,.3+(eave-.3)/2,w-.3,d-.3,eave-.3,8 if not precinct or red else 0)
            for long,half,face in ((w,d/2-.15,0),(d,w/2-.15,1)):
                k=max(1,round((long-.3)/(2.1 if temple else 1.7)))
                step=(long-.3)/k
                for s_ in (-1,1):
                    def on(u,o,z,wu,wo,h,m):
                        X,Y,A,B=(u,s_*o,wu,wo) if face==0 else (s_*o,u,wo,wu)
                        a.box(X,Y,z,A,B,h,m)
                    for i in range(k+1):on(-(long-.3)/2+i*step,half+.02,.3+(eave-.3)/2,.22,.2,eave-.3,post)
                    on(0,half+.02,eave-.32,long-.3,.16,.26,post)
                    for i in range(k):
                        u=-(long-.3)/2+(i+.5)*step
                        kind=(i+int(abs(cx)))%3
                        top=min(2.5,eave-.75)
                        if kind:                                          # lattice screen or window, plaster above
                            on(u,half+.01,.45+(top-.45)/2,step-.35,.06,top-.45,1)
                            m=max(3,int((step-.35)/.24))
                            for t in range(m):on(u-(step-.35)/2+(t+.5)*(step-.35)/m,half+.07,.45+(top-.45)/2,.055,.05,top-.45,post)
                        if eave-top>.8:on(u,half+.01,(top+eave-.45)/2,step-.3,.05,eave-.45-top,plaster)
        over=min(2.0,.5+d*.13)
        W,D=w+2*over,d+2*over
        big=min(d,w)>8
        a.roof(0,0,eave+.62,W,D,rise,max(.6,(W-D)+D*(.18 if temple else .42)),BARK if bark else CAP,
               .45 if temple else .2,seg=10 if big and precinct else 4,rows=14 if big and precinct else 5,
               thick=min(.9,.45+d*.04) if precinct else .45)
        a.finish('House_%d_%d_%d'%(round(cx),round(cy),n),(x,y,floor),ang)


def gate(mp,b,two):
    """The Nio-mon (two storeys) and the West Gate (Sai-mon): vermilion timber, white plaster, cypress-bark roofs
    (cc_21, cc_09). Position and footprint from the map, storey heights estimated from the photos."""
    a,u0,v0,w,d=frame(b['p'])
    c,s=math.cos(a),math.sin(a)
    U,V=u0+w/2,v0+d/2
    x,y=U*c-V*s,U*s+V*c
    if d>w:w,d,a=d,w,a+math.pi/2
    w,d=min(w,11.0),min(d,6.4)
    g=Model()
    floor=pf.gz(x,y)
    low=min(pf.gz(x+i*5,y+j*5) for i in (-1,1) for j in (-1,1))-floor-.5
    g.box(0,0,(low+.4)/2,w+2.2,d+2.6,.4-low,9)
    for k in range(5):                                     # stone steps down on both faces
        for s_ in (-1,1):g.box(0,s_*(d/2+1.45+k*.36),.4-.17*(k+1)-.2,w*.55,.36,.4,9)
    lower=5.6 if two else 5.0
    xs=(-w/2,-w*.19,w*.19,w/2)
    for X in xs:
        for Y in (-d/2,0,d/2):
            g.post(X,Y,.4,lower,.3,7)
            g.post(X,Y,.4,.55,.42,9)
    for s_ in (-1,1):                                      # the side bays: lattice niches below, plaster above
        X=s_*(w/2+w*.19)/2
        bay=w/2-w*.19
        g.box(X,0,.4+(lower-.4)/2,bay-.5,d*.45,lower-.4,8)
        for Y in (-d/2,d/2):
            g.box(X,Y*.86,1.65,bay-.55,.12,2.3,1)
            for t in range(8):g.box(X-(bay-.55)/2+(t+.5)*(bay-.55)/8,Y*.9,1.65,.09,.1,2.3,7)
            g.box(X,Y*.94,2.95,bay-.5,.18,.26,7)
            g.box(X,Y*.86,(3.1+lower)/2,bay-.55,.1,lower-3.1,8)
        for h in (1.5,3.4):                                # rails from post to post, not through them
            for t in (-1,1):g.box(s_*w/2,t*d/4,h,.2,d/2-.56,.3,7)
        for t in (-1,1):g.box(s_*(w/2-.2),t*d/4,.4+(lower-.4)/2,.1,d/2-.62,lower-.4,8)
        for k in range(5):g.box(s_*w/2,(k-2)*d/4.6,.95,.12,.12,1.1,7)
    for Y in (-d/2,0,d/2):
        g.box(0,Y,lower-.17,w+.4,.66,.4,7)                 # the head beam sits on the posts, wider than they are
    for k in range(3):                                     # bracket tiers
        g.box(0,0,lower+.16*(2*k+1),w+.5+.6*k,d+.5+.6*k,.18,7)
        for i in range(9):
            for s_ in (-1,1):g.box((i-4)*(w+.3+.6*k)/8.4,s_*(d/2+.32+.3*k),lower+.16*(2*k+1),.28,.24,.3,7)
    z=lower+1.0
    if two:
        g.box(0,0,z+.12,w+2.4,d+2.4,.22,7)                # the balcony and its rail
        for s_ in (-1,1):
            for h in (.6,1.05):
                g.box(0,s_*(d/2+1.1),z+h,w+2.3,.12,.12,7)
                g.box(s_*(w/2+1.1),0,z+h,.12,d+2.3,.12,7)
            for i in range(13):g.box((i-6)*(w+2.2)/12,s_*(d/2+1.1),z+.62,.14,.14,1.0,7)
            for i in range(9):g.box(s_*(w/2+1.1),(i-4)*(d+2.2)/8,z+.62,.14,.14,1.0,7)
        g.box(0,0,z+1.5,w-.8,d-.9,2.8,8)
        for i in range(7):
            X=(i-3)*(w-.8)/6
            for s_ in (-1,1):g.box(X,s_*(d/2-.45),z+1.5,.24,.18,2.8,7)
        for h in (.5,2.55):
            g.box(0,0,z+h,w-.6,d-.7,.22,7)
        for k in range(3):
            g.box(0,0,z+2.95+.17*(2*k),w+.1+.7*k,d+.1+.7*k,.2,7)
        z+=3.95
    else:
        z+=.1
    W,D,h=w+5.0,d+4.6,3.7 if two else 3.2
    ridge=(W-D)+D*.34
    g.roof(0,0,z+.55,W,D,h,ridge,BARK,.95,seg=12,rows=16,thick=1.0)
    for i in range(26):                                    # the vermilion rafter ends under the eaves
        X=(i-12.5)*(W-1.6)/26
        for s_ in (-1,1):g.box(X,s_*(D/2-1.0),z-.28,.13,1.1,.16,7)
    for s_ in (-1,1):                                      # the gable ends of the hip-and-gable roof
        X=s_*(ridge/2+.55)
        for k in range(8):
            half=1.7*(1-k/8)
            g.box(X,0,z+.55+h*.58+k*h*.052,.16,2*half,h*.056,7)
        for t in (-1,1):g.bar((X+s_*.1,t*1.95,z+.55+h*.56),(X+s_*.1,0,z+.55+h*1.02),.22,1)
    g.finish('Gate_%d_%d'%(round(x),round(y)),(x,y,floor),a)
