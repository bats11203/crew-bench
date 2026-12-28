"""run_v16 = run_v15 plus the two-stage call and the words ahead and astern (Ledger, jobs 127 and 129), joined 2026-12-26 by Sextant (Claude).
run_v15 = run_v14 plus the voice for slow torpedoes dropped by planes (Ledger, jobs 124 and 125), joined 2026-12-26 by Sextant (Claude).
All pieces joined, sixth run, with settings that can be put back: also the ship that fired (89), land (90), one voice (91) and the Lookout (98).
Ideas and first code by Ledger, built and tested by Gunnery (Claude), 2026-12-25.
One step per minimap picture: marks -> first sight -> follow -> dodge -> spoken line -> when to speak."""
import math
from collections import deque
from sixturns import sea,S
import red_v3 as V
from names_v1 import NameMemory
from track_v2 import aimed
from say_v2 import say_turn
from tick_v2 import Arbiter,Fan
from ship_course_v2 import course_from_track
from safe_v2 import safe_actions,lands,pick
from voice_v2 import Voice
from lookout_v2 import Lookout
from ledger_two_stage import TwoStage
from vesper_first_word import first_word
def closing_speed(hist):
    if len(hist)<5:return None
    ts=[q[0] for q in hist]
    if max(ts)-min(ts)<1.0:return None
    ds=[q[2] for q in hist];n=len(hist);mt=sum(ts)/n;md=sum(ds)/n
    den=sum((x-mt)**2 for x in ts)
    if not (den>0.0):return None
    v=-sum((x-mt)*(y-md) for x,y in zip(ts,ds))/den
    return v if math.isfinite(v) and v>=10.0 else None
ACT=['hold','port','starboard','hold_reverse','port_reverse','starboard_reverse'];VT=182.
def hits(ship,tau,b,det,d,wait=.8):                       # expected hits for the six turns, fan of 5 with unknown spacing
    return [sum(sea(ship,tau,b,det,d+e,70,a,wait,5,g)[0] for g in(60,90,130) for e in(-.03,0,.03))/9 for a in range(6)]
