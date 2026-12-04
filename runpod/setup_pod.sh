#!/usr/bin/env bash
# Instala ComfyUI (última versão estável) + LongCat-Video-Avatar 1.6 num VOLUME DE REDE montado em /workspace,
# a partir de um pod SÓ DE CPU (barato). Depois o pod de GPU monta o mesmo volume e roda /workspace/iniciar.sh,
# que sobe o ComfyUI em ~1-2 min (nada é baixado com a GPU ligada).
# Uso (no pod de CPU): bash setup_pod.sh   → log em /workspace/setup.log ; fim marcado por /workspace/INSTALADO
# MOTOR=infinitetalk (teste de comparação): no lugar do LongCat instala InfiniteTalk (MeiGen, Apache-2.0) pelo
# ComfyUI-WanVideoWrapper do kijai + KJNodes + VideoHelperSuite, com Wan 2.1 I2V 480p fp8 (~33 GB de pesos).
set -euo pipefail
W=${W:-/workspace}; mkdir -p "$W"; cd "$W"
MOTOR=${MOTOR:-longcat}
log(){ echo "[setup $(date +%H:%M:%S)] $*"; }
log "motor: $MOTOR"
rm -f "$W/INSTALADO"
python3 --version; python3 -c "import torch;print('torch',torch.__version__,'cuda',torch.version.cuda)"

# 1) venv no volume, reaproveitando o torch da imagem (a GPU usa a mesma imagem)
[ -d venv ] || python3 -m venv --system-site-packages venv
. venv/bin/activate
pip install -q -U pip
# A imagem vem com PyTorch CUDA 12.8; com ele o ComfyUI desliga os kernels CUDA do int8 ("performance will be terrible").
# O driver da Runpod aceita CUDA 13 → PyTorch cu130 no venv (testado: torch 2.14.1+cu130 na 4090).
# ENSAIO=1 (GitHub Actions, CPU): fica com o torch de CPU e só baixa o wav2vec2; os outros pesos viram arquivos vazios
[ "${ENSAIO:-0}" = 1 ] || python -c "import torch,sys;sys.exit(0 if torch.version.cuda and torch.version.cuda.startswith('13') else 1)" 2>/dev/null || \
  pip install -q --upgrade torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu130
python -c "import torch;print('torch venv',torch.__version__,torch.version.cuda)"

# 2) ComfyUI na tag estável mais nova
[ -d ComfyUI ] || git clone -q https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
git fetch -q --tags
ULTIMA=$(git tag --sort=-v:refname | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | head -1)
git -c advice.detachedHead=false checkout -q "$ULTIMA"
log "ComfyUI $ULTIMA"
grep -viE '^(torch|torchvision|torchaudio)([<>=~ ]|$)' requirements.txt > /tmp/req.txt
pip install -q -r /tmp/req.txt
pip install -q -U "huggingface_hub[hf_transfer]" hf_xet
pip show comfyui-frontend-package | grep -i '^version' | sed 's/^/frontend /'
# SAGE=1: SageAttention (triton) para a atenção do ComfyUI, que o LongCat usa (optimized_attention): teste de velocidade
if [ "${SAGE:-0}" = 1 ]; then pip install -q sageattention && python -c "import sageattention" && log "sageattention instalado" || log "sageattention FALHOU"; fi

