src=open('tfs.py').read();i=src.index("def new(");exec(src[:i])
import ledger_changed_v1 as C1,ledger_changed_v2 as C2,sys,time
def sh(m,dx,dy):return cv2.warpAffine(m,np.float32([[1,0,dx],[0,1,dy]]),(343,343),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
GI=[]
for k in range(4):
    m=MP[5*k].astype(int);g=(m[...,1]>=145)&(m[...,0]>=115)&(m[...,1]-m[...,2]>=45)&(m[...,0]-m[...,2]>=20);n,l,s,ce=cv2.connectedComponentsWithStats(g.astype(np.uint8),connectivity=8);GI.append((g,[ce[i] for i in range(1,n) if s[i][4]>=12]))
def seq(k,sp,ang,mark,mode,F,seed):
    """10 pictures and the new one; only the green icons and names slide with sp px a second over a still sea"""
    g,_=GI[k];a=cv2.dilate(g.astype(np.uint8),np.ones((3,3))).astype(np.float32);P=[]
    for j in range(-10,1):
        m=MP[5*k+(j%5)].astype(np.float32)
        if sp:
            d=sp*j/4;sea=cv2.inpaint(MP[5*k],cv2.dilate(a.astype(np.uint8),np.ones((3,3))),2,cv2.INPAINT_TELEA) if (k,'s') not in CA else CA[(k,'s')];CA[(k,'s')]=sea
            A=sh(a,d*math.cos(ang),d*math.sin(ang))[...,None].clip(0,1);m=sea*(1-A)+sh(MP[5*k+(j%5)],d*math.cos(ang),d*math.sin(ang)).astype(np.float32)*A
        m=m.clip(0,255).astype(np.uint8)
        if mark:
            x,y,h=mark;t=j/4
            if mode=='appears' and j==0:m=pnt(m,x,y,h,RED)
            if mode=='sails in':m=pnt(m,x+1.5*t*math.sin(h),y-1.5*t*math.cos(h),h,RED)
        P.append(F(m))
    return P
CA={};nw=lambda P,f,k,x,y:None

fn=sys.argv[1];sp=float(sys.argv[2]);F=(lambda m:m) if fn=='clean' else nv

import ledger_confirm_v1 as K
rng=random.Random(6);T=80;f1=f2=0;ms=[];ns=[]
for tr in range(T):
    k=tr%4;P=seq(k,sp,rng.uniform(0,6.28),None,'',F,tr);S=C1.changed_on_green(P[:-1],P[-1],W[k]);t=time.time();c=K.confirm_on_green(P[:-1],P[-1],S,W[k]);ms.append(1000*(time.time()-t));ns.append(len(S));f1+=len(S);f2+=len(c)
r={}
for mode in('appears','sails in'):
    q=[0]*4;N=160
    for tr in range(N):
        k=tr%4;c=rng.choice(GI[k][1]);x,y=c[0]+rng.uniform(-5,5),c[1]+rng.uniform(-5,5);P=seq(k,sp,rng.uniform(0,6.28),(x,y,rng.uniform(0,6.28)),mode,F,tr)
        h=lambda M:any(math.dist(z,(x,y))<2.5 for z in M)
        S=C1.changed_on_green(P[:-1],P[-1],W[k]);d,a,b=h(V.dots(P[-1],W[k])),h(S),h(K.confirm_on_green(P[:-1],P[-1],S,W[k]))
        for i,z in enumerate((a,b,d or a,d or b)):q[i]+=z
    r[mode]=[round(100*z/N) for z in q]
print(fn,sp,'false/picture v1,confirmed',round(f1/T,2),round(f2/T,2),'| found v1,confirmed,dots+v1,dots+confirmed',r,'| ms middle, worst',round(np.median(ms),1),round(max(ms),1),'most suspects',max(ns))
