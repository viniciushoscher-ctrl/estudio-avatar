"""Junta as falas da narração (fala-001..N.wav) numa trilha única e divide em blocos para o LongCat.

- Pausas: 0,45 s entre linhas + o [pausa: s] do roteiro antes da linha marcada.
- Blocos de ~ALVO s, cortados só no fim de uma linha e, de preferência, na troca de cena
  (fala do Walt sozinho → passo com o celular, ou o contrário), onde o corte de pose não aparece.
Saída: trilha.wav (48 kHz), blocos/bloco-01.wav..., blocos.json (início/fim de cada bloco e de cada linha).
Uso: python blocos.py roteiro.txt pasta_wavs saida/ [alvo_s=150]
"""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf

rot, pasta, saida = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ALVO = float(sys.argv[4]) if len(sys.argv) > 4 else 150.0
SR = 48000
linhas = [l for l in rot.read_text(encoding="utf-8").splitlines() if l.strip()]

itens, t, trilha = [], 0.0, []
for i, l in enumerate(linhas, 1):
    m = re.search(r"\[pausa:\s*([\d.]+)\]", l)
    extra = float(m.group(1)) if m else 0.0
    w, sr = sf.read(pasta / f"fala-{i:03d}.wav", dtype="float32")
    if w.ndim > 1: w = w.mean(1)
    assert sr == SR, (i, sr)
    pausa = (0.45 if i > 1 else 0.0) + extra
    trilha += [np.zeros(int(SR * pausa), np.float32), w]
    t += pausa
    itens.append(dict(n=i, ini=round(t, 3), fim=round(t + len(w) / SR, 3), walt=l.startswith("[w:"), texto=re.sub(r"\[[^\]]*\]", "", l).strip()))
    t += len(w) / SR
audio = np.concatenate(trilha)
saida.mkdir(parents=True, exist_ok=True)
sf.write(saida / "trilha.wav", audio, SR)

# cortes: depois da linha k, quando o bloco já passou de 70% do alvo; prefere troca de cena
blocos, ini, ini_i = [], 0.0, 0
for k, it in enumerate(itens):
    dur = it["fim"] - ini
    ultimo = k == len(itens) - 1
    troca = not ultimo and itens[k + 1]["walt"] != it["walt"]
    if ultimo or (dur >= ALVO * 0.7 and troca) or dur >= ALVO * 1.3:
        fim = it["fim"] if ultimo else round((it["fim"] + itens[k + 1]["ini"]) / 2, 3)  # corta no meio do silêncio
        blocos.append(dict(n=len(blocos) + 1, ini=ini, fim=fim, linhas=[x["n"] for x in itens[ini_i:k + 1]]))
        ini, ini_i = fim, k + 1
(saida / "blocos").mkdir(exist_ok=True)
for b in blocos:
    a, z = int(b["ini"] * SR), int(b["fim"] * SR)
    sf.write(saida / "blocos" / f"bloco-{b['n']:02d}.wav", audio[a:z], SR)
json.dump(dict(duracao=len(audio) / SR, itens=itens, blocos=blocos), open(saida / "blocos.json", "w"), indent=1)
print(f"trilha {len(audio) / SR / 60:.2f} min, {len(blocos)} blocos:")
for b in blocos: print(f"  bloco-{b['n']:02d}: {b['ini']:7.1f}-{b['fim']:7.1f}  ({b['fim'] - b['ini']:.0f} s, linhas {b['linhas'][0]}-{b['linhas'][-1]})")
