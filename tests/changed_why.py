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

from collections import Counter
src=open('ledger_changed_v2.py').read()
def var(reps):
    t=src
    for a,b in reps:
        assert a in t,a
        t=t.replace(a,b)
    d={};exec(t,d);return d
A=("or (x1 - x0) > 18 or (y1 - y0) > 18","or (x1 - x0) > 24 or (y1 - y0) > 24")
B=("fit_err > 14.0","fit_err > 40.0")
D=("if area_n > max_overlap_area","if area_n > 999");D2=("if area_r > max_overlap_area","if area_r > 999")
VS={'as sent':var([]),'box 24':var([A]),'fit 40':var([B]),'box+fit':var([A,B]),'box+fit+area':var([A,B,D,D2])}
# why is the mark's own icon skipped
why=Counter();d0=VS['as sent'];rng=random.Random(6);N=120
hit=Counter();T=[]
for tr in range(N):
    k=tr%4;c=rng.choice(GI[k][1]);x,y=c[0]+rng.uniform(-5,5),c[1]+rng.uniform(-5,5);P=seq(k,sp,rng.uniform(0,6.28),(x,y,rng.uniform(0,6.28)),'appears',F,tr)
    yn,wn,gn=d0['_extract_features'](P[-1]);yr,wr,gr=d0['_extract_features'](P[-5])
    I=d0['_green_icon_boxes'](gn,land=W[k]);R=d0['_green_icon_boxes'](gr,land=W[k])
    I=[i for i in I if i[2]<=x<i[4] and i[3]<=y<i[5]]
    if not I:why['no icon box holds the mark']+=1
    else:
        i=I[0]
        if i[6]>72:why['area over 72']+=1
        elif i[4]-i[2]>18 or i[5]-i[3]>18:why['box over 18']+=1
        else:
            m=[r for r in R if r[6]<=72 and math.hypot(r[0]-i[0],r[1]-i[1])<=2.325]
            if not m:why['no match before']+=1
            else:
                e=d0['_align_patch_subpixel'](yr,0,0,yn,*i[2:6],max_shift_px=2.325)[2];why['fit over 14' if e>14 else 'reached the colour test']+=1
    for n,v in VS.items():hit[n]+=any(math.dist(z,(x,y))<2.5 for z in v['changed_on_green'](P[:-1],P[-1],W[k]))
fa=Counter()
for tr in range(40):
    k=tr%4;P=seq(k,sp,rng.uniform(0,6.28),None,'',F,tr)
    for n,v in VS.items():fa[n]+=len(v['changed_on_green'](P[:-1],P[-1],W[k]))
print(fn,sp,{a:round(100*b/N) for a,b in why.items()});print({n:(round(100*hit[n]/N),round(fa[n]/40,2)) for n in VS})
sz=[(i[4]-i[2]-6,i[5]-i[3]-6,i[6]) for k in range(4) for i in d0['_green_icon_boxes'](d0['_extract_features'](MP[5*k])[2],land=W[k])];print('icon w,h,area',sz)
