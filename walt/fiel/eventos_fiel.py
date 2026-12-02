"""Converte a linha do tempo dos vídeos do Walt (linha.json, ações [a:] e painéis [p:] do roteiro) em eventos do palco-fiel.html
(motor do iPhone fiel do vídeo 9). Guarda a pilha de telas para saber de onde cada toque sai.
Uso: python eventos_fiel.py linha.json eventos.json TEMA   (TEMA: 5, 6, 7 ou 8: muda as cores do fundo a cada vídeo)
"""
import json, re, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).parent
L = json.load(open(sys.argv[1])); OUT = sys.argv[2]; TEMA = sys.argv[3] if len(sys.argv) > 3 else "5"
M = json.loads(subprocess.run(["node", "-e", "const m=require('./telas-fiel.js');console.log(JSON.stringify(m))"],
                              cwd=AQUI, capture_output=True, text=True, check=True).stdout)
T = M["T"]; APP_TELA = M["APP_TELA"]
TEMAS = {"5": dict(c1="#1f8a8a", c2="#13605f", c3="#08302f", ac="#FFD60A"),
         "6": dict(c1="#b5652a", c2="#7d3f17", c3="#3a1c08", ac="#FFE08A"),
         "7": dict(c1="#2f5fc4", c2="#1d3c85", c3="#0b1a40", ac="#FFD60A"),
         "8": dict(c1="#2f8a4e", c2="#1c5c33", c3="#0a2b16", ac="#FFE066")}

def rows(scr):
    return [r for g in T[scr]["groups"] for r in g["rows"]]
def achar(scr, l):
    """rótulo exato, ou o primeiro que começa com o texto (ex.: 'USPS', '+1 (415)', 'Clear History')."""
    if scr not in T: return None
    for r in rows(scr):
        if r["l"] == l: return r
    for r in rows(scr):
        if r["l"].startswith(l) or l.startswith(r["l"]): return r
    return None
def grupo(scr, l):
    for g in T[scr]["groups"]:
        if any(r["l"] == l for r in g["rows"]): return g

EV = []
def ev(t, op, **k): EV.append(dict(t=round(t, 3), op=op, **k))
pilha = []          # telas abertas; vazia = tela inicial
casa = True         # começa na tela inicial
hl_ativo = False
foco = False
erros = []

def atual(): return pilha[-1] if pilha else None
def abrir_app(t, alvo):
    global casa
    app = APP_TELA.get(alvo)
    if not casa:
        ev(t, "home", v=1); t += 0.6
    ev(t, "tap", app=app or "Settings", d=0.6)
    ev(t + 0.35, "home", v=0); ev(t + 0.35, "show", s=alvo, top=1)
    casa = False; pilha.clear(); pilha.append(alvo)
def ir(t, alvo):
    s = atual()
    if casa or s is None:
        abrir_app(t, alvo); return
    r = next((r for r in rows(s) if r.get("to") == alvo), None)
    if r is None and len(pilha) > 1 and any(x.get("to") == alvo for x in rows(pilha[-2])):
        voltar(t, 1); t += 0.75; s = atual(); r = next(x for x in rows(s) if x.get("to") == alvo)
    if r is None:
        if alvo == "settings": abrir_app(t, "settings"); return
        erros.append(f"{t:.1f}: sem linha para {alvo} em {s}")
        ev(t, "push", s=alvo, d=0.4); pilha.append(alvo); return
    ev(t, "scroll", l=r["l"], d=1.0); ev(t + 1.2, "tap", l=r["l"], x=560, d=0.6); ev(t + 1.5, "push", s=alvo, d=0.4)
    pilha.append(alvo)
def voltar(t, n=1):
    n = min(n, len(pilha) - 1)
    if n <= 0: return
    ev(t, "tap", x=110, y=216, d=0.6); del pilha[-n:]; ev(t + 0.25, "pop", s=atual(), d=0.4)

ev(0, "home", v=1)
acoes = sorted(L["acoes"], key=lambda a: a["t"])
fim_total = L["duracao"]
# QR: cartão durante as falas do Walt marcadas com qr
for w in L["walt"]:
    if w.get("qr"):
        acoes.append(dict(t=w["ini"], a="card qr", p=None)); acoes.append(dict(t=w["fim"] - 0.1, a="card none", p=None))
