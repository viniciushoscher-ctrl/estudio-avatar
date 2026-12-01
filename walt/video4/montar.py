"""Montagem do vídeo 4 do Walt em 4K por pedaços: palco (telas do iPhone) + falas do Walt (clipes LongCat 4K, um por fala).

Formato Spencer: o Walt abre em tela cheia; depois aparece num quadro arredondado embaixo à esquerda, sobre o palco.
Falas com "qr": cartão do QR com o Walt num quadro.
Falas seguidas do Walt viram um bloco só: cada clipe entra por cima do silêncio do fim do anterior, com troca seca no quadro
em que a pose dele mais se parece (fusão deixava mãos duplicadas), para parecer uma fala única (sem pausa e sem corte aparente).
Uso: python montar.py pasta_trabalho pasta_clipes_4k saida.mp4
"""
import json, subprocess, sys
from pathlib import Path

d = Path(sys.argv[1]); CLIPES = Path(sys.argv[2]); out = sys.argv[3]
AQUI = Path(__file__).parent
V2 = AQUI.parent / "video2"
L = json.load(open(d / "linha.json"))
FPS = 30
q = lambda t: round(t * FPS) / FPS
tmp = d / "pedacos"; tmp.mkdir(exist_ok=True)
LOGO = str(V2 / "logo-canal.png")
QR = str(AQUI.parent / "telas" / "qr-card-4k.png")
MASCARA = str(AQUI / "pip-mascara.png")
ENC = ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-profile:v", "high", "-video_track_timescale", "15360"]
LOGO_F = "[lg0]scale=iw*0.75:-1:flags=lanczos[lg];[v][lg]overlay=W-w-70:H-h-56:format=auto,format=yuv420p"

# 1) agrupa falas seguidas do Walt (mesmo modo, encostadas ou sobrepostas)
blocos = []
for w in L["walt"]:
    modo = "qr" if w.get("qr") else "walt"
    item = dict(ini=q(w["ini"]), fim=q(w["fim"]), src=str(CLIPES / f"{w['id']}-4k.mp4"))
    b = blocos[-1] if blocos else None
    if b and b["modo"] == modo and item["ini"] <= b["fim"] + 0.05:
        b["itens"].append(item); b["fim"] = max(b["fim"], item["fim"])
    else:
        blocos.append(dict(modo=modo, ini=item["ini"], fim=item["fim"], itens=[item]))
# abertura (antes do primeiro trecho de palco) em tela cheia; depois, quadro pequeno
vis = False
for i, b in enumerate(blocos):
    if b["ini"] > (blocos[i - 1]["fim"] if i else 0.0) + 0.05: vis = True
    if b["modo"] == "walt": b["modo"] = "pip" if vis else "cheio"

# 2) pedaços na ordem: palco entre os blocos
total = q(L["duracao"]); pecas, t = [], 0.0
for b in blocos:
    if b["ini"] > t: pecas.append(dict(tipo="palco", ini=t, dur=b["ini"] - t))
    pecas.append(dict(tipo="walt", ini=b["ini"], dur=b["fim"] - b["ini"], bloco=b))
    t = b["fim"]
if t < total: pecas.append(dict(tipo="palco", ini=t, dur=total - t))

