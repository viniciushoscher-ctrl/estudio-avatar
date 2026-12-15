"""Imagens de b-roll de graça na CPU do GitHub Actions (sem GPU paga).

Modelo: RealVisXL V4.0 Lightning (SDXL fotográfico, licença openrail++, uso comercial liberado),
5 passos. Cada máquina gera uma fatia das linhas [broll:]/[split:] do roteiro.
    python motor/imagens_cpu.py --roteiro r.txt --saida broll --fatia 0 --fatias 6
"""
import argparse
import re
import time
from pathlib import Path

MODELO = "SG161222/RealVisXL_V4.0_Lightning"
ESTILO = (", photorealistic documentary photo, natural light, Japan, candid, 35mm lens, "
          "realistic skin texture, sharp focus, high detail")
NEGATIVO = ("text, letters, subtitles, caption, watermark, logo, signature, cartoon, anime, illustration, "
            "deformed hands, extra fingers, blurry, western people, christian, cross, veil, wimple, headscarf, hood, habit, catholic nun, "
            "nude, naked, nudity, bare chest, bare skin, nipples, cleavage, shirtless, topless, underwear")


# o modelo inventa letras quando o pedido tem escrita grande na cena: troca por algo sem texto
TROCAS = [
    # "Japanese nun" sai com véu de freira católica (15/12): a monja zen tem a cabeça raspada, sem véu
    (r"\b(Japanese |Buddhist |Zen )*nuns\b", "Japanese Buddhist nuns with completely shaved bald heads, no veil, in plain grey samue robes"),
    (r"\b(Japanese |Buddhist |Zen )*nun\b", "Japanese Buddhist nun with a completely shaved bald head, no veil, in a plain grey samue robe"),
    (r"(Japanese )?calligraphy scroll", "ink painting scroll of misty mountains"),
    (r"with (Japanese )?calligraphy", "with a simple ink painting of bamboo"),
    (r"(writing|practicing|starting a) calligraphy( stroke)?", "painting bamboo with an ink brush"),
    (r"(Japanese )?calligraphy", "ink painting of bamboo"),
    (r"handwritten Japanese style brush strokes", "brush paintings of bamboo"),
    (r"handwritten ", ""),
    (r"bright signs", "bright lights"),
    (r"newspapers and magazines", "old boxes"),
    (r"with one task written on the page", "open on a blank page"),
]


def limpar(p):
    for a, b in TROCAS:
        p = re.sub(a, b, p, flags=re.I)
    return p


def instrucoes(roteiro):
    saida = []
    linhas = [l for l in Path(roteiro).read_text(encoding="utf-8").splitlines() if l.strip()]
    for i, l in enumerate(linhas):
        m = re.match(r"^\s*\[(broll|split)\s*:\s*([^\]]+)\]", l, re.I)
        if m:
            saida.append((i, limpar(m.group(2).split("|")[0].strip())))
    return saida


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--roteiro", required=True)
    a.add_argument("--saida", required=True)
    a.add_argument("--fatia", type=int, default=0)
    a.add_argument("--fatias", type=int, default=1)
    a.add_argument("--passos", type=int, default=5)
    o = a.parse_args()
    pedidos = instrucoes(o.roteiro)
    meus = [(n, l, p) for n, (l, p) in enumerate(pedidos) if n % o.fatias == o.fatia]
    Path(o.saida).mkdir(parents=True, exist_ok=True)
    print(f"[imagens] {len(meus)} de {len(pedidos)} imagens nesta máquina", flush=True)
    if not meus:
        return
    import torch
    from diffusers import DPMSolverSDEScheduler, StableDiffusionXLPipeline
    torch.set_num_threads(max(1, torch.get_num_threads()))
    pipe = StableDiffusionXLPipeline.from_pretrained(MODELO, torch_dtype=torch.float32)
    pipe.scheduler = DPMSolverSDEScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
    pipe.set_progress_bar_config(disable=True)
    for n, linha, p in meus:
        t = time.time()
        img = pipe(prompt=p + ESTILO, negative_prompt=NEGATIVO, num_inference_steps=o.passos,
                   guidance_scale=1.5, width=1344, height=768,
                   generator=torch.Generator("cpu").manual_seed(100 + n)).images[0]
        img.save(Path(o.saida, f"linha-{linha:03d}.jpg"), "JPEG", quality=93)
        print(f"[imagens] linha {linha} em {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
