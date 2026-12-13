#!/usr/bin/env python3
"""CosyVoice3 Albanian reference demo free Space; test real full script."""
import json,traceback,subprocess,shutil
from pathlib import Path
import numpy as np
import soundfile as sf
from gradio_client import Client
TEXT="""Natën e fundit në shtëpinë tonë të vjetër, ora në mur ndaloi në 03:17. Unë u zgjova sepse dikush po merrte frymë pranë derës. Mendova se ishte nëna. Thirra emrin e saj, por përgjigjja erdhi nga dhoma tjetër, shumë larg. Zëri ishte i saj, por përsëriste vetëm një fjali: “Mos e hap derën, ai është pas teje.” U ktheva ngadalë. Në pasqyrë pashë veten time në shtrat, ende në gjumë. Trupi im ishte atje, duke fjetur. Por unë isha zgjuar. Dhe diçka tjetër po qëndronte mbi mua, me fytyrën time, duke buzëqeshur. Pastaj ora filloi të rrihte përsëri. Një, dy, tre… dhe në goditjen e katërt, pasqyra u ça. Nga çarja doli një pëshpëritje: “Tani e mban ti radhën.” Unë vrapova drejt derës, por doreza nuk lëvizi. Nga ana tjetër, zëri im tha: “Nuk mund të dalësh. Ky është shtrati yt tani.” Drita u shua. Kur u ndez përsëri, isha në shtrat. Ora shënonte 03:17. Dhe dikush po trokiste lehtë në derë. Ishte zëri i nënës, duke qarë: “Hape, të lutem. Ai po më ndjek.” Por në pasqyrë, pas meje, qëndronte nëna ime. E vdekur. Dhe duke më bërë shenjë të mos përgjigjesha. Trokitja u ndal. Pastaj filloi përsëri, këtë herë nga brenda garderobës. Nga errësira doli frymëmarrja ime. Dhe zëri im tha: “Tani e mbaj mend. Ti nuk u zgjove kurrë.”"""
OUT=Path("cosyvoice3-full-result")
OUT.mkdir(parents=True,exist_ok=True)
(OUT/"original_albanian_script.txt").write_text(TEXT+"\n",encoding="utf-8")
report={"engine":"CosyVoice3 Albanian adapted model","space":"nardi/cosyvoice3-albanian-tts","method":"public community Hugging Face Space API, NOT on-device inference","status":"started","text":TEXT,"test_input":"Natën e fundit në shtëpinë tonë të vjetër, ora në mur ndaloi në 03:17. Unë u zgjova sepse dikush po merrte frymë pranë derës."}
try:
    client=Client("nardi/cosyvoice3-albanian-tts",verbose=False)
    print("REQUESTING_FULL_COSYVOICE3_ALBANIAN_NARRATION",len(TEXT),flush=True)
    result=client.predict("Natën e fundit në shtëpinë tonë të vjetër, ora në mur ndaloi në 03:17. Unë u zgjova sepse dikush po merrte frymë pranë derës.","Male",None,"","", "Speak in a low, suspenseful and cinematic storytelling tone.",0.93,0.8,0.8,25,1986,api_name="/synthesize")
    print("PREDICT_RESULT",str(result)[:1000],flush=True)
    audio_path=Path(result if isinstance(result,str) else result[0])
    if not audio_path.exists():raise RuntimeError("API did not return a local audio file")
    samples,sr=sf.read(audio_path,dtype="float32")
    samples=np.asarray(samples,dtype=np.float32)
    if samples.ndim>1:samples=samples.mean(axis=-1)
    dur=len(samples)/sr
    peak=float(np.max(np.abs(samples))); rms=float(np.sqrt(np.mean(samples**2)))
    if not (10<dur<600 and rms>0.0001 and peak<1.2 and np.isfinite(samples).all()):raise ValueError("Invalid waveform metrics")
    wav=OUT/"Naten_e_Fundit_CosyVoice3_Albanian.wav"
    mp3=OUT/"Naten_e_Fundit_CosyVoice3_Albanian.mp3"
    sf.write(wav,samples,sr)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav),"-codec:a","libmp3lame","-b:a","192k",str(mp3)],check=True)
    subprocess.run(["ffmpeg","-v","error","-i",str(mp3),"-f","null","-"],check=True)
    report.update({"status":"success","duration_seconds":dur,"sample_rate":sr,"rms":rms,"mp3_bytes":mp3.stat().st_size})
    print("COSYVOICE3_ALBANIAN_SUCCESS",json.dumps(report,ensure_ascii=False),flush=True)
except BaseException as e:
    report.update({"status":"failed","error":str(e),"traceback":traceback.format_exc()})
    print("COSYVOICE3_ALBANIAN_FAILED",str(e),flush=True)
    raise
finally:
    (OUT/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