acoes.sort(key=lambda a: a["t"])
card = None
for i, A in enumerate(acoes):
    t = A["t"]; a = A.get("a") or ""; p = A.get("p")
    prox = acoes[i + 1]["t"] if i + 1 < len(acoes) else fim_total
    if p and not a and card and "›" not in p:  # painel novo sem ação: o cartão sai e o celular volta
        ev(t, "card", c=None); card = None
    if p:
        if "›" in p: ev(t, "crumb", c=p.replace("&", "&amp;"))
        else:
            m = re.match(r"^(#\d+|Bonus|Watch out)\s+(.*)$", p)
            txt = p.replace("&", "&amp;").replace("→", '<span class="arrow">→</span>')
            if m:
                n = "★" if m.group(1) == "Bonus" else ("!" if m.group(1) == "Watch out" else m.group(1))
                txt = f"<b>{n}</b> " + m.group(2).replace("&", "&amp;").replace("→", '<span class="arrow">→</span>')
            ev(t, "pill", a=txt)
    if not a: continue
    cmd, _, arg = a.partition(" ")
    if cmd not in ("card", "reveal") and card:
        ev(t, "card", c=None); card = None
    if hl_ativo and cmd not in ("reveal",):
        ev(t, "hl", l=None); hl_ativo = False
    if cmd == "home":
        if not casa: ev(t, "home", v=1); casa = True
    elif cmd == "go": ir(t, arg)
    elif cmd == "back": voltar(t, int(arg) if arg.isdigit() else 1)
    elif cmd == "back3": voltar(t, 3)
    elif cmd == "root":
        if "settings" in pilha and not casa: voltar(t, len(pilha) - 1 - pilha.index("settings"))
        else: abrir_app(t, "settings")
    elif cmd in ("hl", "scroll", "on", "off", "check", "tap"):
        s = atual(); r = achar(s, arg) if s else None
        if r is None: erros.append(f"{t:.1f}: '{arg}' não está na tela {s}"); continue
        l = r["l"]
        ev(t, "scroll", l=l, d=1.0)
        if cmd == "hl": ev(t + 0.5, "hl", l=l); hl_ativo = True
        elif cmd in ("on", "off"):
            k = f"{s}|{l}"; v = 1 if cmd == "on" else 0
            ev(t + 0.4, "hl", l=l); ev(t + 0.6, "focus", l=l, d=0.8)
            ev(t + 1.6, "tap", l=l, tg=1, d=0.6); ev(t + 1.75, "tog", k=k, v=v, d=0.3)
            ev(t + 3.4, "focus", l=None, d=0.8); ev(min(prox - 0.05, t + 5.0), "hl", l=None)
        elif cmd == "check":
            g = grupo(s, l); outros = [f"{s}|{x['l']}" for x in g["rows"] if x["l"] != l and "chk" in x]
            ev(t + 0.4, "hl", l=l); ev(t + 0.6, "focus", l=l, d=0.8); ev(t + 1.6, "tap", l=l, x=560, d=0.6)
            ev(t + 1.75, "chk", k=f"{s}|{l}", off=outros)
            if s == "keepmsg": ev(t + 1.75, "vk", k="keepv", v=l)
            if s == "weatherloc": ev(t + 1.75, "vk", k="weatherv", v="While Using" if l.startswith("While") else l)
            ev(t + 3.4, "focus", l=None, d=0.8); ev(min(prox - 0.05, t + 5.0), "hl", l=None)
        elif cmd == "tap":
            ev(t + 1.1, "tap", l=l, x=560, d=0.6)
            if l.startswith("Clear History"): ev(t + 1.6, "hide", k="records", v=1)
    elif cmd == "card":
        if arg == "none": ev(t, "card", c=None); card = None; continue
        c = {"summary": "sum"}.get(arg, arg); ev(t, "card", c=c); card = c
        if c == "sum": ev(t + 0.6, "reveal", n=2)
    elif cmd == "reveal": ev(t, "reveal", n=int(arg))
    elif cmd == "dot": pass
    else: erros.append(f"{t:.1f}: ação desconhecida {a}")
EV.sort(key=lambda e: e["t"])
json.dump(dict(eventos=EV, resumo=L.get("resumo") or [], tema=TEMAS[TEMA], duracao=fim_total), open(OUT, "w"), ensure_ascii=False, indent=0)
print(f"{len(EV)} eventos; {len(erros)} avisos"); [print("  " + e) for e in erros]
