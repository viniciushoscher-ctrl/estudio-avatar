"""Walt de um vídeo (19 em diante) numa RTX 4090 alugada na RunPod, comandado de dentro do GitHub Actions.

Mesmo caminho do lote dos vídeos 10–18 (claude/walt-video9 runpod/noite.py + monitor.py), sem precisar do computador:
  1. voz pronta da Release walt-videoNN-audio → timbre igualado + blocos (igualar_falas.py, blocos2.py) → vNN-b.zip
     na mesma Release (se já existir, reaproveita);
  2. estimativa de custo; não liga se passar do TETO (US$ por vídeo);
  3. liga a 4090 (boot.sh MODO=walt VOZ_ZIP), acompanha o estado pelo proxy do ComfyUI e baixa cada bloco pronto;
  4. apaga o pod SEMPRE no fim (pronto, erro, teto, tempo esgotado ou falha deste script);
  5. publica pecas.json + trilha.flac + vNN-clipes.zip na Release walt-videoNN-walt e grava walt/videoNN/pecas.json.
Depois o workflow chama o walt-painel.yml, que chama o walt-montagem.yml (vídeo final 4K + legenda).

Uso: python lote_gh.py NN      (precisa de RUNPOD_API_KEY e GH_TOKEN; a chave nunca é impressa)
"""
import json, os, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path

V = sys.argv[1]
REPO = os.environ.get("GITHUB_REPOSITORY", "viniciushoscher-ctrl/estudio-avatar")
RAW9 = f"https://raw.githubusercontent.com/{REPO}/claude/walt-video9"
BOOT = f"https://raw.githubusercontent.com/{REPO}/claude/project-thread-t6i83m/walt/runpod/boot_encadeado.sh"   # blocos em sequência, do último quadro
IMG = "runpod/pytorch:2.2.0-cu1290-torch291-ubuntu2404"
TETO = float(os.environ.get("TETO", "2.40"))          # US$ por vídeo (o lote 10–18 usou 2,20)
POR_S = {"cheio": 15.5, "meio": 11.5}   # em sequência não muda o total de GPU (1 bloco por vez já era o caso na 4090)                  # s de GPU por s de vídeo na 4090 (medido no lote 10–18)
LIMITE_MIN = int(os.environ.get("LIMITE_MIN", "320"))  # tempo máximo de pod ligado
CHAVE = os.environ["RUNPOD_API_KEY"].strip()
GHT = os.environ["GH_TOKEN"]
RAIZ = Path(os.environ.get("RAIZ", "lote")) / f"v{V}"; RAIZ.mkdir(parents=True, exist_ok=True)
AQUI = Path(__file__).resolve().parent; REPO_DIR = AQUI.parent.parent


def diz(m): print(time.strftime("%H:%M:%S ") + m, flush=True)


def pedir(url, metodo="GET", corpo=None, cab=None, timeout=120, bruto=False):
    dados = corpo if isinstance(corpo, (bytes, type(None))) else json.dumps(corpo).encode()
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cab or {})
    for t in range(5):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                b = r.read()
                return b if bruto else (json.loads(b) if b else {})
        except urllib.error.HTTPError as e:
            if e.code in (429,) or e.code >= 500:
                time.sleep(5 * (t + 1)); continue
            raise RuntimeError(f"{metodo} {url.split('?')[0]}: {e.code} {e.read()[:300]!r}")
        except (urllib.error.URLError, TimeoutError) as e:
            time.sleep(5 * (t + 1)); err = e
    raise RuntimeError(f"{metodo} {url.split('?')[0]}: sem resposta")


def rp(metodo, caminho, corpo=None):
    return pedir("https://api.runpod.io/v2" + caminho, metodo, corpo,
                 {"Authorization": f"Bearer {CHAVE}", "Content-Type": "application/json"})


def gh(caminho, metodo="GET", corpo=None):
    return pedir(f"https://api.github.com/repos/{REPO}{caminho}", metodo, corpo,
                 {"Authorization": f"token {GHT}", "Accept": "application/vnd.github+json"})


def baixar(url, destino, timeout=1800):
    subprocess.run(["curl", "-fsSL", "--retry", "5", "--max-time", str(timeout), "-H", f"Authorization: token {GHT}",
                    "-H", "Accept: application/octet-stream", "-o", str(destino), url], check=True)


