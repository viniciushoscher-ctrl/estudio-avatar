"""Lista, para cada vídeo 10–30, as telas que faltam em T (palco9.html) e os ícones que ainda não existem.
Uso: python walt/motor-iphone/telas_novas.py  -> escreve walt/motor-iphone/TELAS-NOVAS-10-30.md e
acrescenta/atualiza a seção "## Motor do iPhone" no cenas.md de cada vídeo."""
import re
from pathlib import Path
M = Path(__file__).resolve().parent
W = M.parent
html = (M / "palco9.html").read_text(encoding="utf-8")
T_EXIST = set(re.findall(r"\n (\w+):\{title", html[html.index("const T={"):]))
ICON_PNG = {p.stem for p in (M / "icones").glob("*.png")}
APP_PNG = {p.stem for p in (M / "apps").glob("*.png")}
ICON_SVG = set(re.findall(r"ic:'(\w+)'", html)) - ICON_PNG
# apps do sistema citados nos roteiros -> nome do arquivo esperado em apps/
APPS = {"Settings": "settings", "Mail": "mail", "Passwords": "passwords", "Phone": "phone", "Messages": "messages",
        "Safari": "safari", "Health": "health", "Magnifier": "magnifier", "Files": "files", "Find My": "findmy",
        "Translate": "translate", "Wallet": "wallet", "Photos": "photos", "Camera": "camera", "Notes": "notes",
        "App Store": "appstore", "Contacts": "contacts", "Calendar": "calendar", "Clock": "clock", "FaceTime": "facetime",
        "Maps": "maps", "Reminders": "reminders", "Shortcuts": "shortcuts", "Weather": "weather", "Music": "music",
        "Books": "books", "Apple TV": "tv", "Home app": "home", "Fitness": "fitness", "Watch app": "watch"}
# linhas da tela Ajustes que pedem ícone de Ajustes (icones/)
SET_ROWS = {"Apple Intelligence": "siri", "Action Button": "actionbutton", "Privacy & Security": "privacy",
            "Emergency SOS": "sos", "Battery": "battery", "Display & Brightness": "display", "Accessibility": "accessibility",
            "Notifications": "notifications", "Screen Time": "screentime", "Wi-Fi": "wifi", "Bluetooth": "bluetooth",
            "General": "general", "Camera": "camera", "Face ID": "faceid", "Wallet": "wallet", "iCloud": "icloud",
            "Siri": "siri", "Apps": "apps", "Control Center": "controlcenter", "Focus": "focus", "Sounds": "sounds"}
MAPA = """Ação do roteiro → evento do motor (`walt/motor-iphone/palco9.html`, gerado por um `gerar_eventos.py` deste vídeo):

| Roteiro | Motor |
|---|---|
| `[a: go <tela>]` | `scroll` até a linha + `tap` + `push` (tela nova em `T.<tela>`); `show` quando é a primeira tela |
| `[a: root]` / `[a: back]` | `show settings` / `tap` no voltar (110,216) + `pop` |
| `[a: hl X]` | `hl` (caixa amarela) na linha `l:X` |
| `[a: on X]` / `[a: off X]` | `scroll` + `hl` + `focus` + `tap tg=1` + `tog` (como `toggle()` do vídeo 9) |
| `[a: check X]` | `tap` + `chk` (desmarca as outras opções do grupo com `off`) |
| `[a: tap X]` | `tap` (círculo de toque) |
| `[a: home]` | `home` (tela inicial montada só com apps do sistema) |
| `[a: lockdemo]` / `[a: unlock]` | `lock` / `cc` (como no vídeo 9) |
| `[a: card X]` / `[a: reveal N]` | `card` / `reveal` (cartões novos: ver "Cartões" acima) |
| `[p: #N ...]` / `[p: Settings › ...]` | `pill` / `crumb` |
| `[qr]` | `card qr` por ~7 s |
| `[pausa: N]` | nada muda na tela; o celular continua na deriva lenta |
"""

