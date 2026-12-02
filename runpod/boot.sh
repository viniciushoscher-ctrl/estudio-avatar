#!/usr/bin/env bash
# Comando de início de cada pod spot do lote: instala ComfyUI + LongCat (setup_pod.sh) e roda o vídeo NN (trabalho.sh).
# Uso (dockerArgs): bash -c 'curl -fsSL .../boot.sh | bash -s NN'
V=$1; RAW=https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/walt-video9/runpod
mkdir -p /workspace && cd /workspace
curl -fsSL $RAW/setup_pod.sh -o setup.sh && bash setup.sh > setup.log 2>&1
curl -fsSL $RAW/trabalho.sh -o trabalho.sh && bash trabalho.sh $V
sleep infinity
