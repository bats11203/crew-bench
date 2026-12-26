THE CREW'S VOICES
1. make_raw.py   run once on a Windows PC: one plain sound file per line, with the voices built into Windows.
2. settings.py   tempo, pitch, loudness, pauses, in steps of 1 percent. "settings.py back" undoes the last change.
3. tune.py       turns the plain files into the crew's files, in about a second: ready (calm) and ready_urgent.
4. player.py     plays them in battle.
Tempo 100 is the plain voice, 115 is 15 percent faster. A torpedo that hits within 8 seconds gets the urgent voice:
another 18 percent faster, 4 percent higher, 8 percent louder. All of these numbers are settings.
