"""Edição final no estilo dos canais de avatar: avatar sozinho, tela dividida e b-roll em tela cheia.

Cada linha do roteiro vira um trecho do vídeo, com a duração exata da fala dessa linha:
  linha sem marca                  -> Hiroshi falando em tela cheia
  [split: descrição da imagem] ... -> Hiroshi à esquerda, imagem à direita (com zoom lento)
  [broll: descrição da imagem] ... -> imagem em tela cheia (zoom lento), a voz continua
  [avatar] ...                     -> força o Hiroshi em tela cheia
As imagens vêm de gpu/broll_imagens.py (broll/linha-NNN.jpg). Só usa ffmpeg (sem dependências).

Uso:
  python motor/montar.py --roteiro r.txt --tempos tempos.json --avatar avatar.mp4 --audio fala.wav \
      --broll broll --saida final.mp4
"""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

FPS = 25
# saída padrão em 4K (o YouTube dá bitrate e codec melhores para vídeos 4K); SAIDA_RES=1920x1080 volta para HD
W, H = map(int, os.environ.get("SAIDA_RES", "3840x2160").split("x"))


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def trechos(roteiro, tempos):
    linhas = [l for l in Path(roteiro).read_text(encoding="utf-8").splitlines() if l.strip()]
    sr, amostras = tempos["sr"], tempos["amostras"]
    assert len(amostras) == len(linhas), f"{len(amostras)} tempos para {len(linhas)} linhas"
    out, q0, acum = [], 0, 0
    for i, (l, n) in enumerate(zip(linhas, amostras)):
        acum += n
        q1 = round(acum / sr * FPS)
        m = re.match(r"^\s*\[(broll|split|avatar)\b", l, re.I)
        tipo = m.group(1).lower() if m else "avatar"
        if out and tipo == "avatar" and out[-1]["tipo"] == "avatar":
            out[-1]["q1"] = q1  # junta falas seguidas do avatar num trecho só
        else:
            out.append({"tipo": tipo, "linha": i, "q0": q0, "q1": q1})
        q0 = q1
    return out


def zoom(img, quadros, w, h, sentido):
    """Filtro de zoom lento (Ken Burns) para uma imagem parada."""
    z = f"min(1+0.10*on/{quadros},1.10)" if sentido else f"max(1.10-0.10*on/{quadros},1.0)"
    k = 2 if w <= 1920 else 1.25  # imagem maior que a saída: zoom suave sem tremer
    sw, sh = int(w * k) // 2 * 2, int(h * k) // 2 * 2
    return (f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,crop={sw}:{sh},"
            f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={quadros}:s={w}x{h}:fps={FPS},"
            f"setsar=1")


def duracao(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout)
    except ValueError:
        return 0.0


def video_broll(clipes, n, seg, enc_extra):
    """Preenche n quadros com vídeos reais: cortes de até 8 s de cada clipe, em sequência (repete se faltar)."""
    tmp = Path(seg).with_suffix("")
    tmp.mkdir(exist_ok=True)
    durs = [(c, duracao(c)) for c in clipes]
    durs = [(c, d) for c, d in durs if d > 0.5]
    if not durs:
        return False
    partes, falta, i = [], n, 0
    while falta > 0:
        c, d = durs[i % len(durs)]
        q = min(falta, max(1, int(min(d - 0.4, 8.0) * FPS)))
        p = tmp / f"p{i:03d}.mp4"
        ini = 0.3 if d > 2 else 0.0
        ff("-ss", f"{ini:.2f}", "-i", str(c), "-vf",
           f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,"
           "tpad=stop_mode=clone:stop=100", "-frames:v", str(q), "-an", "-c:v", "libx264", "-crf", "18",
           "-preset", "fast", "-pix_fmt", "yuv420p", str(p))
        partes.append(p)
        falta -= q
        i += 1
    (tmp / "l.txt").write_text("".join(f"file '{p}'\n" for p in partes))
    ff("-f", "concat", "-safe", "0", "-i", str(tmp / "l.txt"), "-c", "copy", str(seg))
    return True


TOMADA = float(os.environ.get("TOMADA_S", "0"))  # >0: cortes a cada ~N s (retenção), mistura imagem e clipes


def mov_imagem(img, quadros, w, h, tipo):
    """Quatro movimentos de câmera numa imagem parada: aproximar, afastar, panorâmica p/ direita e p/ esquerda."""
    k = 1.25
    sw, sh = int(w * k) // 2 * 2, int(h * k) // 2 * 2
    base = f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,crop={sw}:{sh},"
    if tipo % 4 == 0:
        z, x, y = f"min(1+0.12*on/{quadros},1.12)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif tipo % 4 == 1:
        z, x, y = f"max(1.12-0.12*on/{quadros},1.0)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif tipo % 4 == 2:
        z, x, y = "1.15", f"(iw-iw/zoom)*on/{quadros}", "ih/2-(ih/zoom/2)"
    else:
        z, x, y = "1.15", f"(iw-iw/zoom)*(1-on/{quadros})", "ih/2-(ih/zoom/2)"
    return base + f"zoompan=z='{z}':x='{x}':y='{y}':d={quadros}:s={w}x{h}:fps={FPS},setsar=1"


