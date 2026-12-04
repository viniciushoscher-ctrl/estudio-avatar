"""Pod do Lincoln na RunPod (roda no PC do Vinicius; a chave fica só na variável RUNPOD_API_KEY do Windows, nunca na tela).
Também roda no container do Claude (só pela REST v2; a chave vai só no ambiente do processo, nunca em arquivo).
A conta é dividida com o canal do Walt: este script SÓ mexe no pod com nome "lincoln-" que ele mesmo criou (lincoln-pod.json).

  python pod_lincoln.py saldo              -> saldo da conta e preço atual da 4090 Secure
  python pod_lincoln.py criar --sim        -> cria 1 pod RTX 4090 SECURE (RAM>=62, se não houver RAM>=48; 16 vCPU; CUDA 13; disco 100 GB)
  python pod_lincoln.py estado             -> estado do NOSSO pod (API + status do boot na porta 8000)
  python pod_lincoln.py apagar             -> apaga o NOSSO pod, confere que sumiu e mostra o gasto real (cobrança do pod)
  python pod_lincoln.py gasto              -> gasto real do NOSSO pod pela cobrança da RunPod (billing/pods)
"""
import json, os, sys, time, urllib.error, urllib.request
from pathlib import Path

try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
SHA = os.environ.get("BOOT_SHA", "7e977c06d5e5fa889723fde1386ca0ddaa0ea11e")          # commit fixo do boot (nada de cache do raw.githubusercontent)
BOOT = f"https://raw.githubusercontent.com/viniciushoscher-ctrl/estudio-avatar/{SHA}/runpod/lincoln/boot_ltx.sh"
IMG = "runpod/pytorch:2.2.0-cu1290-torch291-ubuntu2404"
GPU = "NVIDIA GeForce RTX 4090"
EST = Path(__file__).with_name("lincoln-pod.json")


def chave():
    k = os.environ.get("RUNPOD_API_KEY")
    if not k and os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as r: k = winreg.QueryValueEx(r, "RUNPOD_API_KEY")[0]
        except OSError: pass
    if not k: sys.exit("Falta a RUNPOD_API_KEY nas variáveis de usuário do Windows.")
    return k


def _abre(req, tent=5):
    for t in range(tent):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                txt = r.read().decode(); return json.loads(txt) if txt else {}
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")
            if e.code == 429 or e.code >= 500: time.sleep(5 * (t + 1)); continue
            raise RuntimeError(f"{e.code}: {txt[:300]}")
        except urllib.error.URLError: time.sleep(5 * (t + 1))
    raise RuntimeError("muitas tentativas")


def api(metodo, caminho, corpo=None):
    return _abre(urllib.request.Request("https://api.runpod.io/v2" + caminho, method=metodo,
                 data=json.dumps(corpo).encode() if corpo is not None else None,
                 headers={"Authorization": f"Bearer {chave()}", "Content-Type": "application/json"}))


def gql(q):
    r = _abre(urllib.request.Request("https://api.runpod.io/graphql", data=json.dumps({"query": q}).encode(),
              headers={"Authorization": f"Bearer {chave()}", "Content-Type": "application/json"}))
    if r.get("errors"): raise RuntimeError(str(r["errors"])[:300])
    return r["data"]


def saldo():
    try: return float(gql("query { myself { clientBalance } }")["myself"]["clientBalance"])
    except Exception: return None   # chave restrita (só REST): o gasto real vem da cobrança por pod (gasto_real)


def gasto_real(pid, desde):
    """Soma da cobrança da RunPod para ESTE pod (GPU + disco), hora a hora. Pode atrasar alguns minutos."""
    fmt = "%Y-%m-%dT%H:00:00Z"
    ini = time.strftime(fmt, time.gmtime(desde - 3600)); fim = time.strftime(fmt, time.gmtime(time.time() + 7200))
    r = api("GET", f"/billing/pods?bucketSize=hour&startTime={ini}&endTime={fim}&grouping=podId")
    regs = [x for x in r.get("records", []) if x.get("podId") == pid]
    return round(sum(x.get("totalAmount", 0) for x in regs), 4), round(sum(x.get("timeBilledMs", 0) for x in regs) / 3.6e6, 3)


def preco():
    try:   # preço é público: sem chave
        r = _abre(urllib.request.Request("https://api.runpod.io/graphql", headers={"Content-Type": "application/json"},
                  data=json.dumps({"query": 'query { gpuTypes(input: {id: "%s"}) { securePrice } }' % GPU}).encode()))
        return r["data"]["gpuTypes"][0]["securePrice"]
    except Exception: return None


def nosso():
    if not EST.exists(): return None
    return json.loads(EST.read_text(encoding="utf-8"))


