"""Temple precinct, centred on OSM footprints."""
import runpy,os,math
import pf_core as pf
Model=runpy.run_path(os.path.join(os.path.dirname(__file__),'landmark.py'))['Model']

def build(mp):
    a=Model()
    x,y=-105,24
    base=pf.gz(x,y)
    a.box(0,0,-.52,13,13,1.6,9)
    for i in range(3):
        z=.22+6.55*i
        w=10-1.2*i
        a.box(0,0,z+2.13,w,w,4.3,8)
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
        a.roof(0,0,z+4.92,w+5,w+5,3.38,.55,4,1.17)
    a.post(0,0,21.82,22.72,.16,4)
    for i in range(8):a.post(0,0,22.90+i*.68,23.4+i*.68,.16,4)
    a.post(0,0,28.34,30.8,.16,4)
    for i in range(9):a.post(0,0,22.7+i*.68,22.91+i*.68,1-i*.072,4)
    a.post(0,0,30.7,31.05,.28,5)
    a.finish('Sanjunoto',(x,y,base),.34)
    for x,y,w,d in [(-37,7,15,15),(-61,10,12,11),(-84,21,16,15),(57,9,12,12),
                    (56,-10,14,13),(52,-30,14,16),(-81,41,15,12),(-34,-7,25,6),(1,25,10,7),(1,40,11,8)]:
        a=Model()
        floor=pf.gz(x,y)
        low=min(pf.gz(x+i*w*.5,y+j*d*.5) for i in [-1,1] for j in [-1,1])-floor-1
        a.box(0,0,low/2,w,d,1-low,9)
        a.box(0,0,2.45,w*.93,d*.9,4,0)
        for j in range(9):
            X=w*(j-4)/9
            a.box(X,-d*.46,2.6,w*.082,.16,2.9,8 if j%3 else 1)
            a.box(X,-d*.5,2.67,.22,.22,4.5,0)
        a.box(0,-d*.5,4.31,w,.45,.49,1)
        a.roof(0,0,4.83,w+3,d+3,min(d*.29,4.4),w*.45,4)
        a.finish('Hall_%s_%s'%(x,y),(x,y,floor),.15 if x<0 else -.05)
