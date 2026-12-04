"""Controle dos pods da RunPod pela API REST v2 (https://api.runpod.io/v2).

A chave vem da variável de ambiente RUNPOD_API_KEY (nunca escrita em arquivo).
Uso:
  python pod.py criar [nome] [gpu]   -> cria o pod (5090 Community por padrão), espera RUNNING e mostra SSH/URL
  python pod.py status [id]          -> lista os pods (ou um) com custo/h
  python pod.py ssh <id>             -> imprime o comando ssh direto
  python pod.py setup <id>           -> roda setup_pod.sh no pod (ComfyUI + LongCat 1.6)
  python pod.py apagar <id|todos>    -> apaga (para a cobrança)
"""
import json, os, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

API = "https://api.runpod.io/v2"
AQUI = Path(__file__).parent
CHAVE_SSH = Path.home() / ".ssh" / "id_ed25519"
IMAGEM = "runpod/pytorch:2.2.0-cu1290-torch291-ubuntu2404"
# Ordem de preferência: mais barata por segundo de vídeo primeiro (preços da get-capacity em 01/12/2026:
# 4090 Community US$0,34/h, 5090 Community 0,69, RTX 6000 Ada Community 0,74, L40S Community 0,79).
GPUS = [("NVIDIA GeForce RTX 4090", "COMMUNITY"), ("NVIDIA GeForce RTX 5090", "COMMUNITY"),
        ("NVIDIA RTX 6000 Ada Generation", "COMMUNITY"), ("NVIDIA L40S", "COMMUNITY"),
        ("NVIDIA GeForce RTX 5090", "SECURE")]


def chave():
    k = os.environ.get("RUNPOD_API_KEY")
    if not k and os.name == "nt":  # setx grava no registro do usuário; pega dali se o processo é antigo
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as r:
                k = winreg.QueryValueEx(r, "RUNPOD_API_KEY")[0]
        except OSError:
            pass
    if not k:
        sys.exit("Falta a RUNPOD_API_KEY (setx RUNPOD_API_KEY \"...\" no PowerShell).")
    return k


def api(metodo, caminho, corpo=None):
    req = urllib.request.Request(API + caminho, method=metodo,
                                 data=json.dumps(corpo).encode() if corpo is not None else None,
                                 headers={"Authorization": f"Bearer {chave()}", "Content-Type": "application/json"})
    for tentativa in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                txt = r.read().decode()
                return json.loads(txt) if txt else {}
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")
            if e.code == 429 or e.code >= 500:
                time.sleep(int(e.headers.get("Retry-After") or 5 * (tentativa + 1))); continue
            raise RuntimeError(f"{metodo} {caminho} -> {e.code}: {txt[:500]}")
    raise RuntimeError(f"{metodo} {caminho}: muitas tentativas")


def chave_publica():
    if not CHAVE_SSH.exists():
        CHAVE_SSH.parent.mkdir(exist_ok=True)
        subprocess.run(["ssh-keygen", "-t", "ed25519", "-N", "", "-q", "-C", "avatares-runpod", "-f", str(CHAVE_SSH)],
                       check=True)
    return (CHAVE_SSH.with_suffix(".pub")).read_text().strip()


def resumo(p):
    ssh = (p.get("ssh") or {}).get("direct") or {}
    return (f"{p['id']}  {p.get('name')}  {p.get('status')}  {(p.get('gpu') or {}).get('id')}  "
            f"{p.get('cloud')}  US${p.get('cost')}/h  ssh={ssh.get('host')}:{ssh.get('port')}")


def criar(nome="walt-longcat", gpu=None):
    pub = chave_publica()
    opcoes = [(gpu, "COMMUNITY"), (gpu, "SECURE")] if gpu else GPUS
    for gid, nuvem in opcoes:
        corpo = {"name": nome, "image": IMAGEM, "gpu": {"id": gid, "count": 1, "minCudaVersion": "12.8"}, "cloud": nuvem, "disk": 90,
                 "ports": ["8188/http", "22/tcp"], "startSsh": True,
                 "env": {"PUBLIC_KEY": pub, "SSH_PUBLIC_KEY": pub}}
        try:
            p = api("POST", "/pods", corpo)
        except RuntimeError as e:
            print(f"sem vaga: {gid} {nuvem} ({str(e)[:160]})"); continue
        print("criado:", resumo(p))
        return esperar(p["id"])
    sys.exit("Nenhuma GPU disponível agora.")


