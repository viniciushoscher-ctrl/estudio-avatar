"""Servidor que roda DENTRO do pod da RunPod (GPU alugada) e atende os vídeos da Kaien.

O GitHub Actions (motor/runpod.py) liga o pod com este arquivo embutido no comando de início,
manda um .tar.gz por trabalho (código + falas + roteiro) e busca o resultado (clipes do LongCat
e imagens do Qwen-Image). Nenhuma chave do GitHub entra no pod.

Endpoints (porta 8000, pelo proxy https://<pod>-8000.proxy.runpod.net):
  GET  /ping                 -> JSON com a fase da preparação, a fila e o fim de cada trabalho
  PUT  /trabalho/<id>        -> corpo = tar.gz com rodar.sh na raiz; entra na fila
  GET  /saida/<id>/lista     -> nomes das partes do resultado (pedaços de 20 MB, por causa do proxy)
  GET  /saida/<id>/<parte>   -> uma parte
  GET  /log/<id>             -> fim do log do trabalho
Segurança: o pod se apaga sozinho depois de OCIOSO_MIN sem trabalho, e sempre ao passar de MAX_HORAS.
"""
import json
import os
import subprocess
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

W = Path("/w")
W.mkdir(exist_ok=True)
OCIOSO_MIN = float(os.environ.get("OCIOSO_MIN", "25"))
MAX_HORAS = float(os.environ.get("MAX_HORAS", "6"))
INICIO = time.time()
estado = {"preparo": "começando", "fila": [], "rodando": None, "feitos": {}, "ultimo": time.time()}
trava = threading.Lock()

PREPARO = r"""
set -ex
export DEBIAN_FRONTEND=noninteractive
echo "RAM: $(free -g | awk '/Mem/{print $2}') GB | disco: $(df -h / | tail -1) | GPU: $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader)"
apt-get update -qq && apt-get install -y -qq git ffmpeg libgl1 libglib2.0-0 python3.11-venv > /dev/null
# ComfyUI no commit usado no vlog do Lincoln (LTX-2.3 funcionou nele)
git clone -q https://github.com/comfyanonymous/ComfyUI /comfy
cd /comfy && git checkout -q d57b9d0
python3.11 -m venv /venv/cf
/venv/cf/bin/pip install -q torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
/venv/cf/bin/pip install -q -r /comfy/requirements.txt "huggingface_hub[hf_transfer]<1.0"
export HF_HUB_ENABLE_HF_TRANSFER=1
/venv/cf/bin/python - <<'PY'
import os
from huggingface_hub import hf_hub_download as d
M = "/comfy/models"
LISTA = [  # 4 arquivos, conferidos um a um abaixo
    ("Lightricks/LTX-2.3-fp8", "ltx-2.3-22b-dev-fp8.safetensors", "checkpoints"),
    ("Comfy-Org/ltx-2.3", "split_files/loras/ltx_2.3_22b_distilled_1.1_lora_dynamic_fro09_avg_rank_111_bf16.safetensors", "loras"),
    ("Comfy-Org/ltx-2", "split_files/text_encoders/gemma_3_12B_it_fp4_mixed.safetensors", "text_encoders"),
    ("Lightricks/LTX-2.3", "ltx-2.3-spatial-upscaler-x2-1.1.safetensors", "latent_upscale_models"),
]
for repo, arq, pasta in LISTA:
    os.makedirs(f"{M}/{pasta}", exist_ok=True)
    origem = d(repo, arq, local_dir="/pesos")
    destino = f"{M}/{pasta}/{os.path.basename(arq)}"
    if not os.path.exists(destino):
        os.symlink(origem, destino)
    tam = os.path.getsize(origem) / 1e9
    assert tam > 0.3, (arq, tam)
    print(f"ok {pasta}/{os.path.basename(arq)} {tam:.1f} GB", flush=True)
print(f"{len(LISTA)} de {len(LISTA)} modelos prontos", flush=True)
PY
cd /comfy && nohup /venv/cf/bin/python main.py --listen 127.0.0.1 --port 8188 > /w/comfy.log 2>&1 &
for i in $(seq 1 90); do curl -sf http://127.0.0.1:8188/system_stats > /dev/null && break; sleep 5; done
curl -sf http://127.0.0.1:8188/system_stats
"""

