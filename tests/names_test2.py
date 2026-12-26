src=open('tnames.py').read();exec(src[:src.index("for drift in")])
import ledger_names_v1 as LN
class LT:
    def __init__(s,h=3,m=2):s.t=LN.NameMaskTracker(h,m)
    def update(s,mp,land,lift=14,warm=5):
        y,cr,cb=cv2.split(cv2.cvtColor(mp,cv2.COLOR_BGR2YCrCb));t=cv2.morphologyEx(y,cv2.MORPH_TOPHAT,np.ones((9,9),np.uint8));c=((t>=lift)&(cr.astype(np.int16)-cb>=warm));c[land]=0;c=c.astype(np.uint8)
        n,l,st,_=cv2.connectedComponentsWithStats(cv2.dilate(c,np.ones((1,9),np.uint8)),connectivity=8);nm=np.zeros(c.shape,bool)
        for i in range(1,n):
            if st[i][2]>=14 and st[i][2]/st[i][3]>=2.1:nm|=(l==i)&(c>0)
        q=s.t.update_and_subtract(c>0,nm).astype(np.uint8);n,l,st,z=cv2.connectedComponentsWithStats(q,connectivity=8);return [tuple(z[i]) for i in range(1,n) if 2<=st[i][4]<=36 and st[i][2]<=10 and st[i][3]<=10]
for drift in(0,.5):
    N=160;r={n:[0,0,0,0] for n in('Ledger','names_v1')};rng=random.Random(12)
    for tr in range(N):
        k=tr%4;o=OWN[k]
        while 1:
            b=rng.uniform(0,2*math.pi);d=rng.uniform(1000,2500)/G[k];x,y=o[0]+d*math.sin(b),o[1]-d*math.cos(b);h=rng.uniform(0,2*math.pi)
            if 12<x<331 and 12<y<331 and not W[k][int(y),int(x)]:break
        T={'Ledger':LT(),'names_v1':NM.NameMemory(10,3,1)};v=180/G[k];pv={};ok=dict.fromkeys(T,0)
        for j in range(-5,0):
            m=nv(shift(MP[5*k+j%5],drift*j*.25,0))
            for n in T:pv[n]=T[n].update(m,W[k])
        for j in range(3):
            p=(x+v*.25*j*math.sin(h),y-v*.25*j*math.cos(h));m=nv(pnt(shift(MP[5*k+j+1],drift*j*.25,0),*p,h,RED))
            for n in T:
                D=T[n].update(m,W[k]);Z=new(pv[n],D,o,G[k],4.5)
                ok[n]|=any(math.dist(q,p)<2.5 for q in Z);r[n][j]+=ok[n];r[n][3]+=sum(math.dist(q,p)>=2.5 for q in Z)
    for n,q in r.items():print(f'slide {drift}: {n} found',[round(100*a/N) for a in q[:3]],'false',q[3],'in',3*N)
