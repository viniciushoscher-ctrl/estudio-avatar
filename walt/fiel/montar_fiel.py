"""Montagem dos vídeos 5–8 do Walt com o iPhone fiel (palco 3840x2160 do motor do vídeo 9).
Walt em tela cheia na abertura; no meio, quando ele fala, tela dividida: Walt à esquerda, centro do palco (iPhone ou cartão do QR) à direita.
(Base: montagem do vídeo 4.) em 4K por pedaços: palco (telas do iPhone) + falas do Walt (clipes LongCat 4K, um por fala).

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
# onde a voz começa/termina dentro de cada clipe; o bloco só aparece 0,15 s antes da primeira palavra (pula a pose parada)
from costura import fala
T0 = 0.0
for b in blocos:
    for it in b["itens"]: it["voz"] = fala(it["src"])
    novo = q(b["itens"][0]["ini"] + b["itens"][0]["voz"][0] - 0.15)
    if novo > b["ini"]:
        if b["ini"] == 0.0: T0 = novo  # abertura: o vídeo começa aí (narração também)
        b["ini"] = novo
# abertura (antes do primeiro trecho de palco) em tela cheia; depois, quadro pequeno
vis = False
for i, b in enumerate(blocos):
    if b["ini"] > (blocos[i - 1]["fim"] if i else T0) + 0.05: vis = True
    if b["modo"] == "walt": b["modo"] = "pip" if vis else "cheio"
# encerramento: o último bloco do Walt (despedida) volta à tela cheia
if blocos and blocos[-1]["modo"] == "pip": blocos[-1]["modo"] = "cheio"

# 2) pedaços na ordem: palco entre os blocos
total = q(L["duracao"]); pecas, t = [], T0
for b in blocos:
    if b["ini"] > t: pecas.append(dict(tipo="palco", ini=t, dur=b["ini"] - t))
    pecas.append(dict(tipo="walt", ini=b["ini"], dur=b["fim"] - b["ini"], bloco=b))
    t = b["fim"]
if t < total: pecas.append(dict(tipo="palco", ini=t, dur=total - t))

def walt_stream(b, k0):
    """Entradas e filtro que geram [wv]: os clipes do bloco emendados num fluxo só.
    Cada clipe LongCat nasce PARADO na foto (~0,6 s sem nenhum movimento) e isso aparecia como o Walt parando e voltando.
    Agora a parte parada nunca entra: o anterior segue mexendo depois da última palavra e a troca cai 0,08 s antes
    da primeira palavra do próximo, já em movimento. Sem fusão (mãos duplicam). Enquadramento alterna (aberto / fechado
    1,12x no rosto) a cada troca, como corte de câmera, para não parecer pulo."""
    ins, f, segs = [], [], []
    its = b["itens"]
    for i, it in enumerate(its):
        ins += ["-i", it["src"]]
        s0 = b["ini"] if i == 0 else q(it["ini"] + it["voz"][0] - 0.08)
        e0 = b["fim"] if i == len(its) - 1 else q(its[i + 1]["ini"] + its[i + 1]["voz"][0] - 0.08)
        zoom = (",scale=4300:2419:flags=lanczos,crop=3840:2160:230:60") if i % 2 else ""
        f.append(f"[{k0 + i}:v]fps={FPS},setsar=1,tpad=stop_mode=clone:stop_duration=3,settb=AVTB,"
                 f"trim=start={s0 - it['ini']:.4f}:end={e0 - it['ini']:.4f},setpts=PTS-STARTPTS{zoom},setsar=1[c{i}]")
    f.append("".join(f"[c{i}]" for i in range(len(its))) + f"concat=n={len(its)}:v=1:a=0[wv]")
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
        else:  # pip ou qr: tela dividida (Walt à esquerda, centro do palco à direita)
            base = ["-ss", f"{p['ini']:.4f}", "-i", str(d / "palco.mp4"), "-i", LOGO]
            ins, wf = walt_stream(b, 2)
            fil = (f"{wf};[wv]scale=3840:2160,setsar=1,crop=1920:2160:960:0[w];"
                   f"[0:v]fps={FPS},setsar=1,crop=1920:2160:960:0[r];[w][r]hstack=inputs=2[v];[1:v]null[lg0];{LOGO_F}")
        cmd = ["ffmpeg", "-loglevel", "error", "-y"] + base + ins + ["-filter_complex", fil, "-frames:v", str(n)] + ENC + [str(f)]
    subprocess.run(cmd, check=True)
    print(f"{k:02d} {p['tipo']}{' ' + p['bloco']['modo'] + ' x' + str(len(p['bloco']['itens'])) if p['tipo'] == 'walt' else ''} {p['ini']:7.2f} +{p['dur']:5.2f}", flush=True)

# voz igual do começo ao fim (tom e timbre de cada fala trazidos ao padrão do vídeo, sem mexer no tempo)
VOZ = d / "narracao-igual.wav"
if not VOZ.exists():
    subprocess.run([sys.executable, "-W", "ignore", str(AQUI / "igualar_voz.py"), str(d / "narracao.wav"), str(VOZ), str(d / "linha.json")], check=True)
(tmp / "lista.txt").write_text("".join(f"file '{x.name}'\n" for x in lista))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"),
                "-ss", f"{T0:.3f}", "-i", str(VOZ), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{total - T0:.3f}", "-movflags", "+faststart", out], check=True)
print("ok", out)
