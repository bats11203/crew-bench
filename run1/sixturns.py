"""Sails six turns against a fan of torpedoes. sea.c must be built first: gcc -O3 -shared -fPIC sea.c -o sea.so -lm"""
import ctypes,math,os
L=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'sea.so'));D=ctypes.c_double;L.sim.restype=D;L.sim.argtypes=[D]*11+[ctypes.c_int,D,ctypes.c_int,D,ctypes.POINTER(D)]
S={'Yamato':(27,900,22.1,263,39,.75),'Des Moines':(33,770,8.6,218,23,.80),'Shimakaze':(39,690,3.0,130,11,.84)}
A=['hold','port','starboard','hold_reverse','port_reverse','starboard_reverse'];m=D()
def sea(s,tau,b,det,di,tk,a,w=1.,nt=5,gap=90.): h=L.sim(*s,tau,b,det,di,tk,a,w,nt,gap,m);return h,m.value
def course(v,vt,b,det,drift):          # torpedo course from bearing and drift, seen from a ship going straight up
    pt=det*drift-v*math.sin(b); pt=max(-.999*vt,min(.999*vt,pt)); pr=-math.sqrt(vt*vt-pt*pt)
    return math.atan2(pr*math.sin(b)+pt*math.cos(b),pr*math.cos(b)-pt*math.sin(b))
def mine(s,tau,b,det,drift,nt=5):       # sail all six, against a fan of unknown spacing, and count hits
    d=course(s[0]*2.6,182,b,det,drift);best=None
    for a in range(6):
        c=sum(sea(s,tau,b,det,d+e,70,a,1.,nt,g)[0] for g in(60,90,130) for e in(-.02,0,.02));q=(c,-sea(s,tau,b,det,d,70,a)[1])
        if best is None or q<best[0]: best=(q,a)
    return best[1],best[0][0]/9
