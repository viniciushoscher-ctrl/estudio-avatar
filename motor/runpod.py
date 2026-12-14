"""Cliente da GPU alugada na RunPod (roda no GitHub Actions). Liga ou reaproveita o pod "kaien-gpu",
manda um trabalho para gpu/runpod_servidor.py e traz o resultado.

    python motor/runpod.py rodar --id ID --entrada pasta --saida pasta
    python motor/runpod.py apagar          # apaga todo pod cujo nome começa com kaien-

Precisa de RUNPOD_API_KEY no ambiente (secret do repositório). A chave nunca é impressa.
O pod se apaga sozinho depois de 25 min sem trabalho e sempre depois de MAX_HORAS.
"""
import argparse
import base64
import io
import json
import os
import sys
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.runpod.io/v2"
NOME = os.environ.get("RUNPOD_NOME", "kaien-gpu")
IMAGEM = "runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04"
GPUS = ["NVIDIA GeForce RTX 4090"]  # pedido do Vinicius: RTX 4090 em Secure Cloud
PRECO_MAX = float(os.environ.get("RUNPOD_PRECO_MAX", "0.89"))  # pedido do Vinicius: só 4090 até US$0,89/h
CHAVE = os.environ.get("RUNPOD_API_KEY", "").strip()


def api(metodo, caminho, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(API + caminho, data=dados, method=metodo, headers={
        "Authorization": f"Bearer {CHAVE}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode() or "{}"
            return r.status, json.loads(txt)
    except urllib.error.HTTPError as e:
        return e.code, {"erro": e.read().decode(errors="ignore")[:500]}


def pods():
    cod, r = api("GET", "/pods")
    lista = r if isinstance(r, list) else r.get("data") or r.get("pods") or []
    if cod != 200:
        print(f"[runpod] listar pods: {cod} {r}", flush=True)
    return [p for p in lista if str(p.get("name", "")).startswith("kaien-")]


def criar():
    servidor = base64.b64encode((Path(__file__).parent.parent / "gpu/runpod_servidor.py").read_bytes()).decode()
    # forma JSON: a API v2 divide um "args" de texto em palavras sem respeitar aspas (o bash -c '...' quebrava)
    args = json.dumps({"entrypoint": ["/bin/bash", "-c"],
                       "cmd": [f"echo {servidor} | base64 -d > /servidor.py && exec python3 /servidor.py"]})
    espera = float(os.environ.get("RUNPOD_ESPERA_MIN", "120")) * 60
    inicio = time.time()
    tentativa = 0
    while True:
        tentativa += 1
        ram = 62  # sempre 62 GB de RAM (pedido do Vinicius: todas as especificações)
        pid = _criar_uma(args, ram)
        if pid:
            return pid
        if time.time() - inicio > espera:
            sys.exit("[runpod] nenhuma RTX 4090 Secure disponível no tempo de espera")
        print(f"[runpod] sem RTX 4090 Secure (tentativa {tentativa}, RAM {ram} GB): nova tentativa em 3 min", flush=True)
        time.sleep(180)


def _criar_uma(args, ram):
    for gpu in GPUS:
        corpo = {"name": NOME, "image": IMAGEM, "gpu": {"id": gpu, "count": 1, "minRamPerGpu": ram}, "cloud": "SECURE",
                 "disk": 120, "ports": ["8000/http"], "args": args,
                 "env": {"RUNPOD_CHAVE": CHAVE, "OCIOSO_MIN": "20", "MODELO": os.environ.get("RUNPOD_MODELO", "ltx"),
                         "MAX_HORAS": os.environ.get("RUNPOD_MAX_HORAS", "2")}}
        cod, r = api("POST", "/pods", corpo)
        if cod in (200, 201) and r.get("id"):
            preco = r.get("costPerHr") or r.get("cost") or r.get("adjustedCostPerHr")
            print(f"[runpod] pod {r['id']} criado com {gpu} (US$ {preco or '?'}/h)", flush=True)
            if preco is not None and float(preco) > PRECO_MAX:
                apagar(r["id"])
                sys.exit(f"[runpod] RTX 4090 a US$ {preco}/h passa do máximo US$ {PRECO_MAX}/h: pod apagado, tente mais tarde")
            return r["id"]
        print(f"[runpod] {gpu}: {cod} {str(r)[:300]}", flush=True)
    return None


def apagar(pid):
    cod, r = api("DELETE", f"/pods/{pid}")
    if cod not in (200, 202, 204):
        cod, r = api("POST", f"/pods/{pid}/action", {"action": "terminate"})
    print(f"[runpod] apagar {pid}: {cod}", flush=True)


def url(pid, caminho):
    return f"https://{pid}-8000.proxy.runpod.net/{caminho}"


def http(pid, caminho, metodo="GET", dados=None, tempo=90):
    req = urllib.request.Request(url(pid, caminho), data=dados, method=metodo)
    with urllib.request.urlopen(req, timeout=tempo) as r:
        return r.read()


def ping(pid):
    try:
        return json.loads(http(pid, "ping", tempo=30))
    except Exception:  # noqa: BLE001
        return None


def rodar(tid, entrada, saida, limite_h):
    if not CHAVE:
        sys.exit("[runpod] falta o secret RUNPOD_API_KEY")
    vivos = [p for p in pods() if p.get("name") == NOME and str(p.get("status", "")).upper() not in ("TERMINATED", "EXITED", "STOPPED")]
    novo = not vivos
    pid = vivos[0]["id"] if vivos else criar()
    if not novo:
        print(f"[runpod] reaproveitando pod {pid}", flush=True)
    t = time.time()
    while ping(pid) is None:
        if time.time() - t > 15 * 60:
            if novo:
                apagar(pid)
            sys.exit("[runpod] o pod não respondeu em 15 min")
        if int(time.time() - t) % 120 < 20:
            cod, info = api("GET", f"/pods/{pid}")
            print(f"[runpod] aguardando pod: {cod} " + json.dumps({k: info.get(k) for k in info if any(x in k.lower() for x in ("status", "message", "uptime", "image", "error", "args", "runtime"))})[:600], flush=True)
        time.sleep(20)
    print(f"[runpod] pod respondendo ({time.time() - t:.0f}s)", flush=True)

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for f in Path(entrada).iterdir():
            tar.add(f, arcname=f.name)
    http(pid, f"trabalho/{tid}", "PUT", buf.getvalue(), tempo=95)
    print(f"[runpod] trabalho {tid} enviado ({len(buf.getvalue()) / 1e6:.1f} MB)", flush=True)

    t, ultimo = time.time(), ""
    while True:
        time.sleep(60)
        e = ping(pid)
        if e is None:
            print("[runpod] sem resposta agora (proxy pode cair alguns minutos)", flush=True)
            if time.time() - t > limite_h * 3600:
                sys.exit("[runpod] passou do tempo e o pod não responde")
            continue
        if e["preparo"] != "pronto":
            msg = f"preparo: {e['preparo']} | {e.get('preparo_log', '')[-160:]!r}"
            if e["preparo"].startswith("erro"):
                print(msg, flush=True)
                apagar(pid)
                sys.exit("[runpod] preparo falhou")
        elif tid in e["feitos"]:
            print(f"[runpod] terminou: {e['feitos'][tid]}", flush=True)
            break
        else:
            msg = f"fila {e['fila']} rodando {e['rodando']}"
            try:
                fim = http(pid, f"log/{tid}").decode(errors="ignore").strip().splitlines()
                msg += f" | {fim[-1] if fim else ''}"
            except Exception:  # noqa: BLE001
                pass
        if msg != ultimo:
            print(f"[runpod] {(time.time() - t) / 60:.0f} min: {msg}", flush=True)
            ultimo = msg
        if time.time() - t > limite_h * 3600:
            sys.exit("[runpod] passou do tempo limite do trabalho")

    print(http(pid, f"log/{tid}").decode(errors="ignore")[-3000:], flush=True)
    partes = json.loads(http(pid, f"saida/{tid}/lista"))
    dados = b"".join(http(pid, f"saida/{tid}/{p}", tempo=95) for p in partes)
    Path(saida).mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(dados), mode="r:gz") as tar:
        tar.extractall(saida, filter="data")
    print(f"[runpod] resultado em {saida} ({len(dados) / 1e6:.1f} MB)", flush=True)
    if e["feitos"][tid]["codigo"] != 0:
        sys.exit("[runpod] o trabalho terminou com erro (ver log acima)")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("acao", choices=["rodar", "apagar", "ligar"])
    a.add_argument("--id")
    a.add_argument("--entrada")
    a.add_argument("--saida")
    a.add_argument("--limite-h", type=float, default=3.5)
    o = a.parse_args()
    if o.acao == "apagar":
        so = os.environ.get("RUNPOD_NOME")  # com RUNPOD_NOME: só esse pod; sem: todos os kaien-
        for p in pods():
            if not so or p.get("name") == so:
                apagar(p["id"])
    elif o.acao == "ligar":  # espera uma RTX 4090 Secure aparecer e cria o pod (sem rodar nada)
        if not CHAVE:
            sys.exit("[runpod] falta o secret RUNPOD_API_KEY")
        if not [p for p in pods() if p.get("name") == NOME and str(p.get("status", "")).upper() not in ("TERMINATED", "EXITED", "STOPPED")]:
            criar()
    else:
        rodar(o.id, o.entrada, o.saida, o.limite_h)
