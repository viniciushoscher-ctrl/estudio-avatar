"""Junta as falas de UMA aparição do Walt num áudio só, para o LongCat gerar tudo numa tomada contínua.

Por que: cada fala gerada à parte nasce da mesma foto (parada ~0,6 s) e a emenda entre clipes vira corte seco ou pulo
de pose. Gerando a aparição inteira de uma vez (o caderno já faz continuação trecho a trecho com a foto como âncora),
não existe emenda nenhuma: o Walt fala do começo ao fim num plano só.

- corta o silêncio do começo/fim de cada fala e põe uma pausa natural entre elas (0,45 s), preenchida com o ruído de sala da própria fala (silêncio digital soa a corte);
- iguala o loudness de cada fala antes de juntar (voz igual do começo ao fim) e entrega a -16 LUFS, 48 kHz mono;
- grava o mapa (onde cada fala começa no áudio novo) em .json, para a montagem e as legendas.
Uso: python juntar_audio.py saida.wav fala1.wav fala2.wav ...
"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf, pyloudnorm as pyln

PAUSA = 0.35
ENTRADA = 0.5  # ruído de sala antes da 1ª palavra: o LongCat nasce parado ~0,6 s e essa parte é cortada na montagem
SR = 48000


def aparar(x, sr, lim_db=-45.0, folga=0.06):
    jan = int(0.02 * sr)
    n = len(x) // jan
    rms = np.sqrt(np.mean(x[: n * jan].reshape(n, jan) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    ok = np.where(db > lim_db)[0]
    if not len(ok): return x, x[:jan]
    a = max(0, ok[0] * jan - int(folga * sr)); b = min(len(x), (ok[-1] + 1) * jan + int(folga * sr))
    quietos = np.where(db < lim_db - 10)[0]
    ruido = np.concatenate([x[i * jan:(i + 1) * jan] for i in quietos]) if len(quietos) else np.zeros(jan)
    return x[a:b], ruido


def main():
    saida = Path(sys.argv[1]); falas = [Path(p) for p in sys.argv[2:]]
    medidor = pyln.Meter(SR)
    pedacos, mapa, t, ruidos = [], [], 0.0, []
    pre = None
    for i, f in enumerate(falas):
        x, sr = sf.read(f, dtype="float64")
        if x.ndim > 1: x = x.mean(axis=1)
        assert sr == SR, f"{f}: {sr} Hz"
        x, ruido = aparar(x, sr)
        x = pyln.normalize.loudness(x, medidor.integrated_loudness(x), -16.0)
        ruidos.append(ruido)
        if i == 0:
            r = ruido / (np.max(np.abs(ruido)) + 1e-9) * min(0.004, np.max(np.abs(ruido)) + 1e-9)
            n = int(ENTRADA * SR); pedacos.append(np.resize(r, n)); t += n / SR
        if i:
            gap = PAUSA + 0.10  # toda fala termina em fim de frase
            r = np.concatenate(ruidos)
            r = r / (np.max(np.abs(r)) + 1e-9) * min(0.004, np.max(np.abs(r)) + 1e-9)
            n = int(gap * SR)
            pedacos.append(np.resize(r, n) if len(r) else np.zeros(n)); t += n / SR
        mapa.append(dict(fala=f.stem, ini=round(t, 3), fim=round(t + len(x) / SR, 3)))
        pedacos.append(x); t += len(x) / SR
    y = np.concatenate(pedacos)
    y = pyln.normalize.loudness(y, medidor.integrated_loudness(y), -16.0)
    y = np.clip(y, -0.99, 0.99)
    sf.write(saida, y, SR, subtype="PCM_16")
    saida.with_suffix(".json").write_text(json.dumps(dict(duracao=round(t, 3), falas=mapa), indent=1))
    print(f"{saida.name}: {t:.2f} s, {len(falas)} falas")


if __name__ == "__main__":
    main()