PREPARO_LONGCAT = r"""
set -ex
export DEBIAN_FRONTEND=noninteractive
echo "RAM: $(free -g | awk '/Mem/{print $2}') GB | disco: $(df -h / | tail -1) | GPU: $(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader)"
apt-get update -qq && apt-get install -y -qq git ffmpeg libgl1 libglib2.0-0 python3.11-venv > /dev/null
# ComfyUI atual (os nós LongCat Avatar Native foram testados no 0.44) + nós ComfyUI-LongCat-Avatar
git clone -q --depth 1 https://github.com/comfyanonymous/ComfyUI /comfy
git clone -q --depth 1 https://github.com/PedroMarinhoDev/ComfyUI-LongCat-Avatar /comfy/custom_nodes/ComfyUI-LongCat-Avatar
python3.11 -m venv /venv/cf
/venv/cf/bin/pip install -q torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
/venv/cf/bin/pip install -q -r /comfy/requirements.txt "huggingface_hub[hf_transfer]<1.0"
export HF_HUB_ENABLE_HF_TRANSFER=1
/venv/cf/bin/python - <<'PY'
import os
from huggingface_hub import hf_hub_download as d
M = "/comfy/models"
R = "PedroMarinhoDev/LongCat-Video-Avatar-1.6-ComfyUI"
W = "Comfy-Org/Wan_2.1_ComfyUI_repackaged"
LISTA = [  # 6 arquivos, conferidos um a um
    (R, "diffusion_models/longcat-video-avatar/longcat_video_avatar_1.6_int8_convrot.safetensors", "diffusion_models/longcat-video-avatar"),
    (R, "loras/longcat-video-avatar/longcat_video_avatar_1.6_dmd_lora_bf16.safetensors", "loras/longcat-video-avatar"),
    (R, "loras/longcat-video-avatar/longcat_video_avatar_1.6_opsd_lora_bf16.safetensors", "loras/longcat-video-avatar"),
    (R, "audio_encoders/whisper_large_v3_encoder_fp16.safetensors", "audio_encoders"),
    (W, "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors", "text_encoders"),
    (W, "split_files/vae/wan_2.1_vae.safetensors", "vae"),
]
for repo, arq, pasta in LISTA:
    os.makedirs(f"{M}/{pasta}", exist_ok=True)
    origem = d(repo, arq, local_dir="/pesos")
    destino = f"{M}/{pasta}/{os.path.basename(arq)}"
    if not os.path.exists(destino):
        os.symlink(origem, destino)
    tam = os.path.getsize(origem) / 1e9
    assert tam > 0.1, (arq, tam)
    print(f"ok {pasta}/{os.path.basename(arq)} {tam:.1f} GB", flush=True)
print(f"{len(LISTA)} de {len(LISTA)} modelos prontos", flush=True)
PY
EXTRA=""
/venv/cf/bin/python /comfy/main.py --help 2>/dev/null | grep -q -- --use-ck-attention && EXTRA="--use-ck-attention"
cd /comfy && nohup /venv/cf/bin/python main.py --listen 127.0.0.1 --port 8188 $EXTRA > /w/comfy.log 2>&1 &
for i in $(seq 1 90); do curl -sf http://127.0.0.1:8188/system_stats > /dev/null && break; sleep 5; done
curl -sf http://127.0.0.1:8188/object_info/LongCatAvatarVideo | head -c 300
"""
if os.environ.get("MODELO", "ltx") == "longcat":
    PREPARO = PREPARO_LONGCAT