def quadros(src, a, b, fps=15):
    """Quadros pequenos (cinza 96x54) do clipe entre a e b segundos."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{max(a, 0):.3f}", "-to", f"{b:.3f}", "-i", src, "-vf",
                        f"fps={fps},scale=96:54,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, 54, 96).astype(np.float32)

def melhor_corte(prev, it):
    """No trecho em que os dois clipes se sobrepõem (silêncio), o instante em que o fim do anterior mais se parece
    com o começo do próximo: o corte cai ali e quase não se vê."""
    a0, a1 = it["ini"] - prev["ini"], prev["fim"] - prev["ini"]
    if a1 - a0 < 0.1: return it["ini"]
    A = quadros(prev["src"], a0, a1); B = quadros(it["src"], 0, a1 - a0)
    m = min(len(A), len(B))
    if m == 0: return it["ini"]
    err = [((A[i] - B[i]) ** 2).mean() for i in range(m)]
    i = min(range(m), key=lambda i: err[i])
    return it["ini"] + i / 15

def walt_stream(b, k0):
    """Entradas e filtro que geram [wv]: os clipes do bloco emendados (fusão curta no silêncio entre as frases)."""
    ins, f = [], []
    for i, it in enumerate(b["itens"]):
        ins += ["-i", it["src"]]
        f.append(f"[{k0 + i}:v]fps={FPS},setsar=1,tpad=stop_mode=clone:stop_duration=3,settb=AVTB[c{i}]")
    cur = "c0"
    for i in range(1, len(b["itens"])):
        prev, it = b["itens"][i - 1], b["itens"][i]
        corte = melhor_corte(prev, it)  # cada clipe entra no seu tempo; troca seca no quadro mais parecido
        f[i] = f[i].replace(f"[c{i}]", f"[c{i}r]")
        f.append(f"[c{i}r]tpad=start_duration={it['ini'] - b['ini']:.3f}:start_mode=add,trim=start={corte - b['ini']:.3f},setpts=PTS-STARTPTS[c{i}]")
        f.append(f"[{cur}]trim=end={corte - b['ini']:.3f},setpts=PTS-STARTPTS[p{i}];[p{i}][c{i}]concat=n=2:v=1:a=0[x{i}]"); cur = f"x{i}"
    f.append(f"[{cur}]null[wv]")
    return ins, ";".join(f)

lista = []
for k, p in enumerate(pecas):
    f = tmp / f"{k:03d}.mp4"; lista.append(f)
    if f.exists() and f.stat().st_size > 1000 and "--refazer" not in sys.argv: continue
    n = round(p["dur"] * FPS)
    if p["tipo"] == "palco":
        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{p['ini']:.4f}", "-i", str(d / "palco.mp4"), "-i", LOGO,
               "-filter_complex", f"[0:v]fps={FPS},setsar=1[v];[1:v]null[lg0];{LOGO_F}", "-frames:v", str(n)] + ENC + [str(f)]
    else:
        b = p["bloco"]
        if b["modo"] == "cheio":
            base = ["-i", LOGO]; ins, wf = walt_stream(b, 1)
            fil = f"{wf};[wv]scale=3840:2160,setsar=1[v];[0:v]null[lg0];{LOGO_F}"
        elif b["modo"] == "pip":
            base = ["-ss", f"{p['ini']:.4f}", "-i", str(d / "palco.mp4"), "-i", LOGO, "-loop", "1", "-i", MASCARA]
            ins, wf = walt_stream(b, 3)
            fil = (f"{wf};[wv]crop=1400:1400:1220:0,scale=960:960:flags=lanczos,format=rgba[w0];"
                   f"[2:v]format=gray,scale=960:960[m];[w0][m]alphamerge[w];"
                   f"[0:v]fps={FPS},setsar=1[bg];[bg][w]overlay=48:1100:shortest=1[v];[1:v]null[lg0];{LOGO_F}")
        else:  # qr
            base = ["-loop", "1", "-framerate", str(FPS), "-i", QR, "-i", LOGO]; ins, wf = walt_stream(b, 2)
            fil = (f"{wf};[wv]scale=1600:900:flags=lanczos,pad=1624:924:12:12:color=0xF6F0E4[w];"
                   f"[0:v]scale=3840:2160,setsar=1[bg];[bg][w]overlay=2140:1150[v];[1:v]null[lg0];{LOGO_F}")
        cmd = ["ffmpeg", "-loglevel", "error", "-y"] + base + ins + ["-filter_complex", fil, "-frames:v", str(n)] + ENC + [str(f)]
    subprocess.run(cmd, check=True)
    print(f"{k:02d} {p['tipo']}{' ' + p['bloco']['modo'] + ' x' + str(len(p['bloco']['itens'])) if p['tipo'] == 'walt' else ''} {p['ini']:7.2f} +{p['dur']:5.2f}", flush=True)

(tmp / "lista.txt").write_text("".join(f"file '{x.name}'\n" for x in lista))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"),
                "-i", str(d / "narracao.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", out], check=True)
print("ok", out)
