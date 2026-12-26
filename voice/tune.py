"""Sets tempo, pitch, pauses and loudness of the crew's voices in steps of 1 percent, without making them sound squeaky.
Reads raw/, reads crew_settings.json, writes ready/ (calm) and ready_urgent/ (a torpedo that hits soon). numpy only.
Tempo 100 is the plain Windows voice, 115 is 15 percent faster. By Gunnery (Claude), 2026-12-26."""
import os,sys,wave,numpy as np
import lines,settings
HERE=os.path.dirname(os.path.abspath(__file__))
def read(p):
    with wave.open(p,'rb') as w:
        assert w.getsampwidth()==2;x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float64)/32768;x=x.reshape(-1,w.getnchannels()).mean(1);return x,w.getframerate()
def write(p,x,sr):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with wave.open(p,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes())
def pauses(x,sr,keep_ms,edge_ms=8):
    """No silence before the first word or after the last; every gap inside becomes keep_ms long."""
    n=int(sr*.01);e=np.array([np.sqrt(np.mean(x[i:i+n]**2)) for i in range(0,len(x)-n,n)]);loud=e>max(e.max()*.02,1e-4);k=np.where(loud)[0]
    if len(k)==0:return x
    out=[];i=k[0];edge=int(sr*edge_ms/1000);gap=np.zeros(int(sr*keep_ms/1000))
    while i<=k[-1]:
        j=i
        while j<=k[-1] and loud[j:j+12].any():j+=1         # a gap is 0.12 s or more of silence
        a=x[max(0,i*n-edge):min(len(x),(j+1)*n+edge)].copy();f=min(edge,len(a)//2);a[:f]*=np.linspace(0,1,f);a[-f:]*=np.linspace(1,0,f);out+=[a,gap]
        while j<=k[-1] and not loud[j]:j+=1
        i=max(j,i+1)
    return np.concatenate(out[:-1])
def tempo(x,sr,rate):
    """WSOLA: shorter or longer, same pitch."""
    if abs(rate-1)<.002:return x
    N=int(sr*.030)//2*2;H=N//2;S=int(sr*.010);w=.5-.5*np.cos(2*np.pi*np.arange(N)/N);L=int(len(x)/rate);y=np.zeros(L+2*N);g=np.zeros(L+2*N);z=np.concatenate([np.zeros(S),x,np.zeros(2*N+2*S)]);last=None
    for o in range(0,L,H):
        p=S+int(o*rate)
        if last is not None:
            want=z[last+H:last+H+N]
            if len(want)<N:break
            a=z[p-S:p+S+N]
            if len(a)<2*S+N:break
            c=np.correlate(a,want,'valid');E=np.sqrt(np.convolve(a*a,np.ones(N),'valid')+1e-9);p=p-S+int(np.argmax(c/E))
        y[o:o+N]+=z[p:p+N]*w;g[o:o+N]+=w;last=p
    return (y/np.maximum(g,.05))[:L]
def pitch(x,sr,k):
    if abs(k-1)<.002:return x
    y=tempo(x,sr,1/k);i=np.arange(0,len(y)-1,k);return np.interp(i,np.arange(len(y)),y)
def loud(x,v,target=.16):
    e=np.sqrt(np.mean(x[np.abs(x)>.01]**2)) if (np.abs(x)>.01).any() else 1;return np.tanh(x*target/e*v*1.1)/1.0
def tune(x,sr,o,pause,u=None):
    u=u or dict(tempo=100,pitch=100,volume=100);x=pauses(x,sr,pause*o['tempo']/100)     # the tempo change below shortens the gaps to the set length
    r=o['tempo']*u['tempo']/1e4;x=tempo(pitch(x,sr,o['pitch']*u['pitch']/1e4),sr,r);return loud(x,o['volume']*u['volume']/1e4)
def make(d=None,raw=None,out=None):
    d=d or settings.load();v=d['voice'];raw=raw or os.path.join(HERE,'raw');out=out or HERE;T=[]
    for l,who in lines.LINES:
        o=v['officers'][who];x,sr=read(os.path.join(raw,o['voice'].replace('Microsoft ','').replace(' Desktop','').lower(),lines.name(l)))
        y=tune(x,sr,o,v['pause_ms']);write(os.path.join(out,'ready',lines.name(l)),y,sr);z=tune(x,sr,o,v['pause_ms'],v['urgent']) if who=='Torpedo' else y;write(os.path.join(out,'ready_urgent',lines.name(l)),z,sr);T.append((l,len(x)/sr,len(y)/sr,len(z)/sr))
    return T
if __name__=='__main__':
    for l,a,b,c in make():print(f'{l:42s} plain {a:.2f} s   calm {b:.2f} s   urgent {c:.2f} s')
