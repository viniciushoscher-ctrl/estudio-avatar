"""Falas da Kaien com LTX-2.3 (imagem + áudio -> vídeo com lipsync) no ComfyUI do pod da RunPod.

Grafo = template oficial "video_ltx2_3_ia2v" do ComfyUI (2 etapas: 640x360 e depois x2 = 1280x720),
sem o gerador automático de prompt. Os nomes das entradas de cada nó vêm do /object_info do próprio
ComfyUI, na ordem dos widgets do template (assim não depende de adivinhar nomes).
Cada fala SEMPRE parte da imagem original do avatar.

    python runpod_ltx.py --imagem avatar.png --falas falas/ --saida clipes/ --prompt prompt.txt
"""
import argparse
import json
import math
import subprocess
import time
import urllib.parse
import urllib.request
import uuid
import wave
from pathlib import Path

COMFY = "http://127.0.0.1:8188"
SAIDA_COMFY = Path("/comfy/output")
CKPT = "ltx-2.3-22b-dev-fp8.safetensors"
LORA = "ltx_2.3_22b_distilled_1.1_lora_dynamic_fro09_avg_rank_111_bf16.safetensors"
TE = "gemma_3_12B_it_fp4_mixed.safetensors"
UPS = "ltx-2.3-spatial-upscaler-x2-1.1.safetensors"
FPS = 24
LARG, ALT = 1280, 720
NEGATIVO = ("pc game, console game, video game, cartoon, childish, ugly, text, subtitles, captions, letters, "
            "watermark, logo, frozen face, static mouth, closed mouth while speaking, laughing, distorted teeth")

