import hud_feed as H,numpy as np,sys,time,cv2
fps=int(sys.argv[1]);c=sys.argv[2]=='1';got=[]
def crew(mp,dl,sp): got.append((time.perf_counter(),sum((mp[18,18+20*k].mean()>127)<<k for k in range(10)),sp.shape))
r=H.run_benchmark('/tmp/feed.mp4',fps=fps,capture_card_420=c,seconds=10,crew_fn=crew)
f=np.array([g[1] for g in got]);t=np.array([g[0] for g in got]);lag=(t-t[0])*60-(f-f[0])
print(fps,'card' if c else 'full','pictures',len(r),'of',fps*10,'| lost',r[-1]['dropped_incomplete'],r[-1]['dropped_late'],*[f"{k} {np.median([x[k] for x in r]):.1f}/{max(x[k] for x in r):.1f}" for k in('grab_ms','wire_ms','recv_ms')],'| drift ms',round(1000/60*lag.min()),round(1000/60*lag.max()),'shape',got[0][2])
