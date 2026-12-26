"""Torpedo marks on the minimap, brightness first. By Ledger (Google AI Mode), tuned by Gunnery (Claude), 2026-12-25.
Change: a mark that stands still between the first and last picture is no torpedo; line() then wants 4 of 5 pictures on one straight run at torpedo speed."""
import math,cv2,numpy as np
def dots(mp,land=None,lift=14,warm=5):
    y,cr,cb=cv2.split(cv2.cvtColor(mp,cv2.COLOR_BGR2YCrCb));t=cv2.morphologyEx(y,cv2.MORPH_TOPHAT,np.ones((9,9),np.uint8))
    c=((t>=lift)&(cr.astype(np.int16)-cb>=warm)).astype(np.uint8)
    if land is not None: c[land]=0
    n,l,s,_=cv2.connectedComponentsWithStats(cv2.dilate(c,np.ones((1,9),np.uint8)),connectivity=8)
    for i in range(1,n):
        if s[i][2]>=14 and s[i][2]/s[i][3]>=2.1: c[l==i]=0
    n,l,s,_=cv2.connectedComponentsWithStats(c,connectivity=8);o=[]
    for i in range(1,n):
        x,yy,w,h,a=s[i]
        if 2<=a<=36 and w<=10 and h<=10:
            m=(l[yy:yy+h,x:x+w]==i)*t[yy:yy+h,x:x+w].astype(float);o.append((x+(m.sum(0)*np.arange(w)).sum()/m.sum(),yy+(m.sum(1)*np.arange(h)).sum()/m.sum()))
    return o
def moving(D,still=1.0):
    a=[p for p in D[0] if all(math.dist(p,q)>still for q in D[-1])];b=[p for p in D[-1] if all(math.dist(p,q)>still for q in D[0])]
    return [a]+D[1:-1]+[b]
def line(D,ts,mpp,need=4,slow=140,fast=230,off=1.2):
    D=moving(D);T=ts[-1]-ts[0];o=[]
    for a in D[0]:
        for b in D[-1]:
            v=math.dist(a,b)*mpp/T
            if slow<=v<=fast:
                k=[z for z in(min((math.dist(d,(a[0]+(b[0]-a[0])*(t-ts[0])/T,a[1]+(b[1]-a[1])*(t-ts[0])/T)) for d in q),default=9) for q,t in zip(D,ts)) if z<=off]
                if len(k)>=need:o.append((sum(k)/len(k)-.3*len(k),(*b,v,math.degrees(math.atan2(b[0]-a[0],a[1]-b[1]))%360)))
    r=[]
    for _,b in sorted(o):
        if all(math.dist(b[:2],z[:2])>3 for z in r):r.append(b)
    return r
