"""Voz fixa do Hiroshi com o Qwen3-TTS (Apache-2.0), na CPU.

A voz nasceu no Qwen3-TTS VoiceDesign (descrição em texto); o trecho aprovado está em
vozes/hiroshi.wav (+ vozes/hiroshi.txt). O modelo Base clona essa referência, então todas as falas
de todos os vídeos saem com a mesma voz.

Uso:
  python motor/voz_hiroshi.py roteiro.txt pasta/                 # um wav por linha (clipes)
  python motor/voz_hiroshi.py roteiro.txt parte.wav --parte 0 --partes 8   # vídeo longo: um wav
      só com as linhas desta parte, emendadas com pausas naturais
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

AQUI = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("roteiro")
ap.add_argument("saida")
ap.add_argument("--parte", type=int, default=None)
ap.add_argument("--partes", type=int, default=1)
a = ap.parse_args()

torch.manual_seed(1); random.seed(1); np.random.seed(1)
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", dtype=torch.float32, device_map="cpu")
VOZ = __import__("os").environ.get("VOZ", "hiroshi").strip() or "hiroshi"  # vozes/<VOZ>.wav + .txt
prompt = m.create_voice_clone_prompt(ref_audio=str(AQUI / "vozes" / f"{VOZ}.wav"),
                                     ref_text=(AQUI / "vozes" / f"{VOZ}.txt").read_text(encoding="utf-8").strip())
# VOZ_MISTURA="walt-b:0.4": mistura o timbre (vetor do falante) da voz base com o de outra voz,
# mantendo o sotaque/ritmo da base (referência ICL). Deixa a voz única. (Tom e ritmo: pós-processo com ffmpeg rubberband no workflow walt-falas.)
_mix = __import__("os").environ.get("VOZ_MISTURA", "").strip()
if _mix:
    _outra, _peso = _mix.split(":")
    _o = m.create_voice_clone_prompt(ref_audio=str(AQUI / "vozes" / f"{_outra}.wav"),
                                     ref_text=(AQUI / "vozes" / f"{_outra}.txt").read_text(encoding="utf-8").strip())
    _a, _b = prompt[0].ref_spk_embedding, _o[0].ref_spk_embedding
    _w = float(_peso)
    _e = (1 - _w) * _a + _w * _b
    prompt[0].ref_spk_embedding = _e * (_a.norm() / _e.norm())
    print(f"[voz] timbre misturado: {VOZ} {1 - _w:.0%} + {_outra} {_w:.0%}", flush=True)
# "[broll: ...]" / "[split: ...]" / "[avatar]" no começo da linha são instruções de edição (motor/montar.py)
falas = [re.sub(r"^\s*\[[^\]]*\]\s*", "", l).strip()
         for l in Path(a.roteiro).read_text(encoding="utf-8").splitlines() if l.strip()]


# vozes/<VOZ>.json (opcional): {"ritmo": 0.88, "pausa": 0.8} -> fala mais lenta (rubberband, mesma voz) e
# pausa maior entre as linhas. Sem o arquivo, nada muda.
_cfg_arq = AQUI / "vozes" / f"{VOZ}.json"
CFG = json.loads(_cfg_arq.read_text()) if _cfg_arq.exists() else {}
RITMO = float(CFG.get("ritmo", 1.0))
PAUSA = float(CFG.get("pausa", 0.45))


def dizer(texto):
    wavs, sr = m.generate_voice_clone(text=texto, language="English", voice_clone_prompt=prompt)
    w = wavs[0].astype(np.float32)
    if abs(RITMO - 1.0) > 1e-3:
        import subprocess, tempfile
        d = Path(tempfile.mkdtemp())
        sf.write(d / "a.wav", w, sr)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(d / "a.wav"), "-af",
                        f"rubberband=tempo={RITMO}:formant=preserved:pitchq=quality:window=standard",
                        "-ar", str(sr), "-ac", "1", str(d / "b.wav")], check=True)
        w, _ = sf.read(d / "b.wav", dtype="float32")
    return w, sr


if a.parte is None:
    pasta = Path(a.saida); pasta.mkdir(parents=True, exist_ok=True)
    for i, fala in enumerate(falas, 1):
        w, sr = dizer(fala)
        p = np.zeros(int(sr * 0.25), dtype=np.float32)
        sf.write(pasta / f"fala-{i:02d}.wav", np.concatenate([p, w, p]), sr)
        print(f"fala-{i:02d}.wav: {(len(w) / sr) + 0.5:.1f}s", flush=True)
else:
    minhas = np.array_split(np.array(falas, dtype=object), a.partes)[a.parte]
    partes, sr, tempos = [], 24000, []
    import importlib.util as _iu
    _s = _iu.spec_from_file_location("banco", AQUI / "motor" / "banco.py"); _b = _iu.module_from_spec(_s)
    sys.path.insert(0, str(AQUI / "motor")); _s.loader.exec_module(_b)
    BANCO = AQUI / "banco" / VOZ
    IDX = _b.indice(BANCO)
    for fala in minhas:
        s = IDX.get(_b.norm(str(fala)))
        if s and (BANCO / f"{s}.wav").exists() and (BANCO / f"{s}.mp4").exists():
            w, _ = sf.read(BANCO / f"{s}.wav", dtype="float32")  # áudio do banco, já com a pausa
            partes.append(w); tempos.append(len(w))
            print(f"[banco] {s}", flush=True)
            continue
        w, sr = dizer(str(fala))
        partes += [w, np.zeros(int(sr * PAUSA), dtype=np.float32)]
        tempos.append(len(w) + int(sr * PAUSA))
        print(f"{len(w) / sr:.1f}s  {str(fala)[:40]}", flush=True)
    if partes:
        sf.write(a.saida, np.concatenate(partes), sr)
    # duração (em amostras de 24 kHz) de cada linha desta parte, para a montagem saber quando cada frase começa
    Path(a.saida).with_suffix(".json").write_text(json.dumps({"sr": sr, "amostras": tempos}))
