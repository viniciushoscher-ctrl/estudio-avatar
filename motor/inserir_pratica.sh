#!/usr/bin/env bash
# Cartão "Today's practice" antes da despedida: entra na última pausa >=0,4 s antes da fala final.
# Uso: motor/inserir_pratica.sh video.mp4 pratica.txt pratica.wav saida.mp4
set -euo pipefail
V=$1; TXT=$2; VOZW=$3; OUT=$4
python3 - "$V" <<'PY'
import json, re, subprocess, sys
v = sys.argv[1]
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v]))
ini = max(0, dur - 25)
r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(ini), "-i", v, "-vn", "-af", "silencedetect=noise=-38dB:d=0.3",
                    "-f", "null", "-"], capture_output=True, text=True).stderr
s = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
# pausa antes da fala final = última pausa que não é o silêncio do fim do arquivo
pares = [(ini + (a + b) / 2, b - a, ini + b) for a, b in zip(s, e) if ini + b < dur - 1.0 and b - a >= 0.4]
t = pares[-1][0] if pares else dur - 4
print("prática em", round(t, 2), "de", round(dur, 2))
open("corte_p.txt", "w").write(f"{t:.3f}")
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", v], capture_output=True, text=True).stdout)
vs = [x for x in info["streams"] if x["codec_type"] == "video"][0]; au = [x for x in info["streams"] if x["codec_type"] == "audio"][0]
n, d = vs["r_frame_rate"].split("/")
open("formato_p.txt", "w").write(f"{vs['width']} {vs['height']} {float(n)/float(d):.3f} {au['sample_rate']}\n")
PY
T=$(cat corte_p.txt); read W H FPS AR < formato_p.txt
python3 motor/cartao_pratica.py "$TXT" "$VOZW" $W $H $FPS $AR cartao.mkv
CV="-c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -r $FPS -c:a aac -b:a 192k -ar $AR -ac 2"
ffmpeg -y -loglevel error -i "$V" -t $T -map 0:v:0 -map 0:a:0 $CV q1.mp4
ffmpeg -y -loglevel error -i cartao.mkv -map 0:v:0 -map 0:a:0 $CV q2.mp4
ffmpeg -y -loglevel error -ss $T -i "$V" -map 0:v:0 -map 0:a:0 $CV q3.mp4
printf "file 'q1.mp4'\nfile 'q2.mp4'\nfile 'q3.mp4'\n" > partes_p.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i partes_p.txt -c copy -movflags +faststart "$OUT"
rm -f q1.mp4 q2.mp4 q3.mp4 partes_p.txt cartao.mkv
echo "prática em $T s; final $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s"