def esperar(pid, limite=900):
    t = time.time()
    while time.time() - t < limite:
        p = api("GET", f"/pods/{pid}")
        if p.get("status") == "RUNNING" and ((p.get("ssh") or {}).get("direct") or {}).get("port"):
            print("pronto:", resumo(p)); print(f"ComfyUI: https://{pid}-8188.proxy.runpod.net")
            return p
        if p.get("status") in ("ERROR", "TERMINATED", "EXITED"):
            sys.exit(f"pod {pid} em {p.get('status')}")
        time.sleep(10)
    sys.exit(f"pod {pid} não ficou pronto em {limite}s (continua cobrando: apague com pod.py apagar {pid})")


def ssh_args(pid):
    d = api("GET", f"/pods/{pid}")["ssh"]["direct"]
    return ["ssh", "-i", str(CHAVE_SSH), "-o", "StrictHostKeyChecking=no", "-o", "ServerAliveInterval=30",
            "-p", str(d["port"]), f"{d['username']}@{d['host']}"]


def setup(pid):
    with open(AQUI / "setup_pod.sh", "rb") as f:
        subprocess.run(ssh_args(pid) + ["bash -s"], stdin=f, check=True)
    preparar_ui(pid)


EXEMPLO = ("https://raw.githubusercontent.com/PedroMarinhoDev/ComfyUI-LongCat-Avatar/main/"
           "example_workflows/longcat_avatar_video.json")


def preparar_ui(pid):
    """Sobe a foto e o áudio de teste do Walt e salva o workflow 'Walt - LongCat 1.6' na lista de workflows do ComfyUI."""
    import comfy
    base = f"https://{pid}-8188.proxy.runpod.net"
    repo = AQUI.parent / "estudio-avatar"
    img = comfy.enviar(base, repo / "avatares" / "walt-rosto.png")
    aud = comfy.enviar(base, AQUI / "teste" / "walt-teste.wav")
    wf = json.loads(comfy.pedir(EXEMPLO))
    prompt = (repo / "avatares" / "walt-prompt.txt").read_text(encoding="utf-8").strip()
    for n in wf["nodes"]:
        v = n.get("widgets_values")
        if n["type"] == "LongCatAvatarModelLoader": v[0] = comfy.MODELO
        elif n["type"] == "CLIPLoader": v[0] = "umt5_xxl_fp16.safetensors"
        elif n["type"] == "CLIPTextEncode": v[0] = prompt
        elif n["type"] == "LoadImage": v[0] = img
        elif n["type"] == "LoadAudio": v[0] = aud
        elif n["type"] == "LongCatAvatarVideo": v[4], v[5] = 1280, 720
        elif n["type"] == "SaveVideo": v[0] = "walt/teste"
    nome = urllib.request.quote("workflows/Walt - LongCat 1.6.json", safe="")
    comfy.pedir(f"{base}/userdata/{nome}?overwrite=true", json.dumps(wf).encode(), {"Content-Type": "application/json"})
    print(f"workflow 'Walt - LongCat 1.6' salvo. Abra {base} → Workflows.")


def listar():
    r = api("GET", "/pods")
    return r if isinstance(r, list) else r.get("pods") or r.get("data") or []


def apagar(alvo):
    # A conta é dividida com outros agentes (ex.: máquinas "lincoln-"): "todos" = só as do Walt (nome começa com "walt").
    ids = [p["id"] for p in listar() if str(p.get("name", "")).startswith("walt")] if alvo == "todos" else [alvo]
    for pid in ids:
        api("DELETE", f"/pods/{pid}"); print("apagado:", pid)
    if not ids: print("nenhum pod")


if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    if a[0] == "criar": criar(*a[1:3])
    elif a[0] == "status":
        if len(a) > 1: print(resumo(api("GET", f"/pods/{a[1]}")))
        else:
            ps = listar(); [print(resumo(p)) for p in ps]; print(f"{len(ps)} pod(s)")
    elif a[0] == "ssh": print(" ".join(ssh_args(a[1])))
    elif a[0] == "setup": setup(a[1])
    elif a[0] == "ui": preparar_ui(a[1])
    elif a[0] == "apagar": apagar(a[1])
    else: print(__doc__)
