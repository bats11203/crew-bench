"""Island finder, version 2. By Ledger (Google AI Mode) and Gunnery (Claude), 2026-12-25. Minimap 343 x 343 BGR."""
import cv2,numpy as np
def untint(mp):
    """Take the see-through red of a capture circle back out, so rock and water look as they do outside it."""
    m=mp.astype(np.int16);q=cv2.medianBlur((m[...,2]-m[...,1]+100).clip(0,255).astype(np.uint8),7)
    z=(q>108).astype(np.uint8);n,l,st,_=cv2.connectedComponentsWithStats(z,connectivity=8);water=np.median(mp.reshape(-1,3),axis=0);o=mp.astype(np.float32)
    for i in range(1,n):
        if st[i][4]<500: continue
        c,_h=cv2.findContours((l==i).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        p=np.concatenate(c)[:,0,:].astype(float); best=(0,)                                    # best circle through the edge points
        g=np.random.default_rng(1)
        for _ in range(400):
            a,b,d=p[g.integers(0,len(p),3)];A=np.array([b-a,d-a])*2
            if abs(np.linalg.det(A))<50: continue
            x=np.linalg.solve(A,[b@b-a@a,d@d-a@a]);r=np.hypot(*(a-x))
            if 12<r<70:
                k=(abs(np.hypot(*(p-x).T)-r)<1.5).sum()/(2*np.pi*r)
                if k>best[0]: best=(k,x,r)
        if best[0]<.3: continue
        yy,xx=np.mgrid[:343,:343];D=np.hypot(xx-best[1][0],yy-best[1][1]);R=best[2];ins=D<R+.5
        px=mp[ins];sat=px[:,2].astype(int)-px[:,1]; px=px[(sat>4)&(sat<45)]
        if len(px)<100: continue
        t=np.median(px,axis=0);o[ins]+=(water-t); o[abs(D-R)<2.6]=water                         # the rim itself is a drawn line
    return o.clip(0,255).astype(np.uint8)
def land(mp):
    raw=mp; mp=untint(mp)
    m=mp.astype(np.int16);b,g,r=m[...,0],m[...,1],m[...,2];lu=.299*r+.587*g+.114*b;lo=m.min(2);hi=m.max(2)
    f=lambda a,k:cv2.medianBlur(a.clip(0,255).astype(np.uint8),k).astype(np.int16)
    ink=((r-g)>70)|((g-r)>62)|((lo>150)&(hi-lo<40)); R_=raw.astype(np.int16); ink|=(R_[...,2]-R_[...,1]>95); ink=cv2.dilate(ink.astype(np.uint8),np.ones((3,3),np.uint8))>0        # names, ships, white lines
    # Ledger: grey brown rock and pale yellow shore
    rock=((b-r)<14)&((r-g)<28)&((g-r)<24)&(lu>=30)&(lu<=190)
    # Gunnery: a capture circle is a smooth tint; rock is rough
    L=lu.astype(np.float32);sd=np.sqrt(np.maximum(cv2.blur(L*L,(7,7))-cv2.blur(L,(7,7))**2,0)); tint=f((r-b)+100,31)-100
    rock&=sd>2.2
    # inside any tint the shore still stands out as warmer than what is around it
    w=(r-b)+100;edge=((w-f(w,25))>12)&((lu-f(lu.astype(np.int16),25))>-6)&~ink
    s=cv2.morphologyEx((edge).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    x=((rock&~ink)|(s>0)).astype(np.uint8); x=cv2.morphologyEx(x,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    n,l,st,_=cv2.connectedComponentsWithStats(x,connectivity=4);o=np.zeros_like(x)
    for i in range(1,n):
        if st[i][4]>=22 and min(st[i][2:4])>=4:
            c,_h=cv2.findContours((l==i).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
            y=np.zeros_like(x);cv2.drawContours(y,c,-1,1,-1)                       # fill what the outline closes
            if y.sum()<=1.8*st[i][4] or y.sum()<900: o|=y
    o=cv2.morphologyEx(o,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    return o>0, ink
class Chart:
    """The map never changes in a battle: vote over many pictures, and never let ink vote."""
    def __init__(s): s.yes=np.zeros((343,343),np.float32);s.n=s.yes.copy()
    def add(s,mp): a,ink=land(mp);s.yes+=a&~ink;s.n+=~ink
    def map(s): return (s.yes>=.6*np.maximum(s.n,1))&(s.n>0)
