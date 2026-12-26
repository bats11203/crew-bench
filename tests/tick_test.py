import math,random,numpy as np
from ledger_tick_v1 import BridgeArbiter,TrackInput
from tick_v2 import Arbiter,Fan
D={'port':'Torpedoes, port','starboard':'Torpedoes, starboard'}
def show(name,ev,secs=14):
    a,b=BridgeArbiter(),Arbiter();x=[];y=[]
    for i in range(secs*10):
        t=i/10;T=ev(t);j=None
        if isinstance(T,tuple):T,j=T
        o=a.tick([TrackInput(*q) for q in T],t);p=b.tick([Fan(q[0],q[1],q[2],q[4],q[5]) for q in T],t,j)
        if o:x.append(f'{t}s {o}')
        if p:y.append(f'{t}s {p}')
    print(name,'\n   Ledger :',x,'\n   Gunnery:',y)
show('one fan, turn confirmed at 0.5 s, same best action',lambda t:[('a','port','Torpedoes, port' if t<.5 else 'Torpedoes, port. Hard port','port',9-t,2)])
show('both sides, joint turn known at 1 s',lambda t:([('a','port',D['port'],'port',9-t,2),('b','starboard',D['starboard'],'starboard',9-t,2)],None if t<1 else 'Full reverse'))
show('turn changes port, starboard, port',lambda t:[('a','port','Torpedoes, port. '+('Hard port' if t<2 or t>=4 else 'Hard starboard'),'port' if t<2 or t>=4 else 'starboard',12-t,2)])
show('two fans same side',lambda t:[('a','port',D['port'],None,9-t,2)]+([('c','port','Torpedoes, port. Hard port','port',7-t,2)] if t>1 else []))
# passed
from t import S
print('---- passed');rng=random.Random(4);nr=np.random.default_rng(4)
from track_v2 import aimed
for name,s in S.items():
    v0=s[0]*2.6;half=s[3]/2;res={k:[0,0,[]] for k in('Ledger','no beam rule','no beam rule, 1 s of growth')};N=500
    for _ in range(N):
        b=rng.uniform(-math.pi,math.pi);det=rng.uniform(1500,2500);vt=rng.uniform(62,76)*2.6;gap=rng.uniform(60,130);di=aimed(b,det,v0,vt)+rng.uniform(-.15,.15);w=rng.choice((-1,0,1))
        px,py=math.cos(di),-math.sin(di);off=(np.arange(5)-2)*gap;tx=det*math.sin(b)+px*off;ty=det*math.cos(b)+py*off
        x=y=h=0.;v=v0;r=0.;dead=np.zeros(5,bool);H=[];C=np.full(5,1e9);rows=[];hitt=[]
        for i in range(400):
            q=i/10;r+=max(-.1/(s[2]/2),min(.1/(s[2]/2),(w if q>.5 else 0)-r));v+=(v0*(1-(1-s[5])*abs(r))-v)*.1/6;h+=r*v/s[1]*.1;x+=v*math.sin(h)*.1;y+=v*math.cos(h)*.1;tx=tx+vt*math.sin(di)*.1;ty=ty+vt*math.cos(di)*.1
            dx,dy=tx-x,ty-y;f=dx*math.sin(h)+dy*math.cos(h);l=dx*math.cos(h)-dy*math.sin(h);new=(abs(f)<half+9)&(abs(l)<s[4]/2+9)&~dead
            if new.any():hitt.append(q);dead|=new
            n=nr.normal(0,.35*122.4*.5,(2,5));R=np.hypot(dx+n[0],dy+n[1]);B=np.abs(np.degrees(np.arctan2(l,f)));rows.append((q,R,B,~dead,np.hypot(dx,dy)))
        cl=max(( [rr[4][k] for rr in rows].index(min(rr[4][k] for rr in rows))/10 for k in range(5) if not dead[k]),default=None)
        if cl is None: continue
        for nm in res:
            for i in range(12,400):
                q,R,B,al,_=rows[i]
                if not al.any(): break
                if nm.endswith('growth'): g=all(np.polyfit(range(11),[rows[i-10+j][1][k] for j in range(11)],1)[0]>3 for k in range(5) if al[k])
                else: g=((R>rows[i-1][1])&(rows[i-1][1]>rows[i-2][1]))[al].all()
                if g and (R[al]>=half+120).all() and (nm!='Ledger' or (B[al]>=115).all()):
                    res[nm][0]+=1;res[nm][1]+=any(z>q for z in hitt);res[nm][2].append(q-cl);break
    for nm,(n,bad,d) in res.items(): print(f'{name:10s} {nm:28s} spoken {100*n/N:.0f}% | too early (a torpedo still hit) {bad} times | seconds after the last one passed, middle {sorted(d)[len(d)//2] if d else 0:.1f}, earliest {min(d) if d else 0:.1f}')
