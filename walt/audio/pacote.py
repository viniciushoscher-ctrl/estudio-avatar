"""Confere e empacota os áudios de um vídeo do Walt (um wav por linha do roteiro).

Uso: python walt/audio/pacote.py walt/videoNN/roteiro.txt hd/ pacote/
Mede cada linha contra a voz aprovada (ECAPA), transcreve (Whisper) e compara com o roteiro, mede tom,
rouquidão (fry) e DNSMOS. Escreve pacote/linhas/fala-NNN.wav (N = linha do roteiro, igual ao runpod/blocos.py), pacote/walt/fala-XXX.wav (linhas [w]),
pacote/manifest.json, pacote/relatorio.md e pacote/refazer.txt (linhas reprovadas).
"""
import difflib, json, re, shutil, subprocess, sys
from pathlib import Path

import librosa
import numpy as np
import torch

rot, hd, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
AQUI = Path(__file__).resolve().parents[2]
(out / "linhas").mkdir(parents=True, exist_ok=True); (out / "walt").mkdir(exist_ok=True)

linhas = [l.strip() for l in rot.read_text(encoding="utf-8").splitlines() if l.strip()]
TAG = re.compile(r"^\s*(\[[^\]]*\]\s*)+")


def tags(l):
    m = TAG.match(l)
    return re.findall(r"\[([^\]]*)\]", m.group(0)) if m else []


from faster_whisper import WhisperModel
from speechbrain.inference.speaker import EncoderClassifier
asr = WhisperModel("small.en", device="cpu", compute_type="int8")
ecapa = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb", savedir="/tmp/ecapa", run_opts={"device": "cpu"})
try:
    from speechmos import dnsmos
except Exception:
    dnsmos = None


def emb(y):
    with torch.no_grad():
        e = ecapa.encode_batch(torch.tensor(y, dtype=torch.float32)[None]).squeeze().numpy()
    return e / np.linalg.norm(e)


R = emb(librosa.load(str(AQUI / "vozes/walt-aprovada-longa.wav"), sr=16000)[0])
norm = lambda x: re.sub(r"[^a-z0-9 ]", "", re.sub(r"[-/]", " ", x.lower())).split()

itens = []
for i, l in enumerate(linhas, 1):
    tg = tags(l); texto = TAG.sub("", l).strip()
    walt = next((t.split(":", 1)[1].strip() for t in tg if t.startswith("w:")), None)
    f = hd / f"fala-{i:03d}.wav"
    it = {"linha": i, "tipo": "walt" if walt else "narracao", "fala": walt, "tags": tg, "texto": texto,
          "arquivo": f"linhas/fala-{i:03d}.wav"}
    if not f.exists():
        it["falta"] = True; itens.append(it); print(f"linha {i}: FALTA"); continue
    shutil.copy(f, out / "linhas" / f"fala-{i:03d}.wav")
    if walt:
        shutil.copy(f, out / "walt" / f"{walt}.wav"); it["arquivo_walt"] = f"walt/{walt}.wav"
    y, _ = librosa.load(str(f), sr=16000)
    segs, _ = asr.transcribe(y, beam_size=5, language="en")
    ouvido = " ".join(s.text for s in segs).strip()
    erro = 1 - difflib.SequenceMatcher(None, norm(texto), norm(ouvido)).ratio()
    f0 = librosa.yin(y, fmin=60, fmax=300, sr=16000, frame_length=1024, hop_length=320)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=320)[0]
    voz = rms > np.percentile(rms, 40)
    hz = float(np.median(f0[voz])) if voz.sum() > 10 else 0.0
    fry = float(np.mean(f0[voz] < 0.72 * hz)) if voz.sum() > 10 else 0.0
    sig = float(dnsmos.run(y, sr=16000)["sig_mos"]) if dnsmos else None
    it.update(duracao=round(len(y) / 16000, 2), ouvido=ouvido, erro=round(erro, 3), locutor=round(float(emb(y) @ R), 3),
              tom_hz=round(hz, 1), fry=round(fry, 3), dnsmos_sig=None if sig is None else round(sig, 2))
    itens.append(it)
    print(f"linha {i}: {it['duracao']}s erro {erro:.2f} locutor {it['locutor']:.2f} tom {hz:.0f} fry {fry:.2f} sig {sig}", flush=True)

ok = [x for x in itens if "duracao" in x]
med = float(np.median([x["tom_hz"] for x in ok if x["tom_hz"]])) if ok else 0
ruins = []
for x in itens:
    m = []
    if x.get("falta"):
        m.append("arquivo faltando")
    else:
        curta = len(norm(x["texto"])) < 5
        if x["erro"] > (0.25 if curta else 0.12): m.append(f"texto diferente ({x['erro']:.2f}): \"{x['ouvido']}\"")
        if x["locutor"] < (0.45 if curta else 0.60): m.append(f"voz diferente (locutor {x['locutor']:.2f})")
        if x["fry"] > 0.12 and not curta: m.append(f"rouca/grave (fry {x['fry']:.2f})")
        if x["dnsmos_sig"] is not None and x["dnsmos_sig"] < 3.3: m.append(f"robótica (DNSMOS {x['dnsmos_sig']:.2f})")
        if med and x["tom_hz"] and abs(12 * np.log2(x["tom_hz"] / med)) > 2.0: m.append(f"tom fora ({x['tom_hz']:.0f} Hz, mediana {med:.0f})")
    x["problemas"] = m
    if m: ruins.append(x["linha"])

(out / "manifest.json").write_text(json.dumps({"roteiro": str(rot), "linhas": itens, "tom_mediano_hz": round(med, 1),
                                                 "refazer": ruins}, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "refazer.txt").write_text(" ".join(map(str, ruins)))
shutil.copy(rot, out / "roteiro.txt")
dur = sum(x.get("duracao", 0) for x in itens)
locs = [x["locutor"] for x in ok]
rel = [f"# Áudio {rot.parent.name}", "",
       f"- Linhas: {len(itens)} ({sum(1 for x in itens if x['tipo']=='walt')} do Walt na câmera); duração somada {dur/60:.1f} min",
       f"- Locutor (ECAPA contra a voz aprovada): mediana {np.median(locs):.2f}, mínimo {min(locs):.2f}" if locs else "- sem medidas",
       f"- Tom mediano {med:.0f} Hz; erro de texto médio {np.mean([x['erro'] for x in ok]):.3f}" if ok else "",
       f"- Linhas reprovadas: {len(ruins)} {ruins}", ""]
for x in itens:
    if x["problemas"]:
        rel.append(f"- linha {x['linha']} ({x['fala'] or 'narração'}): " + "; ".join(x["problemas"]))
(out / "relatorio.md").write_text("\n".join(rel) + "\n", encoding="utf-8")

# prévia: tudo em sequência, 0,35 s entre linhas
lst = out / "lista.txt"
sil = out / "sil.wav"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.35", str(sil)], check=True)
arqs = [(out / "linhas" / ("fala-%03d.wav" % x["linha"])).resolve() for x in ok]
lst.write_text("".join("file '%s'\nfile '%s'\n" % (a, sil.resolve()) for a in arqs))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-ar", "48000", "-ac", "1",
                "-b:a", "160k", str(out / "previa.mp3")], check=True)
lst.unlink(); sil.unlink()
print("\n".join(rel))
