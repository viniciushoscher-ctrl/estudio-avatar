"""Lote da noite (vídeos 10–18): voz pronta no GitHub (Release walt-videoNN-audio, refações terminadas)
→ aqui, grátis: timbre igualado + blocos → sobe vNN-b.zip na própria Release → liga a 4090 Secure SÓ para o Walt
(MODO=walt, VOZ_ZIP). O monitor.py baixa os vídeos e apaga cada 4090. Trava de saldo: não liga pod sem dinheiro para ele.
Estado em noite.json (pode reiniciar). Uma linha por novidade. Uso: python noite.py
"""
import json, os, shutil, subprocess, sys, time, zipfile
from pathlib import Path
from pod import api, listar, chave

VIDS = list(range(10, 19))
REPO = "viniciushoscher-ctrl/estudio-avatar"
RAW = f"https://raw.githubusercontent.com/{REPO}"
AQUI = Path(__file__).parent; LOTE = AQUI.parent / "producao" / "lote"
IMG = "runpod/pytorch:2.2.0-cu1290-torch291-ubuntu2404"
BOOT = f"{RAW}/claude/walt-video9/runpod/boot.sh"
LIMITE, US_H, TETO = 8, 0.89, 2.20   # GPUs na conta; US$/h 4090 Secure; teto de gasto por vídeo (Vinicius)
POR_S = {"cheio": 15.5, "meio": 11.5}   # s de GPU por s de vídeo (832x480 medido; 512x576 ~74% dos pixels)
EST = AQUI / "noite.json"; st = json.load(open(EST)) if EST.exists() else {}
TOKEN = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n", capture_output=True, text=True).stdout
TOKEN = next((l[9:] for l in TOKEN.splitlines() if l.startswith("password=")), "")

def diz(m): print(time.strftime("%H:%M ") + m, flush=True)
def salva(): json.dump(st, open(EST, "w"), indent=1)
def curl(args, dados=None, timeout=600):
    r = subprocess.run(["curl", "-sS", "-L", "--max-time", str(timeout), "-H", f"Authorization: token {TOKEN}",
                        "-H", "Accept: application/vnd.github+json"] + args, input=dados, capture_output=True)
    return r.stdout
def gh(caminho):
    try: return json.loads(curl([f"https://api.github.com/repos/{REPO}{caminho}"]) or b"{}")
    except Exception: return {}
def saldo():
    import spot
    try: return float(spot.gql("query { myself { clientBalance } }")["myself"]["clientBalance"])
    except Exception: return None

def voz_pronta(v, runs):
    """Release publicada e nenhuma corrida do vídeo na fila/rodando (a refação dispara antes do pacote terminar)."""
    meus = [r for r in runs if r.get("display_title", "").split(" (")[0] == f"Walt áudio vídeo {v}"]
    if not meus or (not os.environ.get("SEM_ESPERAR") and any(r["status"] != "completed" for r in meus)): return None
    rel = gh(f"/releases/tags/walt-video{v}-audio")
    return rel if rel.get("id") else None

def preparar(v, rel):
    d = LOTE / f"v{v}"; tmp = d / "gh"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    a = next(x for x in rel["assets"] if x["name"] == f"walt-video{v}-audio.zip")
    (tmp / "a.zip").write_bytes(curl([a["browser_download_url"]], timeout=1800))
    z = zipfile.ZipFile(tmp / "a.zip"); (tmp / "hd").mkdir()
    for n in z.namelist():
        if n.startswith("linhas/fala-") and n.endswith(".wav"): (tmp / "hd" / Path(n).name).write_bytes(z.read(n))
    for n in ("relatorio.md", "manifest.json", "refazer.txt"):
        if n in z.namelist(): (d / n).write_bytes(z.read(n))
    rot = tmp / "roteiro.txt"; rot.write_bytes(curl([f"{RAW}/claude/project-thread-xbmxc5/walt/video{v}/roteiro.txt"]))
    py = sys.executable
    subprocess.run([py, str(AQUI / "igualar_falas.py"), str(tmp / "hd"), str(tmp / "hd-eq")], check=True, capture_output=True)
    subprocess.run([py, str(AQUI / "blocos2.py"), str(rot), str(tmp / "hd-eq"), str(tmp / "b"), str(v), "150"], check=True, capture_output=True)
    for n in ("trilha.wav", "pecas.json"): shutil.copy(tmp / "b" / n, d / n)
    shutil.make_archive(str(d / f"v{v}-voz-hd-eq"), "zip", tmp, "hd-eq")
    bz = d / f"v{v}-b.zip"
    with zipfile.ZipFile(bz, "w", zipfile.ZIP_DEFLATED) as zz:   # só o que o pod usa: blocos + peças
        zz.write(tmp / "b" / "pecas.json", "b/pecas.json")
        for w in sorted((tmp / "b" / "blocos").glob("*.wav")): zz.write(w, f"b/blocos/{w.name}")
    for x in rel["assets"]:   # sobe na Release (troca se já existir)
        if x["name"] == bz.name: curl(["-X", "DELETE", x["url"]])
    up = rel["upload_url"].split("{")[0] + f"?name={bz.name}"
    r = json.loads(curl(["-X", "POST", "-H", "Content-Type: application/zip", "--data-binary", f"@{bz}", up], timeout=3600) or b"{}")
    if not r.get("browser_download_url"): raise RuntimeError(f"upload falhou: {str(r)[:200]}")
    P = json.load(open(d / "pecas.json")); G = [p for p in P["pecas"] if p["tipo"] == "gen"]; gen_s = sum(p["fim"] - p["ini"] for p in G)
    gpu_s = sum((p["fim"] - p["ini"]) * POR_S[p["formato"]] for p in G) + 8 * 60   # + instalação e carga do modelo
    shutil.rmtree(tmp, ignore_errors=True)
    return r["browser_download_url"], round(gpu_s / 3600 * US_H, 2), gen_s

