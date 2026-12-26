"""Find the N, version 2: use the whole compass. N is a thick mark, and three thin ticks must stand a quarter turn apart.
By Ledger (sliding median that wipes foam) and Gunnery (the four marks together), 2026-12-25. Input: 200 x 200 dial."""
import cv2,numpy as np
def strip(d):
    g=d.min(axis=2).astype(np.float32);p=cv2.warpPolar(g,(200,720),(100,100),100,cv2.WARP_POLAR_LINEAR)[:,168:200][:,::-1].T
    p=np.roll(p,180,1);q=np.c_[p[:,-24:],p,p[:,:24]]                                  # half degree steps, 0 = straight up
    return np.minimum(np.clip(p-np.median(np.lib.stride_tricks.sliding_window_view(q,49,axis=1),axis=-1),0,None),45)
def north(d):
    s=strip(d)[4:20]; c=np.sort(s,axis=0)[3:8].mean(0)                                # a mark is bright along its whole height
    w=lambda a,k:np.convolve(np.r_[a[-(k//2):],a,a[:k//2]],np.ones(k)/k,'valid')
    thick=w(c,11); thin=np.maximum.reduce([np.roll(w(c,3),j) for j in(-2,-1,0,1,2)])-.5*(np.roll(w(c,5),9)+np.roll(w(c,5),-9))
    f=1.3*thick+.6*sum(np.clip(np.roll(thin,-180*j),-8,30) for j in(1,2,3)); i=int(f.argmax()); o=f.copy(); o[[(i+j)%720 for j in range(-16,17)]]=-99
    return ((i/2+180)%360-180, round(float(f[i]),1), round(float(f[i]-o.max()),1))
