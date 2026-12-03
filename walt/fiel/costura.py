"""Costura contínua entre clipes seguidos do Walt (LongCat): em vez de troca seca, o fim do clipe anterior
se transforma no começo do próximo por fluxo óptico (morph de ~0,3 s no silêncio entre as frases).
Assim não aparece o Walt parando e voltando (cada clipe LongCat nasce parado na foto e termina em pose própria).
Nada de fusão (crossfade): o fluxo leva cada pixel até a pose nova, então as mãos não duplicam.
"""
import subprocess
import numpy as np, cv2

FPS = 30
W, H = 3840, 2160

def fala(src):
    """(início, fim) da voz dentro do clipe, pelo áudio dele."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True, check=True).stdout
    s = np.frombuffer(r, np.int16).astype(np.float32)
    e = np.sqrt(np.convolve(s ** 2, np.ones(800) / 800, "same"))
    on = np.where(e > 0.05 * e.max())[0]
    return on[0] / 16000, on[-1] / 16000

def quadros(src, t0, n):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t0, 0):.4f}", "-i", src, "-vf", f"fps={FPS},scale={W}:{H}",
                        "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    f = np.frombuffer(r, np.uint8).reshape(-1, H, W, 3)
    if len(f) < n: f = np.concatenate([f, np.repeat(f[-1:], n - len(f), 0)])
    return f

def fluxo(a, b, s=4):
    ga = cv2.cvtColor(cv2.resize(a, (W // s, H // s), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(cv2.resize(b, (W // s, H // s), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    f = cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 5, 41, 5, 7, 1.5, 0)
    return cv2.resize(f, (W, H), interpolation=cv2.INTER_LINEAR) * s

def amostra(img, fl):
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    return cv2.remap(img, gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def janela(prev, it, fp, fi):
    """Instantes absolutos (m0, m1) do morph: começa logo depois da última palavra do anterior e termina
    logo antes da primeira do próximo; entre 0,2 e 0,35 s."""
    m0 = prev["ini"] + fp[1] + 0.03
    m1 = it["ini"] + fi[0] - 0.04
    if m1 - m0 < 0.2:
        c = (m0 + m1) / 2; m0, m1 = c - 0.1, c + 0.1
    m0 = max(m0, m1 - 0.35)
    return round(m0 * FPS) / FPS, round(m1 * FPS) / FPS

def morph(prev, it, m0, m1, out):
    n = max(2, round((m1 - m0) * FPS))
    A = quadros(prev["src"], m0 - prev["ini"], n)
    B = quadros(it["src"], m0 - it["ini"], n)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                          "-video_track_timescale", "15360", out], stdin=subprocess.PIPE)
    for k in range(n):
        t = (k + 0.5) / n
        t = t * t * (3 - 2 * t)  # suave nas pontas
        F01 = fluxo(A[k], B[k]); F10 = fluxo(B[k], A[k])
        Ft0 = -(1 - t) * t * F01 + t * t * F10
        Ft1 = (1 - t) ** 2 * F01 - t * (1 - t) * F10
        m = (1 - t) * amostra(A[k], Ft0).astype(np.float32) + t * amostra(B[k], Ft1).astype(np.float32)
        p.stdin.write(np.clip(m, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    return n
