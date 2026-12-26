"""Closed loop: made-up battles where the ship really sails, obeys what the crew says, and is really hit or not."""
import sys,math,random,collections,time
src=open('tfs.py').read();i=src.index("def new(");exec(src[:i].replace("print('own'","(lambda *a:None)('own'"));sys.path.insert(0,'run1')
import land_v2,run_v3 as V3,run_v4 as V4,run_v5 as V5
RAW=[]
for k in range(4):
    q=land_v2.land(MP[5*k]);RAW.append((q[0] if isinstance(q,tuple) else q).astype(bool))
S=V3.S
class Boat:
    def __init__(b,s,x,y,h,stop=35):b.s=s;b.x,b.y,b.h=x,y,math.radians(h);b.v=s[0]*2.6;b.r=0.;b.want=0;b.back=False;b.tau=stop/math.log(1+s[0]/(s[0]/4+4.9))
    def go(b,dt,g):
        kn,R,rs,L,B,keep=b.s;st=dt/(rs/2);b.r+=max(-st,min(st,b.want-b.r));to=-(kn/4+4.9)*2.6 if b.back else kn*2.6*(1-(1-keep)*abs(b.r));b.v+=(to-b.v)*dt/(b.tau if b.back else 6)
        b.h+=b.r*abs(b.v)/R*dt;b.x+=b.v*math.sin(b.h)*dt/g;b.y-=b.v*math.cos(b.h)*dt/g
    def ashore(b,m,g):
        L=b.s[3]
        for f in(-.45,0,.45):
            X,Y=round(b.x+f*L/g*math.sin(b.h)),round(b.y-f*L/g*math.cos(b.h))
            if 0<=X<343 and 0<=Y<343 and m[Y,X]:return True
        return False
def order(line):
    o=line.split('. ')[-1].lower();return {'hard port':(-1,False),'hard starboard':(1,False),'full reverse':(0,True),'reverse, port':(-1,True),'reverse, starboard':(1,True)}.get(o) or ((-1,False) if line=='Island ahead, port clear' else (1,False) if line=='Island ahead, starboard clear' else None)
