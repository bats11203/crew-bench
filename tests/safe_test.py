import sys;src=open('tfs.py').read();i=src.index("def new(");exec(src[:i])
import safe_v2 as Z,land_v2,collections
RAW=[]
for k in range(4):
    r=land_v2.land(MP[5*k]);RAW.append((r[0] if isinstance(r,tuple) else r).astype(bool))
S={'Yamato':(27,900,22.1,263,39,.75),'Des Moines':(33,770,8.6,218,23,.80),'Shimakaze':(39,690,3.0,130,11,.84)}
def sail(s,mask,x,y,hd,a,g,T=15,stop=35,wait=.8):        # sail it in small steps with rudder delay and braking; seconds until the hull meets land
    kn,R,rs,L,B,keep=s;v0=v=kn*2.6;h=math.radians(hd);r=0;tau=stop/math.log(1+kn/(kn/4+4.9));w={0:0,1:-1,2:1}[a%3]
    for i in range(int(T*10)):
        t=i/10;q=w if t>=wait else 0;st=.1/(rs/2);r+=max(-st,min(st,q-r));tg=-(kn/4+4.9)*2.6 if a>=3 and t>=wait else v0*(1-(1-keep)*abs(r));v+=(tg-v)*.1/(tau if a>=3 else 6);h+=r*abs(v)/R*.1;x+=v*math.sin(h)*.1/g;y-=v*math.cos(h)*.1/g
        if i%3==0:
            for f in(-.5,-.25,0,.25,.5):
                X,Y=round(x+f*L/g*math.sin(h)),round(y-f*L/g*math.cos(h))
                if 0<=X<343 and 0<=Y<343 and mask[Y,X]:return t
    return None
rng=random.Random(2)
for n,s in S.items():
    C=collections.Counter();tm=[]
    for _ in range(1500):
        k=rng.randrange(4);m=RAW[k];g=G[k];x,y,h=rng.uniform(15,328),rng.uniform(15,328),rng.uniform(0,360)
        if m[int(y)-2:int(y)+3,int(x)-2:int(x)+3].any():continue
        q=time.perf_counter();ok=Z.safe_actions(m,(x,y),h,s,g);tm.append(time.perf_counter()-q);tr={a for a in range(6) if sail(s,m,x,y,h,a,g) is None}
        for a in range(1,6):
            C['n']+=1;C['blocked']+=a not in tr;C['into land']+=a in ok and a not in tr;C['needless']+=a not in ok and a in tr
    print(f"{n}: turns {C['n']}, really blocked {C['blocked']}, let through into land {C['into land']} ({100*C['into land']/max(1,C['blocked']):.0f}% of blocked), refused needlessly {C['needless']} ({100*C['needless']/(C['n']-C['blocked']):.1f}% of open) | {1e3*np.median(tm):.2f} ms")
