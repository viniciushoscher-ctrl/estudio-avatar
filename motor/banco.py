"""Banco de falas reaproveitáveis do avatar (ex.: "See you tomorrow, my friend.").

Cada fala do banco tem o áudio (banco/<voz>/<id>.wav, já com a pausa) e o clipe do LongCat pronto
(banco/<voz>/<id>.mp4). Num roteiro novo, a linha de avatar com o MESMO texto usa o áudio do banco
(motor/voz_hiroshi.py) e o clipe do banco (sem gastar GPU).

  criar   : a partir de uma execução (roteiro, tempos.json, fala.wav, clipes/) grava o banco
  separar : tira da pasta falas/ as falas que o banco já tem (o LongCat não as gera) -> lista.json
  colocar : copia os clipes do banco para clipes/ conforme lista.json
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from montar import FPS, trechos  # noqa: E402


def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"^\s*\[[^\]]*\]\s*", "", t).lower()).strip()


def slug(t):
    return re.sub(r"\s+", "-", norm(t))[:60]


def indice(banco):
    f = Path(banco, "indice.json")
    return json.loads(f.read_text()) if f.exists() else {}


def linhas_de(roteiro):
    return [l for l in Path(roteiro).read_text(encoding="utf-8").splitlines() if l.strip()]


def avatar_sozinhas(roteiro, tempos):
    """Trechos de avatar com uma linha só: {linha: (q0, q1)}."""
    out, ts = {}, trechos(roteiro, tempos)
    n = len(linhas_de(roteiro))
    for k, t in enumerate(ts):
        fim = ts[k + 1]["linha"] if k + 1 < len(ts) else n
        if t["tipo"] == "avatar" and fim - t["linha"] == 1:
            out[t["linha"]] = (t["q0"], t["q1"])
    return out


def criar(a):
    L, T = linhas_de(a.roteiro), json.loads(Path(a.tempos).read_text())
    Path(a.banco).mkdir(parents=True, exist_ok=True)
    idx = indice(a.banco)
    for i, (q0, q1) in avatar_sozinhas(a.roteiro, T).items():
        clipe = Path(a.clipes, f"linha-{i:03d}.mp4")
        if not clipe.exists():
            continue
        s = slug(L[i])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{q0 / FPS:.3f}", "-t", f"{(q1 - q0) / FPS:.3f}",
                        "-i", a.audio, "-ac", "1", "-ar", "24000", str(Path(a.banco, f"{s}.wav"))], check=True)
        shutil.copy(clipe, Path(a.banco, f"{s}.mp4"))
        idx[norm(L[i])] = s
        print("[banco] +", s, flush=True)
    Path(a.banco, "indice.json").write_text(json.dumps(idx, indent=1, ensure_ascii=False))


def separar(a):
    L, T, idx = linhas_de(a.roteiro), json.loads(Path(a.tempos).read_text()), indice(a.banco)
    usar = {}
    for i in avatar_sozinhas(a.roteiro, T):
        s = idx.get(norm(L[i]))
        w = Path(a.falas, f"linha-{i:03d}.wav")
        if s and w.exists() and Path(a.banco, f"{s}.mp4").exists():
            w.unlink()
            usar[f"linha-{i:03d}.mp4"] = s
            print(f"[banco] linha {i}: {s} (sem GPU)", flush=True)
    Path(a.lista).write_text(json.dumps(usar))
    print(f"[banco] {len(usar)} fala(s) do banco; {len(list(Path(a.falas).glob('*.wav')))} para o LongCat", flush=True)


def colocar(a):
    Path(a.clipes).mkdir(parents=True, exist_ok=True)
    for nome, s in json.loads(Path(a.lista).read_text()).items():
        shutil.copy(Path(a.banco, f"{s}.mp4"), Path(a.clipes, nome))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("modo", choices=["criar", "separar", "colocar"])
    for x in ["roteiro", "tempos", "audio", "clipes", "falas", "lista"]:
        ap.add_argument(f"--{x}")
    ap.add_argument("--banco", default="banco/kaien")
    a = ap.parse_args()
    {"criar": criar, "separar": separar, "colocar": colocar}[a.modo](a)
