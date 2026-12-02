"""Montagem final do vídeo 9 em 4K (3840x2160, 30 fps), num único passe do ffmpeg.
- Walt (LongCat 832x480) com o corte da frase 40, em tela cheia na abertura e no encerramento;
- no meio, metade esquerda = Walt (enquadramento alterna aberto/fechado em cada emenda, para esconder o pulo),
  metade direita = painel do iPhone (palco/painel-a.mp4 + painel-b.mp4);
- trilha final (-16 LUFS) com limitador de pico; logo do canal no canto.
Uso: python montar9.py [--teste ini fim]  → walt-video9-4k.mp4 (ou teste.mp4)
"""
import json, subprocess, sys
from pathlib import Path
D = Path(__file__).parent
c = json.load(open(D / "palco" / "corte.json")); B = json.load(open(D / "blocos.json")); SB = json.load(open(D / "subblocos.json"))
C0, C1, CUT = c["c0"], c["c1"], c["corte"]
T = lambda t: t if t < C0 else (C0 if t < C1 else t - CUT)
S, E, FIM = c["palco_ini"], c["palco_fim"], c["duracao_final"]
# emendas do Walt (tempo final) dentro do trecho dividido + o corte da frase 40
emendas = sorted({round(T(x), 3) for x in [b["fim"] for b in B["blocos"][:-1] if not any(p[0].startswith(f"bloco-{b['n']:02d}") for p in SB)] + [p[2] for p in SB]} | {round(C0, 3)})
emendas = [x for x in emendas if S + 0.5 < x < E - 0.5]
cortes = [S] + emendas + [E]
print("emendas no trecho dividido:", emendas)
FRAMING = ["crop=432:480:200:0,scale=1920:2160:flags=lanczos",           # aberto
           "crop=372:418:229:10,scale=1920:2160:flags=lanczos"]          # fechado (~1,16x)
FULL = "scale=3840:-2:flags=lanczos,crop=3840:2160"
SHARP = "unsharp=5:5:0.55:5:5:0.0,setsar=1"
fil = [f"[0:v]trim=0:{C0:.4f},setpts=PTS-STARTPTS[w1]", f"[0:v]trim={C1:.4f},setpts=PTS-STARTPTS[w2]",
       "[w1][w2]concat=n=2:v=1:a=0,fps=30,setsar=1[wc]"]
n_part = len(cortes) - 1
fil.append(f"[wc]split={n_part + 2}" + "".join(f"[s{i}]" for i in range(n_part + 2)))
fil.append(f"[s0]trim=0:{S:.4f},setpts=PTS-STARTPTS,{FULL},{SHARP}[A]")
for i in range(n_part):
    a, b = cortes[i], cortes[i + 1]
    fil.append(f"[s{i + 1}]trim={a:.4f}:{b:.4f},setpts=PTS-STARTPTS,{FRAMING[i % 2]},{SHARP}[l{i}]")
fil.append("".join(f"[l{i}]" for i in range(n_part)) + f"concat=n={n_part}:v=1:a=0[L]")
fil.append(f"[1:v][2:v]concat=n=2:v=1:a=0,trim=0:{E - S:.4f},setpts=PTS-STARTPTS,fps=30,setsar=1[P]")
fil.append("[L][P]hstack=inputs=2[MID]")
fil.append(f"[s{n_part + 1}]trim={E:.4f},setpts=PTS-STARTPTS,{FULL},{SHARP}[C]")
fil.append("[A][MID][C]concat=n=3:v=1:a=0,format=yuv420p[V0]")
fil.append("[3:v]scale=iw*0.75:-1:flags=lanczos[lg]")
fil.append("[V0][lg]overlay=W-w-70:H-h-56:format=auto,format=yuv420p[V]")
fil.append("[4:a]alimiter=limit=0.89:level=false,aresample=48000[A1]")
teste = "--teste" in sys.argv
out = D / ((sys.argv[sys.argv.index("--saida") + 1] if "--saida" in sys.argv else "teste.mp4") if teste else "walt-video9-4k.mp4")
cmd = ["ffmpeg", "-loglevel", "error", "-stats", "-y",
       "-i", str(D / "walt9-walt-completo-480p.mp4"), "-i", str(D / "palco" / "painel-a.mp4"), "-i", str(D / "palco" / "painel-b.mp4"),
       "-i", str(D.parent.parent / "estudio-avatar" / "walt" / "video2" / "logo-canal.png"), "-i", str(D / "trilha-final.wav"),
       "-filter_complex", ";".join(fil), "-map", "[V]", "-map", "[A1]",
       "-c:v", "libx264", "-preset", "faster", "-crf", "18", "-r", "30", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart"]
if teste:
    i = sys.argv.index("--teste"); cmd += ["-ss", sys.argv[i + 1], "-to", sys.argv[i + 2], str(out)]
else:
    cmd += ["-t", f"{FIM:.3f}", str(out)]
subprocess.run(cmd, check=True); print("pronto:", out)
