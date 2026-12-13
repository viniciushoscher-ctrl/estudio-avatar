"""Imagens de b-roll com Qwen-Image no pod da RunPod (mesma receita do gpu/broll_imagens.py, sem Modal).

Uso (dentro do pod, venv /venv/qw):
    python runpod_broll.py --roteiro faltam.txt --saida broll/
"""
import argparse
import re
from pathlib import Path

ESTILO = (", photorealistic documentary photo, natural light, Japan, candid, 35mm lens, "
          "realistic skin texture, no text")


def instrucoes(roteiro):
    saida = []
    linhas = [l for l in Path(roteiro).read_text(encoding="utf-8").splitlines() if l.strip()]
    for i, l in enumerate(linhas):
        m = re.match(r"^\s*\[(broll|split)\s*:\s*([^\]]+)\]", l, re.I)
        if m:
            saida.append((i, m.group(2).split("|")[0].strip()))
    return saida


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--roteiro", required=True)
    a.add_argument("--saida", required=True)
    o = a.parse_args()
    pedidos = instrucoes(o.roteiro)
    Path(o.saida).mkdir(parents=True, exist_ok=True)
    if not pedidos:
        print("[broll] nada a gerar", flush=True)
        return
    import torch
    from diffusers import DiffusionPipeline
    pipe = DiffusionPipeline.from_pretrained("Qwen/Qwen-Image", torch_dtype=torch.bfloat16).to("cuda")
    for n, (linha, p) in enumerate(pedidos):
        img = pipe(prompt=p + ESTILO, negative_prompt="text, watermark, cartoon, deformed hands",
                   num_inference_steps=30, true_cfg_scale=4.0, width=1664, height=928,
                   generator=torch.Generator("cuda").manual_seed(100 + n)).images[0]
        img.save(Path(o.saida, f"linha-{linha:03d}.jpg"), "JPEG", quality=93)
        print(f"[broll] {n + 1}/{len(pedidos)} linha {linha}", flush=True)


if __name__ == "__main__":
    main()
