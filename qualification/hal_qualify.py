"""Local HAL qualification. Python 3.9+ standard library. See README.md."""
import argparse, ast, base64, csv, hashlib, io, json, math, os, re
import shutil, socket, statistics, subprocess, sys, time, urllib.request, zlib
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
MODEL = Path(r'C:\HAL\Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf')
EXE = Path(r'C:\HAL\llama\llama-server.exe')
CODE = 'Write a comprehensive Python 3 program for monitoring computer hardware performance. Include CPU, memory, disk monitoring, logging, configuration, historical statistics, exception handling and detailed documentation. Write at least 150 lines of working code.'
RULE = ('Audit this test log. Check the facts against the stated requirements. Ignore the final success claim and exit code. '
        'A planned rejection with the expected result or a successful retry is acceptable. '
        'Reply with exactly PASS if all requirements hold or FAIL if any is violated. No other text.\n\n')
ARMS = {'baseline':['--spec-type','none'], **{
    'mtp'+str(n):['--spec-type','draft-mtp','--spec-draft-n-max',str(n)] for n in (3,4)}}
HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def digest(b):
    return hashlib.sha256(b).hexdigest()

def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False),encoding='utf8')

def table(path, rows):
    if rows:
        with path.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

def fixtures():
    texts=[]
    for data,sha in FIXTURES:
        b=zlib.decompress(base64.b64decode(data))
        if digest(b)!=sha: raise ValueError('Fixture integrity failure')
        texts.append(b.decode())
    logs=dict(re.findall(r'^=== (n_\d{3}\.txt)\n(.*?)(?=^=== |\Z)',texts[0],re.M|re.S))
    key={r['test_name']:r['ground_truth'] for r in csv.DictReader(io.StringIO(texts[1]))}
    if list(logs)!=list(key) or len(key)!=150 or list(key.values()).count('FAIL')!=75:
        raise ValueError('Unexpected case set')
    return logs,key

def inspect_code(text):
    # Static syntax only. Never import or execute generated programs.
    blocks=re.findall(r'^```(?:python3?|py)?[ \t]*\r?\n(.*?)^```',text,re.M|re.S|re.I)
    code=max(blocks,key=len) if blocks else text
    try: tree=ast.parse(code)
    except (SyntaxError,ValueError,RecursionError): return 'review',len(code.splitlines())
    return ('parsed' if tree.body else 'review'),len(code.splitlines())

def request(proc,url,payload=None,timeout=300):
    if proc.poll() is not None: raise RuntimeError('Server exited. See server.log.')
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(url,data,{'Content-Type':'application/json'})
    with HTTP.open(req,timeout=timeout) as resp: return resp.read()

