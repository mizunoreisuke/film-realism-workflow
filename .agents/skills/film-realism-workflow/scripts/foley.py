"""Time-aligned original noise and physical impacts for a local effects stem. No music or voices."""
import argparse
import json
from fractions import Fraction
import math
from pathlib import Path
import sys
import wave
import numpy as np

RATE=48000
BANDS={"air":(82,1350),"rain":(800,10500),"roll":(42,270),"cloth":(460,4800),"tap":(180,5800),"splash":(160,9000),"drop":(300,4700)}

def noise(t,kind,rng):
    # Filter a short white noise signal by two smooth rolloffs.
    lo,hi=BANDS[kind]
    n=len(t)
    freqs=np.fft.rfftfreq(n,1/RATE)
    shape=1/np.sqrt(1+(freqs/hi)**6)*freqs/np.sqrt(freqs**2+lo**2)
    signal=np.fft.irfft(np.fft.rfft(rng.standard_normal(n))*shape,n=n)
    return signal/max(1e-9,signal.std())

def effect(n,kind,rng):
    t=np.arange(n)/RATE
    u=np.arange(n)/max(n-1,1)
    s=noise(t,kind,rng)
    if kind in ("tap","drop","splash"):
        if kind=="drop":
            # A short rising bubble resonance over a noisy transient.
            s=.32*s+2.2*np.sin(2*np.pi*(485*t+1250*t*t))*np.exp(-t*23)
        if kind=="tap":s+=np.sin(2*np.pi*345*t)*np.exp(-t*94)
        s*=np.exp(-5.2*u)*np.minimum(1,t*1100)
    elif kind=="cloth":
        s*=np.sin(np.pi*u)**1.7
    else:
        s*=.78+.14*np.sin(t*1.6+rng.uniform(0,6))+.08*np.sin(t*4.1)
    fade=max(1,min(n//3,round(RATE*(.002 if kind in ("drop","tap","splash") else .034))))
    env=np.sin(np.linspace(0,np.pi*.5,fade))**2
    s[:fade]*=env
    s[-fade:]*=env[::-1]
    return s/max(1e-10,np.max(abs(s)))

def render(p,plan,path):
    fps=Fraction(p["fps"])
    n=round(Fraction(RATE*p["frames"],1)/fps)
    if n>RATE*180:raise ValueError("For long films mix short scenes separately or supply an aligned WAV")
    track=np.zeros((n,2),dtype=np.float64)
    rng=np.random.default_rng(plan.get("seed",17))
    if not plan.get("events"):raise ValueError("Empty foley sheet")
    for event in plan["events"]:
        kind=event["kind"]
        frame=event["frame"]
        if type(frame)!=int or not p["first"]<=frame<p["first"]+p["frames"]:raise ValueError("Bad event frame")
        offset=round(Fraction((frame-p["first"])*RATE,1)/fps)
        length=round(float(event.get("seconds",(n-offset)/RATE))*RATE)
        pan=event.get("pan",0)
        gain=event.get("peak_db",-16)
        if not (0<=offset<n and 24<=length and length+offset<=n+1 and -1<=pan<=1 and -80<=gain<=0 and kind in BANDS):
            raise ValueError("Check foley type, timing, gain and pan "+str(event))
        signal=effect(min(n-offset,length),kind,rng)*10**(gain/20)
        angle=(pan+1)*np.pi/4
        track[offset:offset+len(signal)]+=signal[:,None]*np.array([np.cos(angle),np.sin(angle)])
    peak=float(abs(track).max())
    if not math.isfinite(peak) or peak==0:raise ValueError("Silent or invalid effects stem")
    if peak>.88:track*=.88/peak
    with Path(path).open("xb") as f:
        with wave.open(f,"wb") as out:
            out.setparams((2,2,RATE,n,"NONE","not compressed"))
            out.writeframes(np.round(track*32767).astype("<i2").tobytes())
    return dict(sample_rate=RATE,channels=2,samples=n,events=len(plan["events"]),peak=float(abs(track).max()))

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
    import film
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    spec=film.load(args.project)
    if spec["audio"]=="silent":sys.exit("This project is silent")
    print(render(spec,json.loads(film.read(args.project/"foley.json")),args.out))
