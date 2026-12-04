#!/usr/bin/env bash
# Pod RunPod Secure 4090 do vídeo "Get Ready With Me, 1863" (Lincoln): ComfyUI fixo + LTX-2.3 ia2v (480p) + vigia.
# NÃO gera nada sozinho: a fila vem de fora (rodar_fila.py pelo proxy 8188). Este script só prepara e se protege.
# Uso (args do pod): bash -c "curl -fsSL https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/<SHA>/runpod/lincoln/boot_ltx.sh | bash"
# Status público (só a pasta st/) na porta 8000: estado.txt, log.txt, gpu.txt, tempos.txt, comfy.txt, vigia.txt
# Env: OCIOSO_MIN=15 ARMAR_MAX_MIN=75 MAX_MIN=240 COMFY_REF=<commit> SAGE=1
set -uo pipefail
COMFY_REF=${COMFY_REF:-d57b9d0ab8a695304490d90afdad026af1cabfe1}
OCIOSO_MIN=${OCIOSO_MIN:-15}; ARMAR_MAX_MIN=${ARMAR_MAX_MIN:-75}; MAX_MIN=${MAX_MIN:-240}; SAGE=${SAGE:-1}

# --- pasta de trabalho: a que tiver mais espaço livre (no RunPod sem volume, /workspace pode ser pequeno) ---
livre(){ df -BG --output=avail "$1" 2>/dev/null | tail -1 | tr -dc 0-9; }
W=/workspace; mkdir -p $W 2>/dev/null
if [ "$(livre $W)" -lt 75 ] 2>/dev/null && [ "$(livre /)" -gt "$(livre $W)" ]; then W=/root/w; mkdir -p $W; fi
ST=$W/st; mkdir -p $ST; cd $W || { sleep 30; cd /; }
[ -s $W/.t0 ] || date +%s > $W/.t0; T0=$(cat $W/.t0)   # reinício do container não zera o tempo máximo
echo "boot $(date -u +%H:%M:%S) (T0 $T0)" >> $ST/reinicios.txt
est(){ echo "$(date -u +%H:%M:%S) $*" >> $ST/log.txt; echo "$*" > $ST/estado.txt; }
marca(){ echo "$1 $(( $(date +%s) - T0 ))s" >> $ST/tempos.txt; }
(nohup python3 -m http.server 8000 -d $ST >/dev/null 2>&1 &)
est "1/7 boot (pasta $W, livre $(livre $W) GB)"

# --- vigia: sobe ANTES de tudo. Apaga o pod (para a cobrança) em qualquer um destes casos ---
cat > $W/vigia.sh <<'EOF'
#!/usr/bin/env bash
W=$1; ST=$W/st; T0=$2
LIM=$(( ${OCIOSO_MIN:-15}*60 )); ARM=$(( ${ARMAR_MAX_MIN:-75}*60 )); MAX=$(( ${MAX_MIN:-240}*60 ))
parado=0; morto=0; armado=0
log(){ echo "$(date -u +%H:%M:%S) $*" >> $ST/vigia.txt; }
apaga(){
  log "APAGANDO: $1"; echo "APAGANDO: $1" > $ST/estado.txt
  for i in 1 2 3 4 5 6 7 8 9 10; do
    runpodctl remove pod "$RUNPOD_POD_ID" >> $ST/vigia.txt 2>&1 || runpodctl pod delete "$RUNPOD_POD_ID" >> $ST/vigia.txt 2>&1 \
      || runpodctl stop pod "$RUNPOD_POD_ID" >> $ST/vigia.txt 2>&1
    sleep 60; log "ainda vivo, tentando de novo ($i)"; echo "ERRO_APAGAR: o vigia não conseguiu apagar" > $ST/estado.txt
  done
  while true; do runpodctl remove pod "$RUNPOD_POD_ID" >> $ST/vigia.txt 2>&1; sleep 120; done   # nunca desiste
}
log "vigia ligado: ocioso ${LIM}s, armar ${ARM}s, máximo ${MAX}s, pod ${RUNPOD_POD_ID:-SEM_ID}"
[ -z "${RUNPOD_POD_ID:-}" ] && log "ATENÇÃO: sem RUNPOD_POD_ID"
command -v runpodctl >/dev/null || log "ATENÇÃO: sem runpodctl"
while true; do
  t=$(( $(date +%s) - T0 ))
  [ -e $W/ComfyUI/input/APAGAR_AGORA.txt ] && apaga "pedido do controle (fim da fila)"
  [ $t -ge $MAX ] && apaga "tempo máximo de ${MAX}s"
  if [ -e $ST/ERRO ] && [ $(( $(date +%s) - $(stat -c %Y $ST/ERRO) )) -ge 300 ]; then apaga "erro na instalação: $(cat $ST/ERRO)"; fi
  q=$(curl -s -m 10 127.0.0.1:8188/queue | python3 -c "import sys,json;d=json.load(sys.stdin);print(len(d['queue_running'])+len(d['queue_pending']))" 2>/dev/null)
  if [ -z "$q" ]; then
    [ $armado = 1 ] && { morto=$((morto+30)); [ $morto -ge 600 ] && apaga "ComfyUI parou de responder há 10 min"; }
    q=0
  else morto=0; fi
  [ "$q" != 0 ] && { armado=1; parado=0; }
  if [ $armado != 1 ]; then [ $t -ge $ARM ] && apaga "nada entrou na fila em $((ARM/60)) min"; continue; fi
  [ "$q" = 0 ] && parado=$((parado+30))
  [ $parado -ge $LIM ] && apaga "fila vazia há $((LIM/60)) min"
  sleep 30
