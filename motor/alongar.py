"""Alonga a narração até o mínimo do canal (13:00 com a chamada) pondo respiro
no fim das linhas de b-roll. Falas com lipsync ficam intactas.
uso: alongar.py ROTEIRO tempos.json fala.wav ALVO_S"""
import json, sys, wave
import numpy as np
rot, tj, wv, alvo = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
L = [l for l in open(rot, encoding="utf-8").read().splitlines() if l.strip()]
d = json.load(open(tj)); sr = d["sr"]; am = d["amostras"]
assert len(L) == len(am), (len(L), len(am))
tot = sum(am) / sr
falta = alvo - tot
br = [i for i, l in enumerate(L) if l.lstrip().startswith("[broll") and i < len(L) - 1]
if falta <= 0 or not br:
    print(f"alongar: {tot:.1f} s, nada a fazer"); sys.exit(0)
por = min(falta / len(br), 4.0)
w = wave.open(wv); p = w.getparams(); a = np.frombuffer(w.readframes(p.nframes), dtype=np.int16); w.close()
ch = p.nchannels; assert p.framerate == sr, (p.framerate, sr)
a = a.reshape(-1, ch)
ext = int(round(por * sr)); pedacos = []; pos = 0; novo = []
for i, n in enumerate(am):
    pedacos.append(a[pos:pos + n]); pos += n
    if i in br:
        pedacos.append(np.zeros((ext, ch), dtype=np.int16)); n += ext
    novo.append(n)
pedacos.append(a[pos:])
b = np.concatenate(pedacos)
w = wave.open(wv, "wb"); w.setparams(p); w.writeframes(b.tobytes()); w.close()
d["amostras"] = novo; json.dump(d, open(tj, "w"))
print(f"alongar: {tot:.1f} s -> {sum(novo)/sr:.1f} s (+{por:.2f} s em {len(br)} linhas de b-roll)")