def apagar_pod(motivo):
    print(f"[pod] apagando: {motivo}", flush=True)
    chave, pod = os.environ.get("RUNPOD_CHAVE", ""), os.environ.get("RUNPOD_POD_ID", "")
    if chave and pod:
        for url, metodo in ((f"https://api.runpod.io/v2/pods/{pod}", "DELETE"),
                            (f"https://rest.runpod.io/v1/pods/{pod}", "DELETE")):
            try:
                req = urllib.request.Request(url, method=metodo, headers={"Authorization": f"Bearer {chave}"})
                urllib.request.urlopen(req, timeout=30)
                return
            except Exception as e:  # noqa: BLE001
                print(f"[pod] falhou {url}: {e}", flush=True)
    os._exit(0)


def vigia():
    while True:
        time.sleep(30)
        if time.time() - INICIO > MAX_HORAS * 3600:
            apagar_pod("passou do tempo máximo")
        with trava:
            ocupado = estado["rodando"] or estado["fila"]
            ocioso = time.time() - estado["ultimo"]
        if not ocupado and ocioso > OCIOSO_MIN * 60:
            apagar_pod(f"ocioso há {ocioso / 60:.0f} min")


def preparar():
    log = open(W / "preparo.log", "w")
    r = subprocess.run(["bash", "-c", PREPARO], stdout=log, stderr=subprocess.STDOUT)
    estado["preparo"] = "pronto" if r.returncode == 0 else f"erro {r.returncode}"


def trabalhar():
    while True:
        time.sleep(3)
        if estado["preparo"] != "pronto":
            continue
        with trava:
            if not estado["fila"]:
                continue
            tid = estado["fila"].pop(0)
            estado["rodando"] = tid
        d = W / tid
        t = time.time()
        with open(d / "log.txt", "w") as log:
            r = subprocess.run(["bash", "rodar.sh"], cwd=d, stdout=log, stderr=subprocess.STDOUT)
        subprocess.run(f"tar czf saida.tgz saida && split -b 20M -d saida.tgz parte- && rm saida.tgz",
                       shell=True, cwd=d)
        with trava:
            estado["feitos"][tid] = {"codigo": r.returncode, "min": round((time.time() - t) / 60, 1)}
            estado["rodando"] = None
            estado["ultimo"] = time.time()


class H(BaseHTTPRequestHandler):
    def _env(self, corpo, tipo="application/json", codigo=200):
        if isinstance(corpo, str):
            corpo = corpo.encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        p = self.path.strip("/").split("/")
        with trava:
            estado["ultimo"] = max(estado["ultimo"], time.time() - 0)
        if p[0] == "ping":
            log = (W / "preparo.log")
            fim = log.read_text(errors="ignore")[-600:] if log.exists() else ""
            return self._env(json.dumps({**estado, "preparo_log": fim}))
        if p[0] == "log" and len(p) == 2:
            f = W / p[1] / "log.txt"
            return self._env(f.read_text(errors="ignore")[-4000:] if f.exists() else "", "text/plain")
        if p[0] == "saida" and len(p) == 3:
            d = W / p[1]
            if p[2] == "lista":
                return self._env(json.dumps(sorted(x.name for x in d.glob("parte-*"))))
            f = d / p[2]
            if f.name.startswith("parte-") and f.exists():
                return self._env(f.read_bytes(), "application/octet-stream")
        self._env("{}", codigo=404)

    def do_PUT(self):
        p = self.path.strip("/").split("/")
        if p[0] != "trabalho" or len(p) != 2 or not p[1].replace("-", "").isalnum():
            return self._env("{}", codigo=400)
        tid = p[1]
        d = W / tid
        d.mkdir(exist_ok=True)
        n = int(self.headers.get("Content-Length", 0))
        (d / "entrada.tgz").write_bytes(self.rfile.read(n))
        subprocess.run(["tar", "xzf", "entrada.tgz"], cwd=d, check=False)
        with trava:
            if tid not in estado["fila"] and tid != estado["rodando"]:
                estado["fila"].append(tid)
            estado["feitos"].pop(tid, None)
            estado["ultimo"] = time.time()
        self._env(json.dumps({"ok": tid}))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    for alvo in (preparar, trabalhar, vigia):
        threading.Thread(target=alvo, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