done
EOF
chmod +x $W/vigia.sh
(OCIOSO_MIN=$OCIOSO_MIN ARMAR_MAX_MIN=$ARMAR_MAX_MIN MAX_MIN=$MAX_MIN nohup $W/vigia.sh $W $T0 >/dev/null 2>&1 &)
# NUNCA sai do script: se o processo principal morre, o container reinicia, o vigia morre junto e o pod fica cobrando.
erro(){ est "ERRO: $*"; [ -e $ST/ERRO ] || echo "$*" > $ST/ERRO; sleep infinity; }   # o vigia apaga 5 min depois (dá tempo de ler o status)
apaga_ja(){ est "$1"; echo "$1" > $ST/ERRO; echo "$(date -u +%H:%M:%S) APAGANDO JÁ: $1" >> $ST/vigia.txt
  for i in 1 2 3 4 5; do runpodctl remove pod "${RUNPOD_POD_ID:-}" >> $ST/vigia.txt 2>&1; sleep 30; done; sleep infinity; }

# --- 2) GPU de verdade, RAM, CPU, disco (máquina ruim = apaga na hora) ---
{ nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader; echo "$(nproc) vCPU"
  free -g | awk '/Mem/{print $2" GB RAM"}'; df -h $W | tail -1
  python3 -c "import torch;x=torch.randn(2048,2048,device='cuda');print('cuda ok',torch.cuda.get_device_name(0),float((x@x).sum())!=0)"; } > $ST/gpu.txt 2>&1
grep -q "cuda ok" $ST/gpu.txt || apaga_ja "GPU_RUIM: $(tail -1 $ST/gpu.txt)"
# RAM e CPU de verdade (limite do container, não do host)
RAM=$(free -g | awk '/Mem/{print $2}'); MX=$(cat /sys/fs/cgroup/memory.max 2>/dev/null || echo max)
[ "$MX" != max ] && [ $((MX/1073741824)) -lt "$RAM" ] && RAM=$((MX/1073741824))
CPU=$(nproc); { read -r CQ CP < /sys/fs/cgroup/cpu.max; } 2>/dev/null || CQ=max
[ "${CQ:-max}" != max ] && [ $((CQ/CP)) -lt "$CPU" ] && CPU=$((CQ/CP))
echo "limites do container: ${RAM} GB RAM, ${CPU} vCPU" >> $ST/gpu.txt
[ "$RAM" -ge 46 ] || apaga_ja "HOST_FRACO: só ${RAM} GB de RAM (precisa de 46)"
[ "$CPU" -ge 16 ] || apaga_ja "HOST_FRACO: só ${CPU} vCPU (precisa de 16)"
[ "$(livre $W)" -ge 70 ] || erro "disco pequeno: $(livre $W) GB livres (precisa de 70)"
marca gpu_ok; est "2/7 GPU ok: $(head -1 $ST/gpu.txt)"

