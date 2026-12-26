"""Blind-spot bridge, version 0.2, with Ledger's cuts. Plain if-then rules, no reasoning, no video: only notes from the officers.
Bearings are degrees from the bow: 0 ahead, + starboard, - port, 180 astern."""
from dataclasses import dataclass, field
def wrap(a): return (a+180)%360-180
def side(b):
    a=abs(wrap(b)); s='starboard' if wrap(b)>0 else 'port'
    return 'ahead' if a<=20 else 'astern' if a>=160 else (s+' bow' if a<65 else s+' side' if a<=115 else s+' quarter')
@dataclass
class Own:                      # read from the dial and the HUD
    camera:float=0; zoomed:bool=False; half_view:float=35; rudder:float=0   # rudder -1 port .. +1 starboard
    slowing:bool=False; spotted:bool=False; broadside_to_bb:float=0          # seconds
    nearest_enemy_km:float=99
@dataclass
class Threat:                   # one note from Lookout or Navigation
    id:str; kind:str; bearing:float; km:float=0; drift:float=9.          # drift: bearing change in degrees a second
    eta:float=99
@dataclass
class Call:
    t:float; voice:str; words:str; urgency:int; id:str
class Bridge:
    def __init__(s): s.said={}; s.quiet_until=-1; s.last_end=-9; s.log=[]; s.in_broadside=False; s.last_t=-99; s.seen={}; s.b_off=None
    def quiet(s,t,secs=300): s.quiet_until=t+secs
    def blind(s,o,b): return abs(wrap(b-o.camera))>(o.half_view if not o.zoomed else 12)
    def step(s,t,o,threats):
        want=[]
        for x in threats:
            new=t-s.seen.setdefault(x.id,t)<=15                    # a ship is news for 15 seconds, then it is known
            k=x.id; first,last,n=s.said.get(k,(None,None,0))
            if x.kind=='torpedo':
                acting=abs(o.rudder)>.25 or o.slowing
                if n==0 and s.blind(o,x.bearing): want.append((1,'Lookout','Torpedoes, '+side(x.bearing),k))
                elif n==0 and x.eta<8: want.append((1,'Lookout','Torpedoes, '+side(x.bearing),k))   # seen, but time is short
                elif n==1 and t-first>=1.75 and x.drift<.5 and x.eta>1: want.append((1,'Lookout','Still closing' if acting else 'Torpedoes, still closing',k))
            elif x.kind=='island' and n==0 and x.eta<=5 and (o.zoomed or s.blind(o,x.bearing)) and not (abs(o.rudder)>.25 and o.rudder*wrap(x.bearing)<=0): want.append((2,'Navigation','Island '+('dead ahead' if abs(wrap(x.bearing))<=20 else side(x.bearing)),k))
            elif x.kind in('destroyer','cruiser','battleship') and n==0 and new and x.km<=(8 if x.kind=='destroyer' else 10) and abs(wrap(x.bearing-o.camera))>90: want.append((2,'Lookout',x.kind.capitalize()+', '+side(x.bearing),k))
        if o.spotted and o.broadside_to_bb>6 and o.nearest_enemy_km>=10 and not s.in_broadside: want.append((3,'Navigation','Broadside to battleship','broadside'))
        if o.broadside_to_bb>0: s.b_off=None
        else:
            s.b_off=t if s.b_off is None else s.b_off
            if t-s.b_off>=60: s.in_broadside=False              # said once, armed again after a minute with the bow in
        if t<s.quiet_until: want=[w for w in want if w[0]==1]
        if sum(c.urgency>1 and t-c.t<60 for c in s.log)>=4: want=[w for w in want if w[0]==1]   # at most 4 lesser calls a minute
        if t-s.last_t<6: want=[w for w in want if w[0]==1]          # 6 seconds between lesser calls
        if not want: return None
        u,v,w,k=min(want,key=lambda c:c[0])
        if t<s.last_end and not(u==1 and s.log[-1].urgency>1): return None      # one voice at a time; torpedoes may cut in
        a=s.said.get(k,(t,t,0)); s.said[k]=(a[0],t,a[2]+1); s.last_end=t+.35*len(w.split())+.3
        c=Call(t,v,w,u,k); s.log.append(c); s.last_t=t; s.in_broadside|=k=='broadside'; return c
