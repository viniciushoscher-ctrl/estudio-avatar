"""Blocos do LongCat para um vídeo do Walt (lote 10–30), com as alavancas de custo:
- formato: 'cheio' (abertura antes do 1º [a:] e encerramento depois do último [a:], 832x480) e
  'meio' (o resto, gerado já em retrato 512x576 para a metade esquerda);
- blocos3 (15/12): as pausas [pausa: N] TAMBÉM são geradas (Walt se mexe calado), nada de Walt congelado (parecia IA);
- blocos de até ~ALVO s, cortados no fim de uma frase.
Saída: trilha.wav (48 kHz), blocos/vNN-bloco-XX.wav, pecas.json [{tipo:gen|parado, ini, fim, formato, n, arquivo}].
Uso: python blocos2.py roteiro.txt pasta_wavs saida/ NN [alvo_s=150]
"""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf

rot, pasta, saida, V = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
ALVO = float(sys.argv[5]) if len(sys.argv) > 5 else 150.0
SR = 48000
PARADO_MIN = 1e9   # nunca vira 'parado'
linhas = [l for l in rot.read_text(encoding="utf-8").splitlines() if l.strip()]
com_a = [i for i, l in enumerate(linhas) if "[a:" in l]
pa, ua = com_a[0], com_a[-1]
itens, trilha, t = [], [], 0.0
for i, l in enumerate(linhas):
    m = re.search(r"\[pausa:\s*([\d.]+)\]", l)
    pausa = (0.45 if i else 0.0) + (float(m.group(1)) if m else 0.0)
    w, sr = sf.read(pasta / f"fala-{i + 1:03d}.wav", dtype="float32")
    if w.ndim > 1: w = w.mean(1)
    assert sr == SR, (i, sr)
    trilha += [np.zeros(int(round(SR * pausa)), np.float32), w]; t += pausa
    itens.append(dict(n=i + 1, ini=t, fim=t + len(w) / SR, formato="cheio" if (i < pa or i > ua) else "meio"))
    t += len(w) / SR
audio = np.concatenate(trilha); saida.mkdir(parents=True, exist_ok=True); sf.write(saida / "trilha.wav", audio, SR)
# grupos contínuos: mesmo formato e sem silêncio longo entre as frases
grupos, g = [], [itens[0]]
for a, b in zip(itens, itens[1:]):
    if b["formato"] != a["formato"] or b["ini"] - a["fim"] >= PARADO_MIN: grupos.append(g); g = [b]
    else: g.append(b)
grupos.append(g)
pecas, nb = [], 0
(saida / "blocos").mkdir(exist_ok=True)
for gi, g in enumerate(grupos):
    ini = g[0]["ini"]; atual = []
    for k, it in enumerate(g):
        atual.append(it)
        ultimo = k == len(g) - 1
        if ultimo or it["fim"] - ini >= ALVO * 0.85:
            fim = it["fim"] if ultimo else (it["fim"] + g[k + 1]["ini"]) / 2
            if ultimo and gi + 1 < len(grupos) and grupos[gi + 1][0]["ini"] - it["fim"] < 1.0:
                fim = grupos[gi + 1][0]["ini"]      # troca de formato sem pausa longa: o bloco cobre o silêncio curto
            nb += 1; nome = f"v{V}-bloco-{nb:02d}"
            sf.write(saida / "blocos" / f"{nome}.wav", audio[int(round(ini * SR)):int(round(fim * SR))], SR)
            pecas.append(dict(tipo="gen", n=nb, ini=round(ini, 3), fim=round(fim, 3), formato=it["formato"], arquivo=nome))
            ini, atual = fim, []
    if gi + 1 < len(grupos) and grupos[gi + 1][0]["ini"] - g[-1]["fim"] > 0.01 and grupos[gi + 1][0]["ini"] - g[-1]["fim"] >= 1.0:
        pecas.append(dict(tipo="parado", ini=round(g[-1]["fim"], 3), fim=round(grupos[gi + 1][0]["ini"], 3), formato=g[-1]["formato"]))
json.dump(dict(video=V, duracao=len(audio) / SR, pecas=pecas, frases=[dict(n=i["n"], ini=round(i["ini"], 3), fim=round(i["fim"], 3)) for i in itens]),
          open(saida / "pecas.json", "w"), indent=1)
ger = [p for p in pecas if p["tipo"] == "gen"]; par = [p for p in pecas if p["tipo"] == "parado"]
print(f"v{V}: {len(audio) / SR / 60:.2f} min, {len(ger)} blocos gerados ({sum(p['fim'] - p['ini'] for p in ger):.0f} s), "
      f"{len(par)} silêncios parados ({sum(p['fim'] - p['ini'] for p in par):.0f} s)")
