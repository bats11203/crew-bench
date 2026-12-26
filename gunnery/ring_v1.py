"""Own ship and map scale from the range circle: the ship is always its center. By Gunnery (Claude), 2026-12-25."""
import cv2,numpy as np
MAPS=np.array([24,30,36,42,48])
def ring(mp):
    """Center x, y and radius of the pale range circle in a 343 x 343 minimap, and how much of it is really there."""
    m=mp.astype(np.float32);g=m.min(2);sp=m.max(2)-g
    h=np.clip(g-cv2.blur(g,(7,7)),0,40)*(sp<75); e=(h>9)
    ys,xs=np.nonzero(e); gx=cv2.Sobel(cv2.GaussianBlur(h,(5,5),0),cv2.CV_32F,1,0)   # line pixels vote along their normal
    P=200;N=343+2*P; best=(0,)
    pts=np.c_[xs,ys].astype(np.float32)
    ex=cv2.GaussianBlur(e.astype(np.float32),(3,3),0)
    J=[]
    k=cv2.cornerEigenValsAndVecs(h,7,3)[ys,xs]; nx,ny=k[:,2],k[:,3]                 # strongest direction = across the line
    acc=np.zeros((N,N),np.float32)
    for r in np.arange(60,200,1.):
        for s in(1,-1):
            cx=(xs+s*r*nx+P).round().astype(int);cy=(ys+s*r*ny+P).round().astype(int);o=(cx>=0)&(cy>=0)&(cx<N)&(cy<N);np.add.at(acc,(cy[o],cx[o]),1/40.)
    acc=cv2.GaussianBlur(acc,(0,0),2); a=np.deg2rad(np.arange(0,360,1.))
    for _ in range(40):
        cy,cx=np.unravel_index(acc.argmax(),acc.shape); acc[max(0,cy-4):cy+5,max(0,cx-4):cx+5]=0; cx-=P;cy-=P
        if not(0<=cx<343 and 0<=cy<343): continue
        for dx in(-2,0,2):
            for dy in(-2,0,2):
                R=np.arange(60,200)[:,None];X=(cx+dx+R*np.sin(a)).round().astype(int);Y=(cy+dy-R*np.cos(a)).round().astype(int)
                ins=(X>=0)&(Y>=0)&(X<343)&(Y<343);v=np.where(ins,ex[Y.clip(0,342),X.clip(0,342)]>.2,False).sum(1)/np.maximum(ins.sum(1),120)
                i=int(v.argmax())
                if v[i]>best[0]: best=(float(v[i]),cx+dx,cy+dy,60+i)
    return best[1:]+(round(best[0],2),) if best[0]>.45 else None
def scale(km,r):
    """Meters for one minimap pixel, snapped to a real map size."""
    raw=km*1000/r*343/1000; k=MAPS[abs(MAPS-raw).argmin()]; return k*1000/343,int(k),round(raw,1)
