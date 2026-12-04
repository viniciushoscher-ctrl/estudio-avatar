"""Teste A/B: rouquidão (fry) da voz do Walt em fp32 x bf16, mesma frase, 8 tentativas em lote.
Uso (no pod, dentro de /workspace/repo): ../venv-voz/bin/python ../teste_fry.py float32|bfloat16
"""
import sys, numpy as np, torch, librosa
from pathlib import Path
from qwen_tts import Qwen3TTSModel

dt = getattr(torch, sys.argv[1]); AQUI = Path(".").resolve()
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", dtype=dt, device_map="cuda:0")
pr = m.create_voice_clone_prompt(ref_audio="vozes/walt-c.wav", ref_text=Path("vozes/walt-c.txt").read_text(encoding="utf-8").strip())
o = m.create_voice_clone_prompt(ref_audio="vozes/walt-b.wav", ref_text=Path("vozes/walt-b.txt").read_text(encoding="utf-8").strip())
a, b = pr[0].ref_spk_embedding, o[0].ref_spk_embedding; e = 0.5 * a + 0.5 * b; pr[0].ref_spk_embedding = e * (a.norm() / e.norm())
frases = ["Before you ever touched a single setting, Apple had already made some choices for you.",
          "Your calendar, your reminders, sometimes even your photos, all without the passcode."]
res = []
for i, t in enumerate(frases):
    torch.manual_seed(1000 + i)
    wavs, sr = m.generate_voice_clone(text=[t] * 8, language=["English"] * 8, voice_clone_prompt=[pr[0]] * 8)
    for w in wavs:
        y = librosa.resample(w.astype(np.float32), orig_sr=sr, target_sr=16000)
        f0 = librosa.yin(y, fmin=60, fmax=300, sr=16000, frame_length=1024, hop_length=320)
        rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=320)[0]; v = rms > np.percentile(rms, 40)
        hz = float(np.median(f0[v])); fv = f0[v]; res.append(float(np.mean(fv < 0.72 * hz)))
r = np.array(res)
print(f"{sys.argv[1]}: fry médio {r.mean():.3f}, mediana {np.median(r):.3f}, acima de 0.12: {(r > 0.12).sum()}/{len(r)}", flush=True)
