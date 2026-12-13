"""LongCat-Video-Avatar 1.5 no pod da RunPod (mesma receita do gpu/kenji_longcat.py, sem Modal).

Uso (dentro do pod, venv /venv/lc):
    python runpod_longcat.py --imagem avatar.png --falas falas/ --saida clipes/ --prompt "..."
"""
import argparse
import math
import os
import sys
import tempfile
import time
from pathlib import Path

FPS, QUADROS, COND = 25, 125, 13


def remendar_app():
    """Pesos completos bf16 em vez do INT8 do Space (o INT8 dava dentes verdes e lábios roxos)."""
    f = Path("/longcat/app.py")
    s = f.read_text()
    if "_M.from_pretrained" in s:
        return
    s = s.replace('"base_model_int8/*",', '"base_model_int8/*", "base_model/*",')
    s = s.replace(
        'dit = load_quantized_dit(str(AVATAR_DIR), subfolder="base_model_int8", cp_split_hw=CP_SPLIT_HW)',
        "from longcat_video.modules.avatar.longcat_video_dit_avatar import LongCatVideoAvatarTransformer3DModel as _M\n"
        "dit = (load_quantized_dit(str(AVATAR_DIR), subfolder=\"base_model_int8\", cp_split_hw=CP_SPLIT_HW) "
        "if os.environ.get(\"AVATAR_PESOS\", \"bf16\") == \"int8\" else _M.from_pretrained(str(AVATAR_DIR), "
        "subfolder=\"base_model\", cp_split_hw=CP_SPLIT_HW, torch_dtype=torch_dtype, enable_flashattn2=False, "
        "enable_flashattn3=False, enable_bsa=False, enable_xformers=True))")
    s = s.replace('if not (AVATAR_DIR / "base_model_int8" / "config.json").exists():',
                  'if not (AVATAR_DIR / "base_model" / "config.json").exists():')
    assert "_M.from_pretrained" in s and '"base_model/*"' in s
    f.write_text(s)


def carregar():
    os.environ.setdefault("WEIGHTS_DIR", "/pesos/longcat")
    os.environ.setdefault("HF_HUB_ENABLE_HF_TRANSFER", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    remendar_app()
    os.chdir("/longcat")
    sys.path.insert(0, "/longcat")
    import torch
    import longcat_video.pipeline_longcat_video_avatar as P

    class TextoNaCPU:
        def __init__(self, m):
            self.m, self.config, self.dtype = m.eval(), m.config, m.dtype

        def to(self, *_a, **_k):
            return self

        def __call__(self, ids, mask):
            with torch.no_grad():
                return self.m(ids.cpu(), mask.cpu())

    mover = P.LongCatVideoAvatarPipeline.to

    def mover_sem_t5(pipe, device):
        t5, pipe.text_encoder = pipe.text_encoder, None
        mover(pipe, device)
        pipe.text_encoder = t5 if isinstance(t5, TextoNaCPU) else TextoNaCPU(t5)
        return pipe

    P.LongCatVideoAvatarPipeline.to = mover_sem_t5
    import app as lc  # baixa os pesos na 1ª vez e monta o pipeline na GPU
    return lc


def gerar(lc, foto_path, aud_path, prompt, seed=42, resolucao="720p", aceleracao="Exact 8-step"):
    import numpy as np
    import torch
    from PIL import Image

    tmp = Path(tempfile.mkdtemp())
    fala, sr = lc._load_audio_16k(str(aud_path))
    dur = len(fala) / sr
    quadros_fala = math.ceil(dur * FPS)
    trechos = 1 + max(0, math.ceil((quadros_fala - QUADROS) / (QUADROS - COND)))
    total = QUADROS + (trechos - 1) * (QUADROS - COND)
    print(f"[longcat] {aud_path.name}: {dur:.1f}s -> {trechos} trecho(s)", flush=True)
    emb = lc._prepare_audio_embedding(str(aud_path), lc.VOCAL_MODE_FAST, total, FPS, 1, lambda *a, **k: None)
    lc._configure_dit_acceleration(aceleracao)
    gen = torch.Generator(device=lc.device).manual_seed(int(seed))
    foto = Image.open(foto_path).convert("RGB")
    with torch.inference_mode():
        saida, latente = lc.pipe.generate_ai2v(
            image=foto, prompt=prompt, negative_prompt=lc.NEGATIVE_PROMPT, resolution=resolucao,
            num_frames=QUADROS, num_inference_steps=8, text_guidance_scale=1.0,
            audio_guidance_scale=1.0, output_type="both", generator=gen,
            audio_emb=emb[:, :QUADROS], use_distill=True)
        atual = [Image.fromarray((q * 255).astype(np.uint8)) for q in saida[0]]
        todos = list(atual)
        ref = latente[:, :, :1].clone()
        largura, altura = atual[0].size
        inicio = 0
        del saida
        torch.cuda.empty_cache()
        for _ in range(1, trechos):
            inicio += QUADROS - COND
            saida, latente = lc.pipe.generate_avc(
                video=atual, video_latent=latente, prompt=prompt, negative_prompt=lc.NEGATIVE_PROMPT,
                height=altura, width=largura, num_frames=QUADROS, num_cond_frames=COND,
                num_inference_steps=8, text_guidance_scale=1.0, audio_guidance_scale=1.0, generator=gen,
                output_type="both", use_kv_cache=True, offload_kv_cache=True, enhance_hf=False,
                audio_emb=emb[:, inicio:inicio + QUADROS], ref_latent=ref, ref_img_index=10,
                mask_frame_range=3, use_distill=True)
            atual = [Image.fromarray((q * 255).astype(np.uint8)) for q in saida[0]]
            todos.extend(atual[COND:])
            del saida
            torch.cuda.empty_cache()
    quadros = np.stack([np.asarray(q) for q in todos[:quadros_fala]])
    final = lc._save_video_ffmpeg_fast(quadros, tmp / "clipe", str(aud_path), fps=FPS, quality=8)
    return Path(final)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--imagem", required=True)
    a.add_argument("--falas", required=True)
    a.add_argument("--saida", required=True)
    a.add_argument("--prompt", default="")
    a.add_argument("--resolucao", default="720p")
    o = a.parse_args()
    imagem, falas, saida = (Path(x).resolve() for x in (o.imagem, o.falas, o.saida))
    saida.mkdir(parents=True, exist_ok=True)
    wavs = sorted(falas.glob("*.wav"))
    if not wavs:
        print("[longcat] nenhuma fala", flush=True)
        return
    t = time.time()
    lc = carregar()
    print(f"[longcat] modelo pronto em {time.time() - t:.0f}s", flush=True)
    for w in wavs:
        t1 = time.time()
        destino = saida / w.with_suffix(".mp4").name
        destino.write_bytes(gerar(lc, imagem, w, o.prompt).read_bytes())
        print(f"[longcat] {destino.name} em {time.time() - t1:.0f}s", flush=True)


if __name__ == "__main__":
    main()
