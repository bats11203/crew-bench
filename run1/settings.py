"""The crew's settings, with a way back. Every change keeps the version before it. By Gunnery (Claude), 2026-12-26.
  python settings.py                          show the settings
  python settings.py turn.wait_s 0.5          change one
  python settings.py back                     undo the last change (again: one step further back)
  python settings.py list                     show every earlier version
  python settings.py back 3                   go back to version 3"""
import json,os,sys,time
HERE=os.path.dirname(os.path.abspath(__file__));FILE=os.path.join(HERE,'crew_settings.json');OLD=os.path.join(HERE,'settings_history')
START={'version':1,'came_from':None,'changed':'first settings','turn':{'wait_s':1.0,'at_once_under_s':8.0,'quiet_after_s':2.0},'lookout':{'gap_s':20.0},'island':{'ahead_s':25.0},
 'voice':{'pause_ms':70,'officers':{'Torpedo':{'voice':'Microsoft David Desktop','tempo':115,'pitch':100,'volume':100},'Navigator':{'voice':'Microsoft Zira Desktop','tempo':105,'pitch':100,'volume':90},'Lookout':{'voice':'Microsoft David Desktop','tempo':108,'pitch':108,'volume':90}},'urgent':{'tempo':118,'pitch':104,'volume':108}}}
LIMITS={'wait_s':(0,5),'at_once_under_s':(0,20),'quiet_after_s':(1,10),'gap_s':(5,120),'ahead_s':(10,90),'pause_ms':(0,500),'tempo':(60,200),'pitch':(70,140),'volume':(20,150)}
def _write(d):
    os.makedirs(OLD,exist_ok=True);n=os.path.join(OLD,'%04d.json'%d['version'])
    if os.path.exists(n):raise RuntimeError('version %d is already there, nothing changed'%d['version'])
    s=json.dumps(d,indent=1)
    with open(n,'w',encoding='utf-8') as f:f.write(s)
    t=FILE+'.new'
    with open(t,'w',encoding='utf-8') as f:f.write(s)
    os.replace(t,FILE);return d
def load():
    if not os.path.exists(FILE):return _write(dict(json.loads(json.dumps(START)),when=time.strftime('%Y-%m-%d %H:%M')))
    with open(FILE,encoding='utf-8') as f:return json.load(f)
def versions():
    load();return [json.load(open(os.path.join(OLD,n),encoding='utf-8')) for n in sorted(os.listdir(OLD)) if n.endswith('.json')]
def _next(d,text,frm):
    d=json.loads(json.dumps(d));d.update(version=max(v['version'] for v in versions())+1,came_from=frm,changed=text,when=time.strftime('%Y-%m-%d %H:%M'));return _write(d)
def change(path,value):
    d=load();q=d;*way,last=path.split('.')
    for k in way:
        if not isinstance(q.get(k),dict):raise KeyError('no setting named '+path)
        q=q[k]
    if last not in q or isinstance(q[last],dict) or path.split('.')[0] in('version','came_from','changed','when'):raise KeyError('no setting named '+path)
    was=q[last]
    if last in LIMITS:
        value=float(value);lo,hi=LIMITS[last]
        if not lo<=value<=hi:raise ValueError('%s must be from %s to %s'%(path,lo,hi))
        if value==int(value) and isinstance(was,int):value=int(value)
    q[last]=value;return _next(d,'%s: %s to %s'%(path,was,value),d['version'])
def back(to=None):
    """Undo. Without a number: the version this one was made from. The version left behind is kept too."""
    d=load();V={v['version']:v for v in versions()}
    if to is None:
        to=d['came_from'] if not str(d['changed']).startswith('back to') else V[int(d['changed'].split()[-1])]['came_from']
        if to is None:raise RuntimeError('this is the first version, there is nothing before it')
    if int(to) not in V:raise KeyError('no version %s'%to)
    return _next(V[int(to)],'back to version %d'%int(to),d['version'])
if __name__=='__main__':
    a=sys.argv[1:]
    if not a:print(json.dumps(load(),indent=1))
    elif a[0]=='list':
        for v in versions():print(v['version'],v.get('when',''),v['changed'])
    else:
        d=back(a[1] if len(a)>1 else None) if a[0]=='back' else change(a[0],a[1]);print('version',d['version']+0,'-',d['changed'])
