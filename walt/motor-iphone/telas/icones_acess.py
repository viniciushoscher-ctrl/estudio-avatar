"""Põe os ícones (desenhados no estilo do iOS) nas linhas da tela Accessibility que estão sem ícone.
Uso: python telas/icones_acess.py 12 14 15"""
import json, sys
from pathlib import Path
MAP = {"VoiceOver":"voiceover","Zoom":"zoom","Display & Text Size":"textsize","Motion":"motion_a","Read & Speak":"readspeak",
 "Spoken Content":"readspeak","Audio Descriptions":"audiodesc","Touch":"touch","Face ID & Attention":"faceid","Switch Control":"switchctl",
 "Voice Control":"voicectl","Side Button":"sidebutton","Apple Watch Mirroring":"watchmirror","Control Nearby Devices":"nearbydev",
 "Hearing Devices":"hearing","Hearing Control Center":"hearingcc","Sound Recognition":"soundrec","Audio & Visual":"audiovisual",
 "Subtitles & Captioning":"subtitles","Live Captions":"captions","Keyboards & Typing":"keyboards_a","Guided Access":"guidedaccess",
 "Accessibility Shortcut":"a11yshortcut","Siri":"siri","Assistive Access":"L:☺:#0A84FF","Live Speech":"L:💬:#0A84FF",
 "Personal Voice":"L:◉:#0A84FF","Vocal Shortcuts":"L:⌁:#0A84FF","Eye Tracking":"L:◎:#0A84FF","Per-App Settings":"L:⚙:#0A84FF","Magnifier":"magnifier","Apple TV Remote":"L:▮:#8E8E93","Music Haptics":"L:♫:#FF2D55"}
for v in sys.argv[1:]:
    p = Path(__file__).parent / f"v{v}.json"; d = json.loads(p.read_text(encoding="utf-8")); n = 0
    for k, s in d.get("telas", {}).items():
        if s.get("title") != "Accessibility": continue
        for g in s.get("groups", []):
            for r in g.get("rows", []):
                l = r["l"].replace("&amp;", "&")
                if l in MAP and not r.get("ic"): r["ic"] = MAP[l]; r.pop("noic", None); n += 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); print(f"v{v}: {n} ícones")
