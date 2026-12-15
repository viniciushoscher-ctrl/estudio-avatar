#!/usr/bin/env bash
# Insere a chamada do guia (cta.wav sobre assets/kaien/chamada-guia.jpg) na pausa >=0,7 s mais perto do alvo.
# Uso: motor/inserir_chamada.sh video.mp4 cta.wav ALVO_S saida.mp4   (ALVO_S vazio = metade do vídeo)
set -euo pipefail
V=$1; CTA=$2; ALVO=${3:-}; OUT=$4
[ -z "$ALVO" ] && ALVO=$(python3 -c "import subprocess;print(float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','$V']))/2)")
python3 - "$V" "$ALVO" <<'PY'
import json, re, subprocess, sys
v, alvo = sys.argv[1], float(sys.argv[2])
ini = max(0, alvo - 30)
r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(ini), "-t", "60", "-i", v, "-vn", "-af",
                    "silencedetect=noise=-38dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr
s = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
pares = [(ini + (a + b) / 2, b - a) for a, b in zip(s, e)]
longos = [m for m, dd in pares if dd >= 0.7] or [m for m, _ in pares]
t = min(longos, key=lambda m: abs(m - alvo)) if longos else alvo
print("corte em", round(t, 2), "alvo", round(alvo, 2))
open("corte.txt", "w").write(f"{t:.3f}")
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", v],
                                 capture_output=True, text=True).stdout)
vs = [x for x in info["streams"] if x["codec_type"] == "video"][0]
au = [x for x in info["streams"] if x["codec_type"] == "audio"][0]
n, d = vs["r_frame_rate"].split("/")
open("formato.txt", "w").write(f"{vs['width']} {vs['height']} {float(n)/float(d):.3f} {au['sample_rate']}\n")
PY
T=$(cat corte.txt); read W H FPS AR < formato.txt
D=$(python3 -c "import subprocess;print(round(float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','$CTA']))+1.4,3))")
ffmpeg -y -loglevel error -loop 1 -framerate $FPS -t $D -i assets/kaien/chamada-guia.jpg -i "$CTA" -filter_complex \
  "[0]scale=${W}x${H},zoompan=z='1+0.0004*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=${W}x${H}:fps=$FPS,fade=in:st=0:d=0.4,fade=out:st=$(python3 -c "print($D-0.4)"):d=0.4,format=yuv420p[v];[1]adelay=700|700,apad=whole_dur=$D,aresample=$AR,aformat=channel_layouts=stereo[a]" \
  -map "[v]" -map "[a]" -t $D -c:v libx264 -preset veryfast -crf 17 -c:a pcm_s16le meio.mkv
# Em 3 pedaços codificados do mesmo jeito e emendados sem recodificar (o filtro trim+concat num 4K de 13 min
# guardava quadros na memória e o runner era morto: 15/12).
CV="-c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -r $FPS -c:a aac -b:a 192k -ar $AR -ac 2"
ffmpeg -y -loglevel error -i "$V" -t $T -map 0:v:0 -map 0:a:0 $CV p1.mp4
ffmpeg -y -loglevel error -i meio.mkv -map 0:v:0 -map 0:a:0 $CV p2.mp4
ffmpeg -y -loglevel error -ss $T -i "$V" -map 0:v:0 -map 0:a:0 $CV p3.mp4
printf "file 'p1.mp4'\nfile 'p2.mp4'\nfile 'p3.mp4'\n" > partes.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i partes.txt -c copy -movflags +faststart "$OUT"
rm -f p1.mp4 p2.mp4 p3.mp4 partes.txt
echo "chamada em $T s ($D s); final $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s"
