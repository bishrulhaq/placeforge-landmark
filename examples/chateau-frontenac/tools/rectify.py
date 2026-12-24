"""Flatten a wall from a solved photo: metre grid, heights above sea level.
rectify.py cam ax ay bx by z0 z1 out.png [px_per_m] ; a = left end, b = right end seen from outside. RT mode: cyl cx cy r a0 a1"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fcam import *
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates
_im={}
def img(k):
    if k not in _im: _im[k]=np.array(Image.open(os.path.join(HERE,cams()[k]["photo"])).convert("RGB"))
    return _im[k]
def sample(k,P,h,w):
    im=img(k); H,W=im.shape[:2]; q=proj(cams()[k]["q"],P.reshape(-1,3),W,H)
    return np.stack([map_coordinates(im[...,c].astype(np.float32),[q[:,1]-.5,q[:,0]-.5],order=1,mode="constant").reshape(h,w) for c in range(3)],-1).astype(np.uint8)
def grid(I,L,z0,z1,s,step=1):
    d=ImageDraw.Draw(I); w,h=I.size
    for m in range(0,int(L)+1):
        if m%5==0: d.line((m*s,0,m*s,h),fill=(255,0,0)); d.text((m*s+2,2),str(m),fill=(255,0,0))
        else: d.line((m*s,0,m*s,8),fill=(255,0,0)); d.line((m*s,h-8,m*s,h),fill=(255,0,0))
    for m in range(math.ceil(z0),int(z1)+1):
        y=(z1-m)*s
        if m%5==0: d.line((0,y,w,y),fill=(0,0,255)); d.text((2,y+1),str(m),fill=(0,0,255))
        else: d.line((0,y,10,y),fill=(0,0,255)); d.line((w-10,y,w,y),fill=(0,0,255))
    return I
def wall(k,a,b,z0,z1,s=30,g=True):
    L=math.hypot(b[0]-a[0],b[1]-a[1]); w,h=int(L*s),int((z1-z0)*s); u=(np.arange(w)+.5)/s; z=z1-(np.arange(h)+.5)/s; U,Z=np.meshgrid(u,z)
    I=Image.fromarray(sample(k,np.stack([a[0]+(b[0]-a[0])*U/L,a[1]+(b[1]-a[1])*U/L,Z],-1),h,w)); return grid(I,L,z0,z1,s) if g else I
def cyl(k,cx,cy,r,a0,a1,z0,z1,s=30):
    """a0..a1 degrees, clockwise seen from above = left to right from outside means a0 > a1"""
    L=abs(a1-a0)*math.pi/180*r; w,h=int(L*s),int((z1-z0)*s); u=(np.arange(w)+.5)/w; z=z1-(np.arange(h)+.5)/s; U,Z=np.meshgrid(u,z); A=np.radians(a0+(a1-a0)*U)
    return grid(Image.fromarray(sample(k,np.stack([cx+r*np.cos(A),cy+r*np.sin(A),Z],-1),h,w)),L,z0,z1,s)
if __name__=="__main__":
    v=sys.argv[1:]
    if v[1]=="cyl": I=cyl(v[0],*[float(q) for q in v[2:9]],float(v[10]) if len(v)>10 else 30); I.save(v[9])
    else: f=[float(q) for q in v[1:7]]; I=wall(v[0],f[:2],f[2:4],f[4],f[5],float(v[8]) if len(v)>8 else 30); I.save(v[7])
    print(I.size)
