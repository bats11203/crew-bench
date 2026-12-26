"""First sight of a torpedo on the minimap: a small warm mark that was not there a moment ago, close to our ship.
Rules by Ledger (Google AI Mode), tested and trimmed by Gunnery (Claude), 2026-12-25. dots() is in red_v2.py.
One picture is enough to warn. Speed needs about 1 second before it can be trusted."""
import math
def first_sight(before,now,own,mpp,reach_km=4.5,gap=1.8):
    return [b for b in now if math.dist(b,own)*mpp<=reach_km*1000 and all(math.dist(a,b)>gap for a in before)]
