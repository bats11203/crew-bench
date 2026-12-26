"""Speed ladder reader, version 2. By Ledger (Google AI Mode) and Gunnery (Claude), 2026-12-25.
Patch: BGR cutout of a 1080p screen, x 240 to 350, y 885 to 1035."""
import cv2,numpy as np
from ledger_speed_v1 import speed_ladder          # Ledger: the order, from the darkest color of the white label
def thin(p,k=11): g=p.min(axis=2).astype(np.float32);return np.clip(g-cv2.blur(g,(k,k)),0,90)
def arrow(p):
    """Ledger's column and scale, Gunnery's thin-line filter; the digits must stand beside the arrow and end cleanly above and below."""
    h=np.minimum(thin(p,11),45); a=h[:,42:51].max(1); d=np.sort(h[:,52:82],axis=1)[:,-9:].mean(1)      # arrow edge, digit strokes in each row
    q=np.convolve(a+1.5*d,np.ones(13)/13,'same'); o=(np.convolve(d,np.ones(5)/5,'same'))
    s=np.array([q[y]-.5*(o[max(0,y-11)]+o[min(149,y+11)]) if 12<=y<=138 else -9 for y in range(150)])
    y=int(s.argmax()); r=np.sort(np.r_[s[:max(0,y-14)],s[y+15:]])[-1]
    return (round((110-y)/92,3) if s[y]-r>=6 else None),round(float(s[y]-r),1)
def read(p): return speed_ladder(p)[0],arrow(p)[0]      # the order, and the share of top speed
