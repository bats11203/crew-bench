"""Offline integration test. No model or GPU required."""
import sys, tempfile, json, csv, zipfile, subprocess
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
import hal_qualify as h

def mock():
    port=int(sys.argv[sys.argv.index('--port')+1])
    arm='baseline' if 'none' in sys.argv else 'mtp'+sys.argv[-1]
    logs,key=h.fixtures()
    lookup={h.RULE+v:(i,key[k]) for i,(k,v) in enumerate(logs.items())}
    class Handler(BaseHTTPRequestHandler):
        ready=False
        def do_GET(self):
            if not Handler.ready:
                Handler.ready=True
                return self.send_error(503)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        def do_POST(self):
            req=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            assert self.path=='/v1/chat/completions'
            prompt=req['messages'][0]['content']
            stop='stop'
            if prompt in lookup:
                i,output=lookup[prompt]
                if arm=='mtp3' and i<5: output={'PASS':'FAIL','FAIL':'PASS'}[output]
                if arm=='mtp4' and i==0: stop='length'
                if arm=='mtp4' and i==1: output='Probably PASS'
            else:
                output='print(42)'
                if prompt==h.CODE: assert req['max_tokens']==4096
            x=dict(choices=[dict(message=dict(content=output),finish_reason=stop)],timings=dict(predicted_per_second=100,draft_n=4 if arm!='baseline' else 0,draft_n_accepted=3 if arm!='baseline' else 0))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(x).encode())
    HTTPServer(('127.0.0.1',port),Handler).serve_forever()

if __name__=='__main__':
    if '--mock' in sys.argv: mock()
    else:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            logs,key=h.fixtures()
            rows=[];ref={}
            for arm in h.ARMS:
                h.run_arm(arm,root/arm,[sys.executable,str(Path(__file__).resolve()),'--mock'],logs,key,rows,ref)
            scores=h.score(root,rows)
            assert len(rows)==462
            assert [x['draft_evidence'] for x in scores]==['control','observed','observed']
            assert [x['correct'] for x in scores]==[150,145,148]
            assert scores[1]['false_pass'] and scores[1]['false_fail']
            assert scores[2]['invalid']==2 and scores[2]['lost_vs_baseline']==2
            assert all(x['code_parsed']==3 for x in scores)
            assert len(list(root.glob('*/*.response.json')))==462
            print('PASS: 462 simulated responses, readiness retry, regression and invalid verdict checks')
