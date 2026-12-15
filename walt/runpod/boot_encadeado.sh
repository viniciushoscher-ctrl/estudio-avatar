#!/usr/bin/env bash
# Comando de início do pod do Walt (vídeos 19+): instala ComfyUI + LongCat (setup_pod.sh do lote 10–18) e gera os
# blocos EM SEQUÊNCIA, cada um partindo do último quadro do anterior (fila_encadeada.py). Precisa de VOZ_ZIP.
# Uso (dockerArgs): bash -c 'curl -fsSL .../boot_encadeado.sh | bash -s NN'
V=$1; RAW9=https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/walt-video9
RAWT=https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/project-thread-t6i83m/walt/runpod
W=/workspace; mkdir -p $W/st $W/v$V && cd $W
(nohup python3 -m http.server 8000 -d $W/st >/dev/null 2>&1 &)
{ nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; echo "$(nproc) vCPU"; free -g | awk '/Mem/{print $2" GB RAM"}'; } > st/gpu.txt 2>&1
curl -fsSL $RAW9/runpod/setup_pod.sh -o setup.sh && bash setup.sh > setup.log 2>&1
O=$W/ComfyUI/output; mkdir -p $O/v$V
est(){ echo "$*" > $O/estado-v$V.txt; }
falha(){ est "ERRO: $*"; tail -n 40 $W/v$V/log > $O/v$V/erro.txt 2>/dev/null; sleep infinity; }
exec >>$W/v$V/log 2>&1
est "walt: baixando a voz pronta"
curl -fsSL $RAW9/runpod/comfy.py -o $W/comfy.py && curl -fsSL $RAWT/fila_encadeada.py -o $W/fila_encadeada.py || falha "baixar scripts"
curl -fsSL $RAW9/avatares/walt-rosto.png -o $W/walt-rosto.png && curl -fsSL $RAW9/avatares/walt-prompt.txt -o $W/walt-prompt.txt || falha "foto/prompt"
curl -fsSL -A Mozilla/5.0 "$VOZ_ZIP" -o $W/v$V/b.zip && (cd $W/v$V && python3 -m zipfile -e b.zip .) || falha "baixar voz pronta"
cp $W/v$V/b/pecas.json $O/v$V/
cd $W && $W/venv/bin/python -c "import av" 2>/dev/null || $W/venv/bin/pip install -q av
$W/venv/bin/python $W/fila_encadeada.py $V $W/v$V/b || falha "fila encadeada"
sleep infinity