# 3) Nodes: LongCat 1.6 (padrão) ou InfiniteTalk (WanVideoWrapper + KJNodes + VideoHelperSuite)
if [ "$MOTOR" = infinitetalk ]; then
  for r in kijai/ComfyUI-WanVideoWrapper kijai/ComfyUI-KJNodes Kosinkadink/ComfyUI-VideoHelperSuite; do
    n=${r#*/}; [ -d custom_nodes/$n ] || git clone -q --depth 1 https://github.com/$r.git custom_nodes/$n
    # sem mexer no torch do venv (cu130)
    grep -viE '^(torch|torchvision|torchaudio)([<>=~ ]|$)' custom_nodes/$n/requirements.txt > /tmp/req-$n.txt || true
    pip install -q -r /tmp/req-$n.txt
    (cd custom_nodes/$n && echo "$n $(git log --oneline -1)")
  done
  # O wav2vec2 do MultiTalk chama self.encoder(output_hidden_states=True); no transformers 5 isso volta
  # hidden_states=None ("'NoneType' object is not subscriptable", 04/12/2026). Travar transformers<5 não serve
  # (rebaixa o huggingface_hub e quebra outro import: resolve_revision). Então: hooks nas camadas do encoder
  # capturam a saída de cada uma = hidden_states[1:] (o único trecho que o node usa; modelo base, sem norma final).
  python - <<'PY'
p = "custom_nodes/ComfyUI-WanVideoWrapper/multitalk/wav2vec2.py"; s = open(p, encoding="utf-8").read()
if "_cap_hs" not in s:
    a = "        encoder_outputs = self.encoder(\n"; b = "        hidden_states = encoder_outputs[0]\n"
    c = "            hidden_states=encoder_outputs.hidden_states,\n"
    assert s.count(a) == s.count(b) == s.count(c) >= 1, "wav2vec2.py mudou: rever o remendo"   # forward e encode
    s = s.replace(a, "        _cap_hs = []\n        _hooks = [l.register_forward_hook(lambda m, i, o: _cap_hs.append(o[0] if isinstance(o, (tuple, list)) else o))"
                     " for l in self.encoder.layers] if output_hidden_states else []\n" + a)
    s = s.replace(b, "        for _h in _hooks: _h.remove()\n" + b)
    s = s.replace(c, "            hidden_states=(encoder_outputs.hidden_states if getattr(encoder_outputs, 'hidden_states', None) is not None"
                     " else ((hidden_states,) + tuple(_cap_hs) if _cap_hs else None)),\n")
    open(p, "w", encoding="utf-8").write(s); print("wav2vec2.py remendado (hooks)")
PY
  # teste na CPU (pesos aleatórios, segundos): falha aqui, antes de baixar 33 GB e de ligar a fila
  python - <<'PY'
import sys, torch, transformers
sys.path.insert(0, "custom_nodes/ComfyUI-WanVideoWrapper/multitalk")
from wav2vec2 import Wav2Vec2Model
from transformers import Wav2Vec2Config
m = Wav2Vec2Model(Wav2Vec2Config.from_json_file("custom_nodes/ComfyUI-WanVideoWrapper/multitalk/wav2vec2_config.json")).eval()
with torch.no_grad(): o = m(torch.zeros(1, 16000), seq_len=25, output_hidden_states=True)
assert o.hidden_states is not None and len(o.hidden_states) == 13, "wav2vec2 sem hidden_states"
print("wav2vec2 ok: transformers", transformers.__version__, len(o.hidden_states), "camadas")
PY
else
  [ -d custom_nodes/ComfyUI-LongCat-Avatar ] || \
    git clone -q https://github.com/PedroMarinhoDev/ComfyUI-LongCat-Avatar.git custom_nodes/ComfyUI-LongCat-Avatar
  (cd custom_nodes/ComfyUI-LongCat-Avatar && git log --oneline -1)
fi

# 4) Script de início do pod de GPU (sobe o ComfyUI + vigia que para e apaga o pod após OCIOSO_MIN sem fila)
cat > "$W/iniciar.sh" <<'EOF'
#!/usr/bin/env bash
W=/workspace; cd $W/ComfyUI; . $W/venv/bin/activate
sobe(){ nohup python3 main.py --listen 0.0.0.0 --port 8188 --enable-cors-header '*' "$@" > $W/comfy.log 2>&1 & echo $! > $W/comfy.pid; }
if [ "${SAGE:-0}" = 1 ] && python3 -c "import sageattention" 2>/dev/null; then sobe --use-sage-attention; else sobe --use-ck-attention; fi
sleep 20
if ! kill -0 "$(cat $W/comfy.pid)" 2>/dev/null; then echo "flag de atenção recusada: subindo sem" >> $W/comfy.log; sobe; fi
nohup $W/vigia.sh > $W/vigia.log 2>&1 &
EOF
cat > "$W/vigia.sh" <<'EOF'
#!/usr/bin/env bash
# GPU cobra por tempo: fila do ComfyUI vazia por OCIOSO_MIN (15) min → apaga esta máquina (RunPod ou Vast).
# Arma quando a 1ª geração entra na fila. Rede extra: se nada entrar na fila em ARMAR_MAX_MIN (75) min
# (instalação travada ou com erro), apaga também.
LIM=$(( ${OCIOSO_MIN:-15} * 60 )); ARM=$(( ${ARMAR_MAX_MIN:-75} * 60 )); parado=0; armado=0; t=0
apaga(){
  echo "[vigia $(date +%H:%M)] $1: apagando a máquina"
  if [ -n "${CONTAINER_ID:-}" ] && [ -n "${CONTAINER_API_KEY:-}" ]; then   # Vast.ai
    curl -sf -X DELETE -H "Authorization: Bearer $CONTAINER_API_KEY" "https://console.vast.ai/api/v0/instances/$CONTAINER_ID/" \
      || curl -sf -X PUT -H "Authorization: Bearer $CONTAINER_API_KEY" -H "Content-Type: application/json" -d '{"state":"stopped"}' "https://console.vast.ai/api/v0/instances/$CONTAINER_ID/"
  else
    runpodctl remove pod "$RUNPOD_POD_ID" || runpodctl pod delete "$RUNPOD_POD_ID" \
      || runpodctl stop pod "$RUNPOD_POD_ID" || runpodctl pod stop "$RUNPOD_POD_ID"
  fi
  exit
}
while sleep 30; do
  t=$((t+30))
  q=$(curl -s localhost:8188/queue | python3 -c "import sys,json;d=json.load(sys.stdin);print(len(d['queue_running'])+len(d['queue_pending']))" 2>/dev/null || echo 0)
  [ "$q" != "0" ] && armado=1
  if [ "$armado" != "1" ]; then [ "$t" -ge "$ARM" ] && apaga "nada na fila em $((ARM/60)) min"; continue; fi
  if [ "$q" = "0" ]; then parado=$((parado+30)); else parado=0; fi
  [ "$parado" -ge "$LIM" ] && apaga "fila vazia há $((LIM/60)) min"
done
EOF
chmod +x "$W/iniciar.sh" "$W/vigia.sh"
if [ -n "${CONTAINER_ID:-}" ]; then log "Vast: o vigia apaga pela API (instância $CONTAINER_ID)"
else command -v runpodctl >/dev/null && log "runpodctl presente" || log "ATENÇÃO: sem runpodctl na imagem"; fi

# Com GPU: já sobe o ComfyUI agora (dá para explorar os menus enquanto os modelos baixam)
if nvidia-smi >/dev/null 2>&1; then bash "$W/iniciar.sh"; log "ComfyUI subindo (porta 8188)"; fi

# 5) Pesos (~35 GB), em paralelo
export HF_HUB_ENABLE_HF_TRANSFER=1
M=models
baixa(){ local repo=$1 arq=$2 dest=$3
  if [ "${ENSAIO:-0}" = 1 ] && [[ $arq != *wav2vec2* ]]; then mkdir -p "$(dirname "$dest")"; : > "$dest"; log "ensaio: vazio $dest"; return; fi
  if [ -s "$dest" ]; then log "ok $dest"; return; fi
  log "baixando $arq"
  hf download "$repo" "$arq" --local-dir "$W/.hf/$repo" >/dev/null
  mkdir -p "$(dirname "$dest")"; mv "$W/.hf/$repo/$arq" "$dest"; log "pronto $dest"; }
LC=PedroMarinhoDev/LongCat-Video-Avatar-1.6-ComfyUI
WAN=Comfy-Org/Wan_2.1_ComfyUI_repackaged
if [ "$MOTOR" = infinitetalk ]; then   # ~33 GB: I2V 16,6 + T5 11,4 + InfiniteTalk 2,7 + clip 1,3 + LoRA 0,7 + VAE + wav2vec
  FP8=Kijai/WanVideo_comfy_fp8_scaled; KJ=Kijai/WanVideo_comfy
  baixa $FP8 I2V/Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors $M/diffusion_models/Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors &
  baixa $FP8 InfiniteTalk/Wan2_1-InfiniteTalk-Single_fp8_e4m3fn_scaled_KJ.safetensors \
             $M/diffusion_models/Wan2_1-InfiniteTalk-Single_fp8_e4m3fn_scaled_KJ.safetensors &
  baixa $KJ Lightx2v/lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors \
            $M/loras/lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors &
  baixa $KJ Wan2_1_VAE_bf16.safetensors $M/vae/Wan2_1_VAE_bf16.safetensors &
  baixa $KJ umt5-xxl-enc-bf16.safetensors $M/text_encoders/umt5-xxl-enc-bf16.safetensors &
  baixa $WAN split_files/clip_vision/clip_vision_h.safetensors $M/clip_vision/clip_vision_h.safetensors &
  baixa Kijai/wav2vec2_safetensors wav2vec2-chinese-base_fp16.safetensors $M/wav2vec2/wav2vec2-chinese-base_fp16.safetensors &
  wait
  rm -rf "$W/.hf"; du -sh $M/*/ 2>/dev/null | sort -h | tail -8
  date > "$W/INSTALADO"; log "INSTALADO (infinitetalk)"; exit 0
fi
baixa $LC diffusion_models/longcat-video-avatar/longcat_video_avatar_1.6_int8_convrot.safetensors \
          $M/diffusion_models/longcat-video-avatar/longcat_video_avatar_1.6_int8_convrot.safetensors &
baixa $LC loras/longcat-video-avatar/longcat_video_avatar_1.6_dmd_lora_bf16.safetensors \
          $M/loras/longcat-video-avatar/longcat_video_avatar_1.6_dmd_lora_bf16.safetensors &
baixa $LC loras/longcat-video-avatar/longcat_video_avatar_1.6_opsd_lora_bf16.safetensors \
          $M/loras/longcat-video-avatar/longcat_video_avatar_1.6_opsd_lora_bf16.safetensors &
baixa $LC audio_encoders/whisper_large_v3_encoder_fp16.safetensors $M/audio_encoders/whisper_large_v3_encoder_fp16.safetensors &
baixa $WAN split_files/text_encoders/umt5_xxl_fp16.safetensors $M/text_encoders/umt5_xxl_fp16.safetensors &
baixa $WAN split_files/vae/wan_2.1_vae.safetensors $M/vae/wan_2.1_vae.safetensors &
wait
rm -rf "$W/.hf"
du -sh $M/*/ 2>/dev/null | sort -h | tail -8

date > "$W/INSTALADO"; log "INSTALADO"
