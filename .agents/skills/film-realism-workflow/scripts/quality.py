"""Decoded picture diagnostics. Decisions are cautious signals, never an aesthetic score."""
import csv
import json
import math
import subprocess
from pathlib import Path
import numpy as np

def stats(y,prev=None):
    # A diagonal high-pass response in comparatively flat areas. Texture can trigger it too.
    y=y.astype(np.float32)
    a,b,c,d=y[:-1,:-1],y[:-1,1:],y[1:,:-1],y[1:,1:]
    low=np.maximum(abs(a-d),abs(b-c))<23
    diag=(a+d-b-c)[low]
    p10,p50,p95,p99=np.percentile(y,[10,50,95,99])
    return dict(mean=float(y.mean()),p10=p10,p50=p50,p95=p95,p99=p99,
        floor=float((y<=2).mean()),ceiling=float((y>=253).mean()),
        residual=float(np.median(abs(diag))*.7413) if len(diag)>y.size*.15 else 0.,
        delta=None if prev is None else float(np.mean(abs(y-prev))))

def inspect(rows,intent="normal",fps=24):
    """Aggregate a single unbroken shot. Luma in 0..255. Never mix two camera angles."""
    if not rows or intent not in ("normal","dark","bright","ungraded"):
        raise ValueError("Invalid review input")
    med=lambda k:float(np.median([x[k] for x in rows]))
    vals={k:round(med(k),4) for k in ("mean","p10","p50","p95","p99","floor","ceiling","residual")}
    issues=[]
    strength=0.
    if vals["p99"]<=3 or vals["p10"]>=252:
        issues.append("blank")
        strength+=5
    if intent not in ("dark","ungraded") and vals["mean"]<32 and vals["p95"]<73:
        issues.append("under")
        strength+=max(0.,(73-vals["p95"])/73)+max(0.,(32-vals["mean"])/32)
    if intent not in ("bright","ungraded") and (vals["ceiling"]>.16 or vals["p10"]>207):
        issues.append("over")
        strength+=vals["ceiling"]+max(0.,(vals["p10"]-207)/48)
    if vals["residual"]>4.2:
        issues.append("check_grain")
        strength+=math.log1p(vals["residual"]/5)
    flash=[]
    cut=[]
    static=[]
    run=0
    for i,row in enumerate(rows):
        if not i: continue
        if row["delta"]>56:cut.append(row["frame"])
        if row["delta"]<.07:run+=1
        else:run=0
        if run==max(3,math.ceil(.35*fps)):static.append(row["frame"]-run)
        if i+1<len(rows):
            lo,hi=rows[i-1]["mean"],rows[i+1]["mean"]
            if abs(hi-lo)<8 and abs(row["mean"]-(hi+lo)/2)>20:flash.append(row["frame"])
    if flash:issues.append("flash")
    if cut:issues.append("within_shot_jump")
    if static:issues.append("check_hold")
    return dict(metrics=vals,flags=issues,penalty=round(strength,5),flash=flash,
                jumps=cut,holds=static,frames=len(rows))

def proposal(report,ev,samples):
    shots=list(report["shots"].values())
    flags=[set(s["flags"]) for s in shots]
    if any("blank" in f for f in flags):return None
    # Exposure is only adjusted when all shots agree. Never introduce exposure pumping.
    correction=1.25 if all("under" in f for f in flags) else -1 if all("over" in f for f in flags) else 0
    candidate=max(-2.,min(2.,ev+correction))
    next_samples=min(samples*2,1024) if any("check_grain" in f for f in flags) and samples<1024 else samples
    if candidate==ev and next_samples==samples:return None
    return dict(ev=candidate,samples=next_samples)

def improved(before,after):
    if set(before["shots"])!=set(after["shots"]):return False
    gain=0
    for name,a in before["shots"].items():
        b=after["shots"][name]
        if a["frames"]!=b["frames"] or set(b["flags"])-set(a["flags"]):return False
        if b["penalty"]>a["penalty"]+.01:return False
        gain+=a["penalty"]-b["penalty"]
    return gain>.035

def sheets(movie,p,folder):
    # Up to six rows per sheet. Each row is first / centre / last (short shots repeat).
    w,h=map(int,p["size"].split("x"))
    width=max(2,2*round(min(400,360*w/h,w)/2))
    height=max(2,2*round(width*h/w/2))
    names=[]
    for start in range(0,len(p["shots"]),6):
        batch=p["shots"][start:start+6]
        indices=[]
        for sh in batch:
            lo,hi=sh["in"]-p["first"],sh["out"]-1-p["first"]
            indices.extend([lo,(lo+hi)//2,hi])
        sel="+".join("eq(n\\,%d)"%i for i in sorted(set(indices)))
        cmd=["ffmpeg","-v","error","-nostdin","-i",str(movie),"-vf",
             f"select={sel},scale={width}:{height}:flags=area,format=rgb24","-fps_mode","passthrough",
             "-frames:v",str(len(set(indices))),"-f","rawvideo","pipe:1"]
        raw=subprocess.check_output(cmd)
        unit=width*height*3
        if len(raw)!=unit*len(set(indices)):raise ValueError("Review frame extraction failed")
        parts={k:raw[j*unit:(j+1)*unit] for j,k in enumerate(sorted(set(indices)))}
        name=f"review-{start//6+1:02d}.jpg"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-f","rawvideo","-pixel_format","rgb24",
            "-video_size",f"{width}x{height}","-i","pipe:0","-vf",f"tile=3x{len(batch)}",
            "-q:v","2","-frames:v","1",str(folder/name)],input=b"".join(parts[j] for j in indices),check=True)
        names.append(name)
    return names

