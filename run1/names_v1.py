"""Remember what stands still on the minimap, so a torpedo beside a ship name is not wiped away with it. By Gunnery (Claude), 2026-12-25."""
import cv2,numpy as np
from collections import deque
class NameMemory:
    def __init__(s,keep=10,need=3,grow=1): s.q=deque(maxlen=keep);s.need=need;s.k=np.ones((2*grow+1,)*2,np.uint8)
    def update(s,mp,land=None,lift=14,warm=5):
        y,cr,cb=cv2.split(cv2.cvtColor(mp,cv2.COLOR_BGR2YCrCb));t=cv2.morphologyEx(y,cv2.MORPH_TOPHAT,np.ones((9,9),np.uint8))
        c=((t>=lift)&(cr.astype(np.int16)-cb>=warm)).astype(np.uint8);near=cv2.dilate(((t>=lift*.6)&(cr.astype(np.int16)-cb>=0)).astype(np.uint8),s.k)
        if land is not None:c[land]=0
        old=(sum(q.astype(np.int16) for q in s.q)>=s.need) if len(s.q)>=s.need else None
        s.q.append(near)
        if old is None:return []
        c[old]=0;n,l,st,z=cv2.connectedComponentsWithStats(c,connectivity=8)
        return [tuple(z[i]) for i in range(1,n) if 2<=st[i][4]<=36 and st[i][2]<=10 and st[i][3]<=10]