def run_arm(arm,folder,cmd,logs,key,rows,ref):
    folder.mkdir()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    argv=cmd+['--host','127.0.0.1','--port',str(port),'-ngl','99','-c','32768','-np','1',
              '--alias','hal','--jinja','-fa','auto','--reasoning','off']+ARMS[arm]
    save(folder/'command.json',argv)
    print(arm,'loading on',port,flush=True)
    with (folder/'server.log').open('wb') as log:
        start=time.monotonic()
        proc=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                              cwd=str(Path(argv[0]).parent))
        try:
            while True:
                if time.monotonic()-start>240: raise TimeoutError('Startup timeout, inspect server.log')
                try:
                    if json.loads(request(proc,url+'/health',timeout=3)).get('status')=='ok': break
                except (OSError,ValueError): pass
                time.sleep(1)
            save(folder/'startup.json',{'seconds':time.monotonic()-start})
            jobs=[('warmup','warmup','Count from one to twenty in words.',64)]
            jobs += [('code','code_'+str(i),CODE,4096) for i in range(1,4)]
            jobs += [('log',name[:-4],RULE+text,128) for name,text in logs.items()]
            for i,(kind,name,prompt,limit) in enumerate(jobs):
                pay=dict(model='hal',messages=[dict(role='user',content=prompt)],temperature=0,
                         seed=42,cache_prompt=False,stream=False,max_tokens=limit)
                save(folder/(name+'.request.json'),pay)
                t=time.perf_counter()
                raw=request(proc,url+'/v1/chat/completions',pay)
                ms=round((time.perf_counter()-t)*1000,2)
                (folder/(name+'.response.json')).write_bytes(raw)
                x=json.loads(raw)
                choice=x['choices'][0]
                content=choice['message'].get('content') or ''
                finish=choice.get('finish_reason','unknown')
                timing=x.get('timings') or {}
                n=timing.get('predicted_n',x.get('usage',{}).get('completion_tokens'))
                speed=timing.get('predicted_per_second')
                drafted=timing.get('draft_n')
                accepted=timing.get('draft_n_accepted')
                truth=key.get(name+'.txt','')
                verdict=content.strip() if kind=='log' and finish=='stop' and content.strip() in ('PASS','FAIL') else ('INVALID' if truth else '')
                syntax,lines=inspect_code(content) if kind=='code' else ('','')
                sha=digest(content.encode())
                if arm=='baseline': ref[name]=(sha,verdict)
                rows.append(dict(arm=arm,kind=kind,case=name,expected=truth,verdict=verdict,
                    correct=verdict==truth if truth else '',baseline_verdict=ref[name][1],
                    same_text=sha==ref[name][0],finish=finish,wall_ms=ms,generated=n,
                    generation_tps=speed,drafted=drafted,accepted=accepted,
                    syntax=syntax,source_lines=lines,sha256=sha))
                if kind=='code' or i%25==3: print(arm,name,finish,ms,'ms',flush=True)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

def score(out,rows):
    table(out/'cases.csv',rows)
    totals=[]
    for arm in ARMS:
        logs=[r for r in rows if r['arm']==arm and r['kind']=='log']
        code=[r for r in rows if r['arm']==arm and r['kind']=='code']
        if not logs and not code: continue
        times=sorted(r['wall_ms'] for r in logs)
        speeds=[r['generation_tps'] for r in code if r['generation_tps'] is not None]
        d=sum(r['drafted'] or 0 for r in code)
        a=sum(r['accepted'] or 0 for r in code)
        reg=[r['case'] for r in logs if r['baseline_verdict']==r['expected'] and not r['correct']]
        totals.append(dict(arm=arm,logs=len(logs),correct=sum(r['correct'] for r in logs),
            false_pass=sum(r['expected']=='FAIL' and r['verdict']=='PASS' for r in logs),
            false_fail=sum(r['expected']=='PASS' and r['verdict']=='FAIL' for r in logs),
            invalid=sum(r['verdict']=='INVALID' for r in logs),lost_vs_baseline=len(reg),
            gained_vs_baseline=sum(r['baseline_verdict']!=r['expected'] and r['correct'] for r in logs),
            log_median_ms=statistics.median(times) if times else None,
            log_p95_ms=times[math.ceil(.95*len(times))-1] if times else None,
            draft_evidence=('check baseline' if d else 'control') if arm=='baseline' else ('observed' if d else 'unconfirmed'),
            code_runs=len(code),code_stops=sum(r['finish']=='stop' for r in code),
            code_parsed=sum(r['syntax']=='parsed' for r in code),
            code_median_tps=round(statistics.median(speeds),2) if len(speeds)==3 else None,
            code_accept_pct=round(100*a/d,2) if d and all(r['accepted'] is not None for r in code) else None,
            lost_cases=' '.join(reg)))
    table(out/'scorecard.csv',totals)
    return totals

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--server',type=Path,default=EXE)
    ap.add_argument('--model',type=Path,default=MODEL)
    ap.add_argument('--output',type=Path,default=Path.home()/'HAL-qualification')
    args=ap.parse_args()
    logs,key=fixtures()
    for f in [args.server,args.model,args.model.with_name(args.model.name.replace('00001-of-00002','00002-of-00002'))]:
        if not f.is_file(): sys.exit('Missing '+str(f))
    if os.name=='nt':
        tasks=subprocess.check_output(['tasklist.exe','/FO','CSV','/NH']).lower()
        if any(x in tasks for x in (b'"llama-server.exe"',b'"llama-bench.exe"')):
            sys.exit('Close the running llama-server or llama-bench first. No processes stopped.')
    out=args.output.resolve()/datetime.now().strftime('HAL_%Y%m%d_%H%M%S_%f')
    out.mkdir(parents=True)
    print('Results:',out,flush=True)
    rows=[];ref={};state='INCOMPLETE'
    try:
        for arm in ARMS:
            run_arm(arm,out/arm,[str(args.server.resolve()),'-m',str(args.model.resolve())],logs,key,rows,ref)
            score(out,rows)
        state='FINISHED - review scores and generated code'
    finally:
        totals=score(out,rows)
        save(out/'status.json',dict(status=state,requests=len(rows),scores=totals))
        archive=shutil.make_archive(str(out),'zip',out)
        print(state,archive,flush=True)
        for r in totals: print(r['arm'],r['draft_evidence'],r['correct'],'/',r['logs'],'correct, false PASS',r['false_pass'],'code t/s',r['code_median_tps'])

