"""Washington Monument. Dimensions and approximations in RESEARCH.md."""
import math
import bmesh
import pf_core as pf

KEEP_OUT=[(0,0,41)]
TOP=169.294
DECK=152.4
BASE=16.8021
NECK=10.5029

def build(mp):
    colors=[(.78,.676,.536),(.875,.812,.7),(.62,.52,.44),(.038,.046,.055),
            (.53,.49,.433),(.6,.032,.027),(.024,.055,.19),(.94,.92,.88),(.96,.63,.21)]
    mats=[pf.simple_mat('mall_'+str(i),c,.77) for i,c in enumerate(colors)]
    for i in (0,1,2):
        pf.viewer_emission(mats[i],(1,.84,.59),(.14,.205,.12)[i])
    pf.viewer_emission(mats[8],(1,.63,.25),3)
    b=bmesh.new()
    def box(x,y,z,w,d,h,m):
        pf.cube(b,(x,y,z),(w,d,h),mat=m)
    def face(v,m):
        b.faces.new(v).material_index=m
    def ring(z,r):
        return [b.verts.new((x*r,y*r,z)) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    def width(z):
        if z<=DECK:return BASE+(NECK-BASE)*z/DECK
        return NECK*(TOP-z)/(TOP-DECK)
    lower=ring(0,BASE/2)
    face(lower[::-1],0)
    # Two-foot courses, with shallow recessed joints.
    for row in range(250):
        end=(row+1)*.6096
        material=0 if row<75 else 2 if row<77 else 1
        for z,inset,m in [(end-.014,0,material),(end,.012,2)]:
            upper=ring(z,width(z)/2-inset)
            for j in range(4):
                face([lower[j-1],lower[j],upper[j],upper[j-1]],m)
            lower=upper
    pf.mesh_obj('Mall shaft',b,mats)
    b=bmesh.new()
    bottom=ring(DECK,NECK/2)
    tip=b.verts.new((0,0,TOP))
    for j in range(4):face([bottom[j-1],bottom[j],tip],1)
    for side in [-1,1]:
        for x in [-1.52,1.52]:
            y=side*width(153.55)/2
            box(x,y,153.55,1.07,.26,.74,3)
            box(y,x,153.55,.26,1.07,.74,3)
    box(8.39,0,1.22,.12,1.73,2.44,3)
    # Glass entry pavilion on the east face
    box(11.55,0,2.9,6.7,8.7,.21,4)
    for y in [-4.2,4.2]:
        box(11.55,y,1.4,6.65,.12,2.8,3)
    for i in range(-4,5):
        box(14.8,i,1.4,.09,.09,2.8,4)
    pf.mesh_obj('Pyramidion and entrance',b,mats)
    b=bmesh.new()
    # Plaza and two rings of paving
    # Fit the plaza around the shaft footprint instead of crossing the marble.
    inner=[]
    for j in range(120):
        a=j*math.pi/60
        x,y=math.cos(a),math.sin(a)
        r=(BASE/2+.01)/max(abs(x),abs(y))
        inner.append(b.verts.new((r*x,r*y,.045)))
    for radius,z,mat in [(34,.045,4),(35,.045,1),(39,.045,4)]:
        edge=[b.verts.new((radius*math.cos(i*math.pi/60),radius*math.sin(i*math.pi/60),z)) for i in range(120)]
        for j in range(120):
            face([inner[j-1],edge[j-1],edge[j],inner[j]],mat)
        inner=edge
    for i in range(50):
        a=(i+.5)*math.pi/25
        x,y=36.5*math.cos(a),36.5*math.sin(a)
        box(x,y,5.10,.105,.105,9.2,4)
        box(x,y,.2725,.5,.5,.455,4)
        box(x,y,9.76,.17,.17,.17,8)
        def point(u,v):
            return b.verts.new((x+2.74*u,y+.21*math.sin(8*u+a),9.6-1.45*v-.13*u))
        for j in range(13):
            for k in range(10):
                u,v=k/10,j/13
                face([point(u,v),point(u+.1,v),point(u+.1,v+1/13),point(u,v+1/13)],6 if k<4 and j<7 else 7 if j%2 else 5)
        # 50 white stars on the blue canton: 9 rows of 6 and 5, on both faces of the cloth
        def star(u,v,r,side):
            o=.012*side
            def at(uu,vv):
                return b.verts.new((x+2.74*uu,y+.21*math.sin(8*uu+a)+o,9.6-1.45*vv-.13*uu))
            du,dv=r/2.74,r/1.45
            for rr,pts in ((1.0,((du,0),(0,dv),(-du,0),(0,-dv))),(.62,((du*.7,dv*.7),(-du*.7,dv*.7),(-du*.7,-dv*.7),(du*.7,-dv*.7)))):
                vs=[at(u+pu,v+pv) for pu,pv in pts]
                if side<0: vs=vs[::-1]
                face(vs,7)
        for row in range(9):
            n=6 if row%2==0 else 5
            for col in range(n):
                u=.4*(col+(.5 if n==6 else 1.0))/6; v=7/13*(row+.5)/9
                for side in (1,-1): star(u,v,.034,side)
    pf.mesh_obj('Flag circle',b,mats)
    return {'height':TOP}