linhas_md = ["# Telas e ícones que faltam no motor do iPhone (vídeos 10–30)", "",
             f"Telas já prontas em `T` (vídeo 9): {', '.join(sorted(T_EXIST))}.",
             f"Ícones de Ajustes prontos (`icones/`): {', '.join(sorted(ICON_PNG))}.",
             f"Ícones de apps prontos (`apps/`): {', '.join(sorted(APP_PNG))}. Desenhados em SVG: {', '.join(sorted(ICON_SVG))}.", "",
             "Para cada tela nova: gravar a tela real (iOS 26), copiar a ordem real das linhas e acrescentar em `T` no mesmo formato. "
             "Para cada ícone que falta: recortar da gravação em 87×87 (Ajustes) ou 196×196 (apps); se não aparecer na gravação, "
             "desenhar SVG no mesmo estilo (quadrado de 87 px, raio 20).", "",
             "| Vídeo | Telas novas em T | Telas do vídeo 9 reaproveitadas | Ícones de apps que faltam | Ícones de Ajustes que faltam |", "|---|---|---|---|---|"]
todas_novas, todos_icones = set(), set()
for v in range(10, 31):
    d = W / f"video{v}"
    rot = (d / "roteiro.txt").read_text(encoding="utf-8")
    cen = (d / "cenas.md").read_text(encoding="utf-8")
    telas = []
    for t in re.findall(r"\[a: go ([\w-]+)", rot):
        if t not in telas: telas.append(t)
    novas = [t for t in telas if t not in T_EXIST]; reuso = [t for t in telas if t in T_EXIST]
    texto = rot + cen
    apps = sorted({f for n, f in APPS.items() if re.search(r"\b" + re.escape(n) + r"\b", texto)})
    faltam_app = [a for a in apps if a not in APP_PNG and a not in ICON_SVG]
    sets = sorted({f for n, f in SET_ROWS.items() if n in texto})
    faltam_set = [s for s in sets if s not in ICON_PNG and s not in ICON_SVG]
    todas_novas |= set(novas); todos_icones |= set(faltam_app) | set(faltam_set)
    linhas_md.append(f"| {v} | {', '.join(novas) or '—'} | {', '.join(reuso) or '—'} | {', '.join(faltam_app) or '—'} | {', '.join(faltam_set) or '—'} |")
    sec = ["## Motor do iPhone", "",
           "Este vídeo usa o motor do iPhone fiel do vídeo 9 (`walt/motor-iphone/`, ver `README-MOTOR-IPHONE.md`): pixels nativos 1170×2532, "
           "ícones reais, medidas da gravação, nada do celular de quem gravou (dono \"Walt Harper\", dados fictícios).", "",
           f"- Telas novas para acrescentar em `T` ({len(novas)}): " + (", ".join(f"`{t}`" for t in novas) or "nenhuma") +
           ". O conteúdo de cada uma (título, grupos, linhas, interruptores e estado inicial) está na seção Telas acima; confira com a gravação real antes de renderizar.",
           f"- Telas do vídeo 9 reaproveitadas: " + (", ".join(f"`{t}`" for t in reuso) or "nenhuma") + ".",
           f"- Ícones de apps que faltam: " + (", ".join(f"`apps/{a}.png`" for a in faltam_app) or "nenhum") + ".",
           f"- Ícones de Ajustes que faltam: " + (", ".join(f"`icones/{s}.png`" for s in faltam_set) or "nenhum") + ".", "", MAPA]
    cen = re.sub(r"\n## Motor do iPhone\n.*", "", cen, flags=re.S).rstrip() + "\n\n" + "\n".join(sec)
    (d / "cenas.md").write_text(cen, encoding="utf-8")
linhas_md += ["", f"Total: {len(todas_novas)} telas novas diferentes; ícones a recortar ou desenhar: {', '.join(sorted(todos_icones))}."]
(M / "TELAS-NOVAS-10-30.md").write_text("\n".join(linhas_md) + "\n", encoding="utf-8")
print("\n".join(linhas_md[-25:]))
