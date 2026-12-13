#!/usr/bin/env python3
"""Real offline-capable ElevenLabs-alternative TTS evaluation, English sample."""
import json, sys, traceback, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
MODEL=sys.argv[1]
OUT=Path("advanced-voice-results")/MODEL
OUT.mkdir(parents=True,exist_ok=True)
TEXT="Listen closely. The same words can sound completely different. Every voice tells a new story, and this one has just begun."
def synthesize():
    if MODEL=="qwen-voice-design":
        import torch
        from qwen_tts import Qwen3TTSModel
        model=Qwen3TTSModel.from_pretrained(
            "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
            device_map="cpu",
            dtype=torch.float32,
            attn_implementation="eager",
        )
        audio,sr=model.generate_voice_design(
            text=TEXT,
            language="English",
            instruct="A natural cinematic male narrator with a rich, deep, resonant baritone, delicate breath texture, measured pacing, expressive human intonation, clear articulation, restrained dramatic power. A wholly original voice.",
            max_new_tokens=1024
        )
        waveform=audio[0]
    elif MODEL=="chatterbox-v3":
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        model=ChatterboxMultilingualTTS.from_pretrained(device="cpu",t3_model="v3")
        output=model.generate(TEXT,language_id="en")
        waveform=output.squeeze().detach().cpu().numpy()
        sr=model.sr
    else:
        raise ValueError(f"Unknown model: {MODEL}")
    wav=np.asarray(waveform,dtype=np.float32).reshape(-1)
    if wav.size<10000 or not np.isfinite(wav).all():
        raise ValueError("Invalid waveform")
    peak=float(np.max(np.abs(wav)))
    rms=float(np.sqrt(np.mean(wav**2)))
    duration=float(wav.size/sr)
    if not(1.0<duration<120.0 and rms>0.0001 and peak<=1.1):
        raise ValueError(f"Unexpected audio metrics: {duration=} {rms=} {peak=}")
    wav_path=OUT/(MODEL+".wav")
    mp3_path=OUT/(MODEL+".mp3")
    sf.write(str(wav_path),wav,int(sr))
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav_path),"-codec:a","libmp3lame","-b:a","192k",str(mp3_path)],check=True)
    subprocess.run(["ffmpeg","-v","error","-i",str(mp3_path),"-f","null","-"],check=True)
    probe=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration,size","-of","json",str(mp3_path)],check=True,capture_output=True,text=True)
    r={"engine":MODEL,"status":"success","text":TEXT,"duration_seconds":duration,"sample_rate":int(sr),"peak":peak,"rms":rms,"mp3_size":mp3_path.stat().st_size,"ffprobe":json.loads(probe.stdout)}
    (OUT/"report.json").write_text(json.dumps(r,indent=2))
    print("SYNTHESIS_SUCCESS",json.dumps(r),flush=True)
try:
    synthesize()
except BaseException as e:
    d={"engine":MODEL,"status":"error","error":str(e),"traceback":traceback.format_exc()}
    (OUT/"report.json").write_text(json.dumps(d,indent=2))
    print("SYNTHESIS_ERROR",json.dumps(d),flush=True)
    raise
