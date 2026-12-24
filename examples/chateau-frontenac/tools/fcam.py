"""Photo cameras for the hotel, solved from lidar points (x, y, z above sea level) and photo pixels."""
import json,math,numpy as np,os
from scipy.optimize import least_squares
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def proj(q,P,W,H):
    x,y,z,yaw,pit,f=q[:6]; rol=q[6] if len(q)>6 else 0.0; d=np.asarray(P,float).reshape(-1,3)-[x,y,z]
    cy,sy=math.cos(yaw),math.sin(yaw); fw=d[:,0]*sy+d[:,1]*cy; rt=d[:,0]*cy-d[:,1]*sy; up=d[:,2]
    cp,sp=math.cos(pit),math.sin(pit); F=fw*cp+up*sp; U=-fw*sp+up*cp; cr,sr=math.cos(rol),math.sin(rol); rt,U=rt*cr+U*sr,-rt*sr+U*cr
    return np.stack([W/2+f*rt/F,H/2-f*U/F],1)
def solve(pts,W,H,q0,roll=False):
    P=[p[0] for p in pts]; I=np.array([p[1] for p in pts],float); w=np.array([p[2] if len(p)>2 else (1,1) for p in pts],float)
    q0=list(q0)+([0.0] if roll else [])
    r=least_squares(lambda q:((proj(q,P,W,H)-I)*w).ravel(),q0,loss="soft_l1",f_scale=W/400,x_scale=[50,50,20,.1,.05,q0[5]*.2]+([.02] if roll else [])); return r.x,proj(r.x,P,W,H)-I
def ray(q,W,H,col,row):
    x,y,z,yaw,pit,f=q[:6]; rol=q[6] if len(q)>6 else 0.0; a=(col-W/2)/f; b=(H/2-row)/f; cr,sr=math.cos(rol),math.sin(rol); a,b=a*cr-b*sr,a*sr+b*cr
    cp,sp=math.cos(pit),math.sin(pit); fw=cp-b*sp; up=sp+b*cp
    return np.array([x,y,z]),np.array([fw*math.sin(yaw)+a*math.cos(yaw),fw*math.cos(yaw)-a*math.sin(yaw),up])
def on_plane(q,W,H,col,row,p0,n):
    o,d=ray(q,W,H,col,row); n=np.array([n[0],n[1],0.0]); t=((np.array([p0[0],p0[1],0])-o)@n)/(d@n); return o+t*d
CJ=os.path.join(HERE,"data","photo_cams.json")
def cams(): return json.load(open(CJ)) if os.path.exists(CJ) else {}
def save(k,q,photo,W,H):
    c=cams(); c[k]={"q":[float(v) for v in q],"photo":photo,"size":[W,H]}; json.dump(c,open(CJ,"w"),indent=1)
