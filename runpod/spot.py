"""Pods spot (interrompíveis) da Runpod pela API GraphQL (a REST v2 não tem spot).
A chave vem de RUNPOD_API_KEY (variável do usuário no Windows). Uso:
  python spot.py preco ["NVIDIA GeForce RTX 4090"]      -> lance mínimo e preço normal (Community)
  python spot.py criar NN [lance] [gpu]                 -> cria o pod do vídeo NN (boot.sh roda tudo sozinho)
  python spot.py lote 10 30 [lance] [gpu]               -> cria um pod por vídeo, do 10 ao 30
"""
import json, sys
import comfy
from pod import chave

GQL = "https://api.runpod.io/graphql"
IMG = "runpod/pytorch:2.2.0-cu1290-torch291-ubuntu2404"
BOOT = "https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/claude/walt-video9/runpod/boot.sh"
GPU0 = "NVIDIA GeForce RTX 4090"

def gql(q, var=None):
    r = json.loads(comfy.pedir(GQL, json.dumps({"query": q, "variables": var or {}}).encode(),
                               {"Content-Type": "application/json", "Authorization": f"Bearer {chave()}"}, 60))
    if r.get("errors"): raise RuntimeError(json.dumps(r["errors"])[:600])
    return r["data"]

def preco(gpu=GPU0):
    d = gql("""query($id:String){ gpuTypes(input:{id:$id}){ id displayName communityPrice securePrice
              lowestPrice(input:{gpuCount:1, secureCloud:false}){ minimumBidPrice uninterruptablePrice stockStatus } } }""", {"id": gpu})
    return d["gpuTypes"][0]

def criar(V, lance, gpu=GPU0):
    inp = {"bidPerGpu": float(lance), "cloudType": "COMMUNITY", "gpuCount": 1, "gpuTypeId": gpu, "name": f"walt-v{V}",
           "imageName": IMG, "containerDiskInGb": 90, "volumeInGb": 0, "minVcpuCount": 8, "minMemoryInGb": 30,
           "ports": "8188/http", "dockerArgs": f"bash -c 'curl -fsSL {BOOT} | bash -s {V}'",
           "env": [{"key": "OCIOSO_MIN", "value": "45"}]}
    d = gql("""mutation($i:PodRentInterruptableInput!){ podRentInterruptable(input:$i){ id costPerHr machineId } }""", {"i": inp})
    return d["podRentInterruptable"]

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "preco": print(json.dumps(preco(*(a[1:2] or [GPU0])), indent=1))
    elif a[0] == "criar":
        p = preco(a[3] if len(a) > 3 else GPU0)["lowestPrice"]; lance = float(a[2]) if len(a) > 2 else round(p["minimumBidPrice"] + 0.02, 3)
        print(json.dumps(criar(a[1], lance, a[3] if len(a) > 3 else GPU0)))
    elif a[0] == "lote":
        ini, fim = int(a[1]), int(a[2]); gpu = a[4] if len(a) > 4 else GPU0
        p = preco(gpu)["lowestPrice"]; lance = float(a[3]) if len(a) > 3 else round(p["minimumBidPrice"] + 0.02, 3)
        print("lance por GPU:", lance, "| normal:", p["uninterruptablePrice"], flush=True)
        pods = {}
        for v in range(ini, fim + 1):
            try: r = criar(v, lance, gpu); pods[v] = r["id"]; print(f"v{v}: {r['id']} US${r['costPerHr']}/h", flush=True)
            except Exception as e: print(f"v{v}: FALHOU {str(e)[:200]}", flush=True)
        json.dump(pods, open("lote-pods.json", "w"), indent=1)
