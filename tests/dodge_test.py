import ctypes,math,random,sys,time
from ledger_dodge_v1 import dodge
L=ctypes.CDLL('./sea.so');D=ctypes.c_double;L.sim.restype=D;L.sim.argtypes=[D]*11+[ctypes.c_int,D,ctypes.c_int,D,ctypes.POINTER(D)]
S={'Yamato':(27,900,22.1,263,39,.75),'Des Moines':(33,770,8.6,218,23,.80),'Shimakaze':(39,690,3.0,130,11,.84)}
A=['hold','port','starboard','hold_reverse','port_reverse','starboard_reverse'];m=D()
def sea(s,tau,b,det,di,tk,a,w=1.,nt=5,gap=90.): h=L.sim(*s,tau,b,det,di,tk,a,w,nt,gap,m);return h,m.value
def course(v,vt,b,det,drift):          # torpedo course from bearing and drift, seen from a ship going straight up
    pt=det*drift-v*math.sin(b); pt=max(-.999*vt,min(.999*vt,pt)); pr=-math.sqrt(vt*vt-pt*pt)
    return math.atan2(pr*math.sin(b)+pt*math.cos(b),pr*math.cos(b)-pt*math.sin(b))
def mine(s,tau,b,det,drift,nt=5):       # sail all six, against a fan of unknown spacing, and count hits
    d=course(s[0]*2.6,182,b,det,drift);best=None
    for a in range(6):
        c=sum(sea(s,tau,b,det,d+e,70,a,1.,nt,g)[0] for g in(60,90,130) for e in(-.02,0,.02));q=(c,-sea(s,tau,b,det,d,70,a)[1])
        if best is None or q<best[0]: best=(q,a)
    return best[1],best[0][0]/9
N=int(sys.argv[1]);t1=t2=0
for name,s in S.items():
  for stop in(15,35):
    random.seed(4);v=s[0]*2.6;tau=stop/math.log(1+s[0]/(s[0]/4+4.9));T=dict(hold=0,L1=0,L2=0,flip=0,mine=0,best=0);same=0
    for _ in range(N):
        b=random.uniform(-math.pi,math.pi);det=random.uniform(1500,2500);tk=random.uniform(62,76);vt=tk*2.6;gap=random.uniform(60,130)
        sx,sy=det*math.sin(b),det*math.cos(b);a=vt*vt-v*v;c=2*sy*v;t=(-c+math.sqrt(c*c+4*a*det*det))/(2*a);di=math.atan2(-sx,v*t-sy)+random.uniform(-.06,.06)
        tx,ty=sx+vt*math.sin(di)*.5,sy+vt*math.cos(di)*.5-v*.5;dr=math.remainder(math.atan2(tx,ty)-b,2*math.pi)/.5+math.radians(random.gauss(0,.1))
        H=[sea(s,tau,b,det,di,tk,k,1.,5,gap)[0] for k in range(6)]
        q=time.perf_counter();l1=dodge(math.degrees(b),math.degrees(dr),det/1000,s[0],s[1],s[2])[0];t1+=time.perf_counter()-q
        l2=dodge(math.degrees(b),math.degrees(dr),det/1000,s[0],2*s[1],s[2])[0]
        q=time.perf_counter();g=mine(s,tau,b,det,dr)[0];t2+=time.perf_counter()-q
        f=(2 if b>0 else 1) if abs(b)<math.radians({'Yamato':80,'Des Moines':70,'Shimakaze':65}[name]) else (1 if b>0 else 2); f+=3 if name=='Yamato' else 0
        T['hold']+=H[0];T['L1']+=H[A.index(l1)];T['L2']+=H[A.index(l2)];T['flip']+=H[f];T['mine']+=H[g];T['best']+=min(H);same+=H[A.index(l1)]==min(H)
    print(f'{name:11s} stops in {stop} s |',' '.join(f'{k} {v/N:.2f}' for k,v in T.items()),'| Ledger as good as best',round(100*same/N),'%')
print('ms Ledger',round(1e3*t1/6/N,2),'mine',round(1e3*t2/6/N,2))
