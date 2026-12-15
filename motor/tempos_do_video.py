"""Reconstrói tempos.json (amostras por linha) a partir do vídeo final, sem baixar o artefato "fala":
detecta pausas no áudio e casa as fronteiras de linha com as pausas (programação dinâmica).
uso: tempos_do_video.py ROTEIRO VIDEO CORTE_CHAMADA DURACAO_FINAL SAIDA.json [DUR_CHAMADA=18.537]"""
import json, re, subprocess, sys
rot, vid, cut, fim, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
CH = float(sys.argv[6]) if len(sys.argv) > 6 else 18.537
tot = fim - CH
r = subprocess.run(["ffmpeg", "-i", vid, "-vn", "-ac", "1", "-af", "silencedetect=noise=-38dB:d=0.45", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
v = [float(x) for x in re.findall(r"silence_(?:start|end): ([0-9.]+)", r)]
S = []
for a, b in zip(v[0::2], v[1::2]):
    if cut - 0.5 < a < cut + CH + 0.5: continue
    if a > cut: a -= CH; b -= CH
    S.append((a, b))
L = [re.sub(r"\[broll:[^\]]*\]", "", l).strip() for l in open(rot, encoding="utf-8") if l.strip()]
w = [len(x.split()) + 2 for x in L]; W = sum(w)
exp = []; c = 0
for x in w[:-1]: c += x; exp.append(c / W * tot)
n, m, INF = len(exp), len(S), 1e18
dp = [[INF] * m for _ in range(n)]; bk = [[-1] * m for _ in range(n)]
cost = lambda i, j: ((S[j][1] - exp[i]) / 15) ** 2 - 3 * min(S[j][1] - S[j][0], 1.5)
for j in range(m): dp[0][j] = cost(0, j)
for i in range(1, n):
    best, bj = INF, -1
    for j in range(m):
        if j > 0 and dp[i - 1][j - 1] < best: best, bj = dp[i - 1][j - 1], j - 1
        if bj >= 0: dp[i][j] = best + cost(i, j); bk[i][j] = bj
j = min(range(m), key=lambda j: dp[n - 1][j]); B = []
for i in range(n - 1, -1, -1): B.append(S[j][1]); j = bk[i][j]
B = B[::-1]
bd = [0] + [b - 0.05 for b in B] + [tot]
json.dump({"sr": 24000, "amostras": [int(round((bd[i + 1] - bd[i]) * 24000)) for i in range(len(L))]}, open(out, "w"))
print("desvio máx vs estimativa:", round(max(abs(b - e) for b, e in zip(B, exp)), 1), "s")
