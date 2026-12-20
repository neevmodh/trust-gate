"""Assemble narration.wav from per-line wavs, write timing.json and cues.json (scene-local word times)."""
import json, os, subprocess, shutil, wave
SCENES=[("hook",["s01","s02"]),("title",["s03","s04"]),("reads",["s05"]),("checks",["s06","s07"]),("verdict",["s08"]),
        ("invoice",["s09","s10","s11"]),("numbers",["s12","s13"]),("cord",["s14"]),("honest",["s15","s16"]),("end",["s17"])]
LEAD, IN_GAP, SC_GAP, TAIL = 0.7, 0.45, 0.95, 3.2
TR=os.environ.get("TR","/private/tmp/claude-501/s/411110781665/scratchpad/tr")
rate=wave.open("assets/voice/s01.wav").getframerate()
sil=lambda s: b"\x00\x00"*int(s*rate)
frames=sil(LEAD); t=LEAD; plan=[]
for si,(name,ids) in enumerate(SCENES):
    start=0 if si==0 else t-SC_GAP/2
    lines=[]
    for j,i in enumerate(ids):
        w=wave.open(f"assets/voice/{i}.wav"); d=w.readframes(w.getnframes()); dur=w.getnframes()/rate
        lines.append({"id":i,"start":round(t,3),"dur":round(dur,3)}); frames+=d; t+=dur
        if j<len(ids)-1: frames+=sil(IN_GAP); t+=IN_GAP
    gap=TAIL if si==len(SCENES)-1 else SC_GAP
    frames+=sil(gap); t+=gap
    plan.append({"scene":name,"start":round(start,3),"end":round(t if si==len(SCENES)-1 else t-SC_GAP/2,3),"lines":lines})
o=wave.open("assets/voice/narration.wav","w"); o.setnchannels(1); o.setsampwidth(2); o.setframerate(rate); o.writeframes(frames); o.close()
json.dump(plan,open("timing.json","w"),indent=1)
os.makedirs(TR,exist_ok=True); cues={}
for sc in plan:
    print("##",sc["scene"],"start",sc["start"],"dur",round(sc["end"]-sc["start"],2))
    for ln in sc["lines"]:
        d=f"{TR}/{ln['id']}"; shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
        shutil.copy(f"assets/voice/{ln['id']}.wav",d)
        subprocess.run(["npx","hyperframes","transcribe",f"{ln['id']}.wav","--json"],cwd=d,capture_output=True)
        w=json.load(open(f"{d}/transcript.json")); off=ln["start"]-sc["start"]
        ws=[(x["text"],round(off+x["start"],2)) for x in w]
        cues[ln["id"]]={"scene":sc["scene"],"local_start":round(off,2),"words":ws}
        print(" ",ln["id"],"@",round(off,2)," ".join(f"{a}@{b}" for a,b in ws))
json.dump(cues,open("cues.json","w"),indent=0)
print("total",round(t,2))
