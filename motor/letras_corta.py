#!/usr/bin/env python3
"""Falas da Kaien: o LongCat às vezes inventa letras/legendas na faixa de baixo do quadro (y >= ~410 de 480).
Mede cada clipe (quadros a cada 0,5 s, pixels claros com borda forte na faixa de baixo) e, nos que têm letras,
corta só o alto do quadro (mesma proporção, ~1,17x mais perto) para tirar a faixa. Confere de novo depois.
Uso: motor/letras_corta.py pasta_entrada pasta_saida   (os sem letras são copiados iguais)"""
import json, shutil, subprocess, sys
from pathlib import Path
import numpy as np

LIM = 40          # pontuação acima disto = tem letras (medido 15/12: limpos ficam < 35, com letras > 100)
CORTES_Y = (400, 360, 330)   # mantém as linhas 0..N de 480 (o primeiro que limpa)


def pontua(f, y0, h, w=832):
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]))
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(f), "-vf",
                          f"fps=2,scale=832:480,crop={w}:{h}:0:{y0},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    n = len(raw) // (w * h)
    if not n:
        return 0
    a = np.frombuffer(raw[:n * w * h], np.uint8).reshape(n, h, w).astype(int)
    g = np.abs(np.diff(a, axis=2))
    return int(((a[:, :, 1:] > 190) & (g > 60)).sum(axis=(1, 2)).max())


def main(ent, sai):
    ent, sai = Path(ent), Path(sai); sai.mkdir(parents=True, exist_ok=True)
    rel = {}
    for f in sorted(ent.glob("*.mp4")):
        s = pontua(f, 395, 85)
        if s < LIM:
            if f.resolve() != (sai / f.name).resolve():
                shutil.copy(f, sai / f.name)
            rel[f.name] = {"letras": s, "acao": "igual"}; continue
        tmp = sai / (f.stem + ".corte.mp4")
        for cy in CORTES_Y:   # corta cada vez mais alto até a faixa de baixo ficar limpa
            w = round(832 * cy / 480 / 2) * 2; x = (832 - w) // 2
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(f), "-vf",
                            f"scale=832:480,crop={w}:{cy}:{x}:0,scale=832:480:flags=lanczos,setsar=1",
                            "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-c:a", "copy", str(tmp)], check=True)
            depois = pontua(tmp, 395, 85)
            if depois < LIM:
                break
        tmp.replace(sai / f.name)
        rel[f.name] = {"letras": s, "acao": "cortado", "corte_y": cy, "depois": depois}
        print(f"[letras] {f.name}: {s} -> cortado em y<{cy} ({depois})", flush=True)
    json.dump(rel, open(sai / "letras.json", "w"), indent=1)
    ruins = [k for k, v in rel.items() if v.get("depois", 0) >= LIM]
    print(f"[letras] {sum(v['acao'] == 'cortado' for v in rel.values())} de {len(rel)} cortados; ainda com letras: {ruins}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
