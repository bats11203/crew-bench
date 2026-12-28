"""Crew test, pack 7. It only reads the clip and writes report.txt beside this file.
  python run_test.py CLIP [MAP_KM 42] [TOP_KNOTS 27.0] [SHIP Yamato]
Part 1: Ledger's TwoStage self-test. Part 2: the clip as it is. Part 3: the clip with the real plane mark and torpedoes painted in, the same six runs as pack 3.
report.txt is written again after every run, so a restart loses nothing that was finished."""
import sys,os,math,time;H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'parts'));sys.dont_write_bytecode=True
try:import cv2,numpy as np
except ImportError as e:sys.exit('MISSING: %s. It needs opencv-python and numpy.'%e.name)
import warnings;warnings.filterwarnings('ignore')
import land_v2,ledger_two_stage as TS,known_v2,ledger_moves_v2 as MV,planes_fast as Q,ledger_find_planes as FP,ledger_beside as LB,ledger_plane_torps_v2 as PT2,ledger_plane_torps_v3 as PT3
import ledger_plane_voice_v2 as V45,ledger_planes_v3 as LP
from read_hud import HudReader
from sixturns import S
ONLY,DROP=(1,4),(2,3,11,20)
a=sys.argv
if len(a)<2:sys.exit(__doc__)
km=float(a[2]) if len(a)>2 else 42.;top=float(a[3]) if len(a)>3 else 27.;ship=a[4] if len(a)>4 else 'Yamato';g=km*1000/343
O=['CREW TEST, pack 7',time.strftime('%Y-%m-%d %H:%M:%S')]
def save():
    s='\n'.join(O);open(os.path.join(H,'report.txt'),'w',encoding='utf-8').write(s+'\n');return s
# part 1
try:TS._self_test();O.append("PART 1, Ledger's TwoStage: all 6 self-test cases passed")
except AssertionError as e:O.append("PART 1, Ledger's TwoStage: FAILED, %s"%e)
try:import vesper_first_word;O.append("PART 1, Vesper's first_word: all 9 checks passed")
except AssertionError as e:O.append("PART 1, Vesper's first_word: FAILED, %s"%(e or 'assertion failed'))
import run_v19
# the clip
c=cv2.VideoCapture(a[1]);w,h,fps=int(c.get(3)),int(c.get(4)),c.get(5)
if (w,h)!=(1920,1080):sys.exit('STOP: the clip is %dx%d, it must be 1920x1080'%(w,h))
F=[];n=0;nxt=0.
while 1:
    ok,f=c.read()
    if not ok:break
    if n/fps+1e-6>=nxt:F.append((n/fps,f[732:1075,1572:1915].copy(),f[860:1060,20:220].copy(),f[885:1035,240:350].copy()));nxt+=.25
    n+=1
q=land_v2.land(F[0][1]);rock=(q[0] if isinstance(q,tuple) else q).astype(bool);land=cv2.dilate(rock.astype(np.uint8),np.ones((7,7)))>0
def crew(maps,PT,log=None):
    """One whole run. Returns lines, fans, planes per picture, not read, times, own place and course per picture, lines from the plane voice."""
    t=[0.];r=HudReader(g,land,clock=lambda:t[0],top=top);M=FP.PlaneMasker();K=PT.PlaneTorps();now=dict(own=(171,171),fans=[],v=(0.,0.),k=0.);air=[];marks=[[] for _ in maps];fans=[];seen=[];L=[];bad=0;ms=[];own=[None]*len(maps)
    def planes(D,mp,ti):
        q=Q.find_planes(mp,.92);D=M.update_and_filter(D,q,ti);D=D+[d for d in LB.torps_beside_plane(mp,q,land) if all(math.dist(d,z)>2 for z in D)]
        marks[now['i']]=[p[:2] for p in q]
        if q:seen.append((ti,min(math.dist(p[:2],now['own']) for p in q)*g))
        now['fans']=(K.update([d[:2] for d in D],q,now['own'],g,ti,now['v']) if PT is PT3 else K.update([d[:2] for d in D],q,now['own'],g,ti));fans.extend((ti,)+tuple(z) for z in now['fans']);return D
    class Ear(V45.PlaneTorpVoice):                           # writes down what the plane voice wants to say
        def update(s,f,o,h,t,v=(0.,0.)):
            l=super().update(f,o,h,t,v)
            if l:air.append((t,l))
            return l
    cr=run_v19.Crew(S[ship],g,land,rock=rock,fps=4,known=known_v2.KnownMarks(),moves=MV.moves_like_torpedo,planes=planes,fans=lambda:now['fans'],fan_voice=Ear(),plane_marks=lambda:marks[now['i']])
    for i,(ti,_,dl,sp) in enumerate(F):
        mp=maps[i];t[0]=ti;b=time.perf_counter();q=r.read(mp,dl,sp)
        if not q:bad+=1;continue
        now['i']=i;now['k']=q[2] if q[2] is not None else now['k'];w=now['k']*2.6/g;c=math.radians(q[1]);now['v']=(w*math.sin(c),-w*math.cos(c))
        now['own']=q[0];own[i]=(q[0],q[1]);l=cr.step(mp,q[0],q[1],ti,q[4],q[3],q[2]);ms.append((time.perf_counter()-b)*1000)
        if log is not None:log[i]=(ti,list(getattr(cr,'why',())),getattr(cr,'said_from',None))
        if l:L.append((i,ti,l))
    return L,fans,seen,bad,ms,own,marks,air
