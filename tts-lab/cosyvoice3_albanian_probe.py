#!/usr/bin/env python3
"""CosyVoice3 Albanian: identify live Space API and attempt full story synthesis.

This is REMOTE inference via the free community Gradio Space, not local offline
inference. Local model installation references are documented in the master ZIP.
"""
import json, os, re, sys, traceback
from pathlib import Path
from gradio_client import Client
OUT=Path("cosyvoice3-results")
OUT.mkdir(parents=True,exist_ok=True)
model="nardi/cosyvoice3-albanian-tts"
try:
    client=Client(model,verbose=True)
    spec=client.view_api(return_format="dict")
    (OUT/"gradio_api.json").write_text(json.dumps(spec,indent=2,ensure_ascii=False,default=str))
    print("API_SPEC",json.dumps(spec,ensure_ascii=False,default=str)[:14000],flush=True)
    # Need API exact arguments before making full-story calls. Read and log
    # startup's available Hugging Face Space files for reproducibility.
    from huggingface_hub import HfApi
    hub=HfApi()
    space_files=hub.list_repo_files(model,repo_type="space")
    model_files=hub.list_repo_files("nardi/cosyvoice3-albanian-llm")
    (OUT/"source_repo_files.json").write_text(json.dumps({
        "space":model,"space_files":space_files,
        "llm_repo":"nardi/cosyvoice3-albanian-llm","llm_files":model_files,
        "acoustics_repo":"FunAudioLLM/Fun-CosyVoice3-0.5B-2512"},indent=2))
    print("COSYVOICE_SPACE_CONNECTION_OK",flush=True)
except BaseException as e:
    (OUT/"error.json").write_text(json.dumps({"error":str(e),"traceback":traceback.format_exc()},indent=2))
    print("COSYVOICE_SPACE_ERROR",str(e),flush=True)
    raise
