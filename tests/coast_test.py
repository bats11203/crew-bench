src=open('tfs.py').read();i=src.index("for r in(3");exec(src[:i])
def new(A,B,own,g,rkm,gap=1.8): return [b for b in B if math.dist(b,own)*g<=rkm*1000 and all(math.dist(a,b)>gap for a in A)]
import ledger_coast_v1 as C1,coast_v2 as C2,copy
def dots6(mp,land,lift=14,kw=9,warm=5):
    y,cr,cb=cv2.split(cv2.cvtColor(mp,cv2.COLOR_BGR2YCrCb));t=cv2.morphologyEx(y,cv2.MORPH_TOPHAT,np.ones((9,9),np.uint8));c=((t>=lift)&(cr.astype(np.int16)-cb>=warm)).astype(np.uint8);c[land]=0
    n,l,s,_=cv2.connectedComponentsWithStats(cv2.dilate(c,np.ones((1,kw),np.uint8)),connectivity=8)
    for i in range(1,n):
        if s[i][2]>=14 and s[i][2]/s[i][3]>=2.1:c[l==i]=0
    n,l,s,z=cv2.connectedComponentsWithStats(c,connectivity=8);return [tuple(z[i]) for i in range(1,n) if 2<=s[i][4]<=36 and s[i][2]<=10 and s[i][3]<=10]
rng=random.Random(12)
BASE={(kw,l):[dots6(nv(MP[5*k]),W[k],l,kw) for k in range(4)] for kw in(9,6) for l in(14,9)}
def spot(k):
    o=OWN[k]
    while 1:
        b=rng.uniform(0,2*math.pi);d=rng.uniform(1000,2500)/G[k];x,y=o[0]+d*math.sin(b),o[1]-d*math.cos(b);h=rng.uniform(0,2*math.pi)
        if 12<x<331 and 12<y<331 and not W[k][int(y),int(x)]:return x,y,h
R={n:[0,0,0,0] for n in('lift 14','name 6','name 6 + lift 9 near a spark')};N=240
for tr in range(N):
    k=tr%4;x,y,h=spot(k);v=180/G[k];P=[(x+v*.25*j*math.sin(h),y-v*.25*j*math.cos(h)) for j in range(3)];pic=[nv(pnt(MP[5*k+j+1],*p,h,RED)) for j,p in enumerate(P)];ok={n:0 for n in R};pre=[]
    for j in range(3):
        for n,kw in(('lift 14',9),('name 6',6),('name 6 + lift 9 near a spark',6)):
            Z=new(BASE[(kw,14)][k],dots6(pic[j],W[k],14,kw),OWN[k],G[k],4.5) if 'new' in globals() else []
            if 'spark' in n:
                lo=new(BASE[(6,9)][k],dots6(pic[j],W[k],9,6),OWN[k],G[k],4.5)
                Z=Z+[q for q in lo if any(math.dist(q,w)<1.5 for w in pre)];pre2=lo
            if any(math.dist(q,P[j])<2.5 for q in Z):ok[n]=1
            R[n][3]+=sum(math.dist(q,P[j])>=2.5 for q in Z)
        pre=pre2
        for n in R:R[n][j]+=ok[n]
for n,z in R.items():print(f'83 {n}: found by picture 1/2/3: '+' / '.join(f'{100*q/N:.0f}%' for q in z[:3]),f'false {z[3]} in {3*N} pictures')
# nothing painted
for hid in(0,.5,1,1.5,1.9):
    z={'v1':0,'v2':0};M=300;fr={'v1':0,'v2':0}
    for tr in range(M):
        k=tr%4;h=rng.uniform(0,2*math.pi);v=rng.uniform(160,198)/G[k];x=y=100.;fs=[i/5 for i in range(26)];T={'v1':[],'v2':[]};first={}
        for t in fs:
            D=[] if 1.5<t<=1.5+hid else [(x+v*t*math.sin(h)+rng.gauss(0,.25),y-v*t*math.cos(h)+rng.gauss(0,.25))]
            for n,C in(('v1',C1),('v2',C2)):T[n]=C.coast(T[n],D,t,G[k])
        for n in z:
            a=[q for q in T[n] if not q['coasting']];z[n]+=any(q['pts'][0][0]<1.3 and q['last_seen']==fs[-1] for q in a);fr[n]+=len(T[n])
    print(f'82 hidden {hid}s: same run kept, Ledger {100*z["v1"]/M:.0f}%, with speed judged after 1 s {100*z["v2"]/M:.0f}% | runs alive at the end {fr["v1"]/M:.1f} {fr["v2"]/M:.1f}')