# (id, classe, widgets do template, ligações)
GRAFO = [
    ("ckpt", "CheckpointLoaderSimple", [CKPT], {}),
    ("lora", "LoraLoaderModelOnly", [LORA, 0.5], {"model": ["ckpt", 0]}),
    ("te", "LTXAVTextEncoderLoader", [TE, CKPT, "default"], {}),
    ("pos", "CLIPTextEncode", [""], {"clip": ["te", 0]}),
    ("neg", "CLIPTextEncode", [NEGATIVO], {"clip": ["te", 0]}),
    ("cond", "LTXVConditioning", [FPS], {"positive": ["pos", 0], "negative": ["neg", 0]}),
    ("img", "LoadImage", ["kaien.png", "image"], {}),
    ("pre", "LTXVPreprocess", [18], {"image": ["img", 0]}),
    ("vazio", "EmptyLTXVLatentVideo", [LARG // 2, ALT // 2, 97, 1], {}),
    ("i2v1", "LTXVImgToVideoInplace", [0.7, False], {"vae": ["ckpt", 2], "image": ["pre", 0], "latent": ["vazio", 0]}),
    ("aud", "LoadAudio", ["fala.wav", None, None], {}),
    ("trim", "TrimAudioDuration", [0, 60], {"audio": ["aud", 0]}),
    ("avae", "LTXVAudioVAELoader", [CKPT], {}),
    ("aenc", "LTXVAudioVAEEncode", [], {"audio": ["trim", 0], "audio_vae": ["avae", 0]}),
    ("masc", "SolidMask", [0, LARG, ALT], {}),
    ("nm", "SetLatentNoiseMask", [], {"samples": ["aenc", 0], "mask": ["masc", 0]}),
    ("cat1", "LTXVConcatAVLatent", [], {"video_latent": ["i2v1", 0], "audio_latent": ["nm", 0]}),
    ("ruido1", "RandomNoise", [42, "fixed"], {}),
    ("g1", "CFGGuider", [1], {"model": ["lora", 0], "positive": ["cond", 0], "negative": ["cond", 1]}),
    ("amostr", "KSamplerSelect", ["euler"], {}),
    ("sig1", "ManualSigmas", ["1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"], {}),
    ("s1", "SamplerCustomAdvanced", [], {"noise": ["ruido1", 0], "guider": ["g1", 0], "sampler": ["amostr", 0],
                                         "sigmas": ["sig1", 0], "latent_image": ["cat1", 0]}),
    ("sep1", "LTXVSeparateAVLatent", [], {"av_latent": ["s1", 0]}),
    ("crop", "LTXVCropGuides", [], {"positive": ["cond", 0], "negative": ["cond", 1], "latent": ["sep1", 0]}),
    ("upm", "LatentUpscaleModelLoader", [UPS], {}),
    ("ups", "LTXVLatentUpsampler", [], {"samples": ["sep1", 0], "upscale_model": ["upm", 0], "vae": ["ckpt", 2]}),
    ("i2v2", "LTXVImgToVideoInplace", [1, False], {"vae": ["ckpt", 2], "image": ["pre", 0], "latent": ["ups", 0]}),
    ("cat2", "LTXVConcatAVLatent", [], {"video_latent": ["i2v2", 0], "audio_latent": ["sep1", 1]}),
    ("ruido2", "RandomNoise", [42, "fixed"], {}),
    ("g2", "CFGGuider", [1], {"model": ["lora", 0], "positive": ["crop", 0], "negative": ["crop", 1]}),
    ("sig2", "ManualSigmas", ["0.85, 0.7250, 0.4219, 0.0"], {}),
    ("s2", "SamplerCustomAdvanced", [], {"noise": ["ruido2", 0], "guider": ["g2", 0], "sampler": ["amostr", 0],
                                         "sigmas": ["sig2", 0], "latent_image": ["cat2", 0]}),
    ("sep2", "LTXVSeparateAVLatent", [], {"av_latent": ["s2", 0]}),
    ("dec", "VAEDecodeTiled", [768, 64, 4096, 4], {"samples": ["sep2", 0], "vae": ["ckpt", 2]}),
    ("adec", "LTXVAudioVAEDecode", [], {"samples": ["sep2", 1], "audio_vae": ["avae", 0]}),
    ("vid", "CreateVideo", [FPS, "auto", "sRGB"], {"images": ["dec", 0], "audio": ["adec", 0]}),
    ("salvar", "SaveVideo", ["kaien/fala", "auto", "auto", "auto"], {"video": ["vid", 0]}),
]
WIDGET = {"INT", "FLOAT", "STRING", "BOOLEAN", "COMBO"}


def get(caminho):
    with urllib.request.urlopen(COMFY + caminho, timeout=60) as r:
        return json.loads(r.read())


def post(caminho, corpo):
    req = urllib.request.Request(COMFY + caminho, data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"[ltx] ComfyUI recusou o grafo: {e.read().decode(errors='ignore')[:3000]}")


def enviar_arquivo(caminho, nome):
    """Coloca o arquivo direto na pasta input do ComfyUI (mesma máquina)."""
    destino = Path("/comfy/input") / nome
    destino.write_bytes(Path(caminho).read_bytes())
    return nome


def montar_grafo(info, valores):
    """valores: {id: {nome_entrada: valor}} para trocar o que o template trazia."""
    prompt = {}
    for nid, classe, widgets, ligacoes in GRAFO:
        if classe not in info:
            raise SystemExit(f"[ltx] o ComfyUI não tem o nó {classe}")
        entradas = {}
        spec = info[classe]["input"]
        ordem = list(spec.get("required", {}).items()) + list(spec.get("optional", {}).items())
        fila = list(widgets)
        for nome, defin in ordem:
            if nome in ligacoes:
                continue
            tipo = defin[0] if isinstance(defin, (list, tuple)) and defin else defin
            eh_widget = isinstance(tipo, list) or tipo in WIDGET
            if not eh_widget or not fila:
                continue
            entradas[nome] = fila.pop(0)
            opcoes = defin[1] if isinstance(defin, (list, tuple)) and len(defin) > 1 and isinstance(defin[1], dict) else {}
            if opcoes.get("control_after_generate") or nome in ("seed", "noise_seed"):
                if fila and fila[0] in ("fixed", "randomize", "increment", "decrement"):
                    fila.pop(0)
        entradas = {k: v for k, v in entradas.items() if v is not None}
        entradas.update(valores.get(nid, {}))
        for nome, origem in ligacoes.items():
            entradas[nome] = origem
        prompt[nid] = {"class_type": classe, "inputs": entradas}
    return prompt


def duracao_wav(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def gerar(info, imagem_nome, wav, texto, saida, semente):
    dur = duracao_wav(wav)
    quadros = 8 * math.ceil(dur * FPS / 8) + 1          # LTX exige 8k+1 quadros
    alvo = (quadros - 1) / FPS
    pad = Path(f"/tmp/{wav.stem}-pad.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", f"apad=whole_dur={alvo:.3f}",
                    "-ar", "48000", "-ac", "2", str(pad)], check=True)
    nome_aud = enviar_arquivo(pad, f"{wav.stem}.wav")
    valores = {
        "pos": {"text": texto},
        "img": {"image": imagem_nome},
        "aud": {"audio": nome_aud},
        "trim": {"duration": alvo, "start_index": 0},
        "vazio": {"width": LARG // 2, "height": ALT // 2, "length": quadros, "batch_size": 1},
        "masc": {"value": 0.0, "width": LARG, "height": ALT},
        "ruido1": {"noise_seed": semente},
        "salvar": {"filename_prefix": f"kaien/{wav.stem}"},
    }
    grafo = montar_grafo(info, valores)
    pid = post("/prompt", {"prompt": grafo, "client_id": str(uuid.uuid4())})["prompt_id"]
    t = time.time()
    while True:
        time.sleep(5)
        h = get(f"/history/{pid}")
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                raise SystemExit(f"[ltx] erro no ComfyUI: {json.dumps(st)[:3000]}")
            if st.get("completed"):
                break
        if time.time() - t > 1800:
            raise SystemExit("[ltx] passou de 30 min numa fala")
    arqs = []
    for out in h[pid]["outputs"].values():
        for chave in ("images", "videos", "gifs"):
            for a in out.get(chave, []):
                arqs.append(SAIDA_COMFY / a.get("subfolder", "") / a["filename"])
    bruto = [a for a in arqs if a.suffix in (".mp4", ".webm", ".mov")][0]
    # vídeo a 25 fps, cortado no tamanho exato da fala, com o áudio original (alinha com a montagem)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(bruto), "-i", str(wav), "-map", "0:v",
                    "-map", "1:a", "-t", f"{dur:.3f}", "-r", "25", "-c:v", "libx264", "-crf", "16",
                    "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(saida)],
                   check=True)
    print(f"[ltx] {wav.name}: {dur:.1f}s de fala, {quadros} quadros, {time.time() - t:.0f}s de GPU", flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--imagem", required=True)
    a.add_argument("--falas", required=True)
    a.add_argument("--saida", required=True)
    a.add_argument("--prompt", required=True, help="arquivo com o texto do prompt")
    a.add_argument("--semente", type=int, default=225158785956033)
    o = a.parse_args()
    Path(o.saida).mkdir(parents=True, exist_ok=True)
    wavs = sorted(Path(o.falas).glob("*.wav"))
    if not wavs:
        print("[ltx] nenhuma fala", flush=True)
        return
    # imagem: centro 16:9 em 1280x720 e lado maior 1536 (o que o template faz com os nós de resize)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", o.imagem, "-vf",
                    "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,scale=1536:864:flags=lanczos",
                    "/comfy/input/kaien.png"], check=True)
    texto = Path(o.prompt).read_text(encoding="utf-8").strip()
    info = get("/object_info")
    for w in wavs:
        gerar(info, "kaien.png", w, texto, Path(o.saida) / w.with_suffix(".mp4").name, o.semente)


if __name__ == "__main__":
    main()