def criar():
    if "--sim" not in sys.argv: sys.exit("Só crio com --sim (o Vinicius autorizou).")
    if "COLOCAR" in SHA: sys.exit("BOOT_SHA não definido.")
    e = nosso()
    if e and not e.get("apagado"): sys.exit(f"Já existe um pod do Lincoln ({e['id']}). Apague antes.")
    s0 = saldo()
    for ram in (62, 48):
        corpo = {"name": f"lincoln-grwm-{time.strftime('%m%d-%H%M')}", "image": IMG, "cloud": "SECURE", "disk": 100,
                 "ports": ["8188/http", "8000/http"],
                 "gpu": {"id": GPU, "count": 1, "minCudaVersion": "13.0", "minRamPerGpu": ram, "minVcpuCountPerGpu": 16},
                 "args": json.dumps({"entrypoint": ["/bin/bash", "-c"],
                                     "cmd": [f"curl -fsSL {BOOT} -o /boot_ltx.sh && bash /boot_ltx.sh"]}),
                 "env": {"OCIOSO_MIN": "15", "ARMAR_MAX_MIN": "75", "MAX_MIN": os.environ.get("MAX_MIN", "240"), "SAGE": "1"}}
        try: p = api("POST", "/pods", corpo)
        except RuntimeError as ex: print(f"sem 4090 Secure com RAM>={ram}: {str(ex)[:150]}"); continue
        custo = p.get("cost") or p.get("costPerHr")
        ok, motivo = conferir(p["id"], ram)
        if not ok:
            api("DELETE", f"/pods/{p['id']}"); print(f"APAGADO NA HORA {p['id']}: {motivo}"); continue
        EST.write_text(json.dumps({"id": p["id"], "nome": corpo["name"], "ram_min": ram, "custo_h": custo,
                                   "saldo_inicial": s0, "criado": time.time()}, indent=1), encoding="utf-8")
        print(f"CRIADO {p['id']} {corpo['name']} US${custo}/h RAM>={ram} saldo inicial US${s0}")
        print(f"status: https://{p['id']}-8000.proxy.runpod.net/estado.txt")
        return
    sys.exit("Nenhuma 4090 Secure disponível agora. Nada foi criado.")


def conferir(pid, ram_min):
    """Depois de criar: o pod tem mesmo SECURE, 4090, disco >= 100, RAM >= 48 e vCPU >= 16? Campo ausente = aviso (o boot confere de novo)."""
    p = api("GET", f"/pods/{pid}"); txt = json.dumps(p)
    print("pod criado (campos da API):", {k: p.get(k) for k in ("name", "cloud", "cloudType", "costPerHr", "cost", "containerDiskInGb",
          "disk", "memoryInGb", "vcpuCount", "image", "imageName")}, (p.get("gpu") or {}).get("id"), (p.get("machine") or {}).get("gpuTypeId"))
    if "4090" not in txt: return False, "não é 4090"
    if "COMMUNITY" in txt.upper() and "SECURE" not in txt.upper(): return False, "não é SECURE"
    for campo, minimo in (("containerDiskInGb", 100), ("disk", 100), ("memoryInGb", 48), ("vcpuCount", 16)):
        v = p.get(campo)
        if isinstance(v, (int, float)) and v < minimo: return False, f"{campo}={v} < {minimo}"
        if v is None: print(f"aviso: a API não mostrou {campo}; o boot confere RAM/CPU/disco e apaga se faltar")
    return True, ""


def estado():
    e = nosso()
    if not e: sys.exit("nenhum pod do Lincoln registrado")
    try: p = api("GET", f"/pods/{e['id']}"); print(e["id"], p.get("name"), p.get("desiredStatus") or p.get("status"), f"US${p.get('costPerHr') or p.get('cost')}/h")
    except RuntimeError as ex: print(e["id"], "não encontrado na API:", str(ex)[:120])
    try:
        r = urllib.request.urlopen(urllib.request.Request(f"https://{e['id']}-8000.proxy.runpod.net/estado.txt",
                                   headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode()
        print("boot:", r.strip())
    except Exception as ex: print("boot: sem resposta", type(ex).__name__)


def apagar():
    e = nosso()
    if not e: sys.exit("nenhum pod do Lincoln registrado")
    pid = e["id"]
    try:
        p = api("GET", f"/pods/{pid}")
        if not str(p.get("name", "")).startswith("lincoln-"): sys.exit(f"{pid} não é um pod lincoln-: NÃO apago")
        api("DELETE", f"/pods/{pid}"); print("apagado:", pid)
    except RuntimeError as ex: print("já não existe (o vigia apagou?):", str(ex)[:120])
    time.sleep(10)
    try: api("GET", f"/pods/{pid}"); print("ATENÇÃO: o pod ainda aparece na API")
    except RuntimeError: print("conferido: o pod sumiu")
    time.sleep(50); g, h = gasto_real(pid, e["criado"])
    e.update(apagado=time.time(), gasto_real=g, horas=h); EST.write_text(json.dumps(e, indent=1), encoding="utf-8")
    print(f"gasto real deste pod: US${g} em {h} h cobradas (cobrança da RunPod; confira de novo com 'gasto' em ~10 min)")


if __name__ == "__main__":
    c = (sys.argv[1:] or ["saldo"])[0]
    if c == "saldo": print(f"saldo US${saldo()}; 4090 Secure US${preco()}/h")
    elif c == "gasto":
        e = nosso(); g, h = gasto_real(e["id"], e["criado"]); print(f"gasto real {e['id']}: US${g} em {h} h cobradas (fonte: cobrança da RunPod)")
    elif c == "criar": criar()
    elif c == "estado": estado()
    elif c == "apagar": apagar()
    else: print(__doc__)
