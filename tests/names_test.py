src=open('tfs.py').read();i=src.index("for r in(3");exec(src[:i])
import names_v1 as NM
def new(A,B,own,g,rkm,gap=1.8): return [b for b in B if math.dist(b,own)*g<=rkm*1000 and all(math.dist(a,b)>gap for a in A)]
def shift(m,dx,dy):return cv2.warpAffine(m,np.float32([[1,0,dx],[0,1,dy]]),(343,343),borderMode=cv2.BORDER_REPLICATE)
for drift in(0,.5):
  for need,grow in((3,1),(2,1),(3,2)):
    rng=random.Random(12);N=160;f=[0,0,0];g=[0,0,0];ff=fg=0
    for tr in range(N):
        k=tr%4;o=OWN[k]
        while 1:
            b=rng.uniform(0,2*math.pi);d=rng.uniform(1000,2500)/G[k];x,y=o[0]+d*math.sin(b),o[1]-d*math.cos(b);h=rng.uniform(0,2*math.pi)
            if 12<x<331 and 12<y<331 and not W[k][int(y),int(x)]:break
        M=NM.NameMemory(10,need,grow);v=180/G[k]
        # the whole picture (names, icons, islands) slides by drift px a second, which is harder than the game
        for j in range(5):M.update(nv(shift(MP[5*k+j%5],drift*(j-5)*.25,0)),W[k])
        A=V.dots(nv(MP[5*k]),W[k]);ok1=ok2=0
        for j in range(3):
            p=(x+v*.25*j*math.sin(h),y-v*.25*j*math.cos(h));m=nv(pnt(shift(MP[5*k+j+1],drift*j*.25,0),*p,h,RED))
            Z=new(A,V.dots(m,W[k]),o,G[k],4.5);Y=[q for q in M.update(m,W[k]) if math.dist(q,o)*G[k]<=4500]
            ok1|=any(math.dist(q,p)<2.5 for q in Z);ok2|=any(math.dist(q,p)<2.5 for q in Y)or ok1;f[j]+=ok1;g[j]+=ok2;ff+=sum(math.dist(q,p)>=2.5 for q in Z);fg+=sum(math.dist(q,p)>=2.5 for q in Y)
    print(f'names slide {drift} px/s, need {need} grow {grow}: now',[round(100*q/N) for q in f],'false',ff,'| with memory added',[round(100*q/N) for q in g],'false',fg,'in',3*N)
