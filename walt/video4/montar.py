"""Montagem do vídeo 4 do Walt em 4K por pedaços: palco (telas do iPhone) + falas do Walt (clipes LongCat 4K, um por fala).
Falas com "qr": cartão do QR e Walt num quadro. Falas com cartão do palco (apostila/resumo) ou [quadro]: cartão ao fundo e Walt num quadro.
Uso: python montar.py pasta_trabalho pasta_clipes_4k saida.mp4
"""
import json, subprocess, sys
from pathlib import Path

d = Path(sys.argv[1]); CLIPES = Path(sys.argv[2]); out = sys.argv[3]  # CLIPES: pasta com fala-NNN-4k.mp4 (LongCat, já em 4K)
AQUI = Path(__file__).parent
V2 = AQUI.parent / "video2"
L = json.load(open(d / "linha.json"))
FPS = 30
q = lambda t: round(t * FPS) / FPS
tmp = d / "pedacos"; tmp.mkdir(exist_ok=True)
LOGO = str(V2 / "logo-canal.png")
QR = str(AQUI.parent / "telas" / "qr-card-4k.png")
SUB = str(V2 / "botao-inscrever.png")
ENC = ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-profile:v", "high", "-video_track_timescale", "15360"]
UP = "scale=3840:2160,setsar=1"
# logo: 75% do tamanho do PNG, 70 px da borda direita e 56 px de baixo
LOGO_F = "[1:v]scale=iw*0.75:-1:flags=lanczos[lg];[v][lg]overlay=W-w-70:H-h-56:format=auto,format=yuv420p"

GANCHO = None
# falas do Walt ditas com um cartão na tela (apostila, resumo): cartão do palco ao fundo, Walt num quadro
QUADRO = {round(a["t"], 1) for a in L["acoes"] if (a.get("a") or "").startswith(("card guide", "card summary", "reveal"))}

