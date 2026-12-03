"""Lote sob demanda (REST v2): um pod 4090 Community por vídeo; o boot.sh instala tudo, faz a voz e enfileira o Walt.
Uso: python lote.py 10 30 [gpu]   -> cria os que faltam em lote-pods.json (pode rodar de novo para tentar os que falharam)
"""
import json, os, sys
from pod import api

BOOT = "https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/walt-video9/runpod/boot.sh"
IMG = "runpod/pytorch:2.2.0-cu1290-torch291-ubuntu2404"
ini, fim = int(sys.argv[1]), int(sys.argv[2]); gpu = sys.argv[3] if len(sys.argv) > 3 else "NVIDIA GeForce RTX 4090"
arq = "lote-pods.json"; pods = json.load(open(arq)) if os.path.exists(arq) else {}
for v in range(ini, fim + 1):
    if str(v) in pods: continue
    corpo = {"name": f"walt-v{v}", "image": IMG, "cloud": "COMMUNITY", "disk": 90, "ports": ["8188/http"],
             "gpu": {"id": gpu, "count": 1, **({} if os.environ.get("SEM_CUDA") else {"minCudaVersion": "13.0"}), **({} if os.environ.get("SEM_FILTRO") else {"minVcpuCountPerGpu": 8, "minRamPerGpu": 30})},
             **({"cloud": os.environ["NUVEM"]} if os.environ.get("NUVEM") else {}),
             "args": json.dumps({"entrypoint": ["/bin/bash", "-c"], "cmd": [f"curl -fsSL {BOOT} | bash -s {v}"]}),
             "env": {"OCIOSO_MIN": "15", **({"MODO": "walt", "VOZ_URL": os.environ["VOZ_URL"]} if os.environ.get("VOZ_URL") else {})}}
    try:
        p = api("POST", "/pods", corpo); pods[str(v)] = p["id"]
        print(f"v{v}: {p['id']} US${p.get('cost') or p.get('costPerHr')}/h", flush=True)
    except Exception as e:
        print(f"v{v}: FALHOU {str(e)[:160]}", flush=True)
    json.dump(pods, open(arq, "w"), indent=1)
print(f"{len(pods)} pods no lote")
