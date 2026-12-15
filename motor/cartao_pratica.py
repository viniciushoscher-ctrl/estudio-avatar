"""Cartão "Today's practice" (aprovado pelo usuário 15/12/2026): paisagem calma de assets/kaien/pratica com
zoom lento, a frase entra e sai devagar, e a voz da Kaien lê a prática por cima.
uso: cartao_pratica.py PRATICA.txt VOZ.wav W H FPS AR saida.mkv
PRATICA.txt: 1ª linha = frase na tela (quebra com |); a voz vem pronta em VOZ.wav."""
import subprocess, sys, zlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
txt, voz, W, H, FPS, AR, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), sys.argv[6], sys.argv[7]
AQUI = Path(__file__).resolve().parent.parent
linhas = open(txt, encoding="utf-8").read().splitlines()[0].strip().split("|")
dv = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voz]))
dur = round(max(8.0, dv + 3.2), 2)
imgs = sorted((AQUI / "assets/kaien/pratica").glob("*.jpg"))
im = Image.open(imgs[zlib.crc32(Path(txt).name.encode()) % len(imgs)]).convert("RGB")
s = max(W * 1.06 / im.width, H * 1.06 / im.height)
im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
u = H / 1080  # escala dos textos
lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
veu = Image.new("L", (W, H), 0)
ImageDraw.Draw(veu).rounded_rectangle((W * .14, H * .28, W * .86, H * .72), int(60 * u), fill=150)
veu = veu.filter(ImageFilter.GaussianBlur(70 * u))
F = AQUI / "assets/kaien/fonts"
fk = ImageFont.truetype(str(F / "EBGaramond.ttf"), int(38 * u)); ff = ImageFont.truetype(str(F / "Cormorant-Italic.ttf"), int(88 * u))
def centro(y, t, f, cor, esp=0):
    x = (W - d.textlength(t, font=f) - esp * len(t)) / 2
    for ch in (t if esp else [t]):
        d.text((x, y), ch, font=f, fill=cor); x += d.textlength(ch, font=f) + esp
y0 = H / 2 - len(linhas) * 50 * u + 20 * u
centro(y0 - 95 * u, "TODAY'S PRACTICE", fk, (245, 225, 180, 255), 7 * u)
d.line((W / 2 - 60 * u, y0 - 38 * u, W / 2 + 60 * u, y0 - 38 * u), fill=(245, 225, 180, 200), width=max(2, int(2 * u)))
for i, l in enumerate(linhas):
    centro(y0 + i * 100 * u, l.strip(), ff, (250, 246, 236, 255))
L = np.asarray(lay).astype(np.float32)
S = np.asarray(lay.split()[3].filter(ImageFilter.GaussianBlur(4 * u))).astype(np.float32)[..., None] / 255
V = np.asarray(veu).astype(np.float32)[..., None] / 255
A = L[..., 3:4] / 255
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", voz, "-filter_complex", f"[1]adelay=1200|1200,apad=whole_dur={dur},aresample={AR},aformat=channel_layouts=stereo[a]",
                      "-map", "0:v", "-map", "[a]", "-t", str(dur), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                      "-c:a", "pcm_s16le", out], stdin=subprocess.PIPE)
N = int(dur * FPS)
for i in range(N):
    t = i / FPS; z = 1.0 + 0.05 * i / N
    cw, ch = int(W * 1.06 / z), int(H * 1.06 / z); cx, cy = im.width // 2, im.height // 2
    fr = np.asarray(im.crop((cx - cw // 2, cy - ch // 2, cx - cw // 2 + cw, cy - ch // 2 + ch)).resize((W, H), Image.BILINEAR)).astype(np.float32)
    k = min(1, max(0, (t - 0.8) / 1.4)) * min(1, max(0, (dur - 0.6 - t) / 1.2)); k = k * k * (3 - 2 * k)
    fade = min(1, t / 0.5, (dur - t) / 0.5)  # entra/sai do preto bem curto, como a chamada
    fr = fr * (1 - 0.6 * V * k) * (1 - 0.55 * S * k)
    fr = (fr * (1 - A * k) + L[..., :3] * A * k) * fade
    p.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
p.stdin.close(); assert p.wait() == 0
print("cartão", out, dur, "s")
