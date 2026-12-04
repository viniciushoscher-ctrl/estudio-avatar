#!/usr/bin/env bash
# Pod de VOZ (GPU barata): faz as vozes de vários vídeos ao mesmo tempo e serve os resultados na porta 8188
# (https://POD-8188.proxy.runpod.net/vNN/b.zip, estado-vNN.txt). Os pods do Walt baixam dali (MODO=walt, VOZ_URL).
# Uso (args do pod): bash -c 'curl -fsSL .../boot_voz.sh | bash -s 18:2 19:2 20:1'   (NN:P = vídeo NN com P geradores; ~8 GB de GPU por gerador)
RAW=https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/walt-video9/runpod
O=/workspace/ComfyUI/output; mkdir -p $O && cd /workspace
(python3 -m http.server 8188 --directory $O >/dev/null 2>&1 &)
curl -fsSL $RAW/trabalho.sh -o trabalho.sh
MODO=instalar bash trabalho.sh ${1%%:*}
for I in "$@"; do V=${I%%:*}; P=${I#*:}; [ "$P" = "$I" ] && P=${VOZ_PARTES:-2}
  MODO=voz VOZ_PARTES=$P bash trabalho.sh $V & done
wait; echo fim > $O/voz-fim.txt
sleep infinity
