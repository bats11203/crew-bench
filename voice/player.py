"""Plays the crew's lines at once, without holding up the crew. By Ledger (job 95), urgent voice and test door by Gunnery, 2026-12-26.
Files come from tune.py: ready/ for calm calls, ready_urgent/ for a torpedo that hits within the time set in crew_settings.json."""
import os,time,wave
import lines,settings
HERE=os.path.dirname(os.path.abspath(__file__))
class Player:
    def __init__(s,folder=HERE,sound=None):
        if sound is None:import winsound as sound
        s.snd=sound;s.dir=folder;s.till=0.;s.under=settings.load()['turn']['at_once_under_s'];s.len={}
        for sub in('ready','ready_urgent'):
            for l,_ in lines.LINES:
                p=os.path.join(folder,sub,lines.name(l))
                with wave.open(p,'rb') as w:s.len[p]=w.getnframes()/w.getframerate()     # a missing file is noticed here, not in battle
    def say(s,line,seconds_to_impact=999.,now=None):
        now=time.monotonic() if now is None else now;who=lines.OFFICER.get(line)
        if who is None:return False
        hot=who=='Torpedo' and seconds_to_impact<s.under
        if now<s.till and not hot:return False
        p=os.path.join(s.dir,'ready_urgent' if hot else 'ready',lines.name(line));s.snd.PlaySound(p,s.snd.SND_FILENAME|s.snd.SND_ASYNC|s.snd.SND_NODEFAULT);s.till=now+s.len[p];return True