def battle(seed,name,mode,secs=45,log=None):
    rng=random.Random(seed);s=S[name];k=seed%4;g=G[k];raw=RAW[k];v=s[0]*2.6
    while 1:
        x,y,h=rng.uniform(70,275),rng.uniform(70,275),rng.uniform(0,360);b=Boat(s,x,y,h)
        if not raw[int(y)-6:int(y)+7,int(x)-6:int(x)+7].any():break
    b=Boat(s,x,y,h);kind=rng.choice(('aimed','aimed','other','both','none'));fans=[];reds=[]
    spec=[] if kind=='none' else [(rng.uniform(4,20),kind!='other')]+([(0,True)] if kind=='both' else [])
    if kind=='both':spec[1]=(spec[0][0]+rng.uniform(0,2),True)
    spec=[(t,a,rng.uniform(-math.pi,math.pi),rng.uniform(1200,2500),rng.uniform(62,76)*2.6,rng.uniform(60,130),rng.uniform(-.12,.12),rng.choice((-1,1))*rng.uniform(.35,1.),rng.uniform(3000,8000),rng.random()<.6,rng.uniform(0,360),rng.uniform(50,95)) for t,a in spec]
    if kind=='both':spec[1]=spec[1][:2]+(math.remainder(spec[0][2]+math.pi+rng.uniform(-.6,.6),2*math.pi),)+spec[1][3:]
    for i in range(4):reds.append(dict(id=i,x=x+rng.uniform(-110,110),y=y+rng.uniform(-110,110),h=rng.uniform(0,360),v=rng.uniform(50,95),pts=[]))
    nr=random.Random(seed+7);C=None
    if mode=='v3 at first sight':C=V3.Crew(s,g,W[k],wait=0.,fit=2.)
    elif mode=='v3, 1 s and 8 s':C=V3.Crew(s,g,W[k],wait=1.,fit=1.,quiet=True,urgent=8.)
    elif mode.startswith('v4'):C=V4.Crew(s,g,W[k],rock=raw,use=tuple(mode.split(' ')[1].split('+')))
    elif mode.startswith('v5'):C=V5.Crew(s,g,W[k],rock=raw,use=tuple(mode.split(' ')[1].split('+')),ahead=float(mode.split(' ')[2]))
    T=collections.Counter(kind=0);until=-1;isl=None;said=[];cam=h;aground=False;dt=.05
    for n in range(int(secs/dt)):
        t=n*dt
        if n%5==0:
            for j,q in enumerate(spec):                       # a fan becomes visible
                if len(fans)==j and t>=q[0]:
                    a=q[2];X=b.x+q[3]/g*math.sin(b.h+a);Y=b.y-q[3]/g*math.cos(b.h+a);c=V3.aimed(a,q[3],max(5,b.v),q[4])+b.h+(q[6] if q[1] else q[7]);fans.append([X,Y,c,q[4],q[5],[False]*5,t]);T['fans']+=1
                    fx,fy=X-q[8]/g*math.sin(c),Y+q[8]/g*math.cos(c);ago=q[8]/q[4]   # the ship that fired: where it was then, and its track since
                    if q[9]:
                        H=math.radians(q[10]);reds.append(dict(id=100+j,x=fx+q[11]*ago/g*math.sin(H),y=fy-q[11]*ago/g*math.cos(H),h=q[10],v=q[11],pts=[(t-ago+e,fx+q[11]*e/g*math.sin(H)+nr.gauss(0,.35),fy-q[11]*e/g*math.cos(H)+nr.gauss(0,.35)) for e in range(-8,int(ago)+1)]))
            for q in reds:
                q['pts'].append((t,q['x']+nr.gauss(0,.3),q['y']+nr.gauss(0,.3)));q['pts']=[p for p in q['pts'] if p[0]>t-90]
            if C and not aground:
                m=MP[5*k+(n//5)%5]
                for X,Y,c,w,gp,d,t0 in fans:
                    if 6<X<337 and 6<Y<337:m=pnt(m,X,Y,c,RED,1.6)
                own=(b.x+nr.gauss(0,.25),b.y+nr.gauss(0,.25));hd=math.degrees(b.h)+nr.gauss(0,.7);tt=time.perf_counter()
                L_=C.step(nv(m),own,hd,t,[dict(id=q['id'],pts=q['pts']) for q in reds],cam) if mode[:2] in('v4','v5') else C.step(nv(m),own,hd,t);TM.append(time.perf_counter()-tt)
                if L_:
                    said.append((round(t,2),L_));T['lines']+=1;o=order(L_)
                    if o:PEND.append((t+.8,o,8 if not L_.startswith('Island') else -30));T['orders']+=1;T['orders with no torpedo']+=not fans and not L_.startswith('Island')
            for q in reds:H=math.radians(q['h']);q['x']+=q['v']*.25/g*math.sin(H);q['y']-=q['v']*.25/g*math.cos(H)
        while PEND and PEND[0][0]<=t:_,(b.want,b.back),d=PEND.pop(0);until=t+abs(d);isl=t if d<0 else None
        if isl is not None and n%20==0 and t-isl>3 and V5.lands(s,raw,b.x,b.y,math.degrees(b.h),0,g,45.) is None:until=t   # the Captain straightens out once the water ahead is open
        if until>0 and t>=until:isl=None;b.want,b.back,until=0,False,-1
        if not aground:
            b.go(dt,g)
            if b.ashore(raw,g):aground=True;T['aground']=1;b.v=0
        sh,ch=math.sin(b.h),math.cos(b.h)
        for f in fans:
            f[0]+=f[3]*dt/g*math.sin(f[2]);f[1]-=f[3]*dt/g*math.cos(f[2])
            for e in range(5):
                if f[5][e]:continue
                of=(e-2)*f[4]/g;dx=(f[0]+of*math.cos(f[2])-b.x)*g;dy=-(f[1]+of*math.sin(f[2])-b.y)*g
                if abs(dx*sh+dy*ch)<s[3]/2 and abs(dx*ch-dy*sh)<s[4]/2+4.6:f[5][e]=True;T['hits']+=1
    PEND.clear();return kind,T,said
TM=[];PEND=[]
if __name__=='__main__':
    n0,n1=int(sys.argv[1]),int(sys.argv[2]);names=sys.argv[3].split(',');modes=sys.argv[4].split(';')
    for name in names:
        for mode in modes:
            A=collections.defaultdict(collections.Counter)
            for sd in range(n0,n1):
                kd,T,_=battle(sd,name,mode);A[kd]+=T;A[kd]['n']+=1
            f=lambda k,x:A[k][x]/max(1,A[k]['n'])
            print(f"{name} | {mode} | hits aimed {f('aimed','hits'):.2f} both sides {f('both','hits'):.2f} other {f('other','hits'):.2f} | aground % {100*sum(A[k]['aground'] for k in A)/(n1-n0):.1f} | orders: other {f('other','orders'):.2f} none {f('none','orders'):.2f} | lines a battle {sum(A[k]['lines'] for k in A)/(n1-n0):.1f} | n {n1-n0}",flush=True)
    if TM:TM.sort();print('ms',round(1e3*TM[len(TM)//2],1),round(1e3*TM[int(.99*len(TM))],1))
