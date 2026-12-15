"""Walt em sequência, cada bloco começando do ÚLTIMO QUADRO do bloco anterior (regra do Vinicius, 09/12:
"sempre fala longa utilizando sempre o último frame"). Roda no pod, depois do setup_pod.sh (ComfyUI no ar).
- 1º bloco do vídeo parte da foto. Depois: 'meio' → 'meio' usa o último quadro como está; 'cheio' → 'meio' recorta
  o centro do último quadro em retrato; 'meio' → 'cheio' (troca para plano aberto, como um corte de câmera) volta à
  foto 16:9, porque um quadro em retrato não vira 16:9 sem inventar imagem.
- Espera cada bloco terminar antes de enfileirar o próximo; grava o estado em ComfyUI/output/estado-vNN.txt.
Uso: /workspace/venv/bin/python fila_encadeada.py NN pasta_b
"""
import json, os, sys, time, uuid
from pathlib import Path
from PIL import Image
import comfy

V, d = sys.argv[1], Path(sys.argv[2]); base = "http://127.0.0.1:8188"; W = Path("/workspace")
O = W / "ComfyUI" / "output"; Q = W / f"v{V}" / "quadros"; Q.mkdir(parents=True, exist_ok=True)
P = json.load(open(d / "pecas.json")); prompt = (W / "walt-prompt.txt").read_text(encoding="utf-8").strip()
tam = {"cheio": (832, 480), "meio": (512, 576)}

def est(m): (O / f"estado-v{V}.txt").write_text(m); print(time.strftime("%H:%M:%S"), m, flush=True)

def retrato(im):
    w, h = im.size; cw = round(h * 512 / 576); x = (w - cw) // 2
    return im.crop((x, 0, x + cw, h)).resize((512, 576), Image.LANCZOS)

def ultimo_quadro(mp4):
    import av
    with av.open(str(mp4)) as c:
        ult = None
        for f in c.decode(video=0): ult = f
    return ult.to_image().convert("RGB")

def esperar(pid):
    while True:
        h = json.loads(comfy.pedir(f"{base}/history/{pid}"))
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error": raise RuntimeError(json.dumps(st)[:800])
            for o in h[pid].get("outputs", {}).values():
                for f in o.get("videos", []) + o.get("images", []) + o.get("gifs", []):
                    if f["filename"].endswith(".mp4"): return O / f.get("subfolder", "") / f["filename"]
            if st.get("completed"): raise RuntimeError("terminou sem mp4")
        time.sleep(10)

foto = Image.open(W / "walt-rosto.png").convert("RGB")
ant, ant_fmt = None, None
gen = [p for p in P["pecas"] if p["tipo"] == "gen"]
for i, p in enumerate(gen, 1):
    fmt = p["formato"]
    if ant is None or (fmt == "cheio" and ant_fmt == "meio"):
        im = foto if fmt == "cheio" else retrato(foto); origem = "foto"
    else:
        im = ant if (fmt == ant_fmt) else (retrato(ant) if fmt == "meio" else foto); origem = "último quadro"
    im = im.resize(tam[fmt], Image.LANCZOS); arq = Q / f"inicio-{p['arquivo']}.png"; im.save(arq)
    img = comfy.enviar(base, arq); aud = comfy.enviar(base, d / "blocos" / f"{p['arquivo']}.wav")
    wf = comfy.workflow(img, aud, prompt, *tam[fmt], 42, 0, f"v{V}/{p['arquivo']}")
    r = json.loads(comfy.pedir(base + "/prompt", json.dumps({"prompt": wf, "client_id": uuid.uuid4().hex}).encode(),
                               {"Content-Type": "application/json"}))
    if r.get("node_errors"): est("ERRO: " + json.dumps(r["node_errors"])[:300]); sys.exit(1)
    est(f"walt: gerando bloco {i}/{len(gen)} ({fmt}, {p['fim'] - p['ini']:.0f} s, início: {origem})")
    mp4 = esperar(r["prompt_id"])
    ant, ant_fmt = ultimo_quadro(mp4), fmt
est(f"walt: todos os {len(gen)} blocos prontos")
