"""All pieces joined, first run. Order by Ledger (job 85), built by Gunnery (Claude), 2026-12-25.
One step per minimap picture: marks -> first sight -> follow -> dodge -> spoken line -> when to speak."""
import math
from collections import deque
from sixturns import sea,S
import red_v2 as V
from names_v1 import NameMemory
from track_v2 import aimed
from say_v2 import say_turn
from tick_v2 import Arbiter,Fan
ACT=['hold','port','starboard','hold_reverse','port_reverse','starboard_reverse'];VT=182.
def hits(ship,tau,b,det,d,wait=.8):                       # expected hits for the six turns, fan of 5 with unknown spacing
    return [sum(sea(ship,tau,b,det,d+e,70,a,wait,5,g)[0] for g in(60,90,130) for e in(-.03,0,.03))/9 for a in range(6)]
class Crew:
    def __init__(s,ship,mpp,land=None,stop=35.,wait=0.,fit=2.,quiet=False,urgent=0.):
        s.ship,s.mpp,s.land=ship,mpp,land;s.tau=stop/math.log(1+ship[0]/(ship[0]/4+4.9));s.mem=NameMemory(10,3,1);s.arb=Arbiter();s.old=deque(maxlen=10);s.tr=[];s.n=0;s.wait,s.fit,s.quiet,s.urgent=wait,fit,quiet,urgent
    def step(s,mp,own,heading,now,clear=True):
        D=s.mem.update(mp,s.land)
        for q in V.dots(mp,s.land):
            if all(math.dist(q,p)>2.5 for p in D):D.append(q)
        near=lambda p:math.dist(p,own)*s.mpp<=4500
        used=set()
        for t in s.tr:                                     # follow: where should it be now, on its course?
            tl,xl,yl=t['p'][-1];w=now-tl;px,py=xl+t['v'][0]*w,yl+t['v'][1]*w
            c=[(math.dist(d,(px,py)),i) for i,d in enumerate(D) if i not in used]
            if c and min(c)[0]<=2.5:
                i=min(c)[1];used.add(i);t['p'].append((now,*D[i]));a=t['p'][0]
                if now-a[0]>=s.fit:t['v']=((D[i][0]-a[1])/(now-a[0]),(D[i][1]-a[2])/(now-a[0]))
        s.tr=[t for t in s.tr if now-t['p'][-1][0]<=2]
        if len(s.old)>=3:                              # first sight: new, near us, not already followed
            for i,d in enumerate(D):
                if i in used or not near(d) or any(math.dist(d,p)<=1.8 for z in s.old for p in z) or any(math.dist(d,t['p'][-1][1:])<6 for t in s.tr):continue
                b,det=s.place(d,own,heading);c=aimed(b,det,s.ship[0]*2.6,VT)+math.radians(heading);s.n+=1
                s.tr.append(dict(id=s.n,p=[(now,*d)],v=(VT/s.mpp*math.sin(c),-VT/s.mpp*math.cos(c))))
        s.old.append(D);F=[];H=[]
        for t in s.tr:
            b,det=s.place(t['p'][-1][1:],own,heading)
            if t['p'][-1][0]<now or det<150:continue
            age=now-t['p'][0][0];d=math.remainder(math.atan2(t['v'][0],-t['v'][1])-math.radians(heading),2*math.pi)
            if s.quiet and age>=2 and max(sum(sea(s.ship,s.tau,b,det,d+e,70,0,.8,5,g)[0] for g in(60,90,130))/3 for e in(-.07,0,.07))<.05:continue   # Ledger, job 87: meant for another ship
            h=hits(s.ship,s.tau,b,det,d);k=min(range(6),key=lambda a:h[a]);H.append((t,h))
            side='starboard' if b>0 else 'port';F.append(Fan(t['id'],side,say_turn(h[0],h[k],len(t['p']),None,ACT[k],side,clear and (age>=s.wait or det/VT<s.urgent)),det/VT,len(t['p'])))
        joint=None
        if len({f.side for f in F if f.frames>=2})==2:
            j=[sum(x) for x in zip(*[h for _,h in H])];k=min(range(6),key=lambda a:j[a])
            if j[0]-j[k]>=.5:joint=say_turn(j[0],j[k],2,None,ACT[k],None,clear).split('. ')[-1]
        return s.arb.tick(F,now,joint)
    def place(s,p,own,heading):
        dx,dy=(p[0]-own[0])*s.mpp,(p[1]-own[1])*s.mpp;return math.remainder(math.atan2(dx,-dy)-math.radians(heading),2*math.pi),max(50,math.hypot(dx,dy))
