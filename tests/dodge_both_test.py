import sys;sys.argv=['x','1']
from t import *
import ledger_say_v1 as v1, say_v2 as v2, itertools
nan=float('nan')
cases={'capital Starboard':((2,1,2,None,'port'),dict(side='Starboard',water_clear=True)),'side unknown':((2,1,2,None,'port'),dict(side='',water_clear=True)),'broken number':((nan,1,2,None,'port'),dict(side='starboard',water_clear=True)),'land never checked':((2,1,2,None,'port'),dict(side='starboard')),'normal':((2,1,2,40,'port_reverse'),dict(side='port',water_clear=True))}
print('=====')
for k,(a,kw) in cases.items(): print(k,'| v1:',v1.say_turn(*a,**kw),'| v2:',v2.say_turn(*a,**kw))
bad=0;n=0
for hh,hb,f,l,a,sd,w in itertools.product((None,nan,0,.4,1,2.5),(None,nan,0,.5,2),(0,1,2,5),(None,nan,3,15,16,60),(None,'x','hold')+tuple(v2.PHRASE),(None,'port','STARBOARD','ahead','astern','junk'),(True,False,None)):
    o=v2.say_turn(hh,hb,f,l,a,sd,w);n+=1
    good=None not in(hh,hb) and hh-hb>=.5 and f>=2 and w is True and (l is None or l>15) and a in v2.PHRASE
    bad+=('.' in o)!=good or len(o.replace(',','').replace('.','').split())>4
print('say v2 cases',n,'wrong',bad)
def fan(rng,v,side):
    b=side*rng.uniform(.3,2.6);det=rng.uniform(1500,2500);tk=rng.uniform(62,76);vt=tk*2.6;gap=rng.uniform(60,130);sx,sy=det*math.sin(b),det*math.cos(b);a=vt*vt-v*v;c=2*sy*v;t=(-c+math.sqrt(c*c+4*a*det*det))/(2*a);di=math.atan2(-sx,v*t-sy)+rng.uniform(-.06,.06)
    dr=math.remainder(math.atan2(sx+vt*math.sin(di)*.5,sy+vt*math.cos(di)*.5-v*.5)-b,2*math.pi)/.5+math.radians(rng.gauss(0,.1));return b,det,di,tk,gap,dr
def pred(s,tau,b,det,dr):
    d=course(s[0]*2.6,182,b,det,dr);return [sum(sea(s,tau,b,det,d+e,70,a,1.,5,g)[0] for g in(60,90,130) for e in(-.02,0,.02))/9 for a in range(6)]
for name,s in S.items():
    rng=random.Random(5);v=s[0]*2.6;tau=35/math.log(1+s[0]/(s[0]/4+4.9));N=1500;T=dict(hold=0,nearest=0,both=0,best=0);sp=he=wo=0
    for _ in range(N):
        F=[fan(rng,v,-1),fan(rng,v,1)];H=[sum(sea(s,tau,b,d,di,tk,k,1.,5,g)[0] for b,d,di,tk,g,_ in F) for k in range(6)]
        P=[pred(s,tau,f[0],f[1],f[5]) for f in F];n=min((0,1),key=lambda i:F[i][1]);kn=min(range(6),key=P[n].__getitem__);J=[x+y for x,y in zip(*P)];kj=min(range(6),key=J.__getitem__)
        T['hold']+=H[0];T['nearest']+=H[kn];T['both']+=H[kj];T['best']+=min(H)
        if J[0]-J[kj]>=.5: sp+=1;he+=H[kj]<H[0];wo+=H[kj]>H[0]
    print(name,{k:round(x/N,2) for k,x in T.items()},f'spoken {100*sp/N:.0f}% helped {100*he/sp:.0f}% worse {100*wo/sp:.1f}%')
