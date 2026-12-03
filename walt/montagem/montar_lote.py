"""Montagem final de um vídeo do Walt (lote 10+) em 4K (3840x2160, 30 fps), num passe do ffmpeg.
Entrada (pasta D): pecas.json, trilha.wav (48 kHz), clipes/vNN-bloco-XX.mp4 (LongCat: 'cheio' 832x480, 'meio' 512x576),
painel-vNN.mp4 + painel-vNN.json (metade direita 1920x2160, começa em 'ini' s da trilha), logo.png; roteiro.txt (legenda).
- 'cheio' (abertura/encerramento): Walt em tela cheia;
- 'meio': metade esquerda Walt (enquadramento alterna aberto/fechado a cada bloco, corte seco), metade direita o iPhone;
- 'parado' (silêncio longo): Walt congelado no último quadro do bloco anterior (sem gerar na GPU);
- trilha com limitador; logo no canto; legenda .srt (inglês) a partir das frases do pecas.json.
Uso: python montar_lote.py D NN saida.mp4 [--teste ini fim] [--preset veryfast]
"""
import json, re, subprocess, sys, textwrap
from pathlib import Path

D, V, OUT = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
P = json.load(open(D / "pecas.json")); pecas = P["pecas"]; DUR = P["duracao"]
PJ = json.load(open(D / f"painel-v{V}.json")); P0 = PJ["ini"]
PAD = 3.0  # o painel ganha 3 s congelados no começo e no fim (margem para trechos 'meio' fora do palco)
FULL = "scale=3840:-2:flags=lanczos,crop=3840:2160"
MEIO = ["scale=1920:2160:flags=lanczos",                                  # aberto
        "crop=446:502:33:0,scale=1920:2160:flags=lanczos"]               # fechado (~1,15x), cabeça no topo
SHARP = "unsharp=5:5:0.55:5:5:0.0,setsar=1"

gens = [p for p in pecas if p["tipo"] == "gen"]
idx = {p["arquivo"]: i for i, p in enumerate(gens)}          # entrada ffmpeg de cada bloco
usos = {p["arquivo"]: 1 for p in gens}                       # quantas vezes cada bloco é usado (bloco + parados seguintes)
anterior, plano = None, []
for p in pecas:
    if p["tipo"] == "gen": anterior = p; plano.append(("gen", p, p))
    else:
        fonte = anterior or gens[0]; usos[fonte["arquivo"]] += 1; plano.append(("parado", p, fonte))
n_meio = sum(1 for _, p, _ in plano if p["formato"] == "meio")

fil = []
for p in gens:   # cada bloco: 30 fps, um pouco de quadro congelado no fim (o LongCat às vezes sai 1-2 quadros curto)
    k = p["arquivo"]
    fil.append(f"[{idx[k]}:v]fps=30,setsar=1,tpad=stop_mode=clone:stop_duration=1,split={usos[k]}" + "".join(f"[{k}_{j}]" for j in range(usos[k])))
ip = len(gens)   # painel
fil.append(f"[{ip}:v]fps=30,setsar=1,tpad=start_mode=clone:start_duration={PAD}:stop_mode=clone:stop_duration={PAD}"
           + (f",split={n_meio}" + "".join(f"[pn{j}]" for j in range(n_meio)) if n_meio > 1 else "[pn0]"))
usado = {k: 0 for k in usos}; segs = []; jm = 0; enq = {}   # enquadramento por bloco 'meio' (alterna)
alt = 0
for tipo, p, fonte in plano:
    if tipo == "gen" and p["formato"] == "meio": enq[p["arquivo"]] = alt % 2; alt += 1
for i, (tipo, p, fonte) in enumerate(plano):
    k = fonte["arquivo"]; s = f"{k}_{usado[k]}"; usado[k] += 1; d = p["fim"] - p["ini"]
    if tipo == "gen": w = f"[{s}]trim=0:{d:.4f},setpts=PTS-STARTPTS"
    else:            # último quadro do bloco anterior, congelado pela duração do silêncio
        fd = fonte["fim"] - fonte["ini"]
        w = f"[{s}]trim={max(0.0, fd - 0.04):.4f}:{fd:.4f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={d + 0.1:.4f},trim=0:{d:.4f},setpts=PTS-STARTPTS"
    if p["formato"] == "cheio":
        fil.append(f"{w},{FULL},{SHARP}[g{i}]")
    else:
        fr = MEIO[enq.get(k, 0)]
        a = p["ini"] - P0 + PAD
        fil.append(f"{w},{fr},{SHARP}[l{i}]")
        fil.append(f"[pn{jm}]trim={max(0.0, a):.4f}:{max(0.0, a) + d:.4f},setpts=PTS-STARTPTS[r{i}]"); jm += 1
        fil.append(f"[l{i}][r{i}]hstack=inputs=2[g{i}]")
    segs.append(f"[g{i}]")
fil.append("".join(segs) + f"concat=n={len(segs)}:v=1:a=0,format=yuv420p[V0]")
il, ia = ip + 1, ip + 2
fil.append(f"[{il}:v]scale=iw*0.75:-1:flags=lanczos[lg]")
fil.append("[V0][lg]overlay=W-w-70:H-h-56:format=auto,format=yuv420p[V]")
fil.append(f"[{ia}:a]alimiter=limit=0.89:level=false,aresample=48000[A1]")

ins = []
for p in gens: ins += ["-i", str(D / "clipes" / f"{p['arquivo']}.mp4")]
ins += ["-i", str(D / f"painel-v{V}.mp4"), "-i", str(D / "logo.png"), "-i", str(D / "trilha.wav")]
preset = sys.argv[sys.argv.index("--preset") + 1] if "--preset" in sys.argv else "veryfast"
cmd = ["ffmpeg", "-loglevel", "error", "-stats", "-y"] + ins + ["-filter_complex", ";".join(fil), "-map", "[V]", "-map", "[A1]",
       "-c:v", "libx264", "-preset", preset, "-crf", "18", "-r", "30", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart"]
if "--teste" in sys.argv:
    i = sys.argv.index("--teste"); cmd += ["-ss", sys.argv[i + 1], "-to", sys.argv[i + 2]]
else:
    cmd += ["-t", f"{DUR:.3f}"]
subprocess.run(cmd + [OUT], check=True); print("pronto:", OUT)

# legenda em inglês (uma ou mais legendas por frase, até 2 linhas de 42 letras), nos tempos reais da voz
rot = D / "roteiro.txt"
if rot.exists():
    linhas = [re.sub(r"\[[^\]]*\]", "", l).strip() for l in rot.read_text(encoding="utf-8").splitlines() if l.strip()]
    def tc(t): h, r = divmod(t, 3600); m, s = divmod(r, 60); return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}"
    out, n = [], 0
    for f in P["frases"]:
        txt = re.sub(r"\s+", " ", linhas[f["n"] - 1]) if f["n"] - 1 < len(linhas) else ""
        if not txt: continue
        pedacos = textwrap.wrap(txt, 84) or [txt]; tot = sum(len(x) for x in pedacos); t = f["ini"]
        for x in pedacos:
            d = (f["fim"] - f["ini"]) * len(x) / tot; n += 1
            out.append(f"{n}\n{tc(t)} --> {tc(t + d)}\n" + "\n".join(textwrap.wrap(x, 42)) + "\n"); t += d
    Path(OUT).with_suffix(".srt").write_text("\n".join(out), encoding="utf-8"); print("legenda:", Path(OUT).with_suffix(".srt"))
