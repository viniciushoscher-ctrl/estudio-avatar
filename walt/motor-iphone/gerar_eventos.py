"""Linha do tempo do iPhone do vídeo 9: transforma as 64 frases (tempos reais do áudio) em eventos do palco9.html.
Aplica o corte da frase 40 ("Find my… find my iPhone" sai, fica "Pause here") e grava eventos9.json + corte.json.
Uso: python gerar_eventos.py ../para-agente-iphone/linha-do-tempo.json ../../../estudio-avatar/walt/video9/resumo.json
"""
import json, sys
J = json.load(open(sys.argv[1], encoding="utf-8")); R = json.load(open(sys.argv[2], encoding="utf-8"))
F = {f["linha"]: f for f in J["frases"]}
# corte da frase 40: fala começa 0,25 s depois do 'ini'; "Pause here" começa ~2,74 s depois
C0, C1 = F[40]["ini"] + 0.60, F[40]["ini"] + 2.70
CUT = C1 - C0
def T(t):  # tempo original -> tempo final
    return t if t < C0 else (C0 if t < C1 else t - CUT)
a = lambda n, o=0.0: T(F[n]["ini"] + 0.3 + o)     # início da fala
e = lambda n, o=0.0: T(F[n]["fim"] + o)           # fim da fala
EV = []
def ev(t, op, **k): EV.append(dict(t=round(t, 3), op=op, **k))
def scroll_tap_push(n, row, scr, t0=None, dur=1.8):
    t0 = a(n) if t0 is None else t0
    ev(t0, "scroll", l=row, d=dur); ev(t0 + dur + 0.25, "tap", l=row, x=560, d=0.6); ev(t0 + dur + 0.55, "push", s=scr, d=0.4)
def toggle(n, row, key, val, t0=None):
    t0 = a(n) if t0 is None else t0
    ev(t0, "scroll", l=row, d=1.0); ev(t0 + 0.4, "hl", l=row); ev(t0 + 0.6, "focus", l=row, d=0.8)
    ev(t0 + 1.6, "tap", l=row, tg=1, d=0.6); ev(t0 + 1.75, "tog", k=key, v=val, d=0.3)
    ev(t0 + 3.4, "focus", l=None, d=0.8); ev(e(n) + 0.2, "hl", l=None)
def back(t0, scr):
    ev(t0, "tap", x=110, y=216, d=0.6); ev(t0 + 0.25, "pop", s=scr, d=0.4)
def pill(t, txt): ev(t, "pill", a=txt)