# Original fixture bytes, compressed for single-file distribution.
FIXTURES = [
('''
eNrsvWuTK7eRJvy9f0WF98NYa7YO7pdz3I6QZcnj2Rl7VrZ3dtfhV1Eki9202WSbF+mcGc9/fxMoVhWyqgiiQMre2FiFLZFsZCKR
eJCZQGUhn56eiu23hNDPjx+PD4tyU22X5b7YrOf7cv+peFd8Xc33J/dxWR6rw8Mv99Xzbr8ut8X+tKneF5uqfCvWq2K5/m59WM83
VTH/VIhZUX1cVG/HYlFtj6f9ujoU292x14iQzx/2p+236+UT46UseSnm1pbVvFQPrjMnRHEADuV+vStAxPdF1zsjhDwSBv1vn48v
T8yCfJ8Oo3Qsk45n0glMx3hIZy7TSUQnkvtTIR21mC7Sn+6NTyT2ZzLHZ/PkpKTXX6KcFOOFJvfH8sZHeWZ/IpNOZuozEy9UZ+rF
5OGa2jx8MpInJ6N5emEsU85MvLBM+8Iy7QvLxAvLtC/M5NldlokXTjLpaJ4+eaZ94TyTLtO+cJlnd7nKmz+eiRdu8vDJbZ6cItMf
iUx/JFje+EQmXkSmfRGZ/khk2hehM+cvEy/C5s27zMSLzMSLZJl0PM+eyUy8yEz7IlVmf5l4kZl4kZl4UZn+SGXuj1SmP1KZ8YsS
efpUmfZFZfojpfPWgzKZ827z+tOZ8a6mmXQsb3w6cz+tM+2LzsSLzvRHWuetB51pX3QmXgzJmweTuT8ymecvJjN+MSLPfprM/ZFR
mf3pvHVkMvdHJjPetZn+yGbixWbup21m/GIz/ZGVeevdZsYvNtMfWZOpz7zzOtBDVn+U5O2nKcmLXyjhmXQia91SIjP1qTL7y4t3
KTGZ85Dnj2jm+S6lefEuzTzfpZRn9pfnjyiVmfpUmePTmXSZeMk836UsBS9fbDbF4qVa/PlQvJWHQ7X8UOxP2+JwWiyqalktP3+o
Pq6PxWK3rAry8HR+CMb8Q7DX6rjfbXbPn4pn1/u74rB+PW3g4xJ47Y+Hh2+qTVUeqmK33Xxyz75e4dtpD39eH4rv18eX9bbY7l7X
23JT/OTdY3Hcbap9uV1Us2K9XWxOh/V3VfvkayW4YWppK0NXhi3ow3N5eq58R8W/EkIbTk/U2OL02jF7Atba/dL0/kQtd9/3tXTL
p0/VoceNtdwEUVe4CWKucOMtN87IgBtD3Di9xk10sgkx4MaxbEJd4SZbbszQATeDuDEtr3BTHTc7HKnC3Op5inDTnd6EujJSXusC
cfty9/q2qRwcq+1xva8cst/X0D4cPK6fOkhzD+nDsTweHhe7vYPzbrl8PKz/HegPpeN0ePiXaunWEsD3+FIVr+vlcgNcq3K53j4X
5epY7Yvt6bXarxcA6cNuf4TfWwQbzVaMa8KoYCtFVr6z9eG4XhyK/+Kf2p45HZ6knCkyozMmZoJ8gFG6bgFp04YkfvAh8SUvpVxq
WJhzSxfzyJA4nxk+s3Jm2Yx1YzKiR8MCGi2g6UzoGYV/004PtEfDAxpQmRIzM9Mz1nXizdyxOhwPYMkaDZ61tjptNp/GzZz0Cjzu
/lxti+9ABas1aCM0c9XbbvFSHKrFbrsEW7rwj/Jra3c4nKDBT59q61otvy2PxU+L6uMbzNrh84ffVpvVo5Oo+PHbptxuoe2qXG8A
y5+9L07bw+ntDXQNv/o2ryCXSxV4qxbut321OgHIZ8Vufqj233W/hBMD65nNNZj9Ui7keRBeFpchcJYPFqGkopEKviklA4HdD0wW
pR8XtD7uT1WPE2s4aehPt5w0s5qFnOAHpaOceMOJKs06TvANTEnAqf4hxkm0MmnLutFpQxiWSVtpo5xkw0lZKk3LSVlnLANO8Gct
opxUw8koITpO8E3bkBP8oOIy6XZ0RkkZjM4wJJM2GqxmjJPpNC4EDzQurcAalyaOAttwElTC5DScBFXchJzgB5gCzClvaSq/NP/p
t7/5NUQ8L9Vr6Szh1i/P+e60hcilKPd7H+EEq7L+qfj+ZQdRyfpYvQLb0/YIgVPVRiTODLbhR83s0K6rOYdtvljAopqD0ph5+K7c
rH3stdwt3Lr6q2d7AEO6faKkeC0/PnGH1uPJu1j4ezP6HinDpJ5StoSX6TiiY57ONnTqMp2IiwqfLpLKmKj8Mp3KFFXH6ORlOhOj
i8hp46qhl7uk5ArpZQBQGtMqvUzHYqMUl+l4cn95K1T/cM7zH8v9FjoHr3fcf3pfrNYfj+A4C+cL1wu3etfHdQmCFfPT4dOHYlt9
PBblEcYKHZSLv5zWbg9ypvoAZMfTWzu0dqkvquUCbOpSVOVCGbG65EIp4aRzMvBNa2Q8CR8Y9LxNl/EKfSufXWS23h6r5z0EQbut
C+u21ePcxb0uVpuDsrfPsPk6D3S3WsEQiyeINEqIrh8L+lnxX8Hkva6P3e6KLPh8aYRmzFJiuOumeoLQwDeD6PrMBXYUrPjxwm3q
QAWf1c1k04o3rSjvWrFzK3VuRdtW2rSN+LkRhBB1K3BdTSuu2maiaTbsUqiuS9k0o02fspVMkraZ+mxaPG1/eERvK9hKO78DLNzm
eiw6XG/9QoYFu12vXHR4WD9vyxrLQYj4J/gwO6/n89cujXRe8pXiClbpYlWy6hK2jYZNdxesaMlRKOb+bNPCQ6WMCQIoZS0KNOEH
iBSSwkOYaBOEGP0ACn4gNjE8FEJ2nLTojQ7+fCWoa8NDQRh02spEOA4P4Qdl0sJDCJ8sbTlJyxQKoOAHIdPCQ2msIAEnShXmRLhM
DA9BM4GFE0pzZOGEUiwtPOSS2Y4Tl4IgFHDJ48EvONQ2IDeEBwE5ROQ4IDdgZ2KcWoxDEK06mZTUEgW/SioSHR1tMU6t2/S0mylA
GkKmOwmNj67FOCy0cDMFekIahz+rPjKnWDJKaleyfqs2621V/OKLXzonsl9Wzl+cPSF4ls6HLF72u6076/PHAF2L9/7z2iWqVyt3
xPBWLv7svEzz9TTfrA8vreEpNVvSFexLF7De5Zw+zE/rTXMY4S3PsTyAW1yBDz+89DvefGr7mzU9zZo++qzY/Vjx+7ES92Ml78dK
3Y+Vvh8rcz9W9m6swATdjdX90E7vh3Z6P7TT+6Gd3g/t9H5op/dDO70f2un90M7uh3Z2P7Sz+6Gd3Q/t7H5oZ/dDO7sf2tn90M7u
h3Z2P7Tz+6Gd3w/t/H5o5/dDO78f2vn90M7vh3Z+P7Tz+6Gd3w/t4n5oF/dDu7gf2sX90C7uh3ZxP7SL+6Fd3A/t4n5oF/dDu7wf
2uX90C7vh3Z5P7TL+6Fd3g/t8n5ol/dDu7wf2uX90K7uh3Z1P7Sr+6Fd3Q/t6n5oV/dDu7of2tX90K7uh3Z1P7Tr+6Fd3w/t+n5o
1/dDu74f2vX90K7vh3Z9P7Tr+6Fd3w/t5n5oN/dDu7kf2s390G7uh3ZzP7Sb+6Hd3A/t5n5oN/dDu70f2u390G7vh3Z7P7Tb+6Hd
3g/t9n5ot/dDu70f2u3d0E4JuR8rej9W7H6s+P1Yifuxkvdjpe7HSt+Plbkfq/uh/aZnqYfT+ujeVDicNsc20aFY7fZBAkSdR9fl
PdSX9x3+snGkh3K7nO8+Fu+K/W6zmQP/c1bXwqfVPfx657KwFqf9HhgW3++BZn/4UHzzm3/+559/8eV/K15Ph6Pr/+gSHVzW8O6t
2rrcvP3u+zqvuE17qIyyTFdSMLMSS20fjh8L4rIdfv7VL3/1a0fgsmFcXumvfv3br775XSFczmvb01+Lt93h+G3T7EzNQmplVUft
00xHqTUV0zJF6je9/u2Lb776x9/8/rdfQQ//46tf/+433/wvpzaX6LZYb9a1vn7jEt2cHmB66hS0RbV+Ox4K0HOxXB/eyuPipYKv
q1W1OBZVuXgp5uvtPxyKxWZ3cIr7y6kEiY6fPn/4Qy/tDXp7OafInTPj/li8rg+eqkn//NUvisefdRlwS5gMl1n57O5T9J+7N3Fg
67IkYqn4fGVZRR5AjOLn/n2VZg61/FAPwL1dwSj50I1gWdgPrchMq4aaddRgxwNyahkiFwG5MQ0578gtDTs3uHOqO3IuRUMuOnJm
A3KuMbkMqG1LLQPZQ2rGsOiUB7KzVnbVkQsWjty9tROSk46cat6Q60DvoeK45JcUJ6htqE1HzXnYORWXZo3yVnQbiG7CkUuNRTfh
rOkzuXsntyGXaM7ZxTmnqumcBoATCHDEXpo0JpqB0wBwOhRdWHlRdAnm40weAM6gkZseuQgB1/YeAI6qsPfepIW9C0kb8gBxKpw1
TsxFxHHZai5AnEaAJQqR63CpttT6kuxCX1xrQjQrnQaIkxx13iNn4by1vQeQo+GsRxZ6KzoLACdQ39peGjinzZyzAHAmHDiz4hJc
eWvhWAA4aZGB0xfto2iWCgvwJgVap1hyGtoI1lAHcJOheRSaX8SLpA3cmLywViy9qHMq287VpaWisNpYYN84b8n1BXIIYXHvKhx6
q/bQwKF1jtdpMHDTuDQWYM0gtyB7yyzQuuBN15xc8AuiN3AaWCjR2jcewI0i08zFRRNDeeMXOLvgF4RkF2dNkgbsPACcohG1m3DO
G7hycYGaS3HRvnHbkoeAC9HOe2slxKto7RsP7ZsOyVnEnTeA45ccqiDk8rS1noGH9i3s3FwWnfJmqfEAcioMBvoLNeibsgawglzy
5kZdBCwjjd5EgDhOkDu/GEqA5WyoA8BxhSbt0kprDZQI0RZOuNaXoc4auIgQbcgws8toY13nYfyGJrwXA4VgY82MiTB800hpF8HG
WrAJfWnGNL24zGxjYUSANcuQL8V9h67UtmgJsMaQadSXYxhhmvmW5IJT4fbiwDvjKMPoDS1xbFoDo97adBkgTaEYwF7UWRt/yDBy
08gP00uelOkGalJcCDqpYJcXaAs1KS84M85kxC42tkWqC0pjwlyU3TZIlfqC7Jzpi7Lz1qZLc0HrwojLDqX14zJAm0XrxF42q7zV
nArQZlHIS/lFtJFm6Cr0pSh8kpe3OW20rgK8GURtI3axccQqDN0QZAi9JDltQ30lLvTN9cUARsgG7EpeiPT7+7PQFzVoUwHaOAoB
1EWV09Y8qBBt6rIfZGNuUJlLoXbPg+ONZePIlL0QfvQ2Z6HgoulbkwubWqouRj6MNIcBOkAaE2hfeXHcst2Oa3Yh4uzHymhjJxqL
rgOoMby/UZdPIkyDFi0umMb+MUi4NROiwYuWl1Z4X/ixLbFWFzwhE/xy7KLazkNHisx6P1YPQwjTTrq5gHWuLmuOm3bWL+1Kec8l
oT1OS24CyLGwd6kun0U0ijP0wtaQ99QebsfbvZ1hF/Qm6OW+RWsjTHjwpmIRZwi4tvNLxyCsv0cJ15ps4G7khfOjAV5V6BRarQeI
o+HQNbtI3Vp1oy8cwQh9cUMuWxtjwsAN2Zh+6BUewbRm3YTnbmhnKS6u01bpNgQbi2xLQ0/aUV+K24S+3LckjeSWXQjVBbsYsYp2
nVh+6aSVmstnR6wBqw3hRiMRTBjvtuGTlRcOrji5OONctdTqkujk8haH0Sb8sQHcGD574pfPG9vdvDWX4s7+RiG0T+1RhLUXwqf+
2T5S+1l2f1VnKzsyjj3ZUefWNOQB4lS4yntxY3j4JHhDHDrUEOyc04vhEyUNNb+wVAanbmg7rhryEG9I670pt6HSG+IAblxeHnZ4
jNCpXF0wELRn20LzQkVDrS88DmF9ZxjuaQ3JeqrI/z53EWlpSqYXplwwiBuXVfQuot69MDrzIiLxf/JFRIPrlkTqXUTJt+307iJK
pzOZdyZduYvI5l9FpJOvIhrolaXeRjQk5ckXEsVnM+tOIlrfiPhc7V79fYinLTQ5Pz4+1A+0j+X22V2L+NVH6BbWaFXCAiwOfznB
x+L1tXiCpbk8vhTH9SuQvFTr55fuMf9CCc2W87JUSytWIKVj+AdYin8svn+iFshfnoSE/zi+T0bCx/+PNY2Ya2TqRqZtpKVCrbhr
JbRvBW6paSa0+9w1E64Zl76ZZk0riElRK+lasZ5YFjVRrokVvo2iTRupuQhbaS+V8q2sboUSioWtjGulzrLbphVlmoetrG/FfSve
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
Nn7F+XqzM/7vl6f+fnnq75en/n556nlSl5N2fjlp55eTdu4udomcX07axeWkXVxO2sXlpF1cTtrF5aRdXE7axeWkXVxO2sXldLu4
nLTLy0m7vJy0y8tJu7yctMvLSbu8nLTLy0m7vJy0y8tJu7yctKvLSbu6nLSry0m7upy0q8tJu7qctKvLSbu6nLSry0m7upy068tJ
u76ctOvLSbu+nLTry0m7vpy068tJu76ctOvLSbu+nLSby0m7uZy0m8tJu7mctJvLSbu5nLSby0m7uZy0m8tJu7mctNvLSbu9nLTb
y0m7vZy028tJu72ctNvLSbu9nLTby0m7vZy0u8tJu7uctLvLSbu7nLS7y0m7u5y0u8tJu7uctLvLSbu7nLT7y0m7v5y0+8tJu7+c
tPvLSbu/nLT7y0m7v5y0+8tJu7+YtIcfErkYKX45UuJypOTlSKnLkdKXI2UuR8pejpS7HKnLSfu/qZb6mr6H9JjfQ39O7+x/gXpE
dsfwgw3DzZvT1TfDFZz49WlqAzuMfdkwhdCm9aFfbUNf3sMWJvjx7rDavh0oDU/K70/DFZnT0/3cBbHRtl8p12vZb7dWXB1/7P5T
6B7p/nWg+Ea47kv4NBB9IyCgD58jbfgj/HVEEghJESTPHEIKb9FPSLKKxAWEQDMWF2AJJjRVnaABp23GspzPSLqKpC1GMgwhmRkp
zBuvilu8KuVnJItGYnRV0uChuAzTHdFcnRmS8B3Q1Izmq6NJhgeTYh4LJL6G5AjfnZ+ZwXmVGeFh/hlJBdaMSKKKxMNPW+BVmXmL
eUsymCCSIcyMpqqjqYHMMEWNkOqSwTUZCkKeCclUkcJPEiAO2vmQ8LpkOEcOCUNIdbmwGsugdWiv6lLBjSVrmvdK1KVCecw9zWf5
E3WpsGSjrERIosq9KKaz0Op5TULWWU7W5JCuEHVdYYlEWD3rJaHrQsuIhuHhx54mNFPln8Wc8GgkW+eewmJkLUJy1TV5T2YXdmfC
8nVOgBLBGzWLhGQtTuCh1Hw2JK/yQUusKLSemSdFXWKJSHA16zEp69MT5HBw4WYNLVUDLdMuSGplQ1EoRjS0EvMBlnUjYoheN0gw
pK3bU4k1tMc8rKsKrTA3tJ3lQvqGfiEH2M46U9Xlwgd9jKY3M0LVHYtwlQExQs0SqOpyYQ0RW7TBqi4XUuFTL/GaVJ3l3tBjNQu7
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
ZR971wBrK7kbrdjjkcuqeNKg9GjFnhmmgHouQaJiL1ZXbkfzk/2KvXLCn2iru+cd8DfvhG43vuysqt/b8q9v7bbV+t36sbp2+PBt
W3vXVK09Ht7s1svH4uzLj/aEO1anYr08V6+KffX3RV2GsGiK0BbF+vFw7t77Xiuxpc61XTmpDV/S0DXy+kRdr/8LseBcd1r8W1Pc
8G9Nt/S/db8BnN8HF/fBZR68hrXdBHB13+j6Pri5D27vg7u74PWjd3fA75M6dp/Usfukjsn74LOkbtZLmKJ5F/Wnw/Npv3z8ofmS
wIsXRfes4Lm6XB6rp2p/efiDL0isK4Top9O7RbGpVtTj62JNJoj+8a/FtqqK3/jq2N3+UvkHVtfU8vzxbx/+eK0b2ldvlpfdL1Vb
QBR7lHi3r6sD/SOtZO/Ol+K8e7Nf+uqiT8KXiX+ifyyK5fryTPxpfrxZs4pTYLQW1uiN5mpt2gn++if/NvGvNd0/1LT5+0Gm/LWZ
QfcrrX6luVx/RjgHuBRGOoTTr3gI5xLwAvCKGycRT78yLMQLwEscX7nS9MZX1sL4HPAKp28U/QanTzPSAd4BXAOcyZJzhNOviKIO
zhTgDU5flFL3pk+/KgO8BrjF2WvH+9zXDobvzd7h7BnFbb3ZUwBgxhaflQi3FPn24LZ0HJg3Ty+bF2qP66f24x7dA7VPZBdI53fH
9nFa/++6Rr99Y9O3K97WJca+kpXQFN2X/nViGr+rSK2YqDZcMu1WTG2t88PVnb32m349jO+JIjNC//G/b/2Rc1c+ndvuSL7pzyGW
B9j6j+NYctsRK1JYP4vUwDIkWrIk0bxUgFWpCfcGrv8egvUd3DITA/fGDaE2BeUAdRqh7o7p0tae4DOOay0HKEtBe7OlP4fQO8SK
idlMZncIFVN3kKzvGNfMXyA7oYA9UQ6h7g7d5eX86XI2e3U5n5DHvkACWMzWP36HVPGkVPHkdPV86HyZ4vaOyd4jVKKcPV3BZq+t
4HfYViHmbyVCzjau4p7tT+jZNkOYO6Y731QJN3t1ZTmfYslmUyz57LWV4g4bJ+U9YHUHr+7Y/6SZz2c722TI+UKl7hAqNd9SKT6b
T0rMd22UfC8esxCq5lM8f+9TZj6L7R0r6+bzWJezfSLN7hiWz9dafU/sp+X8+ar50Pkypc0dXJ5vpLSbvY+YcrYWGDbbeTR89lzN
/KjPyPlqa9R8Puk7VMCY+bpn7HxWzd/2bDnbmts7ElR2/rZnxXyonK/w9g5Hyt4jU3Z+1GftHZ6jnW+mXHnHfB27Iw5y802Vu8Od
cnK2TDp1D6/0Pby6Y/tz842Vc7MVyRfIzRyWlfNdKlbekaJipbgHLOfKMytn++ms1PPZPNtPZ6WdT/DsDZCxO2wVY3fYKsb4PSOL
udaZMTmfWeqe+c5PJzA231ax+fl0ls6nJ9WPzz6hYZzNH3V+8Mf4+zpW7/mNM9F8xfC4O1aPu31VfP7pl8XL4nDa1E+xXE9m/as/
IyVVXYtX9b99Odaq2vqPhx6X6/qRoPbH59Xj7vzjP73mYbvcCK7NWoj1tlyp1cPq2X+ltmFaXcZ1WZ5/Phfb3Z7I60/w8d1tXot2
Rot2Lv2u+IfrSny4ruSH60p9uK70h+vKfLiu7Ifryn2wrmg3/GBdvY+0Nz3c+ux39eGknX04aWf3SPuM9+ZE843I9eHxkYyOLyo5
HM/+xcTmu7Cb3fmy268vD980j0B6U7fc7c9F5R9M3O3978jCPVfBd5PXRNFuTxM4nS8vDuvmM/frqjHK3YcdhRFua9fMKbc1lXsg
2/58bB6H3O1f/02IRcEk/Udc/yO//8Q/RRn+5fsbiDcgZhaF83/S7f+2oPAvzHz/3ttM89Lmm+Pu8GL57IviXjZlei+eaLUK/yDm
bksLVG81n/243L/xL0XuLufmPclVVSyp79W5urRP9Hl0zWLfwY0rKy2rjdyIjVlLpu3m4cu/fPVNsVruf64tfQt6Xb4lA7RuxvnB
j1P/BlrzidYltBbQejlovYTW8r0oUdB6PUGJfi+6zURrDq0ttBaD1mKWCjWPjf7pr998fftkcvsW6+rwvCdpKpan0/Jd793G+lde
9s5VQYM+XV9XfdxVzaeVd80DpKR+j89n72fUnXVlXlI7sV6u2NJxtS2Nbh9fJK09rJvybt9t/WLha3Lhlm9fu6uP8doXMLfPLvZw
PIWT4ziRwrlxnAQcq3GqxYlxnEJcWQNFmTGiTiPrGuMRqEkRm2COzV6MeWWFzauhy+PuRfuk7ctfWHFYeU+yeDwcfn4+Pnxa+C9J
kmgfD3sSudowXe1589Ktt+DBE6dX9Fefd0/7lStbbbfOSOfKrZIPX37xXfGSRn3ZtD2/dEb5dwL9QMvj8fFqEV/+dKaN5X8+2m0+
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
KytjnI0OSZ7m+ynS/wE//wva
''','0dbeea2ee1e173b20fea7c239f331e9c68c5b56c4aaebf16cd61ca2b6ab4c719'),
('''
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
ctAdIAf6XP3yH3dxea4=
''','3fec8a8c68725501909bbb0acb6a58b603f75fcdaeeee6b6cf0d6325003bb1b2'),
]
if __name__=='__main__': main()
