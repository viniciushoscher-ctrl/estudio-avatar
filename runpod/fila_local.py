"""Põe todos os blocos 'gen' de um vídeo na fila do ComfyUI local do pod (de uma vez).
'cheio' = 832x480 com a foto 16:9; 'meio' = 512x576 com a foto recortada em retrato (metade da tela).
Uso: python fila_local.py NN pasta_saida_blocos2
"""
import json, os, sys, uuid
from pathlib import Path
import comfy

V, d = sys.argv[1], Path(sys.argv[2]); base = "http://127.0.0.1:8188"
P = json.load(open(d / "pecas.json")); prompt = Path("/workspace/walt-prompt.txt").read_text(encoding="utf-8").strip()
img = {"cheio": comfy.enviar(base, Path("/workspace/walt-rosto.png")), "meio": comfy.enviar(base, Path("/workspace/walt-retrato.png"))}
tam = {"cheio": (832, 480), "meio": (512, 576)}
for p in P["pecas"]:
    if p["tipo"] != "gen" or p["arquivo"] in os.environ.get("PULAR", "").replace(",", " ").split(): continue   # PULAR: blocos já prontos
    aud = comfy.enviar(base, d / "blocos" / f"{p['arquivo']}.wav"); w, h = tam[p["formato"]]
    wf = comfy.workflow(img[p["formato"]], aud, prompt, w, h, 42, 0, f"v{V}/{p['arquivo']}")
    r = json.loads(comfy.pedir(base + "/prompt", json.dumps({"prompt": wf, "client_id": uuid.uuid4().hex}).encode(), {"Content-Type": "application/json"}))
    if r.get("node_errors"): sys.exit(json.dumps(r["node_errors"])[:1500])
    print("na fila:", p["arquivo"], p["formato"], f"{p['fim'] - p['ini']:.0f} s", flush=True)
