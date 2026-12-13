#!/usr/bin/env python3
"""Independent TTS smoke tests; outputs generated waveforms and validation reports."""
import json, os, subprocess, sys, traceback, wave
from pathlib import Path
import numpy as np
import soundfile as sf
MODEL=sys.argv[1]
OUT=Path("tts-results")/MODEL
OUT.mkdir(parents=True,exist_ok=True)
TEXT="Listen closely. The same words can sound completely different. Every voice tells a new story, and this one has just begun."
def run():
    if MODEL=="kitten":
        from kittenml import KittenTTS
        model=KittenTTS("KittenML/kitten-tts-2-nano",weights="int4")
        audio=model.generate(TEXT,voice="Danny")
        sr=model.sample_rate
    elif MODEL=="qwen":
        import torch
        from qwen_tts import Qwen3TTSModel
        model=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",device_map="cpu",dtype=torch.float32,attn_implementation="eager")
        wavs,sr=model.generate_custom_voice(text=TEXT,language="English",speaker="Aiden",max_new_tokens=1024)
        audio=wavs[0]
    elif MODEL=="chatterbox":
        import torch
        import torchaudio as ta
        from chatterbox.tts_turbo import ChatterboxTurboTTS
        model=ChatterboxTurboTTS.from_pretrained(device="cpu",nano=True)
        reference="tts-results/reference.wav"
        wav=model.generate(TEXT,audio_prompt_path=reference)
        audio=wav.squeeze().detach().cpu().numpy()
        sr=model.sr
    else: raise ValueError(MODEL)
    audio=np.asarray(audio,dtype=np.float32).reshape(-1)
    if not np.all(np.isfinite(audio)):raise ValueError("Nonfinite samples")
    peak=float(np.max(np.abs(audio)))
    rms=float(np.sqrt(np.mean(audio**2)))
    duration=float(len(audio)/sr)
    if not(1<duration<120 and 0.0001<rms and peak<=1.1):raise ValueError(f"Bad waveform: {duration=} {rms=} {peak=}")
    sf.write(OUT/(MODEL+".wav"),audio,sr)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(OUT/(MODEL+".wav")),"-codec:a","libmp3lame","-b:a","192k",str(OUT/(MODEL+".mp3"))],check=True)
    subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1",str(OUT/(MODEL+".mp3"))],check=True)
    result={"model":MODEL,"status":"success","duration_s":duration,"sample_rate":sr,"peak":peak,"rms":rms,"text":TEXT}
    (OUT/"report.json").write_text(json.dumps(result,indent=2))
    print("RESULT",json.dumps(result))
try:run()
except Exception as e:
    err={"model":MODEL,"status":"error","error":str(e),"traceback":traceback.format_exc()}
    (OUT/"report.json").write_text(json.dumps(err,indent=2))
    print("RESULT",json.dumps(err))
    raise
