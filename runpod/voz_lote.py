"""Acelera o motor/voz_hiroshi.py na GPU: gera as N tentativas de cada frase num lote só (uma chamada ao Qwen3-TTS),
em vez de uma por vez. Mesma receita (modelo, voz, mistura, notas); só muda a ordem do sorteio das tentativas.
Uso: python voz_lote.py repo/motor/voz_hiroshi.py   (idempotente)
"""
import sys
from pathlib import Path

p = Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
if "def dizer_lote" in s:
    print("já em lote"); sys.exit(0)
s = s.replace(
    "def dizer(texto):",
    "def dizer_lote(texto, n, semente):\n"
    "    torch.manual_seed(semente)\n"
    "    out = []\n"
    "    for k0 in range(0, n, 8):  # lotes de até 8 (cabe folgado nos 24 GB)\n"
    "        b = min(8, n - k0)\n"
    "        wavs, sr = m.generate_voice_clone(text=[texto] * b, language=[\"English\"] * b, voice_clone_prompt=[prompt[0]] * b)\n"
    "        out += [(w.astype(np.float32), sr) for w in wavs]\n"
    "    return out\n\n\n"
    "def dizer(texto):", 1)
antes = ("            for k in range(TAKES):\n"
         "                torch.manual_seed(1000 * i + k)\n"
         "                w, sr = dizer(fala)\n")
assert antes in s, "trecho das tentativas não encontrado"
s = s.replace(antes,
              "            lote = dizer_lote(fala, TAKES, 1000 * i)\n"
              "            for k in range(TAKES):\n"
              "                w, sr = lote[k]\n", 1)
p.write_text(s, encoding="utf-8"); print("voz em lote: ok")
