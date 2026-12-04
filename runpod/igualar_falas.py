"""Iguala o timbre de todas as falas de um vídeo a um perfil único (a mediana), sem mudar a duração:
EQ de fase zero por fala (correção suavizada em 1/3 de oitava, até ±6 dB) e -16 LUFS. (Mesma técnica do vídeo 9.)
Uso: python igualar_falas.py pasta_hd pasta_saida
"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import welch, firwin2, filtfilt

src, dst = Path(sys.argv[1]), Path(sys.argv[2]); dst.mkdir(parents=True, exist_ok=True); LIM = 6.0
arqs = sorted(src.glob("fala-*.wav")); F = {a.name: sf.read(a, dtype="float64") for a in arqs}
sr = next(iter(F.values()))[1]; f = None; L = {}
for n, (w, _) in F.items(): f, p = welch(w, sr, nperseg=4096); L[n] = 10 * np.log10(p + 1e-14)
def suave(db):
    out = np.empty_like(db)
    for i, fi in enumerate(f):
        m = (f >= fi / 2 ** (1 / 6)) & (f <= fi * 2 ** (1 / 6)); out[i] = db[m].mean() if m.any() else db[i]
    return out
ref = suave(np.median(np.array(list(L.values())), axis=0)); meter = pyln.Meter(sr)
for n, (w, _) in F.items():
    corr = np.clip(ref - suave(L[n]), -LIM, LIM); corr[(f < 60) | (f > 16000)] = 0
    y = filtfilt(firwin2(1023, f / (sr / 2), np.sqrt(10 ** (corr / 20))), [1.0], w)
    y = np.clip(pyln.normalize.loudness(y, meter.integrated_loudness(y), -16.0), -0.98, 0.98)
    sf.write(dst / n, y.astype(np.float32), sr)
print("timbre igualado:", len(F), "falas")
