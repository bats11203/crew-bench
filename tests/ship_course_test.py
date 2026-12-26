import math,random,statistics as st
from ledger_ship_course_v1 import course_from_ship
from ship_course_v2 import course_from_track
MPP=122.4;VT=182.;rng=random.Random(5)
def aimed(m,own,h,v):                       # course to meet us if we hold course (map angle)
    dx,dy=(own[0]-m[0])*MPP,(own[1]-m[1])*MPP;vx,vy=v*math.sin(h),-v*math.cos(h);a=vx*vx+vy*vy-VT*VT;b=2*(dx*vx+dy*vy);c=dx*dx+dy*dy
    t=(-b-math.sqrt(b*b-4*a*c))/(2*a);return math.atan2(dx+vx*t,-(dy+vy*t))
for ships in(1,3):
  for hidden in(0,8,20):
    R={k:[[],0] for k in('assume aimed at us','Ledger, ship where it is now','ship where it was')};N=3000
    for _ in range(N):
        us=rng.random()<.5;own=(170,170);h=rng.uniform(0,6.283);v=rng.uniform(60,100);vt=rng.uniform(62,76)*2.6;seen=rng.uniform(1200,2500);b=rng.uniform(0,6.283)
        m=(own[0]+seen/MPP*math.sin(b),own[1]-seen/MPP*math.cos(b));c=aimed(m,own,h,v)+(rng.uniform(-.15,.15) if us else rng.choice((-1,1))*rng.uniform(.3,.8))
        run=rng.uniform(3000,9000);T=run/vt;tracks=[]
        for s in range(ships):                 # the firing ship and others, all sailing and slowly turning; 1 position a second, 0.4 px rough
            if s==0:p0=(m[0]-run/MPP*math.sin(c),m[1]+run/MPP*math.cos(c))
            else:p0=(own[0]+rng.uniform(-90,90),own[1]+rng.uniform(-90,90))
            sh=rng.uniform(0,6.283);sv=rng.uniform(55,100);w=rng.uniform(-.02,.02);tr=[]
            for i in range(-10,int(T)+1):
                hh=sh+w*i;p0=(p0[0]+(sv/MPP*math.sin(hh) if i>0 else 0),p0[1]-(sv/MPP*math.cos(hh) if i>0 else 0));
                q=p0 if i>0 else (p0[0]+sv/MPP*math.sin(sh)*i,p0[1]-sv/MPP*math.cos(sh)*i)
                tr.append((i-T,q[0]+rng.gauss(0,.4),q[1]+rng.gauss(0,.4)))
            tracks.append([z for z in tr if z[0]<=-hidden])
        mk=(m[0]+rng.gauss(0,.35),m[1]+rng.gauss(0,.35));err=lambda q:abs(math.degrees(math.remainder(q-c,2*math.pi)))
        R['assume aimed at us'][0].append(err(aimed(mk,own,h,v)))
        r=course_from_ship(mk,[(t[-1][1],t[-1][2],t[-1][0]) for t in tracks if t],own,MPP,now=0.)
        if r:R['Ledger, ship where it is now'][0].append(err(r[0]))
        r=course_from_track(mk,tracks,own,MPP,0.)
        if r:R['ship where it was'][0].append(err(r[0]))
    print(f'{ships} red ship(s), hidden for the last {hidden} s')
    for k,(e,_) in R.items():
        e.sort();print(f'   {k}: answers {100*len(e)/N:.0f}%'+(f', off by {st.median(e):.0f} deg (middle), more than 15 deg wrong {100*sum(x>15 for x in e)/len(e):.0f}%' if e else ''))
