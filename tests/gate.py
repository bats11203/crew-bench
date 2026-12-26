import sys;sys.argv=['x','1']
from t import *
print('---')
def pred(s,tau,b,det,dr):
    d=course(s[0]*2.6,182,b,det,dr);r=[]
    for a in range(6): r.append(sum(sea(s,tau,b,det,d+e,70,a,1.,5,g)[0] for g in(60,90,130) for e in(-.02,0,.02))/9-1e-5*sea(s,tau,b,det,d,70,a)[1])
    return r
for name,s in S.items():
    random.seed(11);v=s[0]*2.6;tau=35/math.log(1+s[0]/(s[0]/4+4.9));N=1500;say=good=worse=saved=0;quiet=0
    for _ in range(N):
        b=random.uniform(-math.pi,math.pi);det=random.uniform(1500,2500);tk=random.uniform(62,76);vt=tk*2.6;gap=random.uniform(60,130);sx,sy=det*math.sin(b),det*math.cos(b);a=vt*vt-v*v;c=2*sy*v;t=(-c+math.sqrt(c*c+4*a*det*det))/(2*a);di=math.atan2(-sx,v*t-sy)+random.uniform(-.06,.06)
        dr=math.remainder(math.atan2(sx+vt*math.sin(di)*.5,sy+vt*math.cos(di)*.5-v*.5)-b,2*math.pi)/.5+math.radians(random.gauss(0,.1))
        p=pred(s,tau,b,det,dr);k=min(range(6),key=p.__getitem__);h0=sea(s,tau,b,det,di,tk,0,1.,5,gap)[0]
        if p[k]<=p[0]-.5:
            h=sea(s,tau,b,det,di,tk,k,1.,5,gap)[0];say+=1;good+=h<h0;worse+=h>h0;saved+=h0-h
        else: quiet+=1
    print(f'{name}: turn spoken in {100*say//N}% ; of those it helped {100*good/say:.0f}%, made it worse {100*worse/say:.1f}%, hits saved each time {saved/say:.2f}')
