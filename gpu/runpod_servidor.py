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
apt-get update -qq && apt-get install -y -qq git ffmpeg libgl1 libglib2.0-0 python3.11-venv > /dev/null
export HF_HUB_ENABLE_HF_TRANSFER=1 HF_HOME=/pesos/hf
mkdir -p /pesos
# LongCat (mesmas versões do gpu/kenji_longcat.py)
python3.11 -m venv /venv/lc
TORCH=https://download.pytorch.org/whl/cu124
/venv/lc/bin/pip install -q torch==2.6.0 torchvision==0.21.0 torchaudio==2.6.0 --index-url $TORCH
/venv/lc/bin/pip install -q xformers==0.0.29.post3 --index-url $TORCH
/venv/lc/bin/pip install -q gradio==6.10.0 "spaces>=0.30" "huggingface_hub>=0.27,<1.0" hf_transfer \
  transformers==4.49.0 diffusers==0.32.2 "accelerate>=1.0" "safetensors>=0.4" "einops>=0.8" loguru ftfy \
  regex imageio imageio-ffmpeg opencv-python-headless Pillow numpy==1.26.4 scipy==1.15.3 \
  scikit-image==0.25.2 soundfile==0.13.1 librosa==0.11.0 pyloudnorm==0.1.1 audio-separator==0.30.2 \
  onnx==1.18.0 onnxruntime==1.20.1
rm -rf /longcat
GIT_LFS_SKIP_SMUDGE=1 git clone -q https://huggingface.co/spaces/victor/LongCat-Video-Avatar-1.5 /longcat
cd /longcat && git checkout -q daeb7c18bdfd051b5f94a2e88287a50ccf2988e3 && rm -rf assets
# Qwen-Image (precisa de diffusers novo: venv separado)
python3.11 -m venv /venv/qw
/venv/qw/bin/pip install -q torch==2.6.0 torchvision==0.21.0 --index-url $TORCH
/venv/qw/bin/pip install -q "diffusers>=0.36" "transformers>=4.51,<5" "accelerate>=1.0" safetensors \
  sentencepiece protobuf "huggingface_hub[hf_transfer]<1.0" Pillow
/venv/qw/bin/python -c "from huggingface_hub import snapshot_download as s; s('Qwen/Qwen-Image')"
"""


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
