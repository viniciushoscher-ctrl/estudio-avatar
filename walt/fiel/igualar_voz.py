"""Iguala a voz do Walt ao longo do vídeo inteiro (narração + falas dos clipes), sem mexer no tempo (lipsync intacto).
Cada frase (trecho de voz entre silêncios) é medida e corrigida para o padrão do vídeo:
  - tom: mediana do F0 levada ao alvo (rubberband, formantes preservados, até ±1 semitom)
  - timbre: espectro médio em bandas de 1/3 de oitava igualado ao espectro médio do vídeo (até ±4 dB)
  - volume: RMS da frase igualado à mediana
Uso: python igualar_voz.py entrada.wav saida.wav linha.json
"""
import sys, subprocess, numpy as np, librosa, soundfile as sf

ent, sai = sys.argv[1], sys.argv[2]
y, sr = sf.read(ent, always_2d=False)
mono = y if y.ndim == 1 else y.mean(1)
hop = int(sr * 0.01)
rms = librosa.feature.rms(y=mono, frame_length=hop * 4, hop_length=hop)[0]
# frases = falas do roteiro (linha.json/legendas); a borda entre duas fica no ponto mais silencioso entre elas
import json
leg = sorted(json.load(open(sys.argv[3]))["legendas"], key=lambda x: x["ini"])
bordas = [0]
for x, z in zip(leg, leg[1:]):
    a0, a1 = int(min(z["ini"], x["fim"]) * 100) - 30, int(max(z["ini"], x["fim"]) * 100) + 30
    a0 = max(a0, bordas[-1] // hop + 1); a1 = min(a1, len(rms) - 1)
    bordas.append((a0 + int(np.argmin(rms[a0:a1]))) * hop if a1 > a0 else a0 * hop)
bordas.append(len(mono))
frases = [(bordas[i], bordas[i + 1]) for i in range(len(bordas) - 1) if bordas[i + 1] - bordas[i] > sr * 0.3]
def f0med(s):
    s16 = librosa.resample(s, orig_sr=sr, target_sr=16000)
    f = librosa.yin(s16, fmin=60, fmax=300, sr=16000, frame_length=1024)
    r = librosa.feature.rms(y=s16, frame_length=1024, hop_length=256)[0][:len(f)]
    v = f[(r > r.max() * 0.15) & (f > 85)]
    return float(np.median(v)) if len(v) > 10 else None
N = 4096
fb = librosa.fft_frequencies(sr=sr, n_fft=N)
bandas = 1000 * 2 ** (np.arange(-10, 11) / 3)  # 1/3 de oitava, 100 Hz a 10 kHz
def espectro(s):
    S = np.abs(librosa.stft(s, n_fft=N, hop_length=N // 4)) ** 2
    e = librosa.feature.rms(y=s, frame_length=N, hop_length=N // 4)[0][:S.shape[1]]
    S = S[:, e > e.max() * 0.1].mean(1)
    return np.array([10 * np.log10(S[(fb >= b / 2 ** (1 / 6)) & (fb < b * 2 ** (1 / 6))].mean() + 1e-12) for b in bandas])
info = []
for a, b in frases:
    s = mono[a:b]
    info.append(dict(f0=f0med(s), esp=espectro(s), rms=np.sqrt(np.mean(s[np.abs(s) > 0.005] ** 2))))
alvo_f0 = np.median([x["f0"] for x in info if x["f0"]])
alvo_esp = np.median([x["esp"] for x in info], axis=0)
alvo_rms = np.median([x["rms"] for x in info])
out = np.zeros_like(mono)
X = 2048  # mistura curta nas bordas (no silêncio)
rel = []
for (a, b), x in zip(frases, info):
    s = mono[a:b].astype(np.float32)
    st = 0.0
    if x["f0"]:
        d = 12 * np.log2(alvo_f0 / x["f0"])  # só corrige quem foge: traz para dentro de ±0,4 st (entonação natural fica)
        st = float(np.clip(np.sign(d) * max(abs(d) - 0.4, 0), -1.5, 1.5))
        if abs(st) >= 0.15:
            r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af",
                                f"rubberband=pitch={2 ** (st / 12):.5f}:formant=preserved:pitchq=quality",
                                "-f", "f32le", "-ar", str(sr), "-ac", "1", "-"], input=s.tobytes(), capture_output=True, check=True).stdout
            p = np.frombuffer(r, np.float32)
            s = np.pad(p, (0, max(0, len(s) - len(p))))[:len(s)]
        else: st = 0.0
    g = alvo_esp - espectro(s); g = g - np.median(g)
    g = np.clip(np.sign(g) * np.maximum(np.abs(g) - 1.5, 0), -4, 4)  # só o que foge mais de 1,5 dB  # só a forma do timbre; volume vem depois
    G = 10 ** (np.interp(np.log2(np.maximum(fb, 20)), np.log2(bandas), g) / 20)
    Z = librosa.stft(s, n_fft=N, hop_length=N // 4)
    s = librosa.istft(Z * G[:, None], hop_length=N // 4, length=len(s))
    rr = np.sqrt(np.mean(s[np.abs(s) > 0.005] ** 2)) if np.any(np.abs(s) > 0.005) else alvo_rms
    s = s * float(np.clip(alvo_rms / rr, 0.6, 1.6))
    out[a:b] += s
    rel.append((a / sr, x["f0"], st, float(np.abs(g).max())))
pk = np.abs(out).max()
if pk > 0.98: out *= 0.98 / pk
sf.write(sai, np.stack([out, out], 1) if y.ndim == 2 else out, sr, subtype="PCM_24")
print(f"{len(frases)} frases; tom alvo {alvo_f0:.1f} Hz")
for t, f, st, gm in rel:
    if abs(st) >= 0.2 or gm >= 2.5: print(f"  {t:7.2f}s f0 {f or 0:6.1f} tom {st:+.2f} st, timbre até {gm:.1f} dB")
