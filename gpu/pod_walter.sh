#!/bin/bash
# Falas da Kaien com a MESMA instalação do Walter (runpod/setup_pod.sh do branch claude/walt-video9:
# torch CUDA 13 no venv, ComfyUI estável, --use-ck-attention, LongCat 1.6 int8, 832x480).
# No terminal do pod:
#   curl -sL https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/kaien-roshi/gpu/pod_walter.sh -o /p.sh
#   nohup bash /p.sh "05 06 07" 2.6 > /workspace/direto.log 2>&1 &
# 1) instala; 2) TESTE: gera uma fala e lê a velocidade; se passar de LIMITE s/passo, apaga o pod na hora;
# 3) gera vídeo a vídeo e publica clipes-NN.tgz na porta 8000 (o GitHub copia sozinho a cada 2 min);
# 4) apaga o pod no fim ou ao bater $2 horas.
VIDEOS="$1"; MAXH="${2:-2.6}"; LIMITE="${LIMITE:-9}"
RAW=https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar
R=https://github.com/viniciushoscher-ctrl/estudio-avatar
S=/workspace/saida; mkdir -p /w $S
apaga(){ echo "$1 $(date -u +%H:%M)" >> $S/STATUS.txt; sleep "${2:-0}"; runpodctl remove pod "$RUNPOD_POD_ID"; exit; }
( sleep "$(python3 -c "print(int(float('$MAXH')*3600))")"; echo "TEMPO-MAXIMO $(date -u +%H:%M)" >> $S/STATUS.txt; runpodctl remove pod "$RUNPOD_POD_ID" ) &
( cd $S && nohup python3 -m http.server 8000 > /dev/null 2>&1 & )
echo "inicio $(date -u +%H:%M:%S) videos: $VIDEOS maxh: $MAXH" >> $S/STATUS.txt
cd /workspace
[ -d repo ] || git clone -q --depth 1 -b claude/kaien-roshi $R repo
[ -d audio ] || git clone -q --depth 1 -b kaien-falas-audio $R audio
curl -sfL $RAW/claude/walt-video9/runpod/setup_pod.sh -o /workspace/setup_pod.sh || apaga "ERRO: setup do Walter não baixou"
if [ "${ENSAIO_FILA:-0}" != 1 ]; then
DRV=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1); echo "gpu: $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1), driver $DRV, RAM $(free -g | awk '/Mem:/{print $2}') GB" >> $S/STATUS.txt
[ "${DRV%%.*}" -ge 580 ] 2>/dev/null || apaga "ERRO: driver $DRV não aceita CUDA 13 (precisa 580+); pod apagado antes de instalar" 60
apt-get update -qq > /dev/null 2>&1; apt-get install -y -qq ffmpeg libgl1 libglib2.0-0 python3-venv > /dev/null 2>&1
command -v ffmpeg > /dev/null || apaga "ERRO: sem ffmpeg" 300
export OCIOSO_MIN=25 ARMAR_MAX_MIN=60
bash /workspace/setup_pod.sh > /workspace/setup.log 2>&1 || apaga "ERRO: instalação falhou (setup.log)" 600
echo "instalado em $(( SECONDS / 60 )) min: $(grep -E 'torch venv|ComfyUI v' /workspace/setup.log | tr '\n' ' ')" >> $S/STATUS.txt
ln -sfn /workspace/ComfyUI /comfy
PY=/workspace/venv/bin/python
for i in $(seq 1 60); do curl -sf http://127.0.0.1:8188/object_info/LongCatAvatarVideo > /dev/null && break; sleep 5; done
curl -sf http://127.0.0.1:8188/object_info/LongCatAvatarVideo > /dev/null || apaga "ERRO: ComfyUI/LongCat não subiu (comfy.log)" 600
cp /workspace/comfy.log $S/comfy-inicio.txt
fi

