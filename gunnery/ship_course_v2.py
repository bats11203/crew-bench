"""Course of a torpedo at first sight from the ship that fired it. Idea and first code by Ledger, 2026-12-25.
Gunnery's change: a torpedo seen now was fired some time ago, and the ship has sailed on since. So look back along
each red ship's own track for the moment from which a torpedo would just now have reached the mark."""
import math
def course_from_track(mark,tracks,own,mpp,now,vt=182.,cone=28.,off=.12):
    """tracks: one list per red ship of (time, x, y) in minimap pixels. Returns (course, sure) or None."""
    best=[]
    for tr in tracks:
        for (t0,x0,y0),(t1,x1,y1) in zip(tr,tr[1:]):
            if t1-t0>3: continue
            f0=math.dist(mark,(x0,y0))*mpp-vt*(now-t0);f1=math.dist(mark,(x1,y1))*mpp-vt*(now-t1)
            if f0*f1>0 or f0==f1: continue
            w=f0/(f0-f1);x,y=x0+w*(x1-x0),y0+w*(y1-y0);d=math.dist(mark,(x,y))*mpp
            if d<350: continue
            c=math.atan2(mark[0]-x,y-mark[1]);u=math.atan2(own[0]-mark[0],mark[1]-own[1]);a=abs(math.remainder(c-u,2*math.pi))
            e=1.2*mpp/d+.4*off*0                      # how far the line may be off, radians
            if math.degrees(a)<=cone+20: best.append((e,c,d))
    if not best: return None
    best.sort()
    if any(abs(math.remainder(b[1]-best[0][1],2*math.pi))>math.radians(10) for b in best[1:]): return None
    return best[0][1],best[0][0]
