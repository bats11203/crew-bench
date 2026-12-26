L=open('/mnt/user-data/uploads/dea7b0e3-attachment.txt').read().split('\n')
i=L.index('python');j=next(k for k in range(i,len(L)) if L[k].startswith('Use code with caution'));open('ledger_lookout_v1.py','w').write('\n'.join(L[i+1:j])+'\n')
s=open('ledger_lookout_v1.py').read()
v=s.replace("        re_alert_drop_m=2000.0,","        re_alert_drop_m=2500.0,\n        gap_s=12.0,\n        reach=1.0,").replace("self.re_alert_drop_m = float(re_alert_drop_m)","self.re_alert_drop_m = float(re_alert_drop_m);self.gap_s=float(gap_s);self.reach=float(reach);self.last=-1e9").replace("stale_track_s=15.0","stale_track_s=90.0").replace("thresh_m = _close_threshold_m(ship_class)","thresh_m = _close_threshold_m(ship_class)*self.reach").replace("        if not candidates:\n            return None\n","        if not candidates or now-self.last<self.gap_s:\n            return None\n        self.last=now\n").replace('            abs(float(now) - float(t_last)) > 0.05','            abs(float(now) - float(t_last)) > 0.05')
open('lookout_v2.py','w').write(s and v)
import random,math,importlib,re
def battle(C,seed,ids,**kw):
    rng=random.Random(seed);lk=C.Lookout(**kw);g=122.4;own=[170,250];h=0;cam=0;S=[]
    for i in range(12):S.append(dict(x=rng.uniform(60,280),y=rng.uniform(20,110),h=180+rng.gauss(0,50),v=rng.uniform(40,90),vis=False,flip=rng.uniform(5,60),c=rng.choice(('dd','ca','ca','bb')),pts=[],id=i))
    calls=[];wrong=0;t=0;turn=0
    while t<600:
        if rng.random()<.01:turn=rng.choice((-1,0,0,1))
        h=(h+turn*2*.25)%360;own[0]+=70*.25/g*math.sin(math.radians(h));own[1]-=70*.25/g*math.cos(math.radians(h))
        for a in(0,1):own[a]=min(320,max(20,own[a]))
        if rng.random()<.03:cam=(h+rng.gauss(0,80))%360
        for q in S:
            q['h']+=rng.gauss(0,2);q['x']=min(335,max(8,q['x']+q['v']*.25/g*math.sin(math.radians(q['h']))));q['y']=min(335,max(8,q['y']-q['v']*.25/g*math.cos(math.radians(q['h']))))
            q['flip']-=.25
            if q['flip']<0:q['vis']=not q['vis'];q['flip']=rng.uniform(8,60)
            if q['vis']:q['pts'].append((t,q['x']+rng.gauss(0,.3),q['y']+rng.gauss(0,.3)))
            q['pts']=[p for p in q['pts'] if p[0]>t-90]
        T=[(dict(id=q['id'],pts=q['pts'],**({'class':q['c']})) if ids else q['pts']) for q in S if q['pts']]
        r=lk.update(T,own,h,cam,60,g,t)
        if r:
            calls.append(t);ok=False
            for q in S:
                if not q['vis']:continue
                b=math.degrees(math.atan2(q['x']-own[0],own[1]-q['y']));d=math.dist((q['x'],q['y']),own)*g
                if abs((b-cam+180)%360-180)>30 and d<13000 and C._hull_sector((b-h+180)%360-180)==r[0].split(', ')[1]:ok=True
            wrong+=not ok
        t+=.25
    return calls,wrong
def rep(n,C,ids,**kw):
    a=[battle(C,s,ids,**kw) for s in range(40)];c=[len(x) for x,_ in a];m=[max(sum(u<=y<u+60 for y in x) for u in range(0,600,5)) for x,_ in a]
    print(f'{n}: calls in 10 minutes {sum(c)/40:.0f}, busiest minute {sum(m)/40:.1f}, wrong side {sum(w for _,w in a)} of {sum(c)}')
A=importlib.import_module('ledger_lookout_v1');B=importlib.import_module('lookout_v2')
rep('Ledger, plain lists',A,False);rep('Ledger, with ship numbers',A,True)
rep('+ remembers 90 s, 12 s between calls',B,True);rep('+ and 20 s between calls',B,True,gap_s=20);rep('+ and distances x0.7',B,True,gap_s=20,reach=.7)
# keep_ships looking back 10 s
k=open('ledger_keep_v1.py').read().replace('window = past[-8:]','window = past[-LOOK:]').replace('import math\n','import math\nLOOK=40\n',1);open('keep_v2.py','w').write(k)
import keep_v2 as K2
rng=random.Random(4)
for look in(8,40):
    K2.LOOK=look
    for name,rel in(('together',0),('10 deg, 5 kn apart',1),('any course',2)):
        lost=nm=0;N=1200
        for _ in range(N):
            g=122.4;h=rng.uniform(0,6.283);v=rng.uniform(50,100);h2=h+rng.gauss(0,.17)*(rel==1);v2=v+rng.gauss(0,13)*(rel==1)
            if rel==2:h2=rng.uniform(0,6.283);v2=rng.uniform(50,100)
            dx,dy=rng.uniform(-25,25),rng.uniform(7,13);s1,s2=rng.uniform(101,137),rng.uniform(101,137);F=[];G=[]
            for i in range(-look,1):
                t=i/4;p=(170+v*t/g*math.sin(h),170-v*t/g*math.cos(h));e=lambda:rng.gauss(0,.25)
                F.append([(p[0]+e(),p[1]+e(),s1),(170+dx+v2*t/g*math.sin(h2)+e(),170+dy-v2*t/g*math.cos(h2)+e(),s2)]);G.append([(p[0]+e(),p[1]+e(),120),(p[0]+dx+e(),p[1]+dy+e(),100)])
            lost+=len(K2.keep_ships(F[-1],F[:-1]))<2;nm+=len(K2.keep_ships(G[-1],G[:-1]))<2
        print(f'look back {look/4:.0f} s, two ships {name}: one lost {100*lost/N:.0f}%, real name dropped {100*nm/N:.0f}%')
