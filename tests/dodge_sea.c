#include <math.h>
#define K 2.6
// one ship, nt torpedoes side by side; act 0 hold 1 port 2 starboard, +3 with full reverse. Returns hits; miss = closest hull distance of the middle one
double sim(double kn,double R,double rs,double len,double beam,double keep,double tau,double brg,double det,double dir,double tk,int act,double wait,int nt,double gap,double*miss){
  double v=kn*K,vt=tk*K,x=0,y=0,h=0,r=0,vs=v,dt=.05,want0=(act%3==0)?0:(act%3==1?-1:1);int eng=act/3,hits=0;char dead[16]={0};double tx[16],ty[16];
  double px=cos(dir),py=-sin(dir);*miss=1e9;
  for(int i=0;i<nt;i++){double o=(i-(nt-1)/2.)*gap;tx[i]=det*sin(brg)+px*o;ty[i]=det*cos(brg)+py*o;}
  for(double q=0;q<det/vt*2.0;q+=dt){
    double want=q>=wait?want0:0,st=dt/(rs/2);if(r<want){r+=st;if(r>want)r=want;}else if(r>want){r-=st;if(r<want)r=want;}
    int e=eng&&q>=wait;double tgt=e?-(kn/4+4.9)*K:v*(1-(1-keep)*fabs(r));vs+=(tgt-vs)*dt/(e?tau:6);
    h+=r*fabs(vs)/R*dt;x+=vs*sin(h)*dt;y+=vs*cos(h)*dt;double sh=sin(h),ch=cos(h);
    for(int i=0;i<nt;i++){if(dead[i])continue;tx[i]+=vt*sin(dir)*dt;ty[i]+=vt*cos(dir)*dt;double dx=tx[i]-x,dy=ty[i]-y,f=fabs(dx*sh+dy*ch)-len/2,l=fabs(dx*ch-dy*sh)-beam/2;
      if(i==nt/2){double d=hypot(f>0?f:0,l>0?l:0);if(d<*miss)*miss=d;}
      if(f<0&&l<0){dead[i]=1;hits++;}}}
  return hits;}