def patch_score(y):
    """Robust multi-patch high-pass response, in original pixels. Texture can also score high."""
    y=y.astype(np.float32)
    diag=y[...,1:,1:]+y[...,:-1,:-1]-y[...,:-1,1:]-y[...,1:,:-1]
    return np.median(np.abs(diag),axis=(-2,-1))*.7413

def native_patches(movie,p,report):
    w,h=map(int,p["size"].split("x"))
    if max(w,h)<=480:return
    e=min(144,w//2*2,h//2*2)
    positions=[(.26,.26),(.74,.26),(.50,.50),(.26,.74),(.74,.74)]
    starts=[(max(0,min(w-e,round(w*x)-e//2)),max(0,min(h-e,round(h*y)-e//2))) for x,y in positions]
    wanted={}
    for sh in p["shots"]:
        for f in {sh["in"],(sh["in"]+sh["out"]-1)//2,sh["out"]-1}:wanted[f-p["first"]]=sh["id"]
    indices=sorted(wanted)
    # Limit command-line length for feature films. For many cuts use one decoded pass.
    select=("select="+"+".join("eq(n\\,%d)"%i for i in indices)+",") if len(indices)<=240 else ""
    graph="[0:v]"+select+"format=gray,split=5"+"".join(f"[a{i}]" for i in range(5))+";"
    graph+="".join(f"[a{i}]crop={e}:{e}:{x}:{y}[b{i}];" for i,(x,y) in enumerate(starts))
    graph+="".join(f"[b{i}]" for i in range(5))+"hstack=inputs=5[native]"
    cmd=["ffmpeg","-v","error","-xerror","-nostdin","-i",str(movie),"-filter_complex",graph,
         "-map","[native]","-fps_mode","passthrough","-pix_fmt","gray","-f","rawvideo","pipe:1"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        try:
            for idx in (indices if select else range(p["frames"])):
                raw=proc.stdout.read(5*e*e)
                if len(raw)!=5*e*e:raise ValueError("Missing native crop")
                if idx not in wanted:continue
                fields=np.frombuffer(raw,dtype=np.uint8).reshape(e,5,e).transpose(1,0,2)
                values=patch_score(fields)
                sh=report["shots"][wanted[idx]]
                sh.setdefault("native",[]).append(dict(frame=idx+p["first"],residual=[round(float(v),3) for v in values]))
            if proc.stdout.read(1) or proc.wait():raise ValueError("Native crop extraction failed")
        finally:
            if proc.poll() is None:proc.kill()
    report["native_patches"]=dict(edge=e,top_left=starts)
    for sh in report["shots"].values():
        # Second highest of five per frame, then the median over the shot samples.
        val=float(np.median([sorted(x["residual"])[-2] for x in sh["native"]]))
        sh["metrics"]["native_residual"]=round(val,3)
        if val>5.5:
            sh["penalty"]=round(sh["penalty"]+math.log1p(val/5.5),5)
            if "check_grain" not in sh["flags"]:sh["flags"].append("check_grain")


def audit(folder,p,intent="normal"):
    from fractions import Fraction
    folder=Path(folder)
    movie=folder/("pilot.mp4" if p["target"]=="pilot" and (folder/"pilot.mp4").exists() else "master.mp4")
    w,h=map(int,p["size"].split("x"))
    ratio=min(1,480/max(w,h))
    w,h=max(2,round(w*ratio)),max(2,round(h*ratio))
    cmd=["ffmpeg","-v","error","-xerror","-nostdin","-i",str(movie),"-an","-vf",
         f"scale={w}:{h}:flags=area:out_range=full,format=gray","-fps_mode","passthrough","-f","rawvideo","pipe:1"]
    report=dict(schema=1,source=movie.name,intent=intent,analysis_size=[w,h],shots={},
        scope="Luma, temporal differences and residual texture on proxies plus sampled native patches above 480 px. Review originals at 100%.")
    with (folder/"luma.csv").open("x",encoding="utf-8",newline="") as dest:
        writer=None
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
            try:
                for shot in p["shots"]:
                    prev=None
                    rows=[]
                    for f in range(shot["in"],shot["out"]):
                        buf=proc.stdout.read(w*h)
                        if len(buf)!=w*h:raise ValueError("Missing decoded frame "+str(f))
                        y=np.frombuffer(buf,dtype=np.uint8).reshape(h,w)
                        row=dict(frame=f,shot=shot["id"],**stats(y,prev))
                        if not writer:
                            writer=csv.DictWriter(dest,fieldnames=list(row))
                            writer.writeheader()
                        writer.writerow(row)
                        rows.append(row)
                        prev=y
                    report["shots"][shot["id"]]=inspect(rows,intent,float(Fraction(p["fps"])))
                if proc.stdout.read(1):raise ValueError("Unexpected trailing frames")
                if proc.wait():raise ValueError("Decode error")
            finally:
                if proc.poll() is None:proc.kill()
    native_patches(movie,p,report)
    report["sheets"]=sheets(movie,p,folder)
    report["flags"]=sorted({k for shot in report["shots"].values() for k in shot["flags"]})
    report["status"]="review_flags" if report["flags"] else "inspect_originals"
    (folder/"visual.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    return report
