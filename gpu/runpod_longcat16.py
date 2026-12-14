"""LongCat-Video-Avatar 1.6 no ComfyUI (nós ComfyUI-LongCat-Avatar, int8 ConvRot, 8 passos destilados) numa RTX 4090.

As falas de cada vídeo (NN-linha-XXX.wav, já com a pausa de 0,8 s) são emendadas num áudio só: o LongCat gera
um vídeo contínuo (segmentos de 93 quadros que continuam um do outro) e depois cada fala é cortada no seu lugar.
Assim não se paga um segmento quase vazio por fala, e a Kaien fica igual de uma fala para a outra.

    python runpod_longcat16.py --imagem avatar.png --falas falas/ --saida clipes/ --prompt prompt.txt
"""
import argparse
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

COMFY = "http://127.0.0.1:8188"
SAIDA_COMFY = Path("/comfy/output")
W, H = 832, 480  # balde 480p 16:9 da própria release
MODELO = "longcat-video-avatar/longcat_video_avatar_1.6_int8_convrot.safetensors"
DMD = "longcat-video-avatar/longcat_video_avatar_1.6_dmd_lora_bf16.safetensors"
OPSD = "longcat-video-avatar/longcat_video_avatar_1.6_opsd_lora_bf16.safetensors"


def get(c):
    with urllib.request.urlopen(COMFY + c, timeout=60) as r:
        return json.loads(r.read())


def post(c, corpo):
    req = urllib.request.Request(COMFY + c, data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"[longcat] ComfyUI recusou o grafo: {e.read().decode(errors='ignore')[:3000]}")


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                          "csv=p=0", str(p)]))


def grafo(audio_nome, texto, semente, prefixo, te, vae):
    return {
        "2": {"class_type": "LongCatAvatarModelLoader", "inputs": {"unet_name": MODELO}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": te, "type": "wan", "device": "default"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": texto, "clip": ["3", 0]}},
        "5": {"class_type": "VAELoader", "inputs": {"vae_name": vae}},
        "6": {"class_type": "LoadImage", "inputs": {"image": "kaien.png"}},
        "7": {"class_type": "LoadAudio", "inputs": {"audio": audio_nome}},
        "8": {"class_type": "AudioEncoderLoader", "inputs": {"audio_encoder_name": "whisper_large_v3_encoder_fp16.safetensors"}},
        "9": {"class_type": "LongCatAvatarAudioEncode", "inputs": {"audio_encoder": ["8", 0], "audio": ["7", 0]}},
        "10": {"class_type": "LongCatAvatarVideo", "inputs": {
            "model": ["2", 0], "positive": ["4", 0], "vae": ["5", 0], "audio_features": ["9", 0], "audio": ["7", 0],
            "start_image": ["6", 0], "dmd_lora": DMD, "opsd_lora": OPSD, "seed": semente, "width": W, "height": H,
            "max_segments": 0, "sampler_name": "euler", "mix_steps": 4, "mix_alpha": 1.0, "ref_img_index": 10,
            "encoder": "auto"}},
        "11": {"class_type": "SaveVideo", "inputs": {"video": ["10", 0], "filename_prefix": prefixo,
                                                      "format": "auto", "codec": "auto"}},
    }


def main():
    a = argparse.ArgumentParser()
    for x in ("imagem", "falas", "saida", "prompt"):
        a.add_argument(f"--{x}", required=True)
    a.add_argument("--semente", type=int, default=42)
    o = a.parse_args()
    Path(o.saida).mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", o.imagem, "-vf",
                    f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}",
                    "/comfy/input/kaien.png"], check=True)
    texto = Path(o.prompt).read_text(encoding="utf-8").strip()
    te = next((f for f in ("umt5_xxl_fp8_e4m3fn_scaled.safetensors", "umt5_xxl_fp16.safetensors")
               if Path("/comfy/models/text_encoders", f).exists()))
    vae = "wan_2.1_vae.safetensors"
    wavs = sorted(Path(o.falas).glob("*.wav"))
    videos = sorted({w.name.split("-")[0] for w in wavs})
    t_total = time.time()
    for nn in videos:
        meus = [w for w in wavs if w.name.startswith(nn + "-")]
        lista = Path(f"/tmp/{nn}.txt")
        lista.write_text("".join(f"file '{w.resolve()}'\n" for w in meus))
        junto = Path(f"/comfy/input/kaien-{nn}.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
                        "-ac", "1", "-ar", "24000", str(junto)], check=True)
        cortes, t0 = [], 0.0
        for w in meus:
            d = dur(w)
            cortes.append((w, t0, d))
            t0 += d
        t = time.time()
        pid = post("/prompt", {"prompt": grafo(junto.name, texto, o.semente, f"kaien/{nn}", te, vae),
                               "client_id": str(uuid.uuid4())})["prompt_id"]
        while True:
            time.sleep(10)
            h = get(f"/history/{pid}")
            if pid in h:
                st = h[pid].get("status", {})
                if st.get("status_str") == "error":
                    raise SystemExit(f"[longcat] erro no ComfyUI: {json.dumps(st)[:3000]}")
                if st.get("completed"):
                    break
            if time.time() - t > 3 * 3600:
                raise SystemExit("[longcat] passou de 3 h num vídeo")
        arqs = [SAIDA_COMFY / a.get("subfolder", "") / a["filename"]
                for out in h[pid]["outputs"].values() for k in ("images", "videos", "gifs") for a in out.get(k, [])]
        bruto = [p for p in arqs if p.suffix in (".mp4", ".webm", ".mov", ".mkv")][0]
        for w, ini, d in cortes:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ini:.3f}", "-i", str(bruto), "-ss",
                            f"{ini:.3f}", "-i", str(junto), "-map", "0:v", "-map", "1:a", "-t", f"{d:.3f}", "-r", "25",
                            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac",
                            "-b:a", "192k", str(Path(o.saida) / w.with_suffix(".mp4").name)], check=True)
        g = time.time() - t
        print(f"[longcat] vídeo {nn}: {len(meus)} falas, {t0:.0f}s de fala, {g:.0f}s de GPU ({g / max(t0, 1):.1f} s por s)",
              flush=True)
    print(f"[longcat] total {time.time() - t_total:.0f}s", flush=True)


if __name__ == "__main__":
    main()
