#!/usr/bin/env bash
# Um vídeo do Walt inteiro numa GPU (depois do setup_pod.sh, com o ComfyUI no ar):
#  voz (mesma receita do walt-audio.yml: Qwen3-TTS walt-c + 50% walt-b, 8 takes, tom -0,7, ritmo 0,88,
#  Resemble Enhance, EQ, 48 kHz, -16 LUFS) → conferência (pacote.py) e refação com 16 takes (até 2 rodadas)
#  → timbre igualado → blocos (abertura/encerramento 16:9, meio em retrato, silêncios parados) → LongCat na fila.
# O estado fica em ComfyUI/output/estado-vNN.txt e os arquivos da voz em ComfyUI/output/vNN/ (o monitor baixa pelo proxy).
# Uso: bash trabalho.sh NN
set -uo pipefail
V=$1; W=/workspace; D=$W/v$V; O=$W/ComfyUI/output; mkdir -p $D $O/v$V
exec >>$D/log 2>&1
est(){ echo "$*" > $O/estado-v$V.txt; echo "[$(date +%H:%M:%S)] $*"; }
falha(){ est "ERRO: $*"; tail -n 40 $D/log > $O/v$V/erro.txt; exit 1; }
RAW=https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/walt-video9
MODO=${MODO:-tudo}   # tudo | instalar (só instala a voz) | voz (só a voz: deixa vNN/b.zip) | walt (baixa $VOZ_URL/vNN/b.zip e enfileira)
                     # | it (igual a walt, mas enfileira o teste de ~TESTE_S s do InfiniteTalk: setup com MOTOR=infinitetalk)
