"""Ensaio grátis do InfiniteTalk na CPU do GitHub Actions, antes de pagar GPU (workflow ensaio-it.yml).
Pega o que derrubou as duas máquinas de 04/12/2026: node que não importa, wav2vec2 sem hidden_states, input/enum errado.
1) nenhum custom node com IMPORT FAILED e todos os class_type do fila_it existem;
2) wav2vec2 DE VERDADE (pesos reais, áudio do v20): LoadAudio → Wav2VecModelLoader → MultiTalkWav2VecEmbeds roda até o fim;
3) o workflow inteiro (cheio e meio) passa na validação do ComfyUI (os outros pesos são arquivos vazios: só a validação conta).
Uso (ComfyUI já subindo em 127.0.0.1:8188, log em $W/comfy.log): python ensaio_it.py audio.wav
"""
import json, os, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import comfy, fila_it

B = "http://127.0.0.1:8188"; W = Path(os.environ["W"])


def get(u):
    return json.loads(urllib.request.urlopen(B + u, timeout=60).read())


def post(wf):
    req = urllib.request.Request(B + "/prompt", json.dumps({"prompt": wf, "client_id": uuid.uuid4().hex}).encode(),
                                 {"Content-Type": "application/json"})
    try: return json.loads(urllib.request.urlopen(req, timeout=60).read())
    except urllib.error.HTTPError as e: return {"http": e.code, **json.loads(e.read() or b"{}")}


def falha(msg):
    print("ENSAIO FALHOU:", msg, flush=True); sys.exit(1)


def main():
    aud_local = Path(sys.argv[1])
    for _ in range(180):   # ComfyUI subindo (os nodes do kijai demoram a importar)
        try: get("/system_stats"); break
        except Exception: time.sleep(2)
    else: falha("ComfyUI não subiu")
    log = (W / "comfy.log").read_text(errors="replace")
    ruins = [l for l in log.splitlines() if "IMPORT FAILED" in l or "Cannot import" in l]
    if ruins: falha("custom node não importou:\n" + "\n".join(ruins))
    info = get("/object_info")
    wf = fila_it.workflow("x.png", "x.wav", "p", 832, 480, 100, "x")
    faltam = sorted({n["class_type"] for n in wf.values()} - set(info))
    if faltam: falha(f"nodes inexistentes: {faltam}")
    print("1) nodes ok:", len(info), "classes", flush=True)

    from PIL import Image
    png = W / "ensaio.png"; Image.new("RGB", (832, 480), (90, 80, 70)).save(png)
    img = comfy.enviar(B, png); aud = comfy.enviar(B, aud_local)

    t = {"125": {"class_type": "LoadAudio", "inputs": {"audio": aud}},
         "300": {"class_type": "Wav2VecModelLoader", "inputs": {"model": "wav2vec2-chinese-base_fp16.safetensors",
                                                               "base_precision": "fp32", "load_device": "main_device"}},
         "194": {"class_type": "MultiTalkWav2VecEmbeds", "inputs": {**wf["194"]["inputs"], "wav2vec_model": ["300", 0],
                                                                   "audio_1": ["125", 0], "num_frames": 100}},
         "284": {"class_type": "LoadImage", "inputs": {"image": img}},
         "131": {"class_type": "VHS_VideoCombine", "inputs": {**wf["131"]["inputs"], "images": ["284", 0], "audio": ["194", 1],
                                                             "filename_prefix": "ensaio/wav2vec", "trim_to_audio": False}}}
    r = post(t)
    if "prompt_id" not in r: falha("wav2vec recusado: " + json.dumps(r)[:3000])
    pid = r["prompt_id"]
    for _ in range(600):
        h = get(f"/history/{pid}").get(pid)
        if h and h.get("status", {}).get("completed") is not None and h["status"].get("status_str") in ("success", "error"): break
        time.sleep(2)
    else: falha("wav2vec não terminou em 20 min")
    if h["status"]["status_str"] != "success":
        erro = [m[1] for m in h["status"].get("messages", []) if m[0] == "execution_error"]
        falha("wav2vec deu erro: " + json.dumps(erro)[:4000])
    print("2) wav2vec2 + MultiTalkWav2VecEmbeds rodaram (pesos reais, 4 s de áudio)", flush=True)

    for fmt, (w, hh) in fila_it.TAM.items():   # 3) validação do workflow inteiro
        r = post(fila_it.workflow(img, aud, "ensaio", w, hh, 100, f"ensaio/{fmt}"))
        if r.get("node_errors") or r.get("error") or "prompt_id" not in r: falha(f"workflow {fmt} recusado: " + json.dumps(r)[:4000])
        print(f"3) workflow {fmt} {w}x{hh} aceito pelo ComfyUI", flush=True)
    for u, d in (("/interrupt", b"{}"), ("/queue", b'{"clear": true}')):   # a execução dele cai nos pesos vazios: tanto faz
        try: urllib.request.urlopen(urllib.request.Request(B + u, d, {"Content-Type": "application/json"}), timeout=30)
        except Exception: pass
    print("ENSAIO OK", flush=True)


if __name__ == "__main__":
    main()
