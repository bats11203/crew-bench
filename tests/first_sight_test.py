s=open('tred.py').read();i=s.index("def nv(m");a=s.index("def pair(");src=open('tmov.py').read();exec(src[:src.index('print(')]);exec(s[i:a])
import red_v2 as V,ring_v1
RED=(50,50,167);OWN=[ring_v1.ring(MP[5*k])[:2] for k in range(4)];print('own',[tuple(round(float(q)) for q in o) for o in OWN])
def new(A,B,own,g,rkm,gap=1.8): return [b for b in B if math.dist(b,own)*g<=rkm*1000 and all(math.dist(a,b)>gap for a in A)]
# nothing painted: marks that look new, pictures 1 to 4 against the one before
for r in(3,4.5,99):
    n=c=0
    for k in range(4):
        for i in range(4): c+=1;n+=len(new(V.dots(nv(MP[5*k+i]),W[k]),V.dots(nv(MP[5*k+i+1]),W[k]),OWN[k],G[k],r))
    print('within',r,'km: false new marks',n,'in',c,'pairs')
rng=random.Random(9);N=300;f=0;fa=0;tot=0;sp={d:{'torpedo':[],'ship':[]} for d in(.3,.5,1.,2.)}
for tr in range(N):
    k=tr%4;o=OWN[k]
    while 1:
        b=rng.uniform(0,2*math.pi);d=rng.uniform(1000,2500)/G[k];x,y=o[0]+d*math.sin(b),o[1]-d*math.cos(b);h=rng.uniform(0,2*math.pi)
        if 8<x<335 and 8<y<335 and not W[k][int(y),int(x)]:break
    A=V.dots(nv(MP[5*k]),W[k]);B=V.dots(nv(pnt(MP[5*k+1],x,y,h,RED)),W[k]);z=new(A,B,o,G[k],4.5);hit=any(math.dist(q,(x,y))<2.5 for q in z);f+=hit;fa+=len(z)-hit
    for kind,v in(('torpedo',rng.uniform(160,198)),('ship',rng.uniform(40,101))):
        while 1:
            X,Y=rng.uniform(30,313),rng.uniform(30,313);
            if not W[k][int(Y),int(X)]:break
        for dt in sp:
            q=[]
            for t,i in((0,0),(dt,1)):
                e=(X+v*t/G[k]*math.sin(h),Y-v*t/G[k]*math.cos(h));D=V.dots(nv(pnt(MP[5*k+i],*e,h,RED)),W[k]);u=[p for p in D if math.dist(p,e)<2.5];q.append(min(u,key=lambda p:math.dist(p,e)) if u else None)
            if all(q):sp[dt][kind].append(math.dist(*q)*G[k]/dt)
print(f'first sight, one new picture, torpedo 1 to 2.5 km away: found {100*f/N:.0f}% false {fa} in {N}')
for dt,z in sp.items(): print(f'{dt}s speed 135-235: torpedoes kept {100*np.mean([135<=v<=235 for v in z["torpedo"]]):.0f}%, ships taken for torpedoes {100*np.mean([135<=v<=235 for v in z["ship"]]):.0f}%')
# hidden under a name: a run of 9 pictures over 4 s, pictures h hidden
