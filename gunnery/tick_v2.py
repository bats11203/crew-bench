"""When the crew speaks. Ledger's arbiter, reworked by Gunnery after running it.
A fan is named once. It is named again only if its spoken line changes. Both sides: the danger once, then the joint turn.
The same words are never spoken twice within 6 s."""
from dataclasses import dataclass
import math
@dataclass
class Fan:
    id:str; side:str; line:str; tti:float; frames:int
class Arbiter:
    def __init__(s,cool=6.,stale=8.): s.cool,s.stale=cool,stale;s.said={};s.when={};s.pair={}
    def _say(s,line,now):
        k=line.lower()
        if now-s.when.get(k,-1e9)<s.cool: return None
        s.when[k]=now;return line
    def tick(s,fans,now,joint=None):
        if not math.isfinite(now): return None
        F=[f for f in fans if f.frames>=2 and f.line]
        for d in(s.said,s.pair):
            for k in [k for k,v in d.items() if now-v[1]>s.stale]: del d[k]
        for f in F:
            if f.id in s.said: s.said[f.id][1]=now
        F.sort(key=lambda f:f.tti if math.isfinite(f.tti) else 999.)
        P=[f for f in F if f.side=="port"];S=[f for f in F if f.side=="starboard"]
        if P and S:
            key=(P[0].id,S[0].id);p=s.pair.setdefault(key,[None,now]);p[1]=now
            if p[0] is None:
                o=s._say("Torpedoes both sides",now)
                p[0]=""
                for f in(P[0],S[0]): s.said[f.id]=[f.line,now]
                if o: return o
            if joint and joint!=p[0]:
                o=s._say(joint,now)
                if o: p[0]=joint
                return o
            F=[f for f in F if f.side not in("port","starboard")]
        for f in F:
            old=s.said.get(f.id)
            if old is None or old[0]!=f.line:
                o=s._say(f.line,now)
                if o: s.said[f.id]=[f.line,now];return o
        return None
