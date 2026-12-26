"""Island ahead, version 2. The look along the course is Ledger's; place and scale come from the range circle. 2026-12-25."""
import cv2,numpy as np,math
def north(d):
    """Degrees clockwise from straight up to the N on the 200 x 200 dial."""
    p=cv2.warpPolar(d.min(axis=2).astype(np.float32),(100,720),(100,100),100,cv2.WARP_POLAR_LINEAR)
    q=np.clip(p-cv2.blur(p,(1,61)),0,60)[:,85:97]; s=np.minimum(q,35).mean(1)
    w=np.convolve(np.r_[s[-8:],s,s[:8]],np.ones(15)/15,'same')[8:-8]; k=int(w.argmax()); o=np.delete(w,[(k+j)%720 for j in range(-14,15)]).max()
    a=k/2+90; return ((a+180)%360-180, round(float(w[k]/max(o,1e-3)),2))
def seconds_to_land(mask,x,y,heading,knots,m_per_px,half_len=130,beam=20,limit=60):
    f=math.radians(heading);fx,fy,sx,sy=math.sin(f),-math.cos(f),math.cos(f),math.sin(f);v=knots*2.6
    if v<=1: return None
    best=None
    for o in(-1,0,1):
        run=0
        for i in range(int(2*limit*v/m_per_px)+1):
            q=6+i*.5;X=round(x+o*beam/m_per_px*sx+q*fx);Y=round(y+o*beam/m_per_px*sy+q*fy)
            if not(0<=X<343 and 0<=Y<343): break
            run=run+1 if mask[Y,X] else 0
            if run>=3: t=max(0,(q-1)*m_per_px-half_len)/v; best=t if best is None else min(best,t); break
    return None if best is None or best>limit else round(best,1)
def land_on_curve(mask,x,y,heading,knots,turn_rate,m_per_px,half_len=130,beam=20,limit=60):
    """Seconds until the bow or a side touches land while turning steadily. The curve is Ledger's turning_path."""
    from ledger_path_v2 import turning_path
    pts=turning_path(turn_rate,knots,limit); h=math.radians(heading); run=0
    if not pts: return None
    for i,(a,s) in enumerate(pts):
        t=(i+1)/2; th=h+math.radians(turn_rate*t); cx=x+(a*math.sin(h)+s*math.cos(h))/m_per_px; cy=y+(-a*math.cos(h)+s*math.sin(h))/m_per_px; hit=False
        for f,o in((half_len,0),(half_len*.7,beam),(half_len*.7,-beam)):
            X=round(cx+(f*math.sin(th)+o*math.cos(th))/m_per_px);Y=round(cy+(-f*math.cos(th)+o*math.sin(th))/m_per_px)
            hit|=0<=X<343 and 0<=Y<343 and bool(mask[Y,X])
        run=run+1 if hit else 0
        if run>=2: return round(t-.5,1)
    return None
def clear_side(mask,x,y,heading,knots,m_per_px,rate=3.):
    """Which turn keeps the water open longest: 'port', 'starboard' or 'either'."""
    p,s=[land_on_curve(mask,x,y,heading,knots,r,m_per_px) or 99 for r in(-rate,rate)]
    return 'either' if abs(p-s)<5 else 'port' if p>s else 'starboard',p,s
