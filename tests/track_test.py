import sys;sys.argv=['x','1']
from t import *
import t as T0
from ledger_track_v1 import track
from track_v2 import aimed,course as fit
print('=====')
def pc(s,tau,b,det,d): return [sum(sea(s,tau,b,det,d+e,70,a,.5,5,g)[0] for g in(60,90,130) for e in(-.03,0,.03))/9 for a in range(6)]
MPP=float(42000/343);W=(0.,1.2,2.,3.,4.);N=700
for name,s in S.items():
    v=s[0]*2.6;tau=35/math.log(1+s[0]/(s[0]/4+4.9));rng=random.Random(8);R={};hold=bst=0;cnt={w:[] for w in W};none={w:0 for w in W}
    for _ in range(N):
        b=rng.uniform(-math.pi,math.pi);det=rng.uniform(1500,2500);tk=rng.uniform(62,76);vt=tk*2.6;gap=rng.uniform(60,130);di=aimed(b,det,v,vt)+rng.uniform(-.15,.15)
        sx,sy=det*math.sin(b),det*math.cos(b);hd=rng.uniform(0,360);h=math.radians(hd);ca,sa=math.cos(h),math.sin(h)
        def px(X,Y): return 100+(X*ca+Y*sa)/MPP,100-(-X*sa+Y*ca)/MPP
        nz=lambda p:(round(2*p[0])/2+rng.gauss(0,.3),round(2*p[1])/2+rng.gauss(0,.3))
        hold+=sea(s,tau,b,det,di,tk,0,.5,5,gap)[0];bst+=min(sea(s,tau,b,det,di,tk,k,.5,5,gap)[0] for k in range(6))
        M=[(i/10,)+nz(px(sx+vt*math.sin(di)*i/10,sy+vt*math.cos(di)*i/10)) for i in range(41)]
        for w in W:
            k=int(w*10)+1;m=M[:k];ox,oy=nz(px(0,v*w));t,x,y=m[-1]
            br=math.atan2(x-ox,-(y-oy))-h;d2=max(200,math.hypot(x-ox,y-oy)*MPP)
            A0=aimed(br,d2,v,182);ch={'aimed':A0}
            lb,ld,lk,_=track(m,(ox,oy),hd,MPP)
            if ld is not None: ch['Ledger drift']=T0.course(v,182,math.radians(lb),lk*1000,math.radians(ld))
            else: none[w]+=1;ch['Ledger drift']=None
            if w>0:
                c=fit(m,hd)[0];ch['map course']=c;er=math.atan(.45/math.sqrt(k)*3.5/max(.3,vt/MPP*w));e=math.remainder(c-A0,2*math.pi)
                ch['mix']=A0+e*(.1**2/(.1**2+er**2)); cnt[w].append(abs(math.degrees(math.remainder(c-di,2*math.pi))))
            for nm,c in ch.items():
                if c is None: a=0
                else: P=pc(s,tau,br,d2,c);a=min(range(6),key=P.__getitem__)
                R[(nm,w)]=R.get((nm,w),0)+sea(s,tau,b,det,di,tk,a,w+.5,5,gap)[0]
    print(name,f'hold {hold/N:.2f} best {bst/N:.2f}')
    for nm in('aimed','Ledger drift','map course','mix'): print('  ',nm,' '.join(f'{w}s {R[(nm,w)]/N:.2f}' for w in W if (nm,w) in R))
    print('   course error, middle value, deg:',{w:round(sorted(q)[len(q)//2],1) for w,q in cnt.items() if q},'Ledger gave no drift %',{w:round(100*x/N) for w,x in none.items()})
