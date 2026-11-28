"""Generate a compact rhythm envelope from the actual local MP3s. Requires ffmpeg and numpy."""
from pathlib import Path
import subprocess, json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
STEP=50; RATE=16000; N=RATE*STEP//1000
result={}
for file in sorted((ROOT/'assets/music').glob('*.mp3')):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-f','f32le','-ac','1','-ar',str(RATE),'-'])
    audio=np.frombuffer(raw,dtype='<f4'); n=len(audio)//N
    blocks=audio[:n*N].reshape(n,N)
    fft=np.abs(np.fft.rfft(blocks*np.hanning(N),axis=1))
    # 40–180 Hz low-end energy and positive spectral flux.
    bass=np.sqrt(np.mean(fft[:,2:10]**2,axis=1))
    flux=np.maximum(0,np.diff(bass,prepend=bass[0])); norm=lambda v:np.clip(v/max(1e-6,np.percentile(v,95)),0,1)
    value=np.clip(.45*norm(bass)+.75*norm(flux),0,1)
    # Keep a short decay after strong beats, rather than flicker each 50ms.
    for i in range(1,len(value)):value[i]=max(value[i],value[i-1]*.77)
    result[file.name]=[int(round(x*255)) for x in value]
    print(file.name, len(value))
(ROOT/'assets/music/rhythm.json').write_text(json.dumps({'step_ms':STEP,'tracks':result},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
