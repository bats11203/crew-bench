import sys;sys.argv=['x','1']
from gate import *
src=open('ledger_dodge_v1.py').read();ns={}
i=src.index('  dt = 0.25');exec(src[:i]+"  maneuvers = maneuvers[:1]\n"+src[i:],ns);holdm=ns['dodge']
print('=====')
for name,s in S.items():
    random.seed(11);v=s[0]*2.6;tau=35/math.log(1+s[0]/(s[0]/4+4.9));N=1500;G={k:[0,0,0,0] for k in('Ledger gate','hits gate')};miss_ok=0;quiet=0
    for _ in range(N):
        b=random.uniform(-math.pi,math.pi);det=random.uniform(1500,2500);tk=random.uniform(62,76);vt=tk*2.6;gap=random.uniform(60,130);sx,sy=det*math.sin(b),det*math.cos(b);a=vt*vt-v*v;c=2*sy*v;t=(-c+math.sqrt(c*c+4*a*det*det))/(2*a);di=math.atan2(-sx,v*t-sy)+random.uniform(-.06,.06)
        dr=math.remainder(math.atan2(sx+vt*math.sin(di)*.5,sy+vt*math.cos(di)*.5-v*.5)-b,2*math.pi)/.5+math.radians(random.gauss(0,.1))
        ar=(math.degrees(b),math.degrees(dr),det/1000,s[0],2*s[1],s[2])
        H=[sea(s,tau,b,det,di,tk,k,1.,5,gap)[0] for k in range(6)]
        act,ms=dodge(*ar);hm=holdm(*ar)[1];k=A.index(act)
        p=pred(s,tau,b,det,dr);k2=min(range(6),key=p.__getitem__)
        L1ok=ms>=s[3]/2+45 and ms-hm>=35
        for nm,ok,kk in(('Ledger gate',L1ok,k),('hits gate',p[k2]<=p[0]-.5,k2)):
            g=G[nm]
            if ok: g[0]+=1;g[1]+=H[kk]<H[0];g[2]+=H[kk]>H[0];g[3]+=H[0]-H[kk]
        if not L1ok: quiet+=1;miss_ok+=H[k]<H[0]
    for nm,g in G.items(): print(f'{name} {nm}: spoken {100*g[0]/N:.0f}%, helped {100*g[1]/max(g[0],1):.0f}%, worse {100*g[2]/max(g[0],1):.1f}%, saved {g[3]/max(g[0],1):.2f}, saved per battle {g[3]/N:.2f}')
    print(f'   when Ledger gate stayed quiet, his turn would have helped {100*miss_ok/max(quiet,1):.0f}%')
