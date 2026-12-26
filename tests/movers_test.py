import cv2,numpy as np,math,random,time
from tm import MP
import ledger_movers_v1 as L, land_v2
G=[122.4,122.4,122.4,87.5]
def paint(m,x,y,h,w=1.6):                   # a small red smear, across its own course
    yy,xx=np.mgrid[:343,:343];dx,dy=xx-x,yy-y;a=dx*math.cos(h)+dy*math.sin(h);f=dx*math.sin(h)-dy*math.cos(h)
    al=np.clip(1.3*np.exp(-(a/w)**2-(f/.9)**2),0,1)[...,None];return (m*(1-al)+np.array([45,45,235])*al).astype(np.uint8)
W=[]
for k in range(4):
    r=land_v2.land(MP[5*k]);r=r[0] if isinstance(r,tuple) else r;W.append(cv2.dilate(r.astype(np.uint8),np.ones((7,7)))>0)
print('dots seen with no torpedo, per scene',[len(L._extract_red_dots(MP[5*k])) for k in range(4)],'| on 5 pictures',[len(L._extract_red_dots(MP[i])) for i in range(20)])
print('false movers, no torpedo',[L.movers(MP[5*k],MP[5*k+4],1.0,G[k]) for k in range(4)])
rng=random.Random(3)
def track3(P,ts,mpp):                       # Gunnery: same dots, but one straight line through several pictures at torpedo speed
    D=[L._extract_red_dots(p) for p in P];out=[]
    for a in D[0]:
        for b in D[-1]:
            T=ts[-1]-ts[0];v=math.dist(a,b)*mpp/T
            if not 140<=v<=230: continue
            e=[min((math.dist(d,(a[0]+(b[0]-a[0])*(t-ts[0])/T,a[1]+(b[1]-a[1])*(t-ts[0])/T)) for d in q),default=9) for q,t in zip(D[1:-1],ts[1:-1])]
            if e and max(e)<=1.0: out.append((b[0],b[1],v,math.degrees(math.atan2(b[0]-a[0],-(b[1]-a[1])))%360,sum(e)))
    out.sort(key=lambda o:o[4]);keep=[]
    for o in out:
        if all(math.dist(o[:2],q[:2])>2.5 for q in keep): keep.append(o)
    return keep
for dt in(.5,1,1.5,2,3):
    r=dict(n=0,Lf=0,Lfalse=0,Le=[],Lh=[],Gf=0,Gfalse=0,Ge=[],Gh=[]);tm=0
    for tr in range(200):
        k=tr%4;S=[]
        while len(S)<3:
            x,y,h=rng.uniform(15,328),rng.uniform(15,328),rng.uniform(0,2*math.pi);v=rng.uniform(62,76)*2.6;ex,ey=x+v*dt/G[k]*math.sin(h),y-v*dt/G[k]*math.cos(h)
            if not W[k][int(y),int(x)] and 5<ex<338 and 5<ey<338 and not W[k][int(ey),int(ex)] and all(math.dist((x,y),s[:2])>12 for s in S):S.append((x,y,h,v))
        ts=[0,dt/4,dt/2,3*dt/4,dt];P=[]
        for i,t in enumerate(ts):
            m=MP[5*k+i]
            for x,y,h,v in S: m=paint(m,x+v*t/G[k]*math.sin(h),y-v*t/G[k]*math.cos(h),h)
            P.append(cv2.imdecode(cv2.imencode('.jpg',m,[1,85])[1],1))
        a=[o for o in L.movers(P[0],P[-1],dt,G[k]) if 140<=o[2]<=230];q=time.perf_counter();g=track3(P,ts,G[k]);tm+=time.perf_counter()-q
        for nm,o in(('L',a),('G',g)):
            u=set()
            for x,y,h,v in S:
                e=(x+v*dt/G[k]*math.sin(h),y-v*dt/G[k]*math.cos(h));c=[(math.dist(z[:2],e),i) for i,z in enumerate(o)]
                if c and min(c)[0]<2:
                    i=min(c)[1];u.add(i);r[nm+'f']+=1;r[nm+'e'].append(abs(o[i][2]-v));r[nm+'h'].append(abs((o[i][3]-math.degrees(h)+180)%360-180))
            r[nm+'false']+=len(o)-len(u)
        r['n']+=3
    print(f'{dt}s apart |',' | '.join(f"{w}: found {100*r[c+'f']/r['n']:.0f}% false per picture {r[c+'false']/200:.2f} speed off {np.median(r[c+'e']) if r[c+'e'] else -1:.0f} m/s course off {np.median(r[c+'h']) if r[c+'h'] else -1:.0f} deg" for w,c in(('Ledger','L'),('five pictures','G'))),f'{1e3*tm/200:.1f} ms')
cv2.imwrite('mov.png',cv2.resize(np.hstack([P[0],P[-1]]),None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST))
