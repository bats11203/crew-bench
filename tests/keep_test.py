L=open('/mnt/user-data/uploads/549efe85-attachment.txt').read().split('\n')
i=L.index('python');j=next(k for k in range(i,len(L)) if L[k].startswith('Use code with caution'));open('ledger_keep_v1.py','w').write('\n'.join(L[i+1:j])+'\n')
import numpy as np,math,cv2,random
from tm import MP
import ledger_icons_v2 as B,ledger_keep_v1 as Kp
T=[[(214,121),(221,164),(224,187)],[(91,139),(87,160),(122,151),(201,106)],[(187,170)],[(151,89),(135,102),(194,116),(101,144),(179,161),(102,186),(133,204),(186,132)]]
D=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)).astype(np.float32);D/=D.sum()
def marks(mp,need):
    m=mp.astype(np.float32);d=np.clip(m[...,2]-np.maximum(m[...,0],m[...,1]),0,170);p=cv2.filter2D(d,-1,D);k=cv2.dilate(p,np.ones((9,9)));y,x=np.where((p==k)&(p>=need));raw=((d>=55)&(mp[...,2]>=135)).astype(np.uint8)
    return [(float(a),float(b),float(p[b,a])) for a,b in zip(x,y) if not B._is_inside_cap_frame(raw,a-3,b-3,7,7)]
def sc(P,k):
    u=set();h=0
    for t in T[k]:
        c=[i for i,q in enumerate(P) if math.dist(q[:2],t)<=6]
        if c:h+=1;u|=set(c)
    return h,len(P)-len(u)
for need in(80,88,95):
    a=[0,0];b=[0,0]
    for k in range(4):
        H=[marks(MP[5*k+i],need) for i in range(5)];x=sc(H[4],k);y=sc(Kp.keep_ships(H[4],H[:4]),k);a=[a[0]+x[0],a[1]+x[1]];b=[b[0]+y[0],b[1]+y[1]]
    print('limit',need,'before',a,'after',b,'of 16')
rng=random.Random(4)
for name,rel in(('sailing together',0),('10 deg and 5 kn apart',1),('any course, any speed',2)):
    lost=0;N=3000
    for _ in range(N):
        g=122.4;h=rng.uniform(0,6.283);v=rng.uniform(50,100);h2=h+rng.gauss(0,.17)*(rel==1);v2=v+rng.gauss(0,13)*(rel==1)
        if rel==2:h2=rng.uniform(0,6.283);v2=rng.uniform(50,100)
        dx,dy=rng.uniform(-25,25),rng.uniform(6,14);s1,s2=rng.uniform(101,137),rng.uniform(101,137);F=[]
        for i in range(-8,1):
            t=i/4;F.append([(170+v*t/g*math.sin(h)+rng.gauss(0,.25),170-v*t/g*math.cos(h)+rng.gauss(0,.25),s1),(170+dx+v2*t/g*math.sin(h2)+rng.gauss(0,.25),170+dy-v2*t/g*math.cos(h2)+rng.gauss(0,.25),s2)])
        lost+=len(Kp.keep_ships(F[-1],F[:-1]))<2
    print('two real ships, one above the other,',name,f'- one of them thrown away {100*lost/N:.0f}%')
