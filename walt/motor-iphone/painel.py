"""Painel do iPhone (metade direita, 1920x2160) de um vídeo do Walter Harper Tips, vídeos 10 em diante.

Lê walt/videoNN/roteiro.txt (marcas [a:], [p:], [qr], [pausa:]), o horário de cada fala no pecas.json
(gerado pelo lote na GPU) e as telas de telas/comum.json + telas/vNN.json, e monta a linha do tempo de
eventos do palco.html. Depois renderiza com render.js (Playwright + ffmpeg), em partes paralelas.

Uso (na pasta walt/motor-iphone):
  python painel.py 10                              # só valida (tempos estimados se não houver pecas.json)
  python painel.py 10 --pecas caminho/pecas.json   # eventos com os tempos reais
  python painel.py 10 --pecas p.json --render      # gera painel-v10.mp4 (+ painel-v10.json com o início/fim)
  python painel.py 10 --teste 20                   # render curto de 20 s num trecho com interruptor
  python painel.py 10 --fotos 30,45                # fotos de conferência (segundos do vídeo)
Opções: --partes N (processos em paralelo, padrão 2), --saida arquivo.mp4, --de S --ate S (trecho).
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

M = Path(__file__).resolve().parent
W = M.parent

def carregar_telas(v):
    base = json.loads((M / "telas" / "comum.json").read_text(encoding="utf-8"))
    arq = M / "telas" / f"v{v}.json"
    extra = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    telas = dict(base["telas"]); telas.update(extra.get("telas", {}))
    for k, s in extra.get("remendos", {}).items():          # remendos: muda só algumas linhas de uma tela comum
        for g in telas[k].get("groups", []):
            for r in g.get("rows", []):
                if r.get("l") in s: r.update(s[r["l"]])
    return telas, extra

def rotulos(s):
    """Todos os rótulos (data-l) que existem numa tela."""
    out = []
    if s.get("tipo") == "home":
        out += [n for _, n in s.get("apps", []) + s.get("dock", [])]
    if s.get("tipo") == "lock":
        out += [n.get("l") or n["t"] for n in s.get("notifs", [])]
    if s.get("prof"): out.append("Walt Harper")
    if s.get("hero"): out.append(s["hero"]["t"])
    if s.get("navR"): out.append(s["navR"])
    for g in s.get("groups", []):
        if g.get("l"): out.append(g["l"])
        out += [r["l"] for r in g.get("rows", [])]
    out += re.findall(r'data-l="([^"]+)"', s.get("html", "") + s.get("over", ""))
    return [x.replace("&amp;", "&") for x in out]

def tempos(v, linhas, pecas):
    if pecas:
        P = json.loads(Path(pecas).read_text(encoding="utf-8"))
        F = {f["n"]: (f["ini"], f["fim"]) for f in P["frases"]}
        assert len(F) == len(linhas), f"pecas.json tem {len(F)} frases e o roteiro {len(linhas)} linhas"
        return F, P.get("duracao", max(f for _, f in F.values()))
    # estimativa (sem pecas.json): ~2,45 palavras/s, 0,45 s entre falas, mais as pausas
    F, t = {}, 0.0
    for i, l in enumerate(linhas):
        m = re.search(r"\[pausa:\s*([\d.]+)\]", l)
        t += (0.45 if i else 0.0) + (float(m.group(1)) if m else 0.0)
        txt = re.sub(r"\[[^\]]*\]", "", l).strip(); d = max(1.2, len(txt.split()) / 2.45)
        F[i + 1] = (round(t, 3), round(t + d, 3)); t += d
    return F, t

class Linha:
    def __init__(self, v, linhas, F, telas, extra):
        self.v, self.L, self.F, self.T, self.X = v, linhas, F, telas, extra
        self.EV, self.avisos = [], []
        self.R = {k: rotulos(s) for k, s in telas.items()}
        # pai de cada tela: pela linha com "go" ou pelo "de" da própria tela
        self.pai = {}
        for k, s in telas.items():
            for g in s.get("groups", []):
                for r in g.get("rows", []):
                    if r.get("go") in telas and r["go"] not in self.pai: self.pai[r["go"]] = (k, r["l"])
            for m in re.finditer(r'data-l="([^"]+)"[^>]*data-go="([^"]+)"', s.get("html", "")):
                self.pai.setdefault(m.group(2), (k, m.group(1)))
        self.pais = {k: [v] for k, v in self.pai.items()}
        for k, s in telas.items():
            if s.get("de"):
                de = s["de"]; lst = [tuple(x) for x in de] if isinstance(de[0], list) else [tuple(de)]
                self.pai[k] = lst[0]; self.pais[k] = lst
        # estado inicial dos interruptores / marcas
        self.on, self.ck, self.grupo = {}, {}, {}
        for k, s in telas.items():
            for gi, g in enumerate(s.get("groups", [])):
                for r in g.get("rows", []):
                    key = r.get("k") or f"{k}|{r['l']}"
                    if "tog" in r: self.on[key] = r["tog"]
                    if "ck" in r: self.ck[key] = r["ck"]; self.grupo.setdefault(f"{k}#{gi}", []).append(key)
        self.pilha, self.scr, self.card, self.scroll = [], None, None, {}

    def ev(self, t, op, **k): self.EV.append(dict(t=round(t, 3), op=op, **k))
    def aviso(self, n, msg): self.avisos.append(f"linha {n}: {msg}")
    def row(self, scr, l):
        for g in self.T[scr].get("groups", []):
            for r in g.get("rows", []):
                if r["l"] == l: return r
        return None
    def key(self, scr, l):
        r = self.row(scr, l); return (r or {}).get("k") or f"{scr}|{l}"
    def acha(self, l):
        """Tela visível que tem o rótulo l (a atual; senão, a de cima da pilha)."""
        if self.scr and l in self.R.get(self.scr, []): return self.scr
        return None

    # ---------- navegação ----------
    def mostra(self, t, s, top=True):
        self.ev(t, "show", s=s, top=1 if top else 0); self.scr = s; self.pilha = [s]; self.scroll[s] = 0
    def push(self, t, s):
        self.ev(t, "push", s=s, d=0.4); self.scr = s; self.pilha.append(s); self.scroll[s] = 0
    def pop_ate(self, t, s):
        while self.pilha and self.pilha[-1] != s: self.pilha.pop()
        self.ev(t, "pop", s=s, d=0.4); self.scr = s
    def rola(self, t, l, d=1.0):
        self.ev(t, "scroll", l=l, d=d); return t + d
    def vai(self, t, alvo, n, rapido=False, prof=0):
        """Navega até a tela 'alvo' a partir de t; devolve o instante em que ela está na tela."""
        s = self.T.get(alvo)
        if s is None: self.aviso(n, f"tela '{alvo}' não existe"); return t
        if s.get("alias"):                       # tela que é outra tela rolada até um ponto
            t = self.vai(t, s["alias"], n, rapido, prof)
            if s.get("rolar"): t = self.rola(t, s["rolar"], 1.0)
            return t
        if alvo == self.scr: return t
        if alvo in self.pilha: self.pop_ate(t, alvo); return t + 0.45
        if s.get("tipo") in ("home", "lock") or self.scr is None:
            self.mostra(t, alvo); return t + 0.1
        if s.get("abre") == "show":
            self.mostra(t, alvo); return t + 0.1
        pai = self.pai.get(alvo)
        for cand in self.pais.get(alvo, []):          # várias telas-mãe: a atual, senão uma que está na pilha
            if cand[0] == self.scr: pai = cand; break
            if cand[0] in self.pilha: pai = cand
        if pai and pai[0] != self.scr and prof < 4:
            if pai[0] in self.pilha: self.pop_ate(t, pai[0]); t += 0.5
            elif self.scr == "home" and pai[0] == "settings":
                self.ev(t, "tap", l="Settings", d=0.6); self.mostra(t + 0.3, "settings"); t += 0.5
            else: t = self.vai(t, pai[0], n, True, prof + 1) + 0.2
        if pai and pai[0] == self.scr:
            d = 0.8 if rapido else 1.4
            t = self.rola(t, pai[1], d)
            self.ev(t + 0.15, "tap", l=pai[1], d=0.6); self.push(t + 0.45, alvo); return t + 0.9
        if s.get("app") and "home" in self.T:      # app aberto pela tela inicial
            if self.scr != "home": self.mostra(t, "home"); t += 0.7
            if s["app"] in self.R["home"]: self.ev(t, "tap", l=s["app"], d=0.6); t += 0.3
            else: self.aviso(n, f"app '{s['app']}' não está na tela inicial")
            self.mostra(t, alvo); return t + 0.2
        self.push(t, alvo); return t + 0.45

    # ---------- ações ----------
    def a_hl(self, n, l, t0, t1):
        scr = self.acha(l)
        if not scr: self.aviso(n, f"hl '{l}' não está na tela '{self.scr}'"); return
        self.rola(t0, l, 0.8); self.ev(t0 + 0.5, "hl", l=l); self.ev(t1, "hl", l=None)
    def a_tog(self, n, l, v, t0, t1):
        scr = self.acha(l)
        if not scr: self.aviso(n, f"{'on' if v else 'off'} '{l}' não está na tela '{self.scr}'"); return
        k = self.key(scr, l)
        if k not in self.on: self.aviso(n, f"'{l}' em '{scr}' não tem interruptor (tog)"); return
        if self.on[k] == v: self.aviso(n, f"'{l}' já está {'ligado' if v else 'desligado'}")
        self.ev(t0, "scroll", l=l, d=1.0); self.ev(t0 + 0.4, "hl", l=l); self.ev(t0 + 0.6, "focus", l=l, d=0.8)
        self.ev(t0 + 1.6, "tap", l=l, tg=1, d=0.6); self.ev(t0 + 1.75, "tog", k=k, v=v, d=0.45); self.on[k] = v
        r = self.row(scr, l) or {}
        for j, outro in enumerate(r.get("junto", [])):     # interruptores que mudam junto (ex.: Share With App Developers)
            k2 = self.key(scr, outro); self.ev(t0 + 2.3 + 0.2 * j, "tog", k=k2, v=v, d=0.45); self.on[k2] = v
        for vk, val in (r.get("vk_on" if v else "vk_off") or {}).items(): self.ev(t0 + 1.8, "vk", k=vk, v=val)
        fim = max(t0 + 3.4, min(t1 - 0.6, t0 + 4.2))
        self.ev(fim, "focus", l=None, d=0.8); self.ev(max(t1, fim + 0.8), "hl", l=None)
    def a_check(self, n, l, t0, t1):
        scr = self.acha(l)
        if not scr: self.aviso(n, f"check '{l}' não está na tela '{self.scr}'"); return
        k = self.key(scr, l)
        grp = next((ks for g, ks in self.grupo.items() if k in ks), None)
        if grp is None: self.aviso(n, f"'{l}' em '{scr}' não tem marca (ck)"); return
        self.rola(t0, l, 0.8); self.ev(t0 + 0.6, "hl", l=l); self.ev(t0 + 0.9, "focus", l=l, d=0.7)
        self.ev(t0 + 1.7, "tap", l=l, d=0.6); self.ev(t0 + 1.85, "ck", k=k, off=[x for x in grp if x != k])
        for x in grp: self.ck[x] = 1 if x == k else 0
        r = self.row(scr, l) or {}
        for vk, val in (r.get("vk_on") or {}).items(): self.ev(t0 + 1.9, "vk", k=vk, v=val)
        if r.get("go"): self.push(t0 + 2.3, r["go"])
        fim = max(t0 + 3.2, min(t1 - 0.6, t0 + 4.0)); self.ev(fim, "focus", l=None, d=0.8); self.ev(max(t1, fim + 0.8), "hl", l=None)
    def a_tap(self, n, l, t0, t1):
        scr = self.acha(l)
        if not scr: self.aviso(n, f"tap '{l}' não está na tela '{self.scr}'"); return
        self.rola(t0, l, 0.8); self.ev(t0 + 0.5, "hl", l=l); self.ev(t0 + 1.3, "tap", l=l, d=0.6); self.ev(t0 + 1.5, "hl", l=None)
        r = self.row(scr, l) or {}
        if not r:
            m = re.search(r'data-l="' + re.escape(l) + r'"[^>]*data-go="([^"]+)"', self.T[scr].get("html", "") + self.T[scr].get("over", ""))
            if m: r = {"go": m.group(1)}
        acao = r.get("tapa") or (self.T[scr].get("tapa") or {}).get(l)
        if r.get("go"):
            if r["go"] in self.T and not self.T[r["go"]].get("alias") and r["go"] not in self.pilha: self.push(t0 + 1.6, r["go"])
            else: self.vai(t0 + 1.6, r["go"], n)
        elif acao: self.efeito(n, acao, t0 + 1.6, t1)
    def efeito(self, n, a, t, t1):
        """O que acontece depois de um toque: {alert:{t,m,b}} | {menu:[...]} | {go:tela} | {tog:[rótulo,v]} | {vk:{k:v}}"""
        if "alert" in a: self.ev(t, "alert", v=a["alert"]); self.fechar = ("alert", t1)
        if "menu" in a: self.ev(t, "menu", v=dict(items=a["menu"], x=a.get("x", 360), y=a.get("y", 900))); self.fechar = ("menu", t1)
        if "go" in a: self.vai(t, a["go"], n)
        if "vk" in a:
            for k, v in a["vk"].items(): self.ev(t + 0.2, "vk", k=k, v=v)
        if "pass" in a:
            nd = a.get("n", 6)
            for i in range(nd + 1): self.ev(t + 0.16 * i, "pass", v=dict(prompt=a["pass"], n=nd, f=i))
            self.ev(t + 1.4, "pass", v=None)
    def a_hold(self, n, l, t0, t1):
        scr = self.acha(l)
        if not scr: self.aviso(n, f"hold '{l}' não está na tela '{self.scr}'"); return
        s = self.T[scr]; itens = (s.get("menus") or {}).get(l) or ["Edit Home Screen", "Share App", "!Remove App"]
        self.ev(t0 + 0.3, "hl", l=l); self.ev(t0 + 0.6, "tap", l=l, d=1.2); self.ev(t0 + 1.4, "hl", l=None)
        self.ev(t0 + 1.4, "menu", v=dict(items=itens, x=200, y=640)); self.fechar = ("menu", t1)

    def gerar(self):
        F, L = self.F, self.L
        com_a = [i + 1 for i, l in enumerate(L) if "[a:" in l]
        self.ini, self.fim = F[com_a[0]][0] - 0.4, F[com_a[-1]][1] + 0.6
        cartoes = self.X.get("cartoes", {})
        self.fechar = None
        for n in range(1, len(L) + 1):
            l = L[n - 1]; ini, fim = F[n]; a0 = ini + 0.3; D = fim - ini
            tags = re.findall(r"\[(\w+):\s*([^\]]*)\]|\[(qr|quadro|end)\]", l)
            acoes = [(k, v.strip()) for k, v, s in tags if k == "a"]
            if self.fechar and (acoes or n > com_a[-1]):
                self.ev(ini, self.fechar[0], v=None); self.fechar = None
            # faixa de título
            for k, v, s in tags:
                if k == "p":
                    if "›" in v and "  " not in v: self.ev(ini - 0.3, "crumb", c=v.replace("&", "&amp;"))
                    else:
                        a, _, b = v.partition("  ")
                        self.ev(ini - 0.3, "pill", a=(f"<b>{a}</b> {b}" if b else a).replace(" & ", " &amp; "))
            # QR de ~7 s
            if any(s == "qr" for _, _, s in tags):
                self.ev(ini - 0.2, "card", c="qr"); self.ev(ini + 6.8, "card", c=None)
            if n < com_a[0]:
                continue
            if n == com_a[0] and not any(k in ("go", "home", "root", "lockdemo") or (k == "a" and v.split()[0] in ("go", "home", "root", "lockdemo")) for k, v in acoes):
                self.mostra(ini - 0.4, "settings")
            if n > com_a[-1]: continue
            t = a0
            for k, v in acoes:
                verbo, _, arg = v.partition(" "); arg = arg.strip()
                if verbo == "hl" and self.card and not self.acha(arg):
                    continue                             # destaque de algo do cartão aberto: o cartão fica
                if verbo not in ("card", "reveal", "stamp") and self.card:
                    self.ev(ini - 0.2, "card", c=None); self.card = None
                if verbo == "go": t = self.vai(t, arg, n)
                elif verbo == "root":
                    if "settings" in self.pilha: self.pop_ate(t, "settings"); self.ev(t + 0.5, "scroll", y=0, d=0.8); t += 1.3
                    else: self.mostra(t, "settings"); t += 0.3
                elif verbo == "back":
                    if len(self.pilha) > 1:
                        self.ev(t, "tap", x=110, y=216, d=0.6); self.pop_ate(t + 0.25, self.pilha[-2]); t += 0.8
                    else: self.aviso(n, "back sem tela anterior")
                elif verbo == "home": self.mostra(t - 0.1, "home"); t += 0.3
                elif verbo == "hl": self.a_hl(n, arg, t, fim + 0.15)
                elif verbo in ("on", "off"): self.a_tog(n, arg, 1 if verbo == "on" else 0, t, fim + 0.15)
                elif verbo == "check": self.a_check(n, arg, t, fim + 0.15)
                elif verbo == "tap": self.a_tap(n, arg, t, fim)
                elif verbo == "hold": self.a_hold(n, arg, t, fim)
                elif verbo == "card":
                    cid = arg
                    if cid not in cartoes and cid not in ("guide", "qr"): self.aviso(n, f"cartão '{cid}' não existe")
                    c = cartoes.get(cid, {})
                    self.ev(t - 0.5, "card", c=cid, r=0 if c.get("revelar") else None); self.card = cid
                elif verbo == "reveal":
                    m = re.match(r"(\d+)", arg); self.ev(t, "reveal", n=int(m.group(1)) if m else 99)
                elif verbo == "stamp": self.ev(t + 0.4, "stamp", v=arg)
                elif verbo in ("lockdemo", "unlock", "speakdemo"):
                    nome = f"{verbo}-{arg}" if arg else verbo
                    if nome in self.T:
                        if self.T[nome].get("tipo") in ("lock", "home"): self.mostra(t - 0.2, nome)
                        else: self.vai(t, nome, n)
                        for e in self.T[nome].get("eventos", []):       # eventos próprios da tela, relativos ao início da fala
                            e = dict(e); dt = e.pop("dt"); self.ev(t + dt, e.pop("op"), **e)
                    elif verbo == "lockdemo":                            # demonstração do vídeo 9: bloqueada + Central de Controle
                        volta = self.scr; self.mostra(t - 0.2, "lock")
                        self.ev(t + 1.6, "tap", x=1010, y=70, d=0.6); self.ev(t + 1.8, "cc", v=1, d=0.5)
                        self.ev(t + 4.2, "tap", x=223, y=547, d=0.6); self.ev(t + 4.35, "ccplane", v=1)
                        self.ev(fim, "cc", v=0, d=0.3); self.ev(fim + 0.3, "ccplane", v=0)
                        if volta: self.mostra(fim + 0.3, volta, top=False)
                    else: self.aviso(n, f"'{verbo} {arg}' precisa de uma tela '{nome}' em telas/v{self.v}.json")
                else: self.aviso(n, f"ação desconhecida '{v}'")
        if self.card: self.ev(self.fim, "card", c=None)
        self.EV.sort(key=lambda e: e["t"])
        return self.EV

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--pecas"); ap.add_argument("--render", action="store_true")
    ap.add_argument("--teste", type=float); ap.add_argument("--fotos"); ap.add_argument("--partes", type=int, default=2)
    ap.add_argument("--saida"); ap.add_argument("--de", type=float); ap.add_argument("--ate", type=float)
    ap.add_argument("--fps", type=int, default=30)
    o = ap.parse_args(); v = o.video
    pecas = o.pecas
    if not pecas:
        for c in (W / f"video{v}" / "pecas.json", W.parent.parent / "producao" / "lote" / f"v{v}" / "pecas.json"):
            if c.exists(): pecas = str(c); break
    linhas = [l for l in (W / f"video{v}" / "roteiro.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    F, dur = tempos(v, linhas, pecas)
    telas, extra = carregar_telas(v)
    G = Linha(v, linhas, F, telas, extra); ev = G.gerar()
    resumo_arq = W / f"video{v}" / "resumo.json"
    resumo = json.loads(resumo_arq.read_text(encoding="utf-8")) if resumo_arq.exists() else []
    cartoes = dict(extra.get("cartoes", {}))
    if "summary" not in cartoes:
        cartoes["summary"] = dict(tipo="lista", titulo="Let's go over it", revelar=1, itens=[[a, b] for a, b in resumo])
    # ícones que não existem
    for k, s in telas.items():
        for g in s.get("groups", []):
            for r in g.get("rows", []):
                ic = r.get("ic")
                if ic and not ic.startswith("L:") and not (M / "icones" / f"{ic}.png").exists() and not (M / "apps" / f"{ic}.png").exists() \
                        and ic not in DESENHADOS: G.avisos.append(f"tela {k}: ícone '{ic}' não existe")
    dados = dict(eventos=ev, telas=telas, cartoes=cartoes, resumo=resumo, fundo=extra.get("fundo"), card=extra.get("card"),
                 icones=sorted(p.stem for p in (M / "icones").glob("*.png")), apps=sorted(p.stem for p in (M / "apps").glob("*.png")),
                 palco_ini=round(G.ini, 3), palco_fim=round(G.fim, 3), tempos="pecas.json" if pecas else "estimados")
    arq = M / f"eventos-v{v}.json"; arq.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    print(f"v{v}: {len(ev)} eventos, palco {G.ini:.1f}–{G.fim:.1f} s ({(G.fim - G.ini) / 60:.1f} min), tempos {'do pecas.json' if pecas else 'ESTIMADOS'}")
    for a in G.avisos: print("  AVISO", a)
    if o.fotos:
        subprocess.run(["node", str(M / "foto.js"), str(arq), o.fotos, str(M / f"foto-v{v}")], check=True)
    if o.teste or o.render:
        if o.teste:
            de = o.de if o.de is not None else trecho_teste(ev, G.ini, o.teste)
            ate = de + o.teste
        else:
            de, ate = (o.de if o.de is not None else G.ini), (o.ate if o.ate is not None else G.fim)
        saida = Path(o.saida or (M / (f"teste-v{v}.mp4" if o.teste else f"painel-v{v}.mp4")))
        render(arq, de, ate, saida, o.partes, o.fps)
        (saida.with_suffix(".json")).write_text(json.dumps(dict(video=v, ini=de, fim=ate, fps=o.fps, tempos=dados["tempos"])), encoding="utf-8")
        print("pronto:", saida, f"(começa em {de:.2f} s do vídeo)")

DESENHADOS = {"person", "key", "card", "subs", "family", "findmy", "media", "siwa", "iphone", "recov", "facetime", "maps", "passwords",
              "shortcuts", "magnifier", "walletapp", "fitness", "actionbutton", "tv", "aisiri", "heartapp", "hearing", "captions",
              "icloudkey", "legacy", "sos2", "checkin", "voiceover", "zoom", "textsize", "motion_a", "readspeak", "audiodesc", "touch", "switchctl", "voicectl",
              "sidebutton", "guidedaccess", "a11yshortcut", "soundrec", "audiovisual", "subtitles", "keyboards_a", "watchmirror", "nearbydev", "hearingcc", "noloc"}

def trecho_teste(ev, ini, dur):
    """Começo de um trecho curto que tenha navegação e um interruptor mudando."""
    togs = [e["t"] for e in ev if e["op"] == "tog"]
    if togs: return max(ini, togs[0] - dur * 0.6)
    return ini

def render(arq, de, ate, saida, partes, fps):
    pts = [de + (ate - de) * i / partes for i in range(partes + 1)]
    nomes = [saida.with_name(f"{saida.stem}-p{i}.mp4") for i in range(partes)]
    ps = [subprocess.Popen(["node", str(M / "render.js"), str(arq), f"{pts[i]:.3f}", f"{pts[i + 1]:.3f}", str(fps), str(nomes[i])]) for i in range(partes)]
    for p in ps:
        if p.wait(): sys.exit("render falhou")
    lista = saida.with_name(saida.stem + "-lista.txt")
    lista.write_text("".join(f"file '{n.name}'\n" for n in nomes), encoding="utf-8")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(saida)], check=True, cwd=str(saida.parent))
    for n in nomes: n.unlink()
    lista.unlink()

if __name__ == "__main__":
    main()
