"""Follow one torpedo on the minimap. Gunnery's change to Ledger's track(): fit the torpedo's own course on the map,
so our own movement cannot spoil it. Until the track is long enough, assume it is aimed to meet us."""
import math
def aimed(b,det,v,vt):                     # course (radians from our bow) of a torpedo that would meet us if we hold course
    sx,sy=det*math.sin(b),det*math.cos(b);a=vt*vt-v*v;c=2*sy*v;t=(-c+math.sqrt(c*c+4*a*det*det))/(2*a)
    return math.atan2(-sx,v*t-sy)
def course(marks,heading_deg):             # marks (t,x,y), y grows downward; returns course from our bow, speed in px/s, seconds seen
    n=len(marks);tm=sum(m[0] for m in marks)/n;q=sum((m[0]-tm)**2 for m in marks)
    if q<=0:return None
    vx=sum((m[0]-tm)*m[1] for m in marks)/q;vy=sum((m[0]-tm)*m[2] for m in marks)/q
    return math.remainder(math.atan2(vx,-vy)-math.radians(heading_deg),2*math.pi),math.hypot(vx,vy),marks[-1][0]-marks[0][0]
