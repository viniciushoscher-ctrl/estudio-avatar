#!/bin/bash
# Roda o lipsync LongCat DIRETO no pod da RunPod (sem GitHub Actions no meio).
# No terminal do pod:
#   curl -sL https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/kaien-roshi/gpu/pod_direto.sh -o /d.sh
#   nohup bash /d.sh "03 05 07" 2.5 > /workspace/direto.log 2>&1 &
# $1 = vídeos (NN), $2 = horas máximas do pod (depois disso ele se apaga sozinho)
VIDEOS="$1"; MAXH="${2:-2.5}"
R=https://github.com/viniciushoscher-ctrl/estudio-avatar
S=/workspace/saida
mkdir -p /w $S
( sleep "$(python3 -c "print(int(float('$MAXH')*3600))")"; echo "TEMPO MAXIMO" >> $S/STATUS.txt; runpodctl remove pod "$RUNPOD_POD_ID" ) &
( cd $S && nohup python3 -m http.server 8000 > /dev/null 2>&1 & )
echo "inicio $(date -u +%H:%M:%S) videos: $VIDEOS maxh: $MAXH" >> $S/STATUS.txt
set -x
cd /workspace
[ -d repo ] || git clone -q --depth 1 -b claude/kaien-roshi $R repo
[ -d audio ] || git clone -q --depth 1 -b kaien-falas-audio $R audio
if ! curl -sf http://127.0.0.1:8188/system_stats > /dev/null; then
  cd /workspace/repo/gpu
  MODELO=longcat python3 - <<'PY' > /workspace/preparo.log 2>&1
import subprocess, sys
import runpod_servidor as s
p = s.PREPARO_LONGCAT
v = "%d.%d" % sys.version_info[:2]
p = p.replace("python3.11-venv", f"python{v}-venv python3-venv").replace("python3.11 -m venv", "python3 -m venv")
sys.exit(subprocess.run(["bash", "-c", p]).returncode)
PY
  echo "preparo: codigo $? em $(( SECONDS / 60 )) min" >> $S/STATUS.txt
fi
curl -sf http://127.0.0.1:8188/object_info/LongCatAvatarVideo > /dev/null || { echo "ERRO: ComfyUI/LongCat nao subiu (ver /workspace/preparo.log e /w/comfy.log)" >> $S/STATUS.txt; exit 1; }
for NN in $VIDEOS; do
  T=$SECONDS
  rm -rf /w/lote && mkdir -p /w/lote/falas /w/lote/saida/clipes
  for w in /workspace/audio/falas-audio-$NN/linha-*.wav; do
    ffmpeg -loglevel error -y -i "$w" -af apad=pad_dur=0.8 -ac 1 -ar 24000 "/w/lote/falas/$NN-$(basename "$w")"
  done
  cd /w/lote
  cp /workspace/repo/avatares/kaien-mesa.png avatar.png
  cp /workspace/repo/avatares/kaien-prompt.txt prompt.txt
  cp /workspace/repo/gpu/runpod_longcat16.py .
  if /venv/cf/bin/python runpod_longcat16.py --imagem avatar.png --falas falas --saida saida/clipes --prompt prompt.txt > $S/log-$NN.txt 2>&1; then
    tar czf $S/clipes-$NN.tgz -C saida/clipes .
    echo "$NN ok: $(ls saida/clipes | wc -l) clipes em $(( (SECONDS - T) / 60 )) min ($(date -u +%H:%M))" >> $S/STATUS.txt
  else
    echo "$NN ERRO (ver log-$NN.txt)" >> $S/STATUS.txt
    [ "$NN" = "$(echo $VIDEOS | cut -d' ' -f1)" ] && break
  fi
done
echo "FIM $(date -u +%H:%M)" >> $S/STATUS.txt
sleep 2700
runpodctl remove pod "$RUNPOD_POD_ID"
