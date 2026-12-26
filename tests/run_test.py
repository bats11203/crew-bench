import sys;src=open('tfs.py').read();i=src.index("def new(");exec(src[:i]);sys.path.insert(0,'run1')
import run_v1 as Q,collections
P={'hard port':1,'hard starboard':2,'full reverse':3,'reverse, port':4,'reverse, starboard':5}
N=int(sys.argv[1]);tm=[]
for name,s in Q.S.items():
    rng=random.Random(31);v=s[0]*2.6;T=collections.Counter();lat=[];late=[]
    for tr in range(N):
        k=tr%4;g=G[k];o=OWN[k];empty=tr%8>=4
        while 1:
            hd=rng.uniform(0,360);h=math.radians(hd);b=rng.uniform(-math.pi,math.pi);det=rng.uniform(1500,2500);x=o[0]+det/g*math.sin(b+h);y=o[1]-det/g*math.cos(b+h)
            if 15<x<328 and 15<y<328 and not W[k][int(y),int(x)]:break
        tk=rng.uniform(62,76);vt=tk*2.6;gap=rng.uniform(60,130);di=Q.aimed(b,det,v,vt)+rng.uniform(-.15,.15);tau=35/math.log(1+s[0]/(s[0]/4+4.9))
        c=Q.Crew(s,g,W[k]);first=None;act=0;ta=None;side=None
        for j in range(-6,17):
            t=j*.25;m=MP[5*k+(j%5)]
            if j>=0 and not empty:m=pnt(m,x+vt*t/g*math.sin(di+h),y-vt*t/g*math.cos(di+h),di+h,RED,1.6)
            m=nv(m);own=(o[0]+v*max(t,0)/g*math.sin(h)+rng.gauss(0,.25),o[1]-v*max(t,0)/g*math.cos(h)+rng.gauss(0,.25))
            q=time.perf_counter();L_=c.step(m,own,hd+rng.gauss(0,.7),t);tm.append(time.perf_counter()-q)
            if L_:
                if first is None:first=t;side=L_
                a=P.get(L_.split('. ')[-1].lower())
                if a is not None and ta is None:act,ta=a,t;break
        if empty:T['empty']+=1;T['false']+=first is not None;continue
        T['n']+=1;H0=Q.sea(s,tau,b,det,di,tk,0,.8,5,gap)[0];T['hold']+=H0
        T['crew']+=Q.sea(s,tau,b,det,di,tk,act,(ta or 0)+.8,5,gap)[0];T['best']+=min(Q.sea(s,tau,b,det,di,tk,a,.8,5,gap)[0] for a in range(6))
        if first is None:T['silent']+=1
        else:lat.append(first);T['wrong side']+=abs(math.sin(b))>.2 and (('starboard' if b>0 else 'port') not in side.split('. ')[0])
        T['turn']+=ta is not None
    n=T['n'];lat.sort();print(f"{name}: hits hold {T['hold']/n:.2f}, crew {T['crew']/n:.2f}, best {T['best']/n:.2f} | spoke {100-100*T['silent']/n:.0f}%, turn in {100*T['turn']/n:.0f}%, first words after {lat[len(lat)//2]:.2f} s (middle), wrong side {T['wrong side']} of {n} | no torpedo: spoke {T['false']} of {T['empty']}")
tm.sort();print(f'time per picture ms: middle {1e3*tm[len(tm)//2]:.1f}, slowest 1% {1e3*tm[int(.99*len(tm))]:.1f}')
