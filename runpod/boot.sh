#!/usr/bin/env bash
# Comando de início de cada máquina do lote (RunPod ou Vast): instala ComfyUI + LongCat (setup_pod.sh) e roda o vídeo NN (trabalho.sh).
# Uso (dockerArgs): bash -c 'curl -fsSL .../boot.sh | bash -s NN'
# Status cedo na porta 8000 (só a pasta st/): gpu.txt (teste de CUDA logo no boot), setup.txt (fim do log de instalação),
# estado e vigia, para o controle local descartar uma máquina ruim nos primeiros minutos.
V=$1; RAW=https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/walt-video9/runpod
mkdir -p /workspace/st && cd /workspace
(nohup python3 -m http.server 8000 -d /workspace/st >/dev/null 2>&1 &)
{ nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader; echo "$(nproc) vCPU"; free -g | awk '/Mem/{print $2" GB RAM"}'; df -h /workspace | tail -1
  python3 -c "import torch;print('cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')" 2>&1 | tail -1; } > st/gpu.txt 2>&1
(while sleep 20; do tail -n 15 setup.log > st/setup.txt 2>/dev/null; cp ComfyUI/output/estado-v$V.txt st/ 2>/dev/null; tail -n 5 vigia.log > st/vigia.txt 2>/dev/null
  grep -iE "attention|recusada|it/s|s/it|Traceback|Error" comfy.log 2>/dev/null | tail -n 12 > st/comfy.txt; done &)
curl -fsSL $RAW/setup_pod.sh -o setup.sh && bash setup.sh > setup.log 2>&1
curl -fsSL $RAW/trabalho.sh -o trabalho.sh && bash trabalho.sh $V
sleep infinity
