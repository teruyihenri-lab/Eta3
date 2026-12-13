#!/usr/bin/env python3
"""Real Ming-3.0-TTS 0.5B speech synthesis and audio verification.

Runs upstream official infer.py with its openly licensed checkpoint. Never
claims success unless a new waveform and decodable MP3 are produced.
"""
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path.cwd()
OUT = ROOT / "ming-results"
OUT.mkdir(exist_ok=True)
WAV = OUT / "Ming3_TTS_05_Real.wav"
MP3 = OUT / "Ming3_TTS_05_Real.mp3"
TEXT = "Listen closely. Every voice tells a new story."
MODEL = "inclusionAI/Ming-3.0-tts-0.5B"

report = {
    "engine": "Ming-3.0-TTS 0.5B",
    "checkpoint": MODEL,
    "license": "MIT (code and checkpoint)",
    "status": "started",
    "text": TEXT,
    "execution": "GitHub Actions ubuntu-latest CPU, no paid API",
}
try:
    args = [
        sys.executable, str(ROOT / "ming-upstream" / "infer.py"),
        "--model_path", MODEL,
        "--task", "IP", "--ip", "UK_George",
        "--use_zero_spk_emb",
        "--device", "cpu",
        "--no_text_normalization",
        "--text", TEXT,
        "--output", str(WAV),
    ]
    print("SYNTHESIS_COMMAND", " ".join(args), flush=True)
    subprocess.run(args, cwd=ROOT, check=True, timeout=2200)
    if not WAV.exists() or WAV.stat().st_size < 20000:
        raise RuntimeError("No substantial WAV was generated")
    signal, sr = sf.read(WAV, dtype="float32")
    signal = np.asarray(signal, dtype=np.float32)
    peak = float(np.max(np.abs(signal)))
    rms = float(np.sqrt(np.mean(signal ** 2)))
    duration = float(len(signal) / sr)
    if not (np.all(np.isfinite(signal)) and 2.0 < duration < 90.0 and rms > 0.0001 and peak <= 1.1):
        raise RuntimeError(f"Waveform failed checks: {sr=} {duration=} {rms=} {peak=}")
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(WAV),"-codec:a","libmp3lame",
                    "-b:a","192k",str(MP3)], check=True)
    subprocess.run(["ffmpeg","-v","error","-i",str(MP3),"-f","null","-"], check=True)
    stats = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration,size",
                            "-of","json",str(MP3)],check=True,capture_output=True,text=True)
    report.update({"status":"success","sample_rate":int(sr),"duration_s":duration,
                   "peak":peak,"rms":rms,"wav_bytes":WAV.stat().st_size,
                   "mp3_bytes":MP3.stat().st_size,
                   "ffprobe":json.loads(stats.stdout)})
    print("MING_SUCCESS",json.dumps(report),flush=True)
except BaseException as e:
    report.update({"status":"failure","error":str(e),"traceback":traceback.format_exc()})
    print("MING_FAILURE",json.dumps(report),flush=True)
    raise
finally:
    (OUT / "report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
