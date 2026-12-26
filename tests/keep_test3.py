L=open('/mnt/user-data/uploads/fe55f633-attachment.txt').read().split('\n')
i=L.index('python');j=next(k for k in range(i,len(L)) if L[k].startswith('Use code with caution'));open('ledger_keep_v3.py','w').write('\n'.join(L[i+1:j])+'\n')
import random,math,ledger_keep_v3 as K
src=open('tkeep.py').read();a=src.index("import numpy");b=src.index("for need in");exec(src[a:b].replace('import ledger_icons_v2 as B,ledger_keep_v1 as Kp','import ledger_icons_v2 as B'))
for need in(80,88,95):
    q=[0,0]
    for k in range(4):
        H=[marks(MP[5*k+i%5],need) for i in range(12)];y=sc(K.keep_ships(H[-1],H[:-1]),k);q=[q[0]+y[0],q[1]+y[1]]
    print('4 real maps, limit',need,'ships kept, wrong marks',q)
rng=random.Random(4)
for look in(8,20,40):
    r=[]
    for rel in(0,1,2):
        lost=nm=0;N=1000
        for _ in range(N):
            g=122.4;h=rng.uniform(0,6.283);v=rng.uniform(50,100);h2=h+rng.gauss(0,.17)*(rel==1);v2=v+rng.gauss(0,13)*(rel==1)
            if rel==2:h2=rng.uniform(0,6.283);v2=rng.uniform(50,100)
            dx,dy=rng.uniform(-25,25),rng.uniform(7,13);s1,s2=rng.uniform(101,137),rng.uniform(101,137);F=[];G=[];e=lambda:rng.gauss(0,.25)
            for i in range(-look,1):
                t=i/4;p=(170+v*t/g*math.sin(h),170-v*t/g*math.cos(h));F.append([(p[0]+e(),p[1]+e(),s1),(170+dx+v2*t/g*math.sin(h2)+e(),170+dy-v2*t/g*math.cos(h2)+e(),s2)]);G.append([(p[0]+e(),p[1]+e(),120),(p[0]+dx+e(),p[1]+dy+e(),100)])
            lost+=len(K.keep_ships(F[-1],F[:-1]))<2;nm+=len(K.keep_ships(G[-1],G[:-1]))<2
        r.append((round(100*lost/N),round(100*nm/N)))
    print('seen for',look/4,'s: names dropped',r[0][1],'% | real ship lost: together',r[0][0],'% , 10 deg 5 kn',r[1][0],'% , any course',r[2][0],'%')
R=K.RedShips();x=R.update([(10,10),(50,50)],0.);x=R.update([(50.3,50)],50.);x=R.update([(51,50)],100.);print('ids after the first ship is gone',[q['id'] for q in x])