def broll_misto(img, videos, n, seg, k):
    """Retenção: tomadas de ~TOMADA s alternando a imagem de IA (com movimentos diferentes) e clipes reais."""
    tmp = Path(seg).with_suffix("")
    tmp.mkdir(exist_ok=True)
    vids = [(c, duracao(c)) for c in videos]
    vids = [(c, d) for c, d in vids if d > 1.5]
    alvo = max(int(TOMADA * FPS), FPS * 3)
    nt = max(1, round(n / alvo))
    tam = [n // nt + (1 if i < n % nt else 0) for i in range(nt)]
    partes, iv, im = [], 0, 0
    for i, q in enumerate(tam):
        p = tmp / f"t{i:03d}.mp4"
        usar_video = vids and img.exists() and i % 2 == 1 or (vids and not img.exists())
        if usar_video:
            c, d = vids[iv % len(vids)]
            ini = 0.3 + (iv // len(vids)) * 4.0
            if ini + q / FPS > d:
                ini = 0.3 if d > 2 else 0.0
            iv += 1
            ff("-ss", f"{ini:.2f}", "-i", str(c), "-vf",
               f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,"
               "tpad=stop_mode=clone:stop=300", "-frames:v", str(q), "-an", "-c:v", "libx264", "-crf", "18",
               "-preset", "fast", "-pix_fmt", "yuv420p", str(p))
        else:
            ff("-loop", "1", "-i", str(img), "-vf", mov_imagem(img, q, W, H, k + im), "-frames:v", str(q),
               "-r", str(FPS), "-an", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p",
               str(p))
            im += 1
        partes.append(p)
    (tmp / "l.txt").write_text("".join(f"file '{p}'\n" for p in partes))
    ff("-f", "concat", "-safe", "0", "-i", str(tmp / "l.txt"), "-c", "copy", str(seg))
    return nt


def montar(roteiro, tempos, avatar, audio, broll, saida, clipes=None):
    tempos = json.loads(Path(tempos).read_text())
    tmp = Path(tempfile.mkdtemp())
    lista = []
    for k, t in enumerate(trechos(roteiro, tempos)):
        n = t["q1"] - t["q0"]
        if n <= 0:
            continue
        ini, dur = t["q0"] / FPS, n / FPS
        seg = tmp / f"s{k:04d}.mp4"
        img = Path(broll, f"linha-{t['linha']:03d}.jpg")
        clipe = Path(clipes, f"linha-{t['linha']:03d}.mp4") if clipes else None
        fonte, ini_fonte = (str(clipe), 0.0) if clipe and clipe.exists() else (avatar, ini)
        videos = sorted(Path(broll).glob(f"linha-{t['linha']:03d}-*.mp4"))
        if TOMADA > 0 and t["tipo"] == "broll" and (img.exists() or videos):
            nt = broll_misto(img, videos, n, seg, k)
            lista.append(seg)
            print(f"[montar] misto  {ini:7.2f}s +{dur:5.2f}s ({nt} tomadas, {len(videos)} clipe(s))", flush=True)
            continue
        if t["tipo"] in ("broll", "split") and videos and video_broll(videos, n, seg, None):
            lista.append(seg)
            print(f"[montar] video  {ini:7.2f}s +{dur:5.2f}s ({len(videos)} clipe(s))", flush=True)
            continue
        tipo = t["tipo"] if img.exists() or t["tipo"] == "avatar" else "avatar"
        enc = ["-frames:v", str(n), "-r", str(FPS), "-an", "-c:v", "libx264", "-crf", "18", "-preset", "fast",
               "-pix_fmt", "yuv420p", str(seg)]
        if tipo == "avatar":
            ff("-ss", f"{ini_fonte:.3f}", "-i", fonte, "-vf",
               f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},unsharp=5:5:0.6,setsar=1,"
               "tpad=stop_mode=clone:stop=50", *enc)
        elif tipo == "broll":
            ff("-loop", "1", "-i", str(img), "-vf", zoom(img, n, W, H, k % 2 == 0), *enc)
        else:  # split: Hiroshi à esquerda (recorte central), imagem à direita
            ff("-ss", f"{ini_fonte:.3f}", "-i", fonte, "-loop", "1", "-i", str(img), "-filter_complex",
               f"[0:v]crop=ih*{W // 2}/{H}:ih,scale={W // 2}:{H}:flags=lanczos,unsharp=5:5:0.6,setsar=1,tpad=stop_mode=clone:stop=50[a];"
               f"[1:v]{zoom(img, n, W // 2, H, k % 2 == 0)}[b];[a][b]hstack=inputs=2[v]",
               "-map", "[v]", *enc)
        lista.append(seg)
        print(f"[montar] {tipo:6s} {ini:7.2f}s +{dur:5.2f}s", flush=True)
    (tmp / "lista.txt").write_text("".join(f"file '{p}'\n" for p in lista))
    ff("-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"), "-i", audio, "-map", "0:v", "-map", "1:a",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida)
    print(f"[montar] {saida} pronto", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for a in ["roteiro", "tempos", "audio", "broll", "saida"]:
        ap.add_argument(f"--{a}", required=True)
    ap.add_argument("--avatar", default=None, help="vídeo do avatar inteiro (motor MuseTalk)")
    ap.add_argument("--clipes", default=None, help="pasta com um clipe do LongCat por trecho (linha-NNN.mp4)")
    a = ap.parse_args()
    montar(a.roteiro, a.tempos, a.avatar, a.audio, a.broll, a.saida, a.clipes)
