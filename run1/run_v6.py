"""All pieces joined, sixth run, with settings that can be put back: also the ship that fired (89), land (90), one voice (91) and the Lookout (98).
Ideas and first code by Ledger, built and tested by Gunnery (Claude), 2026-12-25.
One step per minimap picture: marks -> first sight -> follow -> dodge -> spoken line -> when to speak."""
import math
from collections import deque
from sixturns import sea,S
import red_v2 as V
from names_v1 import NameMemory
from track_v2 import aimed
from say_v2 import say_turn
from tick_v2 import Arbiter,Fan
from ship_course_v2 import course_from_track
from safe_v2 import safe_actions,lands,pick
from voice_v2 import Voice
from lookout_v2 import Lookout
ACT=['hold','port','starboard','hold_reverse','port_reverse','starboard_reverse'];VT=182.
def hits(ship,tau,b,det,d,wait=.8):                       # expected hits for the six turns, fan of 5 with unknown spacing
    return [sum(sea(ship,tau,b,det,d+e,70,a,wait,5,g)[0] for g in(60,90,130) for e in(-.03,0,.03))/9 for a in range(6)]
class Crew:
    def __init__(s,ship,mpp,land=None,stop=35.,wait=1.,fit=1.,quiet=True,urgent=8.,rock=None,view=60.,use=('ship','land','lookout'),ahead=25.,calm=2.,gap=20.):
        s.ship,s.mpp,s.land=ship,mpp,land;s.tau=stop/math.log(1+ship[0]/(ship[0]/4+4.9));s.mem=NameMemory(10,3,1);s.arb=Arbiter();s.old=deque(maxlen=10);s.tr=[];s.n=0;s.wait,s.fit,s.quiet,s.urgent=wait,fit,quiet,urgent;s.ahead,s.rock,s.view,s.use=ahead,rock,view,use;s.voice=Voice();s.look=Lookout(gap_s=gap);s.calm=calm;s.offer=[];s.isl=-99
    def step(s,mp,own,heading,now,reds=(),camera=None):
        clear=True;safe=safe_actions(s.rock,own,heading,s.ship,s.mpp) if 'land' in s.use and s.rock is not None and s.tr else set(range(6))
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
                sure=False
                if 'ship' in s.use and reds:
                    q=course_from_track(d,[z['pts'] for z in reds],own,s.mpp,now)
                    if q and q[1]<.08:c,sure=q[0],True
                s.tr.append(dict(id=s.n,p=[(now,*d)],sure=sure,v=(VT/s.mpp*math.sin(c),-VT/s.mpp*math.cos(c))))
        s.old.append(D);F=[];H=[]
        for t in s.tr:
            b,det=s.place(t['p'][-1][1:],own,heading)
            if t['p'][-1][0]<now or det<150:continue
            age=now-t['p'][0][0];d=math.remainder(math.atan2(t['v'][0],-t['v'][1])-math.radians(heading),2*math.pi)
            if s.quiet and age>=s.calm and max(sum(sea(s.ship,s.tau,b,det,d+e,70,0,.8,5,g)[0] for g in(60,90,130))/3 for e in(-.07,0,.07))<.05:continue   # Ledger, job 87: meant for another ship
            h=hits(s.ship,s.tau,b,det,d);k=pick(h,safe);H.append((t,h))
            side='starboard' if b>0 else 'port';line=say_turn(h[0],h[k],len(t['p']),None,ACT[k],side,clear and (age>=s.wait or t['sure'] or det/VT<s.urgent))
            if '. ' in line and 'turn' not in t:t['turn']=(line,now)
            if 'turn' in t:line=t['turn'][0]                 # one torpedo fan, one turn: never back to the bare danger, never a second opinion
            elif t.get('told'):side=t['told'];line=line if '. ' in line else 'Torpedoes, '+side
            t.setdefault('told',side);F.append(Fan(t['id'],side,line,det/VT,len(t['p'])))
        joint=None
        if len({f.side for f in F if f.frames>=2})==2:
            j=[sum(x) for x in zip(*[h for _,h in H])];k=pick(j,safe)
            if j[0]-j[k]>=.5:joint=say_turn(j[0],j[k],2,None,ACT[k],None,clear).split('. ')[-1]
        line=s.arb.tick(F,now,joint);C=[]
        if line:
            u=min((f.tti for f in F),default=9.);o=line.split('. ')[-1].lower();o='reverse' if 'reverse' in o else 'port' if o=='hard port' else 'starboard' if o=='hard starboard' else None
            s.offer=[('torpedo',line,u,o,now+2)]
        s.offer=[q for q in s.offer if q[4]>=now];C+=[q[:4] for q in s.offer]
        if 'land' in s.use and s.rock is not None and now-s.isl>20:      # the Navigator: land ahead within 25 s, and which side is open
            t=lands(s.ship,s.rock,own[0],own[1],heading,0,s.mpp,s.ahead)
            if t is not None:
                a=[lands(s.ship,s.rock,own[0],own[1],heading,k,s.mpp,s.ahead) or 99 for k in(1,2)]
                if max(a)>t+3:C.append(('navigator','Island ahead, '+('port' if a[0]>a[1] else 'starboard')+' clear',t,'port' if a[0]>a[1] else 'starboard'))
        if 'lookout' in s.use and camera is not None and reds and not F:
            q=s.look.update(reds,own,heading,camera,s.view,s.mpp,now)
            if q:s.wait_look=(q[0],now+2.5)
            if getattr(s,'wait_look',None) and s.wait_look[1]>=now:C.append(('lookout',s.wait_look[0],99.,None))
        said=s.voice.speak(C,now)
        if said:
            s.offer=[q for q in s.offer if not q[1].startswith(said)]
            if said.startswith('Island'):s.isl=now
            if said.startswith('Enemy'):s.wait_look=None
        return said
    def place(s,p,own,heading):
        dx,dy=(p[0]-own[0])*s.mpp,(p[1]-own[1])*s.mpp;return math.remainder(math.atan2(dx,-dy)-math.radians(heading),2*math.pi),max(50,math.hypot(dx,dy))
def from_settings(ship,mpp,land,rock,d=None,**kw):
    """The crew with the numbers in crew_settings.json. Change them with settings.py; 'settings.py back' puts them back."""
    import settings
    d=d or settings.load();t=d['turn'];return Crew(ship,mpp,land,rock=rock,wait=t['wait_s'],fit=max(1.,t['wait_s']),urgent=t['at_once_under_s'],calm=t['quiet_after_s'],gap=d['lookout']['gap_s'],ahead=d['island']['ahead_s'],**kw)
