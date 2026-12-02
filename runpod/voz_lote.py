"""Acelera o motor/voz_hiroshi.py na GPU, sem mudar a receita (modelo, voz, mistura, notas):
1) gera as N tentativas de cada frase num lote só (uma chamada ao Qwen3-TTS), em vez de uma por vez;
2) dá a nota das N tentativas ao mesmo tempo (threads na CPU), para a GPU voltar logo a gerar.
Uso: python voz_lote.py repo/motor/voz_hiroshi.py   (idempotente)
"""
import sys
from pathlib import Path

p = Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
if "ThreadPoolExecutor" in s:
    print("já em lote"); sys.exit(0)

def troca(a, b, n=1):
    global s
    assert a in s, f"trecho não encontrado: {a[:60]!r}"
    s = s.replace(a, b, n)

troca("dtype=torch.float32", "dtype=torch.bfloat16")  # precisão recomendada pelo Qwen3-TTS na GPU: metade da memória, 2-3 geradores por GPU
troca("import torch\n","import torch\nimport threading\n_TL = threading.local()  # notas em paralelo: atributos por thread\n")
troca("def dizer(texto):",
      "def dizer_lote(texto, n, semente):\n"
      "    torch.manual_seed(semente)\n"
      "    out = []\n"
      "    for k0 in range(0, n, 8):  # lotes de até 8 (cabe nos 24 GB)\n"
      "        b = min(8, n - k0)\n"
      "        wavs, sr = m.generate_voice_clone(text=[texto] * b, language=[\"English\"] * b, voice_clone_prompt=[prompt[0]] * b)\n"
      "        out += [(w.astype(np.float32), sr) for w in wavs]\n"
      "    return out\n\n\n"
      "def dizer(texto):")
troca('WhisperModel("base.en", device="cpu", compute_type="int8")',
      'WhisperModel("base.en", device="cpu", compute_type="int8", num_workers=8, cpu_threads=4)')
troca("nota.ultima_sim = sim; nota.smin = smin", "_TL.ultima_sim = sim; _TL.smin = smin")
troca("nota.ultima_sig = sig", "_TL.ultima_sig = sig")
troca("nota.ultima_creak = creak", "_TL.ultima_creak = creak")
s = s.replace("getattr(nota, ", "getattr(_TL, ")
troca("            for k in range(TAKES):\n"
      "                torch.manual_seed(1000 * i + k)\n"
      "                w, sr = dizer(fala)\n"
      "                n, st, erro, buraco, cps = nota(w, sr, fala)\n",
      "            lote = dizer_lote(fala, TAKES, 1000 * i)\n"
      "            def _nt(wsr):\n"
      "                r = nota(wsr[0], wsr[1], fala)\n"
      "                return r, {x: getattr(_TL, x) for x in (\"ultima_sim\", \"smin\", \"ultima_creak\", \"ultima_sig\") if hasattr(_TL, x)}\n"
      "            from concurrent.futures import ThreadPoolExecutor\n"
      "            with ThreadPoolExecutor(len(lote)) as _ex:\n"
      "                notas = list(_ex.map(_nt, lote))\n"
      "            for k in range(TAKES):\n"
      "                w, sr = lote[k]\n"
      "                (n, st, erro, buraco, cps), _at = notas[k]\n"
      "                for _x, _v in _at.items(): setattr(_TL, _x, _v)\n")
p.write_text(s, encoding="utf-8"); print("voz em lote + notas em paralelo: ok")