# part 2
P=[f[1] for f in F];T=[f[0] for f in F];L,fans,seen,bad,ms,own,marks,air=crew(P,PT3)
O+=['PART 2, the clip as it is','clip %s, %d bytes, %.2f s, %.2f pictures a second'%(os.path.basename(a[1]),os.path.getsize(a[1]),n/fps,fps),'map %g km, top speed %g, ship %s'%(km,top,ship),'pictures looked at %d, instruments not read %d'%(len(F),bad),'time for one picture: middle %.0f ms, slowest %.0f ms'%(sorted(ms)[len(ms)//2] if ms else 0,max(ms,default=0)),'red plane seen in %d pictures%s'%(len(seen),', closest %.1f km at %.2f s'%(min(z[1] for z in seen)/1000,min(seen,key=lambda z:z[1])[0]) if seen else ''),'slow plane torpedoes: %d pictures'%len(fans),'WHAT THE CREW SAID: %d lines'%len(L)]+['   %6.2f s  %s'%(z[1],z[2]) for z in L]
save()
# part 3: the plane mark is cut from this clip, picture 144, against the same place in picture 100 (the way of pt_test2.py)
O.append('PART 3, the real plane mark and torpedoes painted in');last=((171.,171.),0.);place=[]
for z in own:last=z or last;place.append(last[0])
first=next((z[0] for z in own if z),(171.,171.));place=[first if not any(own[:i+1]) else p for i,p in enumerate(place)]
if len(P)<145:O.append('STOP: the clip is too short to cut the plane mark');sys.exit(save())
mark=P[144][152:169,125:138].astype(np.float32);d=np.abs(mark-P[100][152:169,125:138].astype(np.float32)).max(2);ALPHA=np.clip((d-10)/20,0,1).astype(np.float32);ALPHA[:,:2]=0;ALPHA[:,-2:]=0
def dr(img,x,y):
    h,w=img.shape[:2]
    if not(10<x<w-10 and 12<y<h-12):return
    M=np.float32([[1,0,x-int(x)],[0,1,y-int(y)]]);c=cv2.warpAffine(mark,M,(13,17),borderMode=cv2.BORDER_REPLICATE);z=cv2.warpAffine(ALPHA,M,(13,17))[...,None];Y,X=int(y)-8,int(x)-6;img[Y:Y+17,X:X+13]=img[Y:Y+17,X:X+13]*(1-z)+c*z
LP._draw_plane=dr
def paint(seed,own_at):
    it=iter(own_at);LP._find_own_center=lambda mp:next(it);return LP.paint_planes(P,T,g,seed,leave=True)
def lead(seed):
    """Aim where our ship will be when the torpedo gets there, as a pilot does."""
    N,W=paint(seed,place);t0,kn=W[0]['drop_time'],W[0]['knots'];k=min(range(len(T)),key=lambda i:abs(T[i]-t0));px=W[k]['plane'];tt=0.
    at=lambda t:place[min(len(T)-1,max(0,int(round((t-T[0])*4))))]
    for _ in range(8):tt=math.dist(px,at(t0+tt))*g/(kn*2.6)
    q=list(place);q[k]=at(t0+tt);return paint(seed,q)
for seed in ONLY+DROP:
    N,W=lead(seed) if seed in DROP else paint(seed,place);d=W[0]['drop_time'];n0=0
    O.append('run %d: %s'%(seed,'torpedoes dropped at %.2f s, %.1f knots, aimed ahead of our ship'%(d,W[0]['knots']) if d is not None else 'planes only, no torpedoes'))
    if d is not None:
        e=min((math.dist(p,place[i])*g,T[i]) for i,z in enumerate(W) for p in z['torpedoes']);O.append('   truth: closest to our ship %.0f m at %.2f s'%e)
    for name,PT in ((('v3',PT3),)):
        run_log={};L,fans,seen,bad,ms,own,marks,air=crew(N,PT,run_log);vis=[i for i in range(len(N)) if own[i] and W[i]['plane'] and 12<W[i]['plane'][0]<331 and 14<W[i]['plane'][1]<329];hit=sum(any(math.dist(p,W[i]['plane'])<4 for p in marks[i]) for i in vis)
        _v=lambda x:'None' if x is None else ('%.2f'%x if isinstance(x,(int,float)) and not isinstance(x,bool) else str(x))
        _why=lambda r:'t=%s id=%s age=%s p0=(%s,%s,%s) p=(%s,%s) pl=%s sr=%s ok=%s nb=%s bh=[%s] det=%s spd=%s sec=%s w=%r told=%r k=%s pw=(%s,%s) pa=(%s,%s) ln=%r'%(_v(r['t']),r['id'],_v(r['age']),_v(r['p0'][0]),_v(r['p0'][1]),_v(r['p0'][2]),_v(r['p'][0]),_v(r['p'][1]),r['plane'],r['sure'],r['ok'],r['nbh'],','.join(_v(q) for q in r['bh']),_v(r['det']),_v(r['spd']),_v(r['sec']),r['w'],r['told'],r['k'],_v(r['pdw']),_v(r['ptw']),_v(r['pda']),_v(r['pta']),r['line'])
        _sf=lambda sf:'from None' if sf is None else 'from kind=%r text=%r C=[%s]'%(sf.get('kind'),sf.get('text'),', '.join('(%r,%r,%s,%r)'%(q[0],q[1],_v(q[2]),q[3]) if isinstance(q,tuple) and len(q)>=4 else repr(q) for q in (sf.get('C') or ())))
        O.append('   finder %s: painted plane found in %d of %d pictures, slow torpedoes followed in %d, not read %d, plane voice %d, said %d lines'%(name,hit,len(vis),len(fans),bad,len(air),len(L)))
        if vis and hit<.5*len(vis):O.append('   WARNING: the painted plane is mostly not found, this run proves nothing')
        for t,l in air:O.append('      plane voice %6.2f s  %s'%(t,l))
        for i,ti,l in L:
            k=W[i]['torpedoes'];true='no torpedo on the map'
            if k and own[i]:
                (x,y),hd=own[i];x,y=sum(p[0] for p in k)/len(k)-x,sum(p[1] for p in k)/len(k)-y;s=math.degrees(math.remainder(math.atan2(x,-y)-math.radians(hd),2*math.pi));true='true: %s, %.0f degrees from the bow, %.1f km away'%(TS.side_word(s),s,math.hypot(x,y)*g/1000)
            O.append('      said        %6.2f s  %s   (%s)'%(ti,l,true))
            if i in run_log:
                _,rows,sf=run_log[i]
                for r in rows:O.append('         why '+_why(r))
                O.append('         '+_sf(sf))
        if seed==20:
            O.append('LOG run 20')
            for i in sorted(run_log):
                ti,rows,_=run_log[i]
                if 15.25<=ti<=19.50:
                    for r in rows:O.append('   why '+_why(r))
        save()
O.append('END OF REPORT');print(save())
