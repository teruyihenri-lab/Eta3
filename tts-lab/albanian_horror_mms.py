#!/usr/bin/env python3
"""Real Albanian horror-story narration using Meta MMS VITS sqi.

Preserves all words and punctuation; chunks only at sentence boundaries.
Model license CC BY-NC 4.0: noncommercial testing only.
"""
import json
import re
import subprocess
import traceback
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from transformers import AutoTokenizer, VitsModel

TEXT = """Natën e fundit në shtëpinë tonë të vjetër, ora në mur ndaloi në 03:17. Unë u zgjova sepse dikush po merrte frymë pranë derës. Mendova se ishte nëna. Thirra emrin e saj, por përgjigjja erdhi nga dhoma tjetër, shumë larg. Zëri ishte i saj, por përsëriste vetëm një fjali: “Mos e hap derën, ai është pas teje.” U ktheva ngadalë. Në pasqyrë pashë veten time në shtrat, ende në gjumë. Trupi im ishte atje, duke fjetur. Por unë isha zgjuar. Dhe diçka tjetër po qëndronte mbi mua, me fytyrën time, duke buzëqeshur. Pastaj ora filloi të rrihte përsëri. Një, dy, tre… dhe në goditjen e katërt, pasqyra u ça. Nga çarja doli një pëshpëritje: “Tani e mban ti radhën.” Unë vrapova drejt derës, por doreza nuk lëvizi. Nga ana tjetër, zëri im tha: “Nuk mund të dalësh. Ky është shtrati yt tani.” Drita u shua. Kur u ndez përsëri, isha në shtrat. Ora shënonte 03:17. Dhe dikush po trokiste lehtë në derë. Ishte zëri i nënës, duke qarë: “Hape, të lutem. Ai po më ndjek.” Por në pasqyrë, pas meje, qëndronte nëna ime. E vdekur. Dhe duke më bërë shenjë të mos përgjigjesha. Trokitja u ndal. Pastaj filloi përsëri, këtë herë nga brenda garderobës. Nga errësira doli frymëmarrja ime. Dhe zëri im tha: “Tani e mbaj mend. Ti nuk u zgjove kurrë.”"""
OUT=Path("albanian-tts-results")
OUT.mkdir(parents=True,exist_ok=True)
report={"model":"facebook/mms-tts-sqi","language":"Albanian","status":"started","license":"CC BY-NC 4.0 (noncommercial)","original_text":TEXT}
(OUT/"original_albanian_script.txt").write_text(TEXT+"\n",encoding="utf-8")
try:
    torch.set_num_threads(3)
    model=VitsModel.from_pretrained("facebook/mms-tts-sqi")
    model.eval()
    tokenizer=AutoTokenizer.from_pretrained("facebook/mms-tts-sqi")
    chunks=re.split(r"(?<=[.!?…])\s+(?=[A-ZÇË“])",TEXT)
    sr=int(model.config.sampling_rate)
    pieces=[]
    for i,chunk in enumerate(chunks):
        chunk=chunk.strip()
        if not chunk:continue
        # Spoken 03:17 often benefits from TTS-friendly text normalization.
        spoken=chunk.replace("03:17","tre e shtatëmbëdhjetë")
        inputs=tokenizer(spoken,return_tensors="pt")
        with torch.no_grad():
            audio=model(**inputs).waveform.squeeze().cpu().numpy().astype("float32")
        if audio.ndim!=1 or audio.size<100 or not np.isfinite(audio).all():
            raise ValueError(f"Invalid chunk {i}")
        pieces.append(audio)
        # 0.3 sec narrative pause between sentences, mildly longer after an ellipsis
        pieces.append(np.zeros(int(sr*(0.5 if chunk.endswith("…") else 0.3)),dtype="float32"))
        print("CHUNK_OK",i,len(chunk),round(len(audio)/sr,2),flush=True)
    if not pieces:raise ValueError("No audio produced")
    signal=np.concatenate(pieces)
    peak=float(np.max(np.abs(signal)))
    rms=float(np.sqrt(np.mean(signal**2)))
    duration=float(len(signal)/sr)
    if not(30<duration<600 and rms>0.0001 and peak<=1.1):raise ValueError("Audio validation failed")
    wav=OUT/"Natën_e_Fundit_MMS_Albanian.wav"
    mp3=OUT/"Natën_e_Fundit_MMS_Albanian.mp3"
    sf.write(wav,signal,sr)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav),"-codec:a","libmp3lame","-b:a","192k",str(mp3)],check=True)
    subprocess.run(["ffmpeg","-v","error","-i",str(mp3),"-f","null","-"],check=True)
    report.update({"status":"success","num_chunks":len(chunks),"sample_rate":sr,"duration":duration,"peak":peak,"rms":rms,"mp3_bytes":mp3.stat().st_size})
    print("ALBANIAN_TTS_SUCCESS",json.dumps(report,ensure_ascii=False),flush=True)
except BaseException as e:
    report.update({"status":"failure","error":str(e),"traceback":traceback.format_exc()})
    print("ALBANIAN_TTS_FAILURE",str(e),flush=True)
    raise
finally:
    (OUT/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
