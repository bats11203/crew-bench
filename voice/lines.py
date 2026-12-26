"""Every line the crew can say, its officer and its sound file. List by Ledger (job 95); Lookout added by Gunnery, 2026-12-26."""
LINES=[('Torpedoes','Torpedo')]
for d in('port','starboard','ahead','astern'):
    LINES.append(('Torpedoes, '+d,'Torpedo'))
LINES.append(('Torpedoes both sides','Torpedo'))
TURNS=('Hard port','Hard starboard','Full reverse','Reverse, port','Reverse, starboard')
LINES+=[(t,'Torpedo') for t in TURNS]
LINES+=[('Torpedoes, %s. %s'%(d,t),'Torpedo') for d in('port','starboard','ahead','astern') for t in TURNS]
LINES+=[('Torpedoes. '+t,'Torpedo') for t in TURNS]                                 # side not known
LINES.append(('Torpedoes passed','Torpedo'))
LINES+=[('Island ahead, %s clear'%d,'Navigator') for d in('port','starboard')]
LINES+=[('Enemy close, '+d,'Lookout') for d in('ahead','astern','port','starboard','port bow','starboard bow','port quarter','starboard quarter')]
def name(line): return line.lower().replace(', ','_').replace('. ','_').replace(' ','_')+'.wav'
OFFICER=dict(LINES)
