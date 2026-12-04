"""Põe TODOS os blocos na fila do ComfyUI do pod de uma vez e baixa cada vídeo assim que fica pronto.

Uso: python fila.py <pod_id> <imagem> <saida_dir> bloco-01.wav bloco-02.wav ... [--w 832 --h 480 --seed 42]
Grava <saida_dir>/<nome-do-bloco>.mp4 e fila.log (tempo de GPU por bloco e s de GPU por s de vídeo).
"""
import argparse, json, time, urllib.parse, uuid, wave
from pathlib import Path
import comfy

ap = argparse.ArgumentParser()
ap.add_argument("pod"); ap.add_argument("imagem"); ap.add_argument("saida"); ap.add_argument("audios", nargs="+")
ap.add_argument("--w", type=int, default=832); ap.add_argument("--h", type=int, default=480)
ap.add_argument("--seed", type=int, default=42); ap.add_argument("--prompt")
a = ap.parse_args()
base = f"https://{a.pod}-8188.proxy.runpod.net"
saida = Path(a.saida); saida.mkdir(parents=True, exist_ok=True)
log = open(saida / "fila.log", "a", encoding="utf-8")
def diz(m):
    print(m, flush=True); log.write(time.strftime("%H:%M:%S ") + m + "\n"); log.flush()

repo = Path(__file__).parent.parent / "estudio-avatar"
prompt = Path(a.prompt or repo / "avatares" / "walt-prompt.txt").read_text(encoding="utf-8").strip()
img = comfy.enviar(base, Path(a.imagem))
jobs = []
for arq in map(Path, a.audios):  # envia e enfileira tudo em sequência rápida
    aud = comfy.enviar(base, arq)
    with wave.open(str(arq)) as w: dur = w.getnframes() / w.getframerate()
    wf = comfy.workflow(img, aud, prompt, a.w, a.h, a.seed, 0, f"walt/{arq.stem}")
    r = json.loads(comfy.pedir(base + "/prompt", json.dumps({"prompt": wf, "client_id": uuid.uuid4().hex}).encode(),
                               {"Content-Type": "application/json"}))
    if r.get("node_errors"): raise SystemExit(json.dumps(r["node_errors"])[:2000])
    jobs.append(dict(id=r["prompt_id"], nome=arq.stem, dur=dur, ok=False))
    diz(f"na fila: {arq.stem} ({dur:.0f} s de áudio)")
t0 = time.time(); fim_anterior = t0
while not all(j["ok"] for j in jobs):
    time.sleep(20)
    for j in jobs:
        if j["ok"]: continue
        try: h = json.loads(comfy.pedir(f"{base}/history/{j['id']}")).get(j["id"])
        except Exception as e: diz(f"  (sem resposta: {type(e).__name__})"); break
        if not h: continue
        st = h.get("status", {})
        if st.get("status_str") == "error": raise SystemExit(f"ERRO em {j['nome']}: " + json.dumps(st.get("messages"))[:2000])
        if not st.get("completed"): continue
        f = next(f for o in h["outputs"].values() for k in ("videos", "images", "gifs") for f in o.get(k, [])
                 if f["filename"].endswith(".mp4"))
        q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""), "type": f.get("type", "output")})
        (saida / f"{j['nome']}.mp4").write_bytes(comfy.pedir(f"{base}/view?{q}", timeout=900))
        agora = time.time(); gpu = agora - fim_anterior; fim_anterior = agora; j["ok"] = True
        feitos = sum(x["ok"] for x in jobs)
        diz(f"PRONTO {j['nome']}: {gpu / 60:.1f} min de GPU para {j['dur']:.0f} s = {gpu / j['dur']:.1f} s/s  [{feitos}/{len(jobs)}]")
diz(f"TUDO PRONTO em {(time.time() - t0) / 60:.1f} min")
