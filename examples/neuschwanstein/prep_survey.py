"""Bavarian survey data (Bayerische Vermessungsverwaltung, CC BY 4.0) -> data/dem1.npz (1 m ground round the castle),
data/lod2.json (surveyed building solids in local metres). Run once after downloading data/dgm1, data/lod2."""
import json, math, glob, re, os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
import xml.etree.ElementTree as ET
from scipy.interpolate import RegularGridInterpolator
H=os.path.dirname(os.path.abspath(__file__)); P=json.load(open(H+"/place.json")); LAT,LON=P["lat"],P["lon"]
KY,KX=110574.0,111320.0*math.cos(math.radians(LAT))
def utm(lat,lon,z=32):
    a=6378137.0;f=1/298.257223563;k0=.9996;e2=f*(2-f);ep=e2/(1-e2)
    p=np.radians(lat);l=np.radians(np.asarray(lon)-(z*6-183))
    N=a/np.sqrt(1-e2*np.sin(p)**2);T=np.tan(p)**2;C=ep*np.cos(p)**2;A=np.cos(p)*l
    M=a*((1-e2/4-3*e2**2/64-5*e2**3/256)*p-(3*e2/8+3*e2**2/32+45*e2**3/1024)*np.sin(2*p)+(15*e2**2/256+45*e2**3/1024)*np.sin(4*p)-(35*e2**3/3072)*np.sin(6*p))
    return (k0*N*(A+(1-T+C)*A**3/6+(5-18*T+T*T+72*C-58*ep)*A**5/120)+500000,
            k0*(M+N*np.tan(p)*(A*A/2+(5-T+9*C+4*C*C)*A**4/24+(61-58*T+T*T+600*C-330*ep)*A**6/720)))
def fwd(x,y): return utm(LAT+np.asarray(y)/KY, LON+np.asarray(x)/KX)
E0,N0=fwd(0.0,0.0)
# local affine: utm -> local (accurate to centimetres over 3 km)
ex,nx_=fwd(1000.0,0.0); ey,ny_=fwd(0.0,1000.0)
J=np.array([[ex-E0,ey-E0],[nx_-N0,ny_-N0]])/1000.0; JI=np.linalg.inv(J)
def inv(e,n):
    d=JI@np.vstack([np.asarray(e,float)-E0,np.asarray(n,float)-N0]); return d[0],d[1]
def dem():
    big=np.full((4000,4000),np.nan,np.float32)          # row 0 = north 5271000, col 0 = east 630000
    for f in glob.glob(H+"/data/dgm1/*.tif"):
        x,y=map(int,re.findall(r"(\d+)_(\d+)",os.path.basename(f))[0]); a=np.array(Image.open(f)).astype(np.float32); a[a<-100]=np.nan
        assert a.shape==(1000,1000),a.shape
        r=(5270-y)*1000; c=(x-630)*1000; big[r:r+1000,c:c+1000]=a
    return big
if __name__=="__main__":
    big=dem(); print("nan share",np.isnan(big).mean(), "range",np.nanmin(big),np.nanmax(big))
    es=630000.5+np.arange(4000); ns=5267000.5+np.arange(4000); I=RegularGridInterpolator((ns,es),big[::-1],bounds_error=False,fill_value=np.nan)
    pin=float(I((N0,E0))); print("pin ground",pin)
    t=json.load(open(H+"/map/terrain.json")); old_pin=t["pin_m"] if t["source"]!="dgm1" else t["old_pin"]
    for k in ("fine","coarse"):
        g=t[k]; X,Y=np.meshgrid(g["x0"]+np.arange(g["nx"])*g["step"], g["y0"]+np.arange(g["ny"])*g["step"])
        e,n=fwd(X,Y); z=I(np.stack([n.ravel(),e.ravel()],1)).reshape(X.shape)-pin
        o=np.array(g["z"],float).reshape(X.shape)+(old_pin-pin if t["source"]!="dgm1" else 0)
        m=np.isnan(z); print(k,"survey share",1-m.mean(),"offset median",np.nanmedian((o-z)[~m])); z[m]=o[m]
        g["z"]=[round(float(v),2) for v in z.ravel()]
    t.update(source="dgm1",pin_m=pin,old_pin=old_pin,attribution="Elevation: Bayerische Vermessungsverwaltung DGM1 (CC BY 4.0), AWS Terrain Tiles beyond")
    json.dump(t,open(H+"/map/terrain.json","w"),separators=(",",":"))
    xs=np.arange(-170,171.0); ys=np.arange(-170,171.0); X,Y=np.meshgrid(xs,ys); e,n=fwd(X,Y)
    np.savez_compressed(H+"/data/dem1.npz",x0=-170.0,y0=-170.0,step=1.0,z=I(np.stack([n.ravel(),e.ravel()],1)).reshape(X.shape)-pin)
    G="{http://www.opengis.net/gml}"; out=[]
    for f in glob.glob(H+"/data/lod2/*.gml"):
        for b in ET.parse(f).getroot().iter():
            if not b.tag.endswith("}Building"): continue
            parts=[p for p in b.iter() if p.tag.endswith("}BuildingPart")] or [b]
            for p in parts:
                fs=[]
                for s in p.iter():
                    kind=s.tag.split("}")[-1]
                    if kind in("RoofSurface","WallSurface","GroundSurface"):
                        for pl in s.iter(G+"posList"):
                            v=np.array(list(map(float,pl.text.split()))).reshape(-1,3); x,y=inv(v[:,0],v[:,1])
                            fs.append([kind[0],[[round(a,2),round(c,2),round(d-pin,2)] for a,c,d in zip(x,y,v[:,2])]])
                if fs:
                    q=np.array([c for k,r in fs for c in r]); nm=[e.text for e in b.iter() if e.tag.endswith("}name") or e.tag==G+"name"]
                    out.append(dict(name=nm[:1],lo=float(q[:,2].min()),hi=float(q[:,2].max()),c=[float(q[:,0].mean()),float(q[:,1].mean())],f=fs))
    json.dump(out,open(H+"/data/lod2.json","w"),separators=(",",":")); print("lod2 solids",len(out))
    for b in out:
        if math.hypot(*b["c"])<130:
            r=[max(c[2] for c in s[1]) for s in b["f"] if s[0]=="R"]
            print(b["name"],[round(v,1) for v in b["c"]],"z %.1f..%.1f"%(b["lo"],b["hi"]),len(b["f"]))
