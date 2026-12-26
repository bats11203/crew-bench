src=open('tfs.py').read();i=src.index("def new(");exec(src[:i])
import ledger_green_v1 as Gm
from names_v1 import NameMemory
for sn,F in(('clean',lambda m:m),('4:2:0',nv)):
    c=[len(Gm.red_on_green(F(MP[i]),W[i//5])) for i in range(20)];flick=0
    for k in range(4):
        P=[Gm.red_on_green(F(MP[5*k+i]),W[k]) for i in range(5)];flick+=sum(all(math.dist(q,p)>1.8 for p in P[i-1]) for i in range(1,5) for q in P[i])
    rng=random.Random(3);z=[0,0,0];N=400
    for tr in range(N):
        k=tr%4;m=MP[5*k].astype(int);g=(m[...,1]>=135)&(m[...,1]-m[...,2]>=35)&(m[...,1]-m[...,0]>=40);n,l,s,ce=cv2.connectedComponentsWithStats(g.astype(np.uint8),connectivity=8);C=[ce[i] for i in range(1,n) if s[i][4]>=12]
        a=rng.choice(C);x,y=a[0]+rng.uniform(-5,5),a[1]+rng.uniform(-5,5);p=F(pnt(MP[5*k+1],x,y,rng.uniform(0,6.28),RED));A=F(MP[5*k]);nw=lambda f:any(math.dist(q,(x,y))<2.5 for q in f(p) if all(math.dist(q,o)>1.8 for o in f(A)))
        d=nw(lambda q:V.dots(q,W[k]));e=nw(lambda q:Gm.red_on_green(q,W[k]));z[0]+=d;z[1]+=e;z[2]+=d or e
    print(sn,'nothing painted: marks per picture',c[::5],'new ones between pictures',flick,'in 16 | painted beside green, new mark found: dots',round(100*z[0]/N),'Ledger',round(100*z[1]/N),'both',round(100*z[2]/N))
q=np.concatenate([m.reshape(-1,3) for m in MP]).astype(int);q=q[(q[:,1]-q[:,2]>60)&(q[:,1]>170)];print('real green B G R',np.median(q,axis=0))