def ligar(v):
    corpo = {"name": f"walt-v{v}", "image": IMG, "cloud": "SECURE", "disk": 90, "ports": ["8188/http"],
             "gpu": {"id": "NVIDIA GeForce RTX 4090", "count": 1, "minCudaVersion": "13.0", "minRamPerGpu": 48, "minVcpuCountPerGpu": 16},  # LongCat reserva ~32 GB de RAM do host: com 31 GB a 4090 ficou 65% mais lenta
             "args": json.dumps({"entrypoint": ["/bin/bash", "-c"], "cmd": [f"curl -fsSL {BOOT} | bash -s {v}"]}),
             "env": {"OCIOSO_MIN": "15", "MODO": "walt", "VOZ_ZIP": st[str(v)]["zip"], **({"PULAR": st[str(v)]["pular"]} if st[str(v)].get("pular") else {})}}
    p = api("POST", "/pods", corpo)
    lp = AQUI / "lote-pods.json"; L = json.load(open(lp)) if lp.exists() else {}
    L[str(v)] = p["id"]; json.dump(L, open(lp, "w"), indent=1)
    return p["id"]

if not TOKEN: sys.exit("sem token do GitHub")
diz(f"noite: vídeos {VIDS[0]}–{VIDS[-1]}, saldo US${saldo()}")
while True:
    runs = gh("/actions/runs?per_page=100&created=%3E%3D2026-12-03").get("workflow_runs", [])
    for v in VIDS:
        e = st.setdefault(str(v), {"fase": "voz no GitHub"})
        if e["fase"] == "voz no GitHub":
            rel = voz_pronta(v, runs)
            if rel:
                try:
                    e["zip"], e["custo"], e["gen_s"] = preparar(v, rel); e["fase"] = "voz pronta"; salva()
                    diz(f"v{v}: voz pronta ({e['gen_s']:.0f} s de Walt, ~US${e['custo']})")
                except Exception as ex:
                    diz(f"v{v}: ERRO ao preparar a voz: {str(ex)[:200]}")
    # liga as 4090 (no máximo LIMITE ao mesmo tempo; só se o saldo cobre este e os que já estão rodando)
    for v in VIDS:
        e = st[str(v)]
        if e["fase"] != "voz pronta": continue
        if e["custo"] > TETO - 0.10:
            if not e.get("aviso_teto"): diz(f"v{v}: estimativa US${e['custo']} passa do teto US${TETO}; NÃO liguei"); e["aviso_teto"] = 1; salva()
            continue
        ativos = len(listar()); s = saldo()
        rodando = sum(max(0.0, st[k]["custo"] - (time.time() - st[k]["t0"]) / 3600 * US_H) for k in st if st[k]["fase"] == "walt na 4090")  # o que ainda vão gastar
        if ativos >= LIMITE: break
        if s is None or s - rodando < e["custo"] + 0.3:
            if not e.get("aviso"): diz(f"v{v}: SALDO insuficiente (US${s}, comprometido ~US${rodando:.2f}); não liguei"); e["aviso"] = 1; salva()
            continue
        try:
            e["pod"] = ligar(v); e["fase"] = "walt na 4090"; e["t0"] = time.time(); salva()
            diz(f"v{v}: 4090 do Walt ligada {e['pod']} (saldo US${s:.2f})")
        except Exception as ex:
            if e.get("erro_pod") != str(ex)[:60]: diz(f"v{v}: sem 4090 agora ({str(ex)[:100]})"); e["erro_pod"] = str(ex)[:60]
    # trava durante: 4090 que chega ao teto é apagada (o monitor já baixou o que ficou pronto)
    vivos = {p["id"] for p in listar()}
    for v in VIDS:
        e = st[str(v)]
        if e["fase"] == "walt na 4090" and e.get("pod") in vivos and (time.time() - e["t0"]) / 3600 * US_H >= TETO:
            api("DELETE", f"/pods/{e['pod']}"); e["fase"] = "parado no teto"; salva(); diz(f"v{v}: chegou a US${TETO}: pod APAGADO")
    if all(st[str(v)]["fase"] in ("walt na 4090", "parado no teto") for v in VIDS) and not (vivos & {st[str(v)].get("pod") for v in VIDS}):
        diz("todas as 4090 terminaram; fim da noite"); break
    time.sleep(240)
