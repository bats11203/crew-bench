"""Which of the six turns stay clear of land. Plan by Ledger (job 90); Gunnery sails each one in small steps, with the
delay before the helm answers, the rudder's slow swing and the slowing in reverse. 2026-12-25."""
import math
def lands(ship,mask,x,y,heading,act,mpp,secs=15.,stop=35.,wait=.8):
    """Seconds until the hull meets land, or None. ship: knots, turning radius m, rudder s, length m, width m, speed kept in a turn."""
    kn,R,rs,L,_,keep=ship;v0=v=kn*2.6;h=math.radians(heading);r=0.;tau=stop/math.log(1+kn/(kn/4+4.9));want={0:0,1:-1,2:1}[act%3];dt=.25
    for i in range(int(secs/dt)+1):
        t=i*dt
        for f in(-.5,-.25,0,.25,.5):
            X,Y=round(x+f*L/mpp*math.sin(h)),round(y-f*L/mpp*math.cos(h))
            if 0<=X<343 and 0<=Y<343 and mask[Y,X]:return t
        q=want if t>=wait else 0;st=dt/(rs/2);r+=max(-st,min(st,q-r));back=act>=3 and t>=wait;to=-(kn/4+4.9)*2.6 if back else v0*(1-(1-keep)*abs(r));v+=(to-v)*dt/(tau if back else 6)
        h+=r*abs(v)/R*dt;x+=v*math.sin(h)*dt/mpp;y-=v*math.cos(h)*dt/mpp
    return None
def safe_actions(mask,own,heading,ship,mpp,secs=15.):
    return set(range(6)) if mask is None else {a for a in range(6) if lands(ship,mask,own[0],own[1],heading,a,mpp,secs) is None}
def pick(h,safe):
    return min(safe|{0},key=lambda a:(h[a],a))