FILA=fila_local.py; [ $MODO = it ] && FILA=fila_it.py
cd $W
retrato(){ P=$W/venv-voz/bin/python; [ -x $P ] || { P=python3; $P -c "import PIL" 2>/dev/null || pip install -q pillow; }; $P -c "
from PIL import Image; im=Image.open('$W/walt-rosto.png').convert('RGB'); w,h=im.size; cw=round(h*512/576); x=(w-cw)//2
im.crop((x,0,x+cw,h)).resize((512,576),Image.LANCZOS).save('$W/walt-retrato.png')"; }
if [ $MODO = walt ] || [ $MODO = it ]; then
  est "walt: baixando a voz pronta"
  for f in comfy.py $FILA; do curl -fsSL $RAW/runpod/$f -o $W/$f || falha "baixar $f"; done
  curl -fsSL $RAW/avatares/walt-rosto.png -o $W/walt-rosto.png && curl -fsSL $RAW/avatares/walt-prompt.txt -o $W/walt-prompt.txt || falha "foto/prompt"
  retrato || falha "retrato"
  curl -fsSL -A Mozilla/5.0 "${VOZ_ZIP:-$VOZ_URL/v$V/b.zip}" -o $D/b.zip && (cd $D && python3 -m zipfile -e b.zip .) || falha "baixar voz pronta"
  cp $D/b/trilha.wav $D/b/pecas.json $O/v$V/
  est "walt: enfileirando ($MODO)"; python3 $W/$FILA $V $D/b || falha "fila"
  est "walt: gerando ($MODO)"; exit 0
fi
if [ ! -f $W/.voz-instalada ]; then
est "instalando voz"
[ -d repo ] || git clone -q --depth 1 -b claude/project-thread-xbmxc5 https://github.com/viniciushoscher-ctrl/estudio-avatar.git repo || falha "clone"
for f in igualar_falas.py blocos2.py comfy.py fila_local.py; do curl -fsSL $RAW/runpod/$f -o $W/$f || falha "baixar $f"; done
curl -fsSL $RAW/avatares/walt-rosto.png -o $W/walt-rosto.png && curl -fsSL $RAW/avatares/walt-prompt.txt -o $W/walt-prompt.txt || falha "foto/prompt"
(ffmpeg -hide_banner -filters 2>/dev/null | grep -q rubberband) || { apt-get update -qq && apt-get install -y -qq ffmpeg sox zip >/dev/null; } || falha "ffmpeg"
[ -d venv-voz ] || python3 -m venv --system-site-packages venv-voz
venv-voz/bin/pip install -q qwen-tts soundfile librosa faster-whisper speechbrain speechmos pyloudnorm scipy pillow || falha "pip voz"
# cache do numba por processo: vários geradores escrevendo o mesmo cache do librosa corrompiam e davam segfault
echo 'import os; os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba-%d" % os.getpid())' > $(ls -d venv-voz/lib/python3*/site-packages)/zz_numba_cache.pth
pip install -q uv && { [ -d venv-re ] || uv venv -q -p 3.10 venv-re; } || falha "uv"
VIRTUAL_ENV=$W/venv-re uv pip install -q torch==2.1.1 torchaudio==2.1.1 --index-url https://download.pytorch.org/whl/cu121 || falha "torch re"
VIRTUAL_ENV=$W/venv-re DS_BUILD_OPS=0 uv pip install -q resemble-enhance || falha "resemble"
git -C repo checkout -q motor/voz_hiroshi.py; sed -i 's/device_map="cpu"/device_map="cuda:0"/' repo/motor/voz_hiroshi.py
curl -fsSL $RAW/runpod/voz_lote.py -o $W/voz_lote.py && python3 $W/voz_lote.py repo/motor/voz_hiroshi.py || falha "voz em lote"
touch $W/.voz-instalada
fi
[ $MODO = instalar ] && { est "voz instalada"; exit 0; }
cd $W/repo; ROT=walt/video$V/roteiro.txt
gerar(){ # $1 pasta bruta, $2 linhas ('' = todas), $3 takes → grava/atualiza $D/hd/fala-NNN.wav
  L="$2"
  if [ -n "${RETOMAR:-}" ] && [ -z "$2" ] && [ -d $1 ]; then   # retomada: mantém as frases brutas já feitas e gera só as que faltam
    rm -rf $1-re; L=$(python3 -c "
import re,os,sys; n=len([l for l in open('$ROT',encoding='utf-8').read().splitlines() if l.strip()])
print(' '.join(str(i) for i in range(1,n+1) if not os.path.exists('$1/fala-%03d.wav'%i)))")
    echo "retomando: faltam $(echo $L | wc -w) frases"
  else rm -rf $1 $1-re; fi
  P=${VOZ_PARTES:-2}; PIDS=""   # P geradores em paralelo na mesma GPU (o TTS sozinho usa ~25% dela)
  [ -n "${RETOMAR:-}" ] && [ -z "$2" ] && [ -z "$L" ] && P=0   # retomada sem nada faltando
  for k in $(seq 0 $((P-1))); do
    LINHAS="$L" TAKES=$3 SIM_REF=vozes/walt-aprovada-longa.wav SIM_MIN=0.74 ALVO_HZ=145.4 CLIPES=1 VOZ=walt-c VOZ_MISTURA=walt-b:0.5 \
      PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True $W/venv-voz/bin/python motor/voz_hiroshi.py $ROT $1 --parte $k --partes $P & PIDS="$PIDS $!"
  done
  for p in $PIDS; do wait $p || return 1; done
  for f in $1/*.wav; do C=0; [ -f "${f%.wav}.st" ] && C=$(cat "${f%.wav}.st"); P=$(python3 -c "print(2**((-0.7+$C)/12))")
    ffmpeg -loglevel error -y -i "$f" -af "rubberband=pitch=$P:tempo=0.88:formant=preserved:pitchq=quality:window=standard" -ar 24000 "$f.t.wav" && mv "$f.t.wav" "$f"; done
  $W/venv-re/bin/resemble-enhance $1 $1-re --device cuda || cp -r $1 $1-re
  mkdir -p $D/hd; for f in $1/*.wav; do n=$(basename $f); s=$1-re/$n; [ -f $s ] || s=$f
    ffmpeg -loglevel error -y -i "$s" -af "highpass=f=70,equalizer=f=3200:t=q:w=1.2:g=1.5,loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 -ac 1 "$D/hd/$n"; done
}
est "voz: gerando (8 takes por frase)"; gerar $D/bruto "" 8 || falha "voz"
for R in 1 2 3; do
  est "voz: conferindo (rodada $R)"; rm -rf $D/pacote; $W/venv-voz/bin/python walt/audio/pacote.py $ROT $D/hd $D/pacote || falha "pacote"
  RUINS=$(cat $D/pacote/refazer.txt 2>/dev/null); [ -z "$RUINS" ] && break; [ $R = 3 ] && break
  est "voz: refazendo $RUINS (16 takes)"; gerar $D/refaz "$RUINS" 16 || falha "refação"
done
cp $D/pacote/relatorio.md $D/pacote/manifest.json $O/v$V/ 2>/dev/null
est "voz: timbre e blocos"
$W/venv-voz/bin/python $W/igualar_falas.py $D/hd $D/hd-eq || falha "timbre"
$W/venv-voz/bin/python $W/blocos2.py $ROT $D/hd-eq $D/b $V 150 || falha "blocos"
cp $D/b/trilha.wav $D/b/pecas.json $O/v$V/; (cd $D && zip -qr $O/v$V/voz-hd-eq.zip hd-eq)
if [ $MODO = voz ]; then (cd $D && rm -f $O/v$V/b.zip && zip -qr $O/v$V/b.zip b) || falha "zip"; est "voz pronta"; exit 0; fi
retrato || falha "retrato"
est "walt: enfileirando"
cd $W && $W/venv-voz/bin/python $W/fila_local.py $V $D/b || falha "fila"
est "walt: gerando"