# 5–15: #1 Stolen Device Protection
ev(a(5, -0.3), "show", s="settings", top=1); pill(a(5, -0.3), "<b>#1</b> Stolen Device Protection → ON")
ev(a(6), "scroll", l="Face ID & Passcode", d=2.0); ev(a(6, 2.3), "hl", l="Face ID & Passcode"); ev(a(6, 2.9), "hl", l=None)
ev(a(6, 3.0), "tap", l="Face ID & Passcode", x=560, d=0.6)
ev(a(6, 3.3), "pass", v=dict(prompt="Enter Passcode", n=6, f=0))
for i in range(1, 7): ev(a(6, 3.3 + 0.16 * i), "pass", v=dict(prompt="Enter Passcode", n=6, f=i))
ev(a(6, 4.6), "pass", v=None); ev(a(6, 4.6), "show", s="facepass", top=1)
scroll_tap_push(7, "Stolen Device Protection", "stolen", dur=1.8)
ev(a(8), "hl", l="Stolen Device Protection"); ev(e(8, 0.3), "hl", l=None)
ev(a(9), "crumb", c="Settings › Face ID &amp; Passcode › Stolen Device Protection")
toggle(10, "Stolen Device Protection", "sdp", 1); ev(a(10, 1.8), "vk", k="sdpv", v="On")
ev(a(12), "scroll", l="Always", d=1.0); ev(a(12, 1.0), "hl", l="Away from Familiar Locations"); ev(e(12, 0.2), "hl", l=None)
ev(a(13, 1.4), "hl", l="Always"); ev(a(13, 1.6), "focus", l="Always", d=0.8); ev(a(13, 2.6), "tap", l="Always", x=560, d=0.6)
ev(a(13, 2.75), "chk", k="d2", off=["d1"]); ev(a(13, 4.2), "focus", l=None, d=0.8); ev(e(13, 0.2), "hl", l=None)
ev(a(14, -0.2), "card", c="qr"); ev(a(14, 6.8), "card", c=None)          # QR ~7 s (6–8 s pedido)
# 16–22: #2 senha
pill(a(16, -0.3), "<b>#2</b> A stronger passcode"); back(a(16, 0.9), "facepass")
ev(a(17), "scroll", l="Change Passcode", d=1.2); ev(a(17, 1.2), "hl", l="Change Passcode"); ev(e(17, 0.2), "hl", l=None)
ev(a(18, 0.4), "tap", l="Change Passcode", x=420, d=0.6)
ev(a(18, 0.7), "pass", v=dict(prompt="Enter your old passcode", n=6, f=0))
for i in range(1, 7): ev(a(18, 0.9 + 0.16 * i), "pass", v=dict(prompt="Enter your old passcode", n=6, f=i))
ev(a(18, 2.2), "pass", v=dict(prompt="Enter your new passcode", n=6, f=0, opts=1))
ev(e(18, -0.9), "tap", x=585, y=990, d=0.6); ev(e(18, -0.6), "sheet", v=1)
ev(a(19), "hl", l="6-Digit Numeric Code"); ev(a(19), "sheet", v=1, hl=1); ev(a(19, 2.2), "tap", sheet="6-Digit Numeric Code", d=0.6)
ev(e(19, 0.3), "hl", l=None); ev(e(19, 0.3), "sheet", v=0); ev(e(19, 0.3), "pass", v=dict(prompt="Enter your new passcode", n=6, f=0))
ev(a(21, -0.2), "pass", v=None); ev(a(21, -0.2), "show", s="facepass"); ev(a(21), "scroll", l="Change Passcode", d=0.6)
ev(a(21, 0.6), "hl", l="Change Passcode"); ev(e(22, 0.2), "hl", l=None)
ev(a(22), "crumb", c="Settings › Face ID &amp; Passcode › Change Passcode")
# 23–31: #3 Allow Access When Locked
pill(a(23, -0.3), "<b>#3</b> Allow Access When Locked")
ev(a(23), "scroll", l="Today View and Search", d=2.2); ev(a(24), "scroll", l="Control Center", d=0.6)
ev(a(24, 0.4), "hl", l="Control Center"); ev(e(24, 0.2), "hl", l=None)
ev(a(26, -0.2), "lock", v=1); ev(a(26, 1.6), "tap", x=1010, y=70, d=0.6); ev(a(26, 1.8), "cc", v=1, d=0.5)
ev(a(26, 4.2), "tap", x=223, y=547, d=0.6); ev(a(26, 4.35), "ccplane", v=1)
ev(a(27, -0.3), "cc", v=0, d=0.01); ev(a(27, -0.3), "lock", v=0); ev(a(27, -0.3), "ccplane", v=0)
toggle(27, "Control Center", "acc_cc", 0, t0=a(27, 0.3))
toggle(28, "Accessories", "acc_usb", 0, t0=a(28, 0.8))
toggle(29, "Reply with Message", "acc_reply", 0, t0=a(29, 0.6))
ev(a(30), "scroll", l="Siri", d=0.8); ev(a(30, 0.8), "hl", l="Siri"); ev(e(30, 0.2), "hl", l=None)
ev(a(31), "crumb", c="Settings › Face ID &amp; Passcode › Allow Access When Locked")
ev(a(33, 1.6), "card", c="guide")
# 36–44: #4 Find My
ev(a(36, -0.3), "card", c=None); ev(a(36, -0.3), "show", s="settings", top=1); pill(a(36, -0.3), "<b>#4</b> Find My → all ON")
ev(a(36, 2.6), "hl", l="Walt Harper"); ev(e(36, -0.5), "tap", l="Walt Harper", x=560, d=0.6); ev(e(36, -0.2), "hl", l=None)
ev(e(36, -0.2), "push", s="appleacct", d=0.4)
ev(a(37), "scroll", l="Find My", d=0.7); ev(a(37, 0.7), "tap", l="Find My", x=560, d=0.6); ev(a(37, 1.0), "push", s="findmy", d=0.4)
ev(a(38, 0.2), "hl", l="Find My iPhone"); ev(e(39, 0.2), "hl", l=None)
ev(a(40), "crumb", c="Settings › Walt Harper › Find My › Find My iPhone")
ev(a(41, 0.2), "tap", l="Find My iPhone", x=560, d=0.6); ev(a(41, 0.5), "push", s="findmyiphone", d=0.4)
ev(a(41, 1.2), "hl", l="Find My iPhone"); ev(e(41, 0.1), "hl", l=None)
ev(a(42), "hl", l="Find My network"); ev(e(42, 0.1), "hl", l=None)
toggle(43, "Send Last Location", "sll", 1, t0=a(43, 0.8))
# 45–50: #5 Recovery Contact
pill(a(45, -0.3), "<b>#5</b> Recovery Contact"); back(a(45, 0.6), "appleacct")
ev(e(45, -0.9), "tap", l="Sign-In & Security", x=560, d=0.6); ev(e(45, -0.6), "push", s="signin", d=0.4)
ev(e(46, -0.9), "tap", l="Recovery Contacts", x=560, d=0.6); ev(e(46, -0.6), "push", s="recovery", d=0.4)
ev(a(47, 0.2), "hl", l="Add Recovery Contact"); ev(e(48, 0.2), "hl", l=None)
# 51–55: bônus Medical ID
pill(a(51, -0.3), "<b>Bonus</b> Medical ID on the lock screen")
ev(a(51, -0.3), "home", v=1, hl=1); ev(a(51, 2.0), "hl", l="Health"); ev(e(51, 0.3), "hl", l=None); ev(e(51, -0.7), "tap", health=1, d=0.6)
ev(a(52, -0.2), "home", v=0); ev(a(52, -0.2), "show", s="medicalid", top=1)
toggle(53, "Show When Locked", "swl", 1, t0=a(53, 1.2))
# 56–62: cartões
ev(a(56, -0.2), "card", c="lost"); ev(a(56, -0.2), "lost", n=1)
ev(a(57), "lost", n=2); ev(a(58), "lost", n=3); ev(a(59), "lost", n=4, hot=4); ev(a(60), "lost", n=4, hot=1)
ev(a(61, -0.2), "card", c="sum"); ev(a(61, 2.0), "reveal", n=1); ev(a(61, 6.0), "reveal", n=2)
ev(a(62, 0.2), "reveal", n=3); ev(a(62, 3.6), "reveal", n=4); ev(a(62, 7.0), "reveal", n=5)
EV.sort(key=lambda x: x["t"])
inicio, fim = a(5, -0.3), T(F[63]["ini"])
json.dump(dict(eventos=EV, resumo=R), open("eventos9.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
json.dump(dict(c0=C0, c1=C1, corte=CUT, palco_ini=inicio, palco_fim=fim, duracao_final=J["duracao_s"] - CUT,
               frases={n: [round(T(f["ini"]), 3), round(T(f["fim"]), 3)] for n, f in F.items()}), open("corte.json", "w"), indent=0)
print(len(EV), "eventos; palco", round(inicio, 2), "→", round(fim, 2), "s; corte", round(C0, 2), "-", round(C1, 2), f"({CUT:.2f} s); vídeo final {J['duracao_s'] - CUT:.1f} s")
