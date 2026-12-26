import random,collections,importlib,sys
M=importlib.import_module(sys.argv[1]);V=M.Voice
def show(n,ev,T=14):
    v=V();o=[]
    for i in range(T*4):
        t=i/4;l=v.speak(ev(t),t)
        if l:o.append(f'{t} {l}')
    print(n,o)
show('torpedo and island together',lambda t:[("torpedo","Torpedoes, port. Hard port",9-t,"port"),("navigator","Island ahead, starboard clear",14-t,"starboard")] if t<4 else [])
show('danger, then turn at 1 s',lambda t:[("torpedo","Torpedoes, port"+(". Hard port" if t>=1 else ""),9-t,"port" if t>=1 else None)] if t<6 else [])
show('turn changes at 2 s, urgent',lambda t:[("torpedo","Torpedoes, port. "+("Hard port" if t<2 else "Hard starboard"),7-t,"port" if t<2 else "starboard")] if t<5 else [])
show('one offer only at 0, busy after',lambda t:[("navigator","Island ahead, port clear",14,"port")] if t==0 else [("torpedo","Torpedoes, starboard. Hard starboard",12,"starboard")] if t==.5 else [])
show('order only spoken as danger, then lock ends',lambda t:[("navigator","Island ahead, port clear",14,"port")] if t==0 else [("torpedo","Torpedoes, starboard. Hard starboard",12-t,"starboard")] if 2<=t<9 else [])
v_last=[];rng=random.Random(1);c=collections.Counter()
for run in range(4000):
    v=V();last=None;end=-9;off={};ps={}
    act=[]
    for i in range(80):
        t=i/4;calls=[]
        if rng.random()<.06:
            s=rng.choice(('port','starboard'));a=rng.choice(('port','starboard','reverse',None));L="Torpedoes, "+s+("" if a is None else ". "+("Full reverse" if a=="reverse" else "Hard "+a));act.append(("torpedo",L,rng.uniform(3,14),a,t,t+rng.uniform(.3,5)))
        if rng.random()<.04:
            a=rng.choice(('port','starboard'));act.append(("navigator","Island ahead, "+a+" clear",rng.uniform(8,30),a,t,t+rng.uniform(.3,5)))
        act=[q for q in act if q[5]>=t]
        for q in act:calls.append((q[0],q[1],q[2]-(t-q[4]),q[3]));off.setdefault(q[1],[]).append(t)
        o=v.speak(calls,t)
        if not o:continue
        c['spoken']+=1;live=[q for q in calls if q[1]==o or q[1].split('. ')[0]==o];src=live[0] if live else None
        od=None
        if '. ' in o:od='reverse' if 'reverse' in o else o.split('Hard ')[-1]
        elif 'clear' in o:od=o.split(', ')[1].split()[0]
        if od and last and t-last[1]<6 and od!=last[0]:c['orders fight']+=1
        if od:last=(od,t)
        age=t-max((x for q,z in off.items() if q==o or q.split('. ')[0]==o for x in z),default=-99)
        if age>3:c['stale']+=1
        elif age>0:c['no longer true when spoken']+=1
        if t<end and not(o.startswith('Torp') and any(q[0]=='torpedo' and q[2]<8 for q in v_last+calls)):c['talked over']+=1
        if t<end:c['cut in']+=1
        end=t+1.5
        if o.startswith('Island') and any(q[0]=='torpedo' for q in calls):c['island before a live torpedo']+=1
        v_last=calls
    v_last=[]
print(dict(c))