def subir(rel, arq):
    for a in rel["assets"]:
        if a["name"] == arq.name: gh(f"/releases/assets/{a['id']}", "DELETE")
    up = rel["upload_url"].split("{")[0] + "?name=" + urllib.parse.quote(arq.name)
    r = subprocess.run(["curl", "-fsS", "--retry", "3", "-X", "POST", "-H", f"Authorization: token {GHT}",
                        "-H", "Content-Type: application/octet-stream", "--data-binary", f"@{arq}", up],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def release(tag, titulo, notas):
    try: return gh(f"/releases/tags/{tag}")
    except RuntimeError:
        return gh("/releases", "POST", {"tag_name": tag, "name": titulo, "body": notas,
                                        "target_commitish": os.environ.get("GITHUB_SHA", "main")})


# 1. voz pronta → blocos
def preparar():
    rel = gh(f"/releases/tags/walt-video{V}-audio")
    if True:   # sempre refaz os blocos aqui (CPU, grátis): garante trilha.wav igual aos blocos
        a = next(x for x in rel["assets"] if x["name"] == f"walt-video{V}-audio.zip")
        tmp = RAIZ / "gh"; shutil.rmtree(tmp, ignore_errors=True); (tmp / "hd").mkdir(parents=True)
        baixar(a["url"], tmp / "a.zip")
        z = zipfile.ZipFile(tmp / "a.zip")
        for n in z.namelist():
            if n.startswith("linhas/fala-") and n.endswith(".wav"): (tmp / "hd" / Path(n).name).write_bytes(z.read(n))
        for f in ("igualar_falas.py", "blocos3.py"): shutil.copy(AQUI / f, tmp / f)
        rot = REPO_DIR / f"walt/video{V}/roteiro.txt"
        subprocess.run([sys.executable, str(tmp / "igualar_falas.py"), str(tmp / "hd"), str(tmp / "hd-eq")], check=True)
        subprocess.run([sys.executable, str(tmp / "blocos3.py"), str(rot), str(tmp / "hd-eq"), str(tmp / "b"), V, "150"], check=True)
        bz = RAIZ / f"v{V}-b.zip"
        with zipfile.ZipFile(bz, "w", zipfile.ZIP_DEFLATED) as zz:
            zz.write(tmp / "b" / "pecas.json", "b/pecas.json")
            zz.write(tmp / "b" / "trilha.wav", "b/trilha.wav")
            for w in sorted((tmp / "b" / "blocos").glob("*.wav")): zz.write(w, f"b/blocos/{w.name}")
        shutil.copy(tmp / "b" / "trilha.wav", RAIZ / "trilha.wav")
        b = {"browser_download_url": "file://" + str(bz.resolve())} if os.environ.get("SO_PREPARAR") else subir(rel, bz)
        shutil.rmtree(tmp, ignore_errors=True)
        diz(f"v{V}: blocos prontos e enviados ({bz.stat().st_size/1e6:.0f} MB)")
    url = b["browser_download_url"]
    bz = RAIZ / "b.zip"
    if url.startswith("file://"): shutil.copy(url[7:], bz)
    else: subprocess.run(["curl", "-fsSL", "-o", str(bz), url], check=True)
    P = json.loads(zipfile.ZipFile(bz).read("b/pecas.json"))
    G = [p for p in P["pecas"] if p["tipo"] == "gen"]
    gpu_s = sum((p["fim"] - p["ini"]) * POR_S[p["formato"]] for p in G) + 8 * 60
    return url, gpu_s, P


# 3. pod
def ligar(voz_zip):
    gpu = {"id": "NVIDIA GeForce RTX 4090", "count": 1, "minCudaVersion": "13.0", "minRamPerGpu": 64, "minVcpuCountPerGpu": 16}
    base = {"name": f"walt-v{V}", "image": IMG, "cloud": "SECURE", "disk": 100, "ports": ["8188/http"], "gpu": gpu,
            "args": json.dumps({"entrypoint": ["/bin/bash", "-c"], "cmd": [f"curl -fsSL {BOOT} | bash -s {V}"]}),
            "env": {"OCIOSO_MIN": "15", "MODO": "walt", "VOZ_ZIP": voz_zip}}   # mesmo corpo do noite.py (lote 10–18)
    ult = None
    for t in range(40):   # até ~40 min esperando uma 4090 livre
        for nuvem in ("SECURE", "COMMUNITY"):
            try:
                p = rp("POST", "/pods", dict(base, cloud=nuvem))
                if p.get("id"):
                    diz(f"v{V}: pod {p['id']} ligado ({nuvem}, US$ {p.get('cost', '?')}/h)")
                    return p["id"], float(p.get("cost") or p.get("costPerHr") or 0.89)
            except RuntimeError as e:
                if str(e)[:80] != ult: diz(f"v{V}: sem 4090 agora ({str(e)[:160]})"); ult = str(e)[:80]
        time.sleep(60)
    raise RuntimeError("nenhuma 4090 disponível em 40 min")


def view(pid, nome, sub=""):
    q = urllib.parse.urlencode({"filename": nome, "subfolder": sub, "type": "output"})
    return pedir(f"https://{pid}-8188.proxy.runpod.net/view?{q}", timeout=900, bruto=True)


def acompanhar(pid, custo_h, P):
    d = RAIZ / "saida"; (d / "clipes").mkdir(parents=True, exist_ok=True)
    gen = [p["arquivo"] for p in P["pecas"] if p["tipo"] == "gen"]
    t0, visto, ult_novo = time.time(), None, time.time()
    while True:
        gasto = (time.time() - t0) / 3600 * custo_h
        if gasto >= TETO: raise RuntimeError(f"chegou ao teto de US${TETO}")
        if time.time() - t0 > LIMITE_MIN * 60: raise RuntimeError("tempo máximo esgotado")
        if time.time() - ult_novo > 75 * 60: raise RuntimeError("75 min sem novidade")
        try: st = rp("GET", f"/pods/{pid}").get("status")
        except Exception: st = "?"
        if st in ("EXITED", "TERMINATED", "STOPPED"): raise RuntimeError(f"pod {st}")
        try: est = view(pid, f"estado-v{V}.txt").decode(errors="replace").strip()
        except Exception: est = "subindo/instalando"
        if est != visto: diz(f"v{V}: {est} (US$ {gasto:.2f} até agora)"); visto = est; ult_novo = time.time()
        if est.startswith("ERRO"):
            try: diz(view(pid, "erro.txt", f"v{V}").decode(errors="replace")[-3000:])
            except Exception: pass
            raise RuntimeError("erro no pod")
        if est.startswith("walt"):
            for nome in ("pecas.json",):
                if not (d / nome).exists():
                    try: (d / nome).write_bytes(view(pid, nome, f"v{V}"))
                    except Exception: pass
            try: h = json.loads(pedir(f"https://{pid}-8188.proxy.runpod.net/history?max_items=200", bruto=True))
            except Exception: h = {}
            for x in h.values():
                for o in x.get("outputs", {}).values():
                    for f in o.get("videos", []) + o.get("images", []) + o.get("gifs", []):
                        n = next((g for g in gen if f["filename"].startswith(g)), None)
                        if n and f["filename"].endswith(".mp4") and not (d / "clipes" / f"{n}.mp4").exists():
                            (d / "clipes" / f"{n}.mp4").write_bytes(view(pid, f["filename"], f.get("subfolder", "")))
                            ult_novo = time.time()
                            diz(f"v{V}: baixado {n} ({len(list((d / 'clipes').glob('*.mp4')))}/{len(gen)})")
            if (d / "pecas.json").exists() and all((d / "clipes" / f"{g}.mp4").exists() for g in gen):
                return d, (time.time() - t0) / 3600 * custo_h
        time.sleep(45)


def main():
    voz, gpu_s, P = preparar()
    est = gpu_s / 3600 * 0.89
    diz(f"v{V}: {sum(p['fim']-p['ini'] for p in P['pecas'] if p['tipo']=='gen'):.0f} s de Walt, estimativa US$ {est:.2f} (teto {TETO})")
    if os.environ.get("SO_PREPARAR"): return
    if est > TETO - 0.10: sys.exit(f"v{V}: estimativa passa do teto; NÃO liguei")
    try:
        saldo = float(pedir("https://api.runpod.io/graphql", "POST", {"query": "query { myself { clientBalance } }"},
                            {"Authorization": f"Bearer {CHAVE}", "Content-Type": "application/json"})["data"]["myself"]["clientBalance"])
        diz(f"v{V}: saldo da RunPod US$ {saldo:.2f}")
        if saldo < est + 0.5: sys.exit(f"v{V}: SALDO insuficiente (US$ {saldo:.2f}); NÃO liguei")
    except (KeyError, TypeError, RuntimeError) as e:
        diz(f"v{V}: não consegui ler o saldo ({str(e)[:120]}); sigo com o teto por vídeo")
    pid, custo_h = ligar(voz)
    try:
        d, gasto = acompanhar(pid, custo_h, P)
    finally:
        for t in range(5):
            try: rp("DELETE", f"/pods/{pid}"); diz(f"v{V}: pod {pid} APAGADO"); break
            except Exception as e: diz(f"v{V}: apagar pod falhou ({e}); tentando de novo"); time.sleep(10)
    diz(f"v{V}: Walt pronto, gasto ~US$ {gasto:.2f}")
    if not (d / "trilha.wav").exists(): shutil.copy(RAIZ / "trilha.wav", d / "trilha.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(d / "trilha.wav"), str(d / "trilha.flac")], check=True)
    cz = d / f"v{V}-clipes.zip"
    with zipfile.ZipFile(cz, "w", zipfile.ZIP_STORED) as zz:
        for c in sorted((d / "clipes").glob("*.mp4")): zz.write(c, c.name)
    rel = release(f"walt-video{V}-walt", f"Walt vídeo {V}: clipes do Walt (LongCat)", "Clipes LongCat, trilha e pecas.json (lote na RunPod pelo GitHub Actions).")
    for f in (d / "pecas.json", d / "trilha.flac", cz): subir(rel, f)
    shutil.copy(d / "pecas.json", REPO_DIR / f"walt/video{V}/pecas.json")
    diz(f"v{V}: Release walt-video{V}-walt publicada")


if __name__ == "__main__":
    main()
