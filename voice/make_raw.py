"""Makes one plain sound file per line with the voices built into Windows. Run once on a Windows PC, nothing to install.
  python make_raw.py            writes raw/<voice>/<line>.wav
Tempo, pitch and pauses are set afterwards by tune.py, so this is only needed again for a new voice or a new line."""
import json,os,subprocess,sys
from xml.sax.saxutils import escape
import lines
HERE=os.path.dirname(os.path.abspath(__file__));VOICES=['Microsoft David Desktop','Microsoft Zira Desktop']
def short(v): return v.replace('Microsoft ','').replace(' Desktop','').lower()
def ssml(line):                                   # a clear gap where the comma and the full stop are; tune.py cuts it to size
    t=escape(line).replace('. ','<break time="300ms"/>').replace(', ','<break time="300ms"/>')
    return '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'+t+'</speak>'
PS='''$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; Write-Output ('VOICES: '+(($s.GetInstalledVoices()|ForEach-Object{$_.VoiceInfo.Name}) -join '; ')); $f=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(22050,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono); foreach($j in (Get-Content -Raw -Encoding UTF8 -LiteralPath $env:CREW_JOBS|ConvertFrom-Json)){ $s.SelectVoice($j.voice); $s.Rate=0; $s.Volume=100; $s.SetOutputToWaveFile($j.file,$f); $s.SpeakSsml($j.ssml); $s.SetOutputToNull() }; $s.Dispose(); Write-Output 'DONE' '''
def jobs():
    J=[]
    for v in VOICES:
        d=os.path.join(HERE,'raw',short(v));os.makedirs(d,exist_ok=True)
        J+=[dict(voice=v,file=os.path.join(d,lines.name(l)),ssml=ssml(l)) for l,_ in lines.LINES]
    return J
if __name__=='__main__':
    p=os.path.join(HERE,'raw_jobs.json');os.makedirs(os.path.join(HERE,'raw'),exist_ok=True)
    with open(p,'w',encoding='utf-8') as f:json.dump(jobs(),f)
    r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',PS],env=dict(os.environ,CREW_JOBS=p),capture_output=True,text=True)
    print(r.stdout);print(r.stderr);n=sum(os.path.getsize(j['file'])>2000 for j in jobs() if os.path.exists(j['file']));print(n,'of',len(jobs()),'files made');sys.exit(0 if n==len(jobs()) else 1)
