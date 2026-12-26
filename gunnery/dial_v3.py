"""Dial reader, version 3. By Ledger (Google AI Mode) and Gunnery (Claude), 2026-12-25.
Input: 200 x 200 BGR cutout, dial centered. The camera is always straight up."""
import cv2,numpy as np
from ledger_dial_v2 import _HULL_BANK          # Ledger: 120 outlines drawn once, matched in one step
_A=np.arange(-180.,180.);_R=np.arange(60,86,2.)
_X=np.round(100+np.outer(_R,np.sin(np.deg2rad(_A)))).astype(int);_Y=np.round(100-np.outer(_R,np.cos(np.deg2rad(_A)))).astype(int)
def hull(d):
    """Degrees the hull points from straight up, clockwise; and how well it fits."""
    g=d[32:168,32:168].min(axis=2).astype(np.float32); h=cv2.GaussianBlur(np.clip(g-cv2.blur(g,(9,9)),0,30),(3,3),0)
    yy,xx=np.mgrid[:136,:136]; h[(xx-68)**2+(yy-68)**2>62**2]=0; b=(-1.,0)
    for dx in(-3,0,3):
        for dy in(-3,0,3):
            v=np.roll(h,(dy,dx),(0,1)).ravel(); s=_HULL_BANK@(v/(np.linalg.norm(v)+1e-6)); i=int(s.argmax())
            if s[i]>b[0]: b=(float(s[i]),i*3)
    return ((b[1]+180)%360-180, round(b[0],2)) if b[0]>=.3 else None
def cone(d):
    """Width of the view in degrees. Under 45 means zoomed."""
    b=d.astype(float);p=np.median((b[...,1]-b[...,2])[_Y,_X],axis=0);c=np.cumsum(np.r_[0,p]);o=np.abs(_A)<=100;T=p[o].sum();n=o.sum();q0=None
    for L in range(2,61):
        for R in range(max(2,L-8),min(60,L+8)+1):
            i,j=180-L,181+R;m=j-i;s=c[j]-c[i];e=s/m-(T-s)/(n-m);q=e*np.sqrt(m*(n-m)/n)
            if q0 is None or q>q0[0]: q0=(q,L+R,e)
    return float(q0[1]) if q0[2]>=5 else None
def camera_turn(d1,d2):
    """Degrees the N ring turned between two pictures, clockwise."""
    q=[]
    for d in(d1,d2):
        p=cv2.warpPolar(d.min(axis=2).astype(np.float32),(100,1440),(100,100),100,cv2.WARP_POLAR_LINEAR)[:,90:100]
        p=np.clip(p-cv2.blur(p,(1,121)),0,60).mean(1);q.append(p-p.mean())
    i=int(np.fft.irfft(np.fft.rfft(q[1])*np.conj(np.fft.rfft(q[0])),1440).argmax());return (i if i<720 else i-1440)/4
