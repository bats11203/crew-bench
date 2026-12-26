src=open('tmov.py').read();a=src.index('print(');exec(src[:a])
def nv(m):
    q=cv2.copyMakeBorder(m,0,1,0,1,cv2.BORDER_REPLICATE);return cv2.cvtColor(cv2.cvtColor(q,cv2.COLOR_BGR2YUV_I420),cv2.COLOR_YUV2BGR_I420)[:343,:343]
for gap in(20,30):
 for dt in(1,2):
    rng=random.Random(5);f=n=fa=0
    for tr in range(200):
        k=tr%4;S=[]
        while len(S)<3:
            x,y,h=rng.uniform(15,328),rng.uniform(15,328),rng.uniform(0,2*math.pi);v=rng.uniform(62,76)*2.6;ex,ey=x+v*dt/G[k]*math.sin(h),y-v*dt/G[k]*math.cos(h)
            if not W[k][int(y),int(x)] and 5<ex<338 and 5<ey<338 and not W[k][int(ey),int(ex)] and all(math.dist((x,y),s[:2])>12 for s in S):S.append((x,y,h,v))
        P=[]
        for i,t in((0,0),(4,dt)):
            m=MP[5*k+i]
            for x,y,h,v in S:m=paint(m,x+v*t/G[k]*math.sin(h),y-v*t/G[k]*math.cos(h),h)
            P.append(nv(m))
        o=[q for q in (LL(P,dt,G[k],gap)) if 140<=q[2]<=230] if 0 else None
        s=open('ledger_movers_v1.py').read() if tr==0 else None
        if s: ns={};exec(s.replace('>= 30',f'>= {gap}'),ns)
        o=[q for q in ns['movers'](*P,dt,G[k]) if 140<=q[2]<=230];u=set();n+=3
        for x,y,h,v in S:
            e=(x+v*dt/G[k]*math.sin(h),y-v*dt/G[k]*math.cos(h));q=[(math.dist(z[:2],e),i) for i,z in enumerate(o)]
            if q and min(q)[0]<2:f+=1;u.add(min(q)[1])
        fa+=len(o)-len(u)
    print('capture-card colour, red threshold',gap,f'{dt}s found {100*f/n:.0f}% false/pic {fa/200:.2f}')