def atraso_gancho(mp4, wav):
    """Onde o áudio do gancho.wav começa dentro do clipe do HeyGen (correlação cruzada)."""
    import numpy as np, soundfile as sf, tempfile
    tmpw = tempfile.mktemp(suffix=".wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mp4, "-ac", "1", "-ar", "8000", tmpw], check=True)
    a, _ = sf.read(tmpw, dtype="float32")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-ac", "1", "-ar", "8000", tmpw], check=True)
    b, _ = sf.read(tmpw, dtype="float32")
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    k = int(np.argmax(c[: len(a)])); return k / 8000

pecas, t = [], 0.0
total = q(L["duracao"])
for w in L["walt"]:
    ini, fim = q(w["ini"]), q(w["fim"])
    if ini > t:
        if pecas and pecas[-1][0] in ("walt", "gancho") and ini - t < 1.2:
            # pausa curta entre duas falas do Walt: o Walt continua na tela (sem piscar o iPhone)
            tp, i0, d0, s0, q0 = pecas[-1]; pecas[-1] = (tp, i0, d0 + ini - t, s0, q0)
        else:
            pecas.append(("palco", t, ini - t, None, False))
    if w["id"] == "GANCHO":
        SEM = "--sem-gancho" in sys.argv  # prepara todos os outros pedaços enquanto o clipe do HeyGen não chega
        assert GANCHO or SEM, "falta o clipe do gancho do HeyGen (não usar foto parada)"
        off = atraso_gancho(GANCHO, str(d / "gancho.wav")) if GANCHO else 0.0
        if GANCHO: print(f"gancho: áudio começa em {off:.3f}s do clipe")
        pecas.append(("gancho", ini, fim - ini, off, False))
    else:
        # formato Spencer: o Walt abre em tela cheia; depois aparece num quadro arredondado embaixo à esquerda,
        # sobre o celular (ou o cartão) do palco. QR: cartão do QR com o Walt num quadro.
        abertura = not any(p[0] == "palco" for p in pecas)
        modo = "qr" if w.get("qr") else (("zoom" if sum(1 for p in pecas if p[4] in (False, "zoom") and p[0] == "walt") % 2 else False) if abertura else "pip")
        pecas.append(("walt", ini, fim - ini, str(CLIPES / f"{w['id']}-4k.mp4"), modo))
    t = fim
if t < total: pecas.append(("palco", t, total - t, None, False))

lista = []
for k, (tipo, ini, dur, src, qr) in enumerate(pecas):
    f = tmp / f"{k:03d}.mp4"; lista.append(f)
    if f.exists() and f.stat().st_size > 1000 and "--refazer" not in sys.argv:
        continue
    n = round(dur * FPS)
    if tipo == "gancho" and not GANCHO:
        print("gancho: pedaço pulado (sem o clipe do HeyGen)"); continue
    if tipo == "palco":
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{ini:.4f}", "-i", str(d / "palco.mp4"), "-i", LOGO,
               "-filter_complex", f"[0:v]fps={FPS},setsar=1[v];{LOGO_F}", "-frames:v", str(n)] + ENC + [str(f)]
    elif tipo == "gancho":
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{src:.4f}", "-i", GANCHO, "-i", LOGO, "-filter_complex",
               f"[0:v]scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,crop=3840:2160,"
               f"unsharp=5:5:0.6:5:5:0.0,setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=2[v];{LOGO_F}",
               "-frames:v", str(n)] + ENC + [str(f)]
    elif qr == "sub" and False:
        # pedido de inscrição no meio do vídeo: botão vermelho de inscrever no alto, à direita
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-i", LOGO, "-loop", "1", "-i", SUB,
               "-filter_complex", f"[0:v]{UP},fps={FPS},tpad=stop_mode=clone:stop_duration=2[w];[2:v]format=rgba,fade=in:st=0.6:d=0.3:alpha=1[b];"
               f"[w][b]overlay=W-w-150:150:shortest=1[v];{LOGO_F}", "-frames:v", str(n)] + ENC + [str(f)]
    elif qr == "pip":
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{ini:.4f}", "-i", str(d / "palco.mp4"), "-i", LOGO, "-i", src,
               "-loop", "1", "-i", str(AQUI / "pip-mascara.png"), "-filter_complex",
               f"[2:v]crop=1400:1400:1220:0,scale=960:960:flags=lanczos,fps={FPS},tpad=stop_mode=clone:stop_duration=2,format=rgba[w0];"
               f"[3:v]format=gray,scale=960:960[m];[w0][m]alphamerge,fade=in:st=0:d=0.2:alpha=1[w];"
               f"[0:v]fps={FPS},setsar=1[bg];[bg][w]overlay=48:1100:shortest=1[v];{LOGO_F}",
               "-frames:v", str(n)] + ENC + [str(f)]
    elif qr == "quadro":
        # cartão do palco (apostila/resumo) ao fundo e o Walt num quadro com borda creme, embaixo à direita
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{ini:.4f}", "-i", str(d / "palco.mp4"), "-i", LOGO, "-i", src,
               "-filter_complex", f"[2:v]scale=1440:810:flags=lanczos,pad=1464:834:12:12:color=0xF6F0E4,fps={FPS},"
               f"tpad=stop_mode=clone:stop_duration=2[w];[0:v]fps={FPS},setsar=1[bg];[bg][w]overlay=2300:1270[v];{LOGO_F}",
               "-frames:v", str(n)] + ENC + [str(f)]
    elif qr == "zoom":
        # abertura: um corte sim, um não, aproxima o rosto (corte de câmera, como nos vídeos de quem fala para a câmera)
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-i", LOGO,
               "-filter_complex", f"[0:v]crop=3200:1800:320:80,scale=3840:2160:flags=lanczos,setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=2[v];{LOGO_F}",
               "-frames:v", str(n)] + ENC + [str(f)]
    elif not qr:
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-i", LOGO,
               "-filter_complex", f"[0:v]{UP},fps={FPS},tpad=stop_mode=clone:stop_duration=2[v];{LOGO_F}",
               "-frames:v", str(n)] + ENC + [str(f)]
    else:
        # QR à esquerda (como no cartão), Walt num quadro com borda creme sobre a parte de baixo do texto
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", QR, "-i", LOGO,
               "-i", src, "-filter_complex",
               f"[2:v]scale=1600:900:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,pad=1624:924:12:12:color=0xF6F0E4,fps={FPS},"
               f"tpad=stop_mode=clone:stop_duration=2[w];[0:v]scale=3840:2160,setsar=1[bg];[bg][w]overlay=2140:1150[v];{LOGO_F}",
               "-frames:v", str(n)] + ENC + [str(f)]
    subprocess.run(cmd, check=True)
    print(f"{k:02d} {tipo}{' +QR' if qr else ''} {ini:7.2f} +{dur:5.2f}", flush=True)
if not GANCHO and "--sem-gancho" in sys.argv:
    sys.exit("pedaços prontos; falta só o gancho. Rode de novo com o clipe do HeyGen.")
(tmp / "lista.txt").write_text("".join(f"file '{p.name}'\n" for p in lista))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"),
                "-i", str(d / "narracao.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", out], check=True)
print("ok", out)
