"""Roda o LongCat-Video-Avatar 1.6 no ComfyUI do pod (pela URL de proxy da RunPod) e baixa o MP4.

Uso: python comfy.py <pod_id> <imagem> <audio.wav> <saida.mp4> [--prompt arquivo.txt] [--w 1280 --h 720] [--seed 42]
     [--segmentos N]  (N>0 para só um pedaço, ex.: teste)
Mede o tempo de GPU e imprime "s de GPU por s de vídeo".
"""
import argparse, json, mimetypes, time, urllib.parse, urllib.request, uuid, wave
from pathlib import Path

MODELO = "longcat-video-avatar/longcat_video_avatar_1.6_int8_convrot.safetensors"
DMD = "longcat-video-avatar/longcat_video_avatar_1.6_dmd_lora_bf16.safetensors"
OPSD = "longcat-video-avatar/longcat_video_avatar_1.6_opsd_lora_bf16.safetensors"


def workflow(img, aud, prompt, w, h, seed, segs, prefixo):
    """O example_workflows/longcat_avatar_video.json do node, em formato API."""
    return {
        "2": {"class_type": "LongCatAvatarModelLoader", "inputs": {"unet_name": MODELO}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp16.safetensors", "type": "wan", "device": "default"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": prompt}},
        "5": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
        "6": {"class_type": "LoadImage", "inputs": {"image": img}},
        "7": {"class_type": "LoadAudio", "inputs": {"audio": aud}},
        "8": {"class_type": "AudioEncoderLoader", "inputs": {"audio_encoder_name": "whisper_large_v3_encoder_fp16.safetensors"}},
        "9": {"class_type": "LongCatAvatarAudioEncode", "inputs": {"audio_encoder": ["8", 0], "audio": ["7", 0]}},
        "10": {"class_type": "LongCatAvatarVideo", "inputs": {
            "model": ["2", 0], "positive": ["4", 0], "vae": ["5", 0], "audio_features": ["9", 0], "audio": ["7", 0],
            "start_image": ["6", 0], "dmd_lora": DMD, "opsd_lora": OPSD, "seed": seed, "width": w, "height": h,
            "max_segments": segs, "sampler_name": "euler", "mix_steps": int(__import__("os").environ.get("MIX_STEPS", 4)),
            "mix_alpha": float(__import__("os").environ.get("MIX_ALPHA", 1.0)), "ref_img_index": 10,
            "encoder": "auto"}},
        "11": {"class_type": "SaveVideo", "inputs": {"video": ["10", 0], "filename_prefix": prefixo,
                                                       "format": "auto", "codec": "auto"}},
    }


def pedir(url, dados=None, headers=None, timeout=90):
    """HTTP pelo curl: no Windows o urllib leva ~40 s por chamada no proxy da Runpod (e o proxy recusa o
    User-Agent do Python com 403). Corpo vai pelo stdin."""
    import subprocess
    cmd = ["curl", "-sS", "--fail-with-body", "-4", "--max-time", str(timeout), "-A", "Mozilla/5.0 estudio-avatares"]
    for k, v in (headers or {}).items(): cmd += ["-H", f"{k}: {v}"]
    if dados is not None: cmd += ["--data-binary", "@-"]
    r = subprocess.run(cmd + [url], input=dados, capture_output=True)
    if r.returncode: raise RuntimeError(f"curl {r.returncode} {url}: {r.stderr.decode(errors='replace')[:300]} {r.stdout[:300]!r}")
    return r.stdout


def enviar(base, arq: Path):
    """POST /upload/image (serve para qualquer arquivo; vai para a pasta input)."""
    b = uuid.uuid4().hex
    tipo = mimetypes.guess_type(arq.name)[0] or "application/octet-stream"
    corpo = (f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{arq.name}\"\r\n"
             f"Content-Type: {tipo}\r\n\r\n").encode() + arq.read_bytes() + \
            f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{b}--\r\n".encode()
    r = json.loads(pedir(base + "/upload/image", corpo, {"Content-Type": f"multipart/form-data; boundary={b}"}, 300))
    return r["name"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pod"); ap.add_argument("imagem"); ap.add_argument("audio"); ap.add_argument("saida")
    ap.add_argument("--prompt"); ap.add_argument("--w", type=int, default=1280); ap.add_argument("--h", type=int, default=720)
    ap.add_argument("--seed", type=int, default=42); ap.add_argument("--segmentos", type=int, default=0)
    a = ap.parse_args()
    base = f"https://{a.pod}-8188.proxy.runpod.net"
    prompt = Path(a.prompt).read_text(encoding="utf-8").strip() if a.prompt else \
        Path(__file__).parent.parent.joinpath("estudio-avatar/avatares/walt-prompt.txt").read_text(encoding="utf-8").strip()
    img = enviar(base, Path(a.imagem)); aud = enviar(base, Path(a.audio))
    with wave.open(a.audio) as w: dur = w.getnframes() / w.getframerate()
    prefixo = f"walt/{Path(a.saida).stem}"
    wf = workflow(img, aud, prompt, a.w, a.h, a.seed, a.segmentos, prefixo)
    r = json.loads(pedir(base + "/prompt", json.dumps({"prompt": wf, "client_id": uuid.uuid4().hex}).encode(),
                         {"Content-Type": "application/json"}))
    if r.get("node_errors"): raise SystemExit(json.dumps(r["node_errors"], indent=1))
    pid, t0 = r["prompt_id"], time.time()
    print(f"enviado {pid}: {dur:.1f}s de áudio a {a.w}x{a.h}", flush=True)
    while True:
        time.sleep(15)
        try:
            h = json.loads(pedir(f"{base}/history/{pid}"))
        except Exception as e:
            print("aguardando (", type(e).__name__, ")", flush=True); continue
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                raise SystemExit("erro no ComfyUI: " + json.dumps(st.get("messages"))[:3000])
            if st.get("completed"): break
        print(f"  {time.time() - t0:.0f}s ...", flush=True)
    gpu = time.time() - t0
    arqs = [f for saida in h[pid]["outputs"].values() for k in ("videos", "images", "gifs") for f in saida.get(k, [])]
    if not arqs: raise SystemExit("sem arquivo de saída: " + json.dumps(h[pid]["outputs"])[:1000])
    f = arqs[0]
    q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""), "type": f.get("type", "output")})
    Path(a.saida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.saida).write_bytes(pedir(f"{base}/view?{q}", timeout=600))
    print(f"pronto: {a.saida}  GPU {gpu:.0f}s para {dur:.1f}s de vídeo = {gpu / dur:.1f} s de GPU por s")


if __name__ == "__main__":
    main()
