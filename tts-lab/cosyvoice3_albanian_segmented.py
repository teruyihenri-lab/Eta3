#!/usr/bin/env python3
"""CosyVoice3 Albanian full horror narration with bounded segments.

Requires the free Hugging Face public Space. Does not imply offline inference.
Audio is saved after every successfully synthesized segment so quota errors
do not cause loss of earlier output. A final joined MP3 exists only if all
segments were completed and verified.
"""
import json,sys,os,re,time,subprocess,traceback
from pathlib import Path
import numpy as np
import soundfile as sf
from gradio_client import Client
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/"tts-lab"))
from pathlib import Path as _Path
import ast
source=(_Path("tts-lab")/"cosyvoice3_albanian_full.py").read_text()
tree=ast.parse(source)
TEXT=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="TEXT" for t in node.targets))

OUT=Path("cosyvoice3-segmented-results");OUT.mkdir(parents=True,exist_ok=True)
(OUT/"original_albanian_script.txt").write_text(TEXT+"\n",encoding="utf-8")
sentences=re.split(r'(?<=[.!?…])\s+(?=[A-ZÇË“])',TEXT)
chunks=[];block=""
for sentence in sentences:
    if block and len(block)+len(sentence)>125:
        chunks.append(block.strip());block=""
    block=(block+" "+sentence).strip()
if block:chunks.append(block)
report={"engine":"CosyVoice3 Albanian","backend":"public Gradio Space","status":"started","total_chunks":len(chunks),"completed_chunks":0,"chunks":chunks}
def save():
    (OUT/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
save()
try:
    client=Client("nardi/cosyvoice3-albanian-tts",verbose=False)
    files=[];sr_initial=None
    for i,chunk in enumerate(chunks):
        print(f"CHUNK_START {i+1}/{len(chunks)}: {chunk}",flush=True)
        result=client.predict(chunk,"Male",None,"","",
          "Speak in a low, suspenseful and cinematic storytelling tone.",
          0.93,0.8,0.8,25,1986,api_name="/synthesize")
        path=Path(result if isinstance(result,str) else result[0])
        arr,sr=sf.read(path,dtype="float32")
        if arr.ndim>1:arr=arr.mean(axis=-1)
        duration=len(arr)/sr
        rms=float(np.sqrt(np.mean(arr**2)))
        if not (duration>0.3 and rms>0.0001 and np.isfinite(arr).all()):
            raise ValueError(f"Bad audio chunk {i+1}: {duration=}, {rms=}")
        if sr_initial is None:sr_initial=sr
        elif sr_initial!=sr:raise ValueError("Sampling rates inconsistent")
        target=OUT/f"part_{i+1:02d}.wav"
        sf.write(target,arr,sr)
        files.append(arr)
        report["completed_chunks"]=i+1
        save()
        print("CHUNK_SUCCESS",i+1,round(duration,2),flush=True)
        time.sleep(0.5)
    joined=[]
    for arr in files:
        joined.extend([arr,np.zeros(int(sr_initial*0.25),dtype=np.float32)])
    full=np.concatenate(joined)
    wav=OUT/"Naten_e_Fundit_CosyVoice3_Albanian_FULL.wav"
    mp3=OUT/"Naten_e_Fundit_CosyVoice3_Albanian_FULL.mp3"
    sf.write(wav,full,sr_initial)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav),"-codec:a","libmp3lame","-b:a","192k",str(mp3)],check=True)
    subprocess.run(["ffmpeg","-v","error","-i",str(mp3),"-f","null","-"],check=True)
    report.update({"status":"success","duration_seconds":len(full)/sr_initial,"mp3_bytes":mp3.stat().st_size})
    print("COSYVOICE3_FULL_SUCCESS",json.dumps(report,ensure_ascii=False)[:1000],flush=True)
except BaseException as e:
    report.update({"status":"partial_or_failed","error":str(e),"traceback":traceback.format_exc()})
    print("COSYVOICE3_FULL_ERROR",str(e),flush=True)
    raise
finally:
    save()