# --- 3) pesos (~43 GB) em paralelo, fixos por revisão; confere o tamanho exato ---
# 1º pod (04/12) ficou 22 min em "esperando os pesos" sem mostrar nada: agora aria2c com 16 conexões por arquivo,
# progresso público em st/dl.txt e trava: se nada crescer em 6 min, ERRO (o vigia apaga).
{ command -v aria2c || { apt-get update -qq && apt-get install -y -qq aria2; }; } >> $W/setup.log 2>&1
python3 -m pip install -q -U "huggingface_hub[hf_transfer]" >> $W/setup.log 2>&1
export HF_HUB_ENABLE_HF_TRANSFER=1 HF_HUB_DISABLE_PROGRESS_BARS=1
M=$W/ComfyUI/models
baixa(){ local repo=$1 rev=$2 arq=$3 dest=$4 tam=$5 k
  mkdir -p "$(dirname $dest)"
  for k in 1 2 3; do
    [ "$(stat -c %s $dest 2>/dev/null)" = "$tam" ] && return 0
    if command -v aria2c >/dev/null; then
      aria2c -x16 -s16 -k16M --file-allocation=none --summary-interval=30 --console-log-level=warn --show-console-readout=false --continue=true --max-tries=5 --retry-wait=5 \
        -d "$(dirname $dest)" -o "$(basename $dest)" "https://huggingface.co/$repo/resolve/$rev/$arq" >> $W/dl.log 2>&1
    else
      hf download "$repo" "$arq" --revision "$rev" --local-dir "$W/.hf/$repo" >> $W/dl.log 2>&1 && mv -f "$W/.hf/$repo/$arq" "$dest"
    fi
  done
  [ "$(stat -c %s $dest 2>/dev/null)" = "$tam" ]
}
mkdir -p $W/ComfyUI   # o clone vem depois; os pesos já vão para o lugar certo
(baixa Lightricks/LTX-2.3-fp8 91eda216f820e5ecb3d17dc9fe3b7cdaf56b587d ltx-2.3-22b-dev-fp8.safetensors $M/checkpoints/ltx-2.3-22b-dev-fp8.safetensors 29145431166 && echo ok > $W/.ok1) &
(baixa Lightricks/LTX-2.3 c1521179de480464f366a98a9d9b2acc4cc097b9 ltx-2.3-spatial-upscaler-x2-1.1.safetensors $M/latent_upscale_models/ltx-2.3-spatial-upscaler-x2-1.1.safetensors 995743560 && echo ok > $W/.ok2) &
(baixa Comfy-Org/ltx-2.3 f20f3a54378001e5e6d642acc84719cc78addf4b split_files/loras/ltx_2.3_22b_distilled_1.1_lora_dynamic_fro09_avg_rank_111_bf16.safetensors $M/loras/ltx_2.3_22b_distilled_1.1_lora_dynamic_fro09_avg_rank_111_bf16.safetensors 2741024390 && echo ok > $W/.ok3) &
(baixa Comfy-Org/ltx-2 ccde4ba417d7900669fd56dd292a883cee11ff37 split_files/text_encoders/gemma_3_12B_it_fp4_mixed.safetensors $M/text_encoders/gemma_3_12B_it_fp4_mixed.safetensors 9447702218 && echo ok > $W/.ok4) &
DLPIDS=$(jobs -p)
# progresso + trava de download parado
( ult=0; parado=0; t0=$(date +%s)
  while sleep 20; do
    b=$(du -s --block-size=1 $M $W/.hf 2>/dev/null | awk '{s+=$1} END{print s+0}'); dt=$(( $(date +%s) - t0 ))
    echo "$(date -u +%H:%M:%S) $((b/1000000000)) de ~43 GB  média $((b/1000000/(dt+1))) MB/s  ok:$(ls $W/.ok* 2>/dev/null | wc -l)/4" > $ST/dl.txt
    du -s --block-size=1M $M/*/* 2>/dev/null | sort -n | tail -n 6 >> $ST/dl.txt
    grep -vE "^\s*$" $W/dl.log 2>/dev/null | tail -n 8 >> $ST/dl.txt
    [ -e $W/.ok1 ] && [ -e $W/.ok2 ] && [ -e $W/.ok3 ] && [ -e $W/.ok4 ] && break
    if [ "$b" -le "$ult" ]; then parado=$((parado+20)); else parado=0; fi; ult=$b
    [ $parado -ge 360 ] && { echo "download parado 6 min" > $ST/ERRO; est "ERRO: download parado 6 min"; break; }
  done ) &

# --- 4) enquanto baixa: venv com PyTorch cu130, ComfyUI no commit validado, SageAttention testado na GPU ---
est "3/7 instalando (pesos baixando em paralelo)"
{
python3 -m venv --system-site-packages $W/venv && . $W/venv/bin/activate && pip install -q -U pip
python -c "import torch,sys;sys.exit(0 if (torch.version.cuda or '').startswith('13') else 1)" 2>/dev/null || \
  pip install -q torch==2.14.1 torchvision torchaudio --index-url https://download.pytorch.org/whl/cu130
python -c "import torch;assert torch.cuda.is_available();x=torch.randn(64,64,device='cuda');print('torch venv',torch.__version__,torch.version.cuda,float((x@x).sum()))"
} >> $W/setup.log 2>&1 || {
  echo "cu130 falhou: volta para o torch da imagem" >> $W/setup.log; rm -rf $W/venv
  python3 -m venv --system-site-packages $W/venv && . $W/venv/bin/activate >> $W/setup.log 2>&1 || erro "venv"; }
. $W/venv/bin/activate
python -c "import torch;print(torch.__version__,torch.version.cuda)" > $ST/torch.txt 2>&1
cd $W/ComfyUI || erro "sem pasta ComfyUI"
{ git init -q && git remote add origin https://github.com/comfyanonymous/ComfyUI.git 2>/dev/null; \
  git fetch -q --depth 1 origin $COMFY_REF && git -c advice.detachedHead=false checkout -q -f FETCH_HEAD; } >> $W/setup.log 2>&1 || erro "ComfyUI $COMFY_REF não baixou"
[ "$(git rev-parse HEAD)" = "$COMFY_REF" ] || [ "$(git describe --tags --exact-match 2>/dev/null)" = "$COMFY_REF" ] || erro "ComfyUI em commit errado"
grep -viE '^(torch|torchvision|torchaudio)([<>=~ ]|$)' requirements.txt > /tmp/req.txt
pip install -q -r /tmp/req.txt >> $W/setup.log 2>&1 || erro "requirements do ComfyUI"
python -c "import torch;assert (torch.version.cuda or '')" || erro "requirements trocaram o torch"
SAGEFLAG=""
if [ "$SAGE" = 1 ]; then
  pip install -q sageattention==1.0.6 >> $W/setup.log 2>&1 && python - >> $W/setup.log 2>&1 <<'PY' && SAGEFLAG=--use-sage-attention
import torch
from sageattention import sageattn
q=torch.randn(1,8,512,128,device='cuda',dtype=torch.float16)
o=sageattn(q,q,q,tensor_layout="HND",is_causal=False); torch.cuda.synchronize(); assert torch.isfinite(o).all(); print("sage ok")
PY
fi
echo "sage=${SAGEFLAG:-NAO}" >> $ST/torch.txt
cd $W || erro "cd"; marca instalado

# --- 5) espera os pesos e confere ---
est "4/7 esperando os pesos"
for p in $DLPIDS; do wait $p; done
for i in 1 2 3 4; do [ -e $W/.ok$i ] || erro "peso $i não baixou certo (ver dl.txt)"; done
# reserva do text encoder (fp8) baixa depois, sem segurar nada
(baixa Comfy-Org/ltx-2 ccde4ba417d7900669fd56dd292a883cee11ff37 split_files/text_encoders/gemma_3_12B_it_fp8_scaled.safetensors $M/text_encoders/gemma_3_12B_it_fp8_scaled.safetensors 13205434827 && echo ok > $W/.ok5) &
rm -rf $W/.hf; du -sh $M/*/ > $ST/pesos.txt 2>&1; marca pesos

# --- 6) sobe o ComfyUI (sage se passou no teste; se cair, sobe sem) ---
sobe(){ cd $W/ComfyUI; nohup python main.py --listen 0.0.0.0 --port 8188 --disable-auto-launch "$@" > $W/comfy.log 2>&1 & echo $! > $W/comfy.pid; cd $W; }
espera(){ for i in $(seq 1 120); do curl -sf -m 5 127.0.0.1:8188/system_stats >/dev/null && return 0
  kill -0 "$(cat $W/comfy.pid)" 2>/dev/null || return 1; sleep 5; done; return 1; }
est "5/7 subindo o ComfyUI ${SAGEFLAG}"
sobe $SAGEFLAG
if ! espera; then
  tail -n 30 $W/comfy.log > $ST/comfy.txt; kill "$(cat $W/comfy.pid)" 2>/dev/null
  [ -n "$SAGEFLAG" ] || erro "ComfyUI não subiu (ver comfy.txt)"
  SAGEFLAG=""; echo "sage=RECUSADO pelo ComfyUI" >> $ST/torch.txt; sobe; espera || { tail -n 30 $W/comfy.log > $ST/comfy.txt; erro "ComfyUI não subiu sem sage"; }
fi
(while sleep 20; do grep -iE "attention|Traceback|Error|out of memory|it/s|s/it|Prompt executed" $W/comfy.log | tail -n 25 > $ST/comfy.txt; done &)
marca comfy_no_ar
est "PRONTO $(git -C $W/ComfyUI rev-parse --short HEAD) ${SAGEFLAG:-sem-sage}"
sleep infinity
