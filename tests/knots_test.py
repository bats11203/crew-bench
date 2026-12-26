import sys
src=open('tspeed.py').read();exec(src[:src.index("W=[")])
import speed_v2 as V2,ledger_knots_v1 as K
KN=[8.1,8.7,17.2,19.2]
for k in range(4):
    fr=[V2.arrow(P[5*k+i])[0] for i in range(5)];f=sorted(fr)[2];print('scene',k+1,'share of top speed',f,'read by eye',KN[k],'-> top speed',round(KN[k]/f,1),'| Ledger for a 21 kn / 27.5 kn ship',K.knots_from_arrow(995-92*f,21.)[0],K.knots_from_arrow(995-92*f,27.5)[0])