roda(){  # $1 = pasta com falas NN-linha-XXX.wav, $2 = pasta de saída, $3 = log
  cd /w/lote
  cp /workspace/repo/avatares/kaien-mesa.png avatar.png
  cp /workspace/repo/avatares/kaien-prompt.txt prompt.txt
  cp /workspace/repo/gpu/runpod_longcat16.py .
  if [ "${ENSAIO_FILA:-0}" = 1 ]; then  # gerador falso: um mp4 preto com o áudio de cada fala
    for w in "$1"/*.wav; do ffmpeg -loglevel error -y -f lavfi -i color=black:s=64x36:r=25 -i "$w" -shortest -c:v libx264 -preset ultrafast -c:a aac "$2/$(basename "${w%.wav}").mp4" || return 1; done
    echo "[ensaio] $(ls "$1" | wc -l) falas" > "$3"; return 0
  fi
  $PY runpod_longcat16.py --imagem avatar.png --falas "$1" --saida "$2" --prompt prompt.txt > "$3" 2>&1
}
pad(){ ffmpeg -loglevel error -y -i "$1" -af apad=pad_dur=0.8 -ac 1 -ar 24000 "$2"; }

# TESTE de velocidade com uma fala (a mais curta do primeiro vídeo)
P=$(echo $VIDEOS | cut -d' ' -f1)
rm -rf /w/lote && mkdir -p /w/lote/teste /w/lote/saida-teste
CURTA=$(ls -S /workspace/audio/falas-audio-$P/linha-*.wav | tail -1)
pad "$CURTA" /w/lote/teste/99-linha-000.wav
roda teste saida-teste $S/log-teste.txt || apaga "ERRO: teste falhou (log-teste.txt)" 600
[ "${ENSAIO_FILA:-0}" = 1 ] && echo "5.5s/step" > /workspace/comfy.log
PASSO=$(tr '\r' '\n' < /workspace/comfy.log | grep -oE '[0-9.]+s/(step|it)' | tail -1 | grep -oE '^[0-9.]+')
TERR=$(grep -ci 'terrible' /workspace/comfy.log)
cp /w/lote/saida-teste/*.mp4 $S/teste.mp4 2>/dev/null
echo "TESTE: ${PASSO:-?} s/passo (limite $LIMITE; Walter ~5,5); avisos 'terrible': $TERR; $(tail -2 $S/log-teste.txt | head -1)" >> $S/STATUS.txt
OK=$(python3 -c "print(1 if '$PASSO' and float('$PASSO') <= float('$LIMITE') else 0)" 2>/dev/null)
[ "$OK" = 1 ] || apaga "LENTO: velocidade fora do esperado, pod apagado sem rodar o lote" 420

for NN in $VIDEOS; do
  T=$SECONDS
  rm -rf /w/lote && mkdir -p /w/lote/falas /w/lote/saida/clipes
  for w in /workspace/audio/falas-audio-$NN/linha-*.wav; do pad "$w" "/w/lote/falas/$NN-$(basename "$w")"; done
  if roda falas saida/clipes $S/log-$NN.txt && [ "$(ls /w/lote/saida/clipes | wc -l)" = "$(ls /w/lote/falas | wc -l)" ]; then
    tar czf $S/clipes-$NN.tmp -C /w/lote/saida/clipes . && mv $S/clipes-$NN.tmp $S/clipes-$NN.tgz
    echo "$NN ok: $(ls /w/lote/saida/clipes | wc -l) clipes em $(( (SECONDS - T) / 60 )) min ($(date -u +%H:%M)) $(tail -2 $S/log-$NN.txt | head -1 | grep -oE '[0-9.]+ s por s')" >> $S/STATUS.txt
  else
    echo "$NN ERRO (log-$NN.txt)" >> $S/STATUS.txt
    ERROS=$((ERROS + 1)); [ "$ERROS" -ge 2 ] && apaga "ERRO: dois vídeos falharam, parei" 600
  fi
done
apaga "FIM" 900
