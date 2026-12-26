src=open('tmov.py').read();a=src.index('print(');exec(src[:a])
import ledger_red_v1 as R
px=np.concatenate([m.reshape(-1,3) for m in MP]).astype(int);q=px[(px[:,2]-px[:,1]>90)&(px[:,2]-px[:,0]>90)];RED=np.median(q,axis=0);WAT=np.median(MP[0].reshape(-1,3),axis=0)
print('real strong red on the maps, B G R',RED,'count',len(q),'water',WAT)
Yf=lambda c:.114*c[0]+.587*c[1]+.299*c[2];print('brightness: red',round(Yf(RED)),'my paint',round(Yf((45,45,235))),'water',round(Yf(WAT)))
def nv(m,h=2):
    y=cv2.cvtColor(m,cv2.COLOR_BGR2YCrCb).astype(np.float32);H,Wd=343,343
    c=y[...,1:];c=cv2.copyMakeBorder(c,0,1,0,1,cv2.BORDER_REPLICATE);s=(172,172) if h==2 else (172,344)
    c=cv2.resize(cv2.resize(c,s,interpolation=cv2.INTER_AREA),(344,344),interpolation=cv2.INTER_LINEAR)[:343,:343];y[...,1:]=c
    return cv2.cvtColor(y.round().clip(0,255).astype(np.uint8),cv2.COLOR_YCrCb2BGR)
def pnt(m,x,y,h,col,w=1.6):
    x0,y0=max(0,int(x)-8),max(0,int(y)-8);s=m[y0:y0+17,x0:x0+17];yy,xx=np.mgrid[y0:y0+s.shape[0],x0:x0+s.shape[1]];dx,dy=xx-x,yy-y;a=dx*math.cos(h)+dy*math.sin(h);f=dx*math.sin(h)-dy*math.cos(h)
    al=np.clip(1.3*np.exp(-(a/w)**2-(f/.9)**2),0,1)[...,None];m=m.copy();m[y0:y0+17,x0:x0+17]=(s*(1-al)+np.array(col)*al).astype(np.uint8);return m
def pair(A,B,dt,g):
    c=sorted((abs(math.dist(a,b)*g/dt-180),i,j) for i,a in enumerate(A) for j,b in enumerate(B) if 140<=math.dist(a,b)*g/dt<=230);u=set();v=set();o=[]
    for _,i,j in c:
        if i in u or j in v:continue
        u.add(i);v.add(j);o.append((*B[j],0))
    return o
def line(D,ts,g,need=4):
    o=[];T=ts[-1]-ts[0]
    for a in D[0]:
        for b in D[-1]:
            if 140<=math.dist(a,b)*g/T<=230:
                e=[min((math.dist(d,(a[0]+(b[0]-a[0])*t/T,a[1]+(b[1]-a[1])*t/T)) for d in q),default=9) for q,t in zip(D,ts)]
                k=[z for z in e if z<=1.2]
                if len(k)>=need:o.append((sum(k)/len(k)-.3*len(k),b))
    o.sort();r=[]
    for _,b in o:
        if all(math.dist(b,z)>3 for z in r):r.append(b)
    return r
F={'old red rule':lambda m,k:L._extract_red_dots(m),'Ledger brightness':lambda m,k:R.extract_smear_candidates_y(m,W[k])}
print('dots with nothing painted, capture colour',{n:[len(f(nv(MP[5*k]),k)) for k in range(4)] for n,f in F.items()})
for cn,col in(('my paint',(45,45,235)),('real map red',tuple(RED))):
  for sn,S0 in(('clean',lambda m:m),('4:2:2',lambda m:nv(m,1)),('4:2:0',nv)):
    rng=random.Random(5);C={};n=0;dt=2.
    for tr in range(120):
        k=tr%4;S=[]
        while len(S)<3:
            x,y,h=rng.uniform(15,328),rng.uniform(15,328),rng.uniform(0,2*math.pi);v=rng.uniform(62,76)*2.6;ex,ey=x+v*dt/G[k]*math.sin(h),y-v*dt/G[k]*math.cos(h)
            if not W[k][int(y),int(x)] and 5<ex<338 and 5<ey<338 and not W[k][int(ey),int(ex)] and all(math.dist((x,y),s[:2])>12 for s in S):S.append((x,y,h,v))
        n+=3;ts=[0,.5,1,1.5,2];P=[]
        for i,t in enumerate(ts):
            m=MP[5*k+i]
            for x,y,h,v in S:m=pnt(m,x+v*t/G[k]*math.sin(h),y-v*t/G[k]*math.cos(h),h,col)
            P.append(S0(m))
        E=[(x+v*dt/G[k]*math.sin(h),y-v*dt/G[k]*math.cos(h)) for x,y,h,v in S]
        for nm,f in F.items():
            D=[f(p,k) for p in P]
            for mn,o in(('2 pics',pair(D[0],D[-1],dt,G[k])),('4 of 5',line(D,ts,G[k]))):
                z=C.setdefault((nm,mn),[0,0]);u={min(range(len(o)),key=lambda i:math.dist(o[i][:2],e)) for e in E if o and min(math.dist(q[:2],e) for q in o)<2.5}
                z[0]+=len(u);z[1]+=len(o)-len(u)
    print(cn,sn,' | '.join(f'{a} {b}: {100*z[0]/n:.0f}% false/pic {z[1]/120:.2f}' for (a,b),z in C.items()))
t=time.perf_counter();[F['Ledger brightness'](MP[0],0) for _ in range(100)];print('ms',(time.perf_counter()-t)*10)
