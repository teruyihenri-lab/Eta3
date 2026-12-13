#!/usr/bin/env python3
"""Verify ComfyUI --cpu generated a real PNG via its native /prompt API."""
import json,sys,time,urllib.request,urllib.error,subprocess
from pathlib import Path
from PIL import Image,ImageStat
root=Path.cwd()
comfy=root/"ComfyUI"
out=root/"comfy-cpu-results";out.mkdir(exist_ok=True)
log=(out/"comfy-server.log").open("w")
prompt="Photorealistic photo of a red fox in a misty green forest at sunrise, realistic detailed fur, amber eyes, shallow depth of field, sunlight, cinematic 50mm lens"
neg="cartoon, illustration, drawing, blur, watermark, text"
info={"runner":"GitHub Actions ubuntu-latest CPU","device":"cpu","engine":"ComfyUI native API","checkpoint":"segmind/tiny-sd","prompt":prompt,"status":"started"}
def api(path,payload=None):
    data=json.dumps(payload).encode() if payload is not None else None
    rq=urllib.request.Request("http://127.0.0.1:8188"+path,data=data,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(rq,timeout=25) as x:return json.loads(x.read())
g={
"1":{"class_type":"DiffusersLoader","inputs":{"model_path":"segmind-tiny-sd"}},
"2":{"class_type":"CLIPTextEncode","inputs":{"text":prompt,"clip":["1",1]}},
"3":{"class_type":"CLIPTextEncode","inputs":{"text":neg,"clip":["1",1]}},
"4":{"class_type":"EmptyLatentImage","inputs":{"width":384,"height":384,"batch_size":1}},
"5":{"class_type":"KSampler","inputs":{"model":["1",0],"positive":["2",0],"negative":["3",0],"latent_image":["4",0],"seed":142857,"steps":12,"cfg":7.0,"sampler_name":"euler","scheduler":"normal","denoise":1.0}},
"6":{"class_type":"VAEDecode","inputs":{"samples":["5",0],"vae":["1",2]}},
"7":{"class_type":"SaveImage","inputs":{"filename_prefix":"ComfyUI_CPU_Fox","images":["6",0]}}
}
(out/"workflow_api.json").write_text(json.dumps(g,indent=2))
server=None
try:
    import torch
    assert not torch.cuda.is_available()
    torch.set_num_threads(4)
    server=subprocess.Popen([sys.executable,"main.py","--cpu","--listen","127.0.0.1","--port","8188","--disable-auto-launch","--output-directory",str(out)],cwd=comfy,stdout=log,stderr=subprocess.STDOUT)
    start=time.monotonic()
    while time.monotonic()-start<180:
        if server.poll() is not None:raise RuntimeError("Server exited: "+str(server.returncode))
        try:
            a=api("/object_info/DiffusersLoader")
            if "DiffusersLoader" in a:break
        except Exception:pass
        time.sleep(2)
    else:raise TimeoutError("ComfyUI server did not start")
    print("COMFYUI_CPU_SERVER_READY",flush=True)
    job=api("/prompt",{"prompt":g,"client_id":"test-cpu"})
    if "prompt_id" not in job:raise RuntimeError("Prompt submission failed: "+repr(job))
    print("COMFYUI_CPU_JOB_SUBMITTED",job["prompt_id"],flush=True)
    start=time.monotonic()
    while time.monotonic()-start<1800:
        if server.poll() is not None:raise RuntimeError("Server exited in generation")
        h=api("/history/"+job["prompt_id"])
        if job["prompt_id"] in h:
            (out/"history.json").write_text(json.dumps(h[job["prompt_id"]],indent=2))
            if h[job["prompt_id"]].get("status",{}).get("status_str")=="error":
                raise RuntimeError("ComfyUI job failed: "+json.dumps(h[job["prompt_id"]]["status"])[:1000])
            pics=list(out.glob("ComfyUI_CPU_Fox_*.png"))
            if not pics:raise RuntimeError("Job returned but saved no PNG")
            img=Image.open(pics[0]).convert("RGB")
            stats=ImageStat.Stat(img)
            if img.width<256 or img.height<256 or min(stats.stddev)<2:raise RuntimeError("Invalid image quality metrics")
            info.update({"status":"success","image":pics[0].name,"width":img.width,"height":img.height,"stddev":stats.stddev,"duration_sec":round(time.monotonic()-start,1)})
            print("COMFYUI_CPU_IMAGE_SUCCESS",json.dumps(info),flush=True)
            break
        time.sleep(4)
    else:raise TimeoutError("Image job timed out")
except BaseException as ex:
    info.update({"status":"failure","error":str(ex)})
    print("COMFYUI_CPU_IMAGE_ERROR",repr(ex),flush=True)
    raise
finally:
    (out/"run_info.json").write_text(json.dumps(info,indent=2))
    if server and server.poll() is None:server.terminate()
    log.close()
    print("SERVER_LOG_TAIL", (out/"comfy-server.log").read_text(errors="replace")[-9000:],flush=True)