class Crew:
    def __init__(s,ship,mpp,land=None,stop=35.,wait=1.,fit=1.,quiet=True,urgent=8.,rock=None,view=60.,use=('ship','land','lookout'),ahead=25.,calm=2.,gap=20.,fps=4.,known=None,moves=None,at_once=True,planes=None,fans=None,fan_voice=None,plane_marks=None):
        s.two=TwoStage();s.plane_marks=plane_marks;s.now=0.;s.air_at=None
        if fan_voice:fan_voice._side_of_bow=s.air_word
        s.planes=planes;s.fans,s.fan_voice=fans,fan_voice;s.knots=0.;s.air=[]      # run_v15: fans() gives the plane torpedoes of this picture, fan_voice makes the line
        s.ship,s.mpp,s.land=ship,mpp,land;s.tau=stop/math.log(1+ship[0]/(ship[0]/4+4.9));s.fps=float(fps);s.known=known;s.moves,s.at_once=moves,at_once;s.mem=NameMemory(max(3,round(2.5*s.fps)),max(2,round(.75*s.fps)),1);s.need=max(2,math.floor(.25*s.fps+.5)+1)                                   # Ledger, job 108: seconds instead of pictures
        s.arb=Arbiter();s.old=deque(maxlen=max(3,round(2.5*s.fps)));s.tr=[];s.n=0;s.wait,s.fit,s.quiet,s.urgent=wait,fit,quiet,urgent;s.ahead,s.rock,s.view,s.use=ahead,rock,view,use;s.voice=Voice();s.look=Lookout(gap_s=gap);s.calm=calm;s.offer=[];s.isl=-99
        s.why=[];s.said_from=None
    def step(s,mp,own,heading,now,reds=(),camera=None,knots=None):
        s.why=[];s.said_from=None
        clear=True;safe=safe_actions(s.rock,own,heading,s.ship,s.mpp) if 'land' in s.use and s.rock is not None and s.tr else set(range(6))
        D=s.mem.update(mp,s.land)
        for q in V.dots(mp,s.land):
            if all(math.dist(q,p)>2.5 for p in D):D.append(q)
        if s.planes:D=s.planes(D,mp,now)                     # Ledger, job 120: what lies on a red plane mark is no torpedo
        s.now=now;pos={}
        if s.plane_marks:s.two.planes(s.plane_marks(),now)
        air=None
        if s.fans and s.fan_voice:                           # Ledger, jobs 123 to 125: slow torpedoes dropped by planes
            if knots is not None:s.knots=float(knots)
            w=s.knots*2.6/s.mpp;h=math.radians(heading);Z=s.fans()
            air=s.fan_voice.update(Z,own,heading,now,(w*math.sin(h),-w*math.cos(h)))
            if air:s.air=[('torpedo',air,min(z[4] for z in Z if z[4]>0),None,now+2)]
        if s.known:s.known.update(D,now)                     # Ledger, job 112: marks that stood here before
        near=lambda p:math.dist(p,own)*s.mpp<=4500
        used=set()
        for t in s.tr:                                     # follow: where should it be now, on its course?
            tl,xl,yl=t['p'][-1];w=now-tl;px,py=xl+t['v'][0]*w,yl+t['v'][1]*w
            c=[(math.dist(d,(px,py)),i) for i,d in enumerate(D) if i not in used]
            if c and min(c)[0]<=2.5:
                i=min(c)[1];used.add(i);t['p'].append((now,*D[i]));a=t['p'][0]
                if now-a[0]>=s.fit:t['v']=((D[i][0]-a[1])/(now-a[0]),(D[i][1]-a[2])/(now-a[0]))
        s.tr=[t for t in s.tr if now-t['p'][-1][0]<=2]
        if len(s.old)>=max(3,s.need) and (not s.known or len(s.old)==s.old.maxlen):   # with KnownMarks: look 2.5 s before the first call                              # first sight: new, near us, not already followed
            for i,d in enumerate(D):
                if i in used or not near(d) or math.dist(d,own)<5 or (not(s.known and s.known.moving(d,now)) and ((s.known and not s.known.is_new(d,now)) or any(math.dist(d,p)<=1.8 for z in s.old for p in z))) or any(math.dist(d,t['p'][-1][1:])<6 for t in s.tr):continue
                b,det=s.place(d,own,heading);c=aimed(b,det,s.ship[0]*2.6,VT)+math.radians(heading);s.n+=1
                sure=False
                if 'ship' in s.use and reds:
                    q=course_from_track(d,[z['pts'] for z in reds],own,s.mpp,now)
                    if q and q[1]<.08:c,sure=q[0],True
                s.tr.append(dict(id=s.n,p=[(now,*d)],sure=sure,c0=(VT/s.mpp*math.sin(c),-VT/s.mpp*math.cos(c)),v=(VT/s.mpp*math.sin(c),-VT/s.mpp*math.cos(c))))
        s.old.append(D);F=[];H=[]
        for t in s.tr:
            b,det=s.place(t['p'][-1][1:],own,heading)
            if t['p'][-1][0]<now or det<150:continue
            t['bh']=[q for q in t.get('bh',[])+[(now,math.degrees(b),det)] if now-q[0]<=2.]
            a0=t['p'][0]
            if not t.get('plane') and s.two._from_plane((a0[1],a0[2],a0[0])):t['plane']=True
            if s.moves and not t.get('ok') and not t['sure']:                      # Ledger, job 113: does it sail, or does it stand still?
                a,c=s.moves(t['p'],t['c0'],s.mpp,now)
                if a=='yes':t['ok'],t['v']=True,c              # follow the course it is seen to sail
                elif a=='no':t['dead']=True;continue
                elif not(s.at_once and det/VT<s.urgent):continue
            age=now-t['p'][0][0];d=math.remainder(math.atan2(t['v'][0],-t['v'][1])-math.radians(heading),2*math.pi)
            if s.quiet and age>=s.calm and max(sum(sea(s.ship,s.tau,b,det,d+e,70,0,.8,5,g)[0] for g in(60,90,130))/3 for e in(-.07,0,.07))<.05:continue   # Ledger, job 87: meant for another ship
            n=2 if len(t['p'])>=s.need else 1;h=hits(s.ship,s.tau,b,det,d);k=pick(h,safe);H.append((t,h))
            if t.get('plane'):
                spd=closing_speed(t['bh']);sec=det/spd if spd is not None else 99.0
                if not math.isfinite(sec):sec=99.0
                w,ok=first_word([q[1] for q in t['bh']],sec,bool(t['sure'] or t.get('ok')))
                if not ok:w=None
                if len(t['bh'])>=2 and t['bh'][-1][2]-t['bh'][0][2]>100:w=None
            else:
                spd=None;sec=det/VT;w=s.two.word((a0[1],a0[2],a0[0]),*t['p'][-1][1:],math.degrees(b),sec,bool(t['sure'] or t.get('ok')),now)
            pos[t['id']]=t['p'][-1][1:]
            prev_told=t.get('told')
            if w is None and not t.get('told'):
                s._log_why(now,t,a0,det,spd,sec,w,prev_told,k,'Torpedoes')
                F.append(Fan(t['id'],'','Torpedoes',det/VT,n));continue      # stage 1: near a plane and not sure, so no side and no turn
            side=w or t['told'];line=say_turn(h[0],h[k],n,None,ACT[k],side,clear and (age>=s.wait or t['sure'] or sec<s.urgent))
            if '. ' in line and 'turn' not in t:t['turn']=(line,now)
            if 'turn' in t:line=t['turn'][0]                 # one torpedo fan, one turn: never back to the bare danger, never a second opinion
            elif t.get('told'):side=t['told'];line=line if '. ' in line else 'Torpedoes, '+side
            s._log_why(now,t,a0,det,spd,sec,w,prev_told,k,line)
            t.setdefault('told',side);F.append(Fan(t['id'],side,line,det/VT,n))
        s.tr=[t for t in s.tr if not t.get('dead')]
        joint=None
        if len({f.side for f in F if f.frames>=2}&{'port','starboard'})==2:
            j=[sum(x) for x in zip(*[h for _,h in H])];k=pick(j,safe)
            if j[0]-j[k]>=.5:joint=say_turn(j[0],j[k],2,None,ACT[k],None,clear).split('. ')[-1]
        s.eta=min((f.tti for f in F),default=None)          # seconds to impact, for the voice
        line=s.arb.tick(F,now,joint);C=[]
        if line:
            u=min((f.tti for f in F),default=9.);o=line.split('. ')[-1].lower();o='reverse' if 'reverse' in o else 'port' if o=='hard port' else 'starboard' if o=='hard starboard' else None
            s.offer=[('torpedo',line,u,o,now+2)]
        s.offer=[q for q in s.offer if q[4]>=now];C+=[q[:4] for q in s.offer]
        s.air=[q for q in s.air if q[4]>=now];C+=[q[:4] for q in s.air]
        if s.air:s.eta=min(q for q in (s.eta,s.air[0][2]) if q is not None)
        if 'land' in s.use and s.rock is not None and now-s.isl>20:      # the Navigator: land ahead within 25 s, and which side is open
            t=lands(s.ship,s.rock,own[0],own[1],heading,0,s.mpp,s.ahead)
            if t is not None:
                a=[lands(s.ship,s.rock,own[0],own[1],heading,k,s.mpp,s.ahead) or 99 for k in(1,2)]
                if max(a)>t+3:C.append(('navigator','Island ahead, '+('port' if a[0]>a[1] else 'starboard')+' clear',t,'port' if a[0]>a[1] else 'starboard'))
        if 'lookout' in s.use and camera is not None and reds and not F:
            q=s.look.update(reds,own,heading,camera,s.view,s.mpp,now)
            if q:s.wait_look=(q[0],now+2.5)
            if getattr(s,'wait_look',None) and s.wait_look[1]>=now:C.append(('lookout',s.wait_look[0],99.,None))
        C_log=list(C)
        said=s.voice.speak(C,now)
        try:
            win=None
            if said:
                win=next(((q[0],q[1]) for q in C_log if len(q)>=2 and q[1]==said),None)
                if win is None:win=next(((q[0],q[1]) for q in C_log if len(q)>=2 and (q[1].startswith(said) or said.startswith(q[1]))),None)
            s.said_from=dict(kind=win[0] if win else None,text=win[1] if win else None,C=C_log)
        except Exception:pass
        if said:
            s.offer=[q for q in s.offer if not q[1].startswith(said)]
            s.air=[q for q in s.air if not said.startswith(q[1])]   # the same side was just called
            if said.startswith('Torpedoes, '):                 # remember the side, where and when, for both callers
                q=said.split('. ')[0][11:];z=[(f.tti,*pos[f.id]) for f in F if f.side==q and f.id in pos]
                if z:s.two.spoken(q,*min(z)[1:],now)
                elif s.air_at and s.air_at[0]==q:s.two.spoken(*s.air_at,now)
            if said.startswith('Island'):s.isl=now
            if said.startswith('Enemy'):s.wait_look=None
        return said
    def air_word(s,x,y,ox,oy,heading):                       # the plane voice uses the same words; it speaks only when sure or close
        b=math.degrees(math.remainder(math.atan2(x-ox,oy-y)-math.radians(heading),2*math.pi));w=s.two.word((x,y,-1e9),x,y,b,0.,True,s.now);s.air_at=(w,x,y);return w
    def _log_why(s,now,t,a0,det,spd,sec,w,prev_told,k,line):
        try:
            t0,x0,y0=a0;ps=getattr(s.two,'_planes',None) or ()
            in_w=[(math.hypot(p[1]-x0,p[2]-y0),p[0]) for p in ps if t0-8.<=p[0]<=t0]
            all_p=[(math.hypot(p[1]-x0,p[2]-y0),p[0]) for p in ps]
            pw=min(in_w) if in_w else (None,None)
            pa=min(all_p) if all_p else (None,None)
            if not t.get('plane'):spd=closing_speed(t['bh'])
            s.why.append(dict(t=now,id=t['id'],age=now-t0,p0=(x0,y0,t0),p=t['p'][-1][1:],plane=bool(t.get('plane')),sure=bool(t.get('sure')),ok=bool(t.get('ok')),nbh=len(t['bh']),bh=[q[1] for q in t['bh'][-4:]],det=det,spd=spd,sec=sec,w=w,told=prev_told,k=k,line=line,pdw=pw[0],ptw=pw[1],pda=pa[0],pta=pa[1]))
        except Exception:pass
    def place(s,p,own,heading):
        dx,dy=(p[0]-own[0])*s.mpp,(p[1]-own[1])*s.mpp;return math.remainder(math.atan2(dx,-dy)-math.radians(heading),2*math.pi),max(50,math.hypot(dx,dy))
def from_settings(ship,mpp,land,rock,d=None,**kw):
    """The crew with the numbers in crew_settings.json. Change them with settings.py; 'settings.py back' puts them back."""
    import settings
    d=d or settings.load();t=d['turn'];return Crew(ship,mpp,land,rock=rock,wait=t['wait_s'],fit=max(1.,t['wait_s']),urgent=t['at_once_under_s'],calm=t['quiet_after_s'],gap=d['lookout']['gap_s'],ahead=d['island']['ahead_s'],**kw)
