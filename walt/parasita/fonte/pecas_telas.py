"""Ajuda a montar telas/vNN.json dos vídeos do método parasita reaproveitando telas já validadas."""
import json, copy, os
AQUI = os.path.dirname(os.path.abspath(__file__)); TELAS = os.path.join(AQUI, '../../motor-iphone/telas')
def pega(v, k):
    return copy.deepcopy(json.load(open(f'{TELAS}/{v}.json'))['telas'][k])
def acha(tela, l):
    for g in tela.get('groups', []):
        for r in g.get('rows', []):
            if r.get('l') == l: return r
    raise KeyError(l)
FUNDO = "radial-gradient(110% 90% at 50% 25%,#26324a,#070a12)"
def grava(nn, telas, cartoes=None, titulo_resumo="Let's go over it", rod=None, **extra):
    cartoes = dict(cartoes or {})
    res = os.path.join(AQUI, f'../../video{nn}/resumo.json')
    if 'summary' not in cartoes and os.path.exists(res):
        cartoes['summary'] = {"tipo": "lista", "titulo": titulo_resumo, "num": True, "revelar": 1, "itens": json.load(open(res)), "fundo": FUNDO}
        if rod: cartoes['summary']['rod'] = rod
    d = {'telas': telas}
    if cartoes: d['cartoes'] = cartoes
    d.update(extra)
    json.dump(d, open(f'{TELAS}/v{nn}.json', 'w'), ensure_ascii=False, indent=1)
EXTRA = json.load(open(os.path.join(AQUI, 'extra.json')))['telas']
