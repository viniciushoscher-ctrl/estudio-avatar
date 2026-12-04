"""Acompanha o lote: lê o estado de cada pod (arquivo no ComfyUI), baixa a voz (trilha, peças, relatório) e cada bloco
do Walt assim que fica pronto, e APAGA o pod quando todos os blocos do vídeo dele estiverem baixados.
Imprime uma linha por novidade (para o Monitor). Uso: python monitor.py lote-pods.json ../producao/lote
"""
import json, shutil, subprocess, sys, time, urllib.parse
from pathlib import Path
import comfy
from pod import api

pods = {int(k): v for k, v in json.load(open(sys.argv[1])).items()}; raiz = Path(sys.argv[2]); raiz.mkdir(parents=True, exist_ok=True)
visto, feito = {}, set()
def diz(m): print(time.strftime("%H:%M ") + m, flush=True)
def view(pid, nome, sub=""):
    q = urllib.parse.urlencode({"filename": nome, "subfolder": sub, "type": "output"})
    return comfy.pedir(f"https://{pid}-8188.proxy.runpod.net/view?{q}", timeout=900)
while len(feito) < len(pods):
    if shutil.disk_usage(raiz).free < 1.5e9: diz("ATENÇÃO: menos de 1,5 GB livres no disco")
    pods = {int(k): v for k, v in json.load(open(sys.argv[1])).items()}   # permite trocar um pod interrompido
    for v, pid in pods.items():
        if v in feito: continue
        d = raiz / f"v{v}"; (d / "clipes").mkdir(parents=True, exist_ok=True)
        try: st = api("GET", f"/pods/{pid}").get("status")
        except Exception as e: st = "SUMIU"
        if st not in ("RUNNING", "PROVISIONING", "STARTING"):
            if visto.get(v) != "caiu": diz(f"v{v}: POD {st} ({pid}), interrompido ou parado"); visto[v] = "caiu"
            continue
        try: est = view(pid, f"estado-v{v}.txt").decode(errors="replace").strip()
        except Exception: est = "subindo/instalando"
        if est != visto.get(v): diz(f"v{v}: {est}"); visto[v] = est
        if est.startswith("ERRO"):
            try: (d / "erro.txt").write_bytes(view(pid, "erro.txt", f"v{v}"))
            except Exception: pass
            continue
        if not est.startswith("walt"): continue
        for nome in ("pecas.json", "trilha.wav", "relatorio.md"):
            if not (d / nome).exists() and not (nome == "trilha.wav" and (d / "trilha.flac").exists()):
                try: (d / nome).write_bytes(view(pid, nome, f"v{v}"))
                except Exception: continue
                if nome == "trilha.wav":   # FLAC sem perda: metade do espaço (o disco está quase cheio)
                    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(d / nome), str(d / "trilha.flac")])
                    if r.returncode == 0: (d / nome).unlink()
                    diz(f"v{v}: voz baixada")
        if not (d / "pecas.json").exists(): continue
        P = json.load(open(d / "pecas.json")); gen = [p["arquivo"] for p in P["pecas"] if p["tipo"] == "gen"]
        try: h = json.loads(comfy.pedir(f"https://{pid}-8188.proxy.runpod.net/history?max_items=200"))
        except Exception: continue
        for x in h.values():
            for o in x.get("outputs", {}).values():
                for f in o.get("videos", []) + o.get("images", []):
                    n = next((g for g in gen if f["filename"].startswith(g)), None)
                    if n and f["filename"].endswith(".mp4") and not (d / "clipes" / f"{n}.mp4").exists():
                        (d / "clipes" / f"{n}.mp4").write_bytes(view(pid, f["filename"], f.get("subfolder", "")))
                        diz(f"v{v}: baixado {n} ({len(list((d / 'clipes').glob('*.mp4')))}/{len(gen)})")
        if all((d / "clipes" / f"{g}.mp4").exists() for g in gen):
            api("DELETE", f"/pods/{pid}"); feito.add(v); diz(f"v{v}: PRONTO, pod apagado ({len(feito)}/{len(pods)})")
    time.sleep(45)
diz("LOTE COMPLETO")
