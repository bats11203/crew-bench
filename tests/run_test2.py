import sys;src=open('tfs.py').read();i=src.index("def new(");exec(src[:i]);sys.path.insert(0,'run1')
import run_v2 as Q,collections
P={'hard port':1,'hard starboard':2,'full reverse':3,'reverse, port':4,'reverse, starboard':5}

N=int(sys.argv[1])
MODES={'now (turn at first sight)':{},'+ Ledger quiet after 2 s':dict(quiet=True),'turn after 0.5 s':dict(wait=.5),'turn after 1 s, map course':dict(wait=1.,fit=1.),'turn after 1.5 s, map course':dict(wait=1.5,fit=1.5),'turn after 2 s, map course':dict(wait=2.)}
for name in sys.argv[2:]:
  s=Q.S[name];v=s[0]*2.6;tau=35/math.log(1+s[0]/(s[0]/4+4.9))
  for mode,kw in MODES.items():
    rng=random.Random(41);T=collections.Counter()
    for tr in range(N):
        k=tr%4;g=G[k];o=OWN[k];other=tr%8>=4;z='o' if other else 'u'
        while 1:
            hd=rng.uniform(0,360);h=math.radians(hd);b=rng.uniform(-math.pi,math.pi);det=rng.uniform(1500,2500);x=o[0]+det/g*math.sin(b+h);y=o[1]-det/g*math.cos(b+h)
            if 15<x<328 and 15<y<328 and not W[k][int(y),int(x)]:break
        tk=rng.uniform(62,76);vt=tk*2.6;gap=rng.uniform(60,130);di=Q.aimed(b,det,v,vt)+(rng.choice((-1,1))*rng.uniform(.35,1.2) if other else rng.uniform(-.15,.15))
        c=Q.Crew(s,g,W[k],**kw);act=0;ta=None;words=0;late=0
        for j in range(-6,17):
            t=j*.25;m=MP[5*k+(j%5)]
            if j>=0:m=pnt(m,x+vt*t/g*math.sin(di+h),y-vt*t/g*math.cos(di+h),di+h,RED,1.6)
            own=(o[0]+v*max(t,0)/g*math.sin(h)+rng.gauss(0,.25),o[1]-v*max(t,0)/g*math.cos(h)+rng.gauss(0,.25));q=c.step(nv(m),own,hd+rng.gauss(0,.7),t)
            if q:
                words+=1;late+=t>=2;a=P.get(q.split('. ')[-1].lower())
                if a is not None and ta is None:act,ta=a,t
        T[z]+=1;T[z+'w']+=words>0;T[z+'t']+=ta is not None;T[z+'l']+=late
        T[z+'h']+=Q.sea(s,tau,b,det,di,tk,0,.8,5,gap)[0];T[z+'c']+=Q.sea(s,tau,b,det,di,tk,act,(ta or 0)+.8,5,gap)[0]
    print(f"{name} {mode}: MEANT FOR US hold {T['uh']/T['u']:.2f} crew {T['uc']/T['u']:.2f} turn {100*T['ut']/T['u']:.0f}% | FOR ANOTHER hold {T['oh']/T['o']:.2f} crew {T['oc']/T['o']:.2f} warned {100*T['ow']/T['o']:.0f}% turned {100*T['ot']/T['o']:.0f}% late words {T['ol']/T['o']:.2f}")
