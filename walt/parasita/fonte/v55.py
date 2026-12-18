from pecas_telas import *
import json
V49 = json.load(open(TELAS + '/v49.json'))['telas']; V51 = json.load(open(TELAS + '/v51.json'))['telas']
T = {}
for k in ['locservices', 'systemservices', 'sigloc', 'loc-weather']: T[k] = V49[k]
acha(T['locservices'], 'Camera')['go'] = 'loc-camera'
T['loc-camera'] = pega('v11', 'loc-camera')
T['bluetooth-priv'] = pega('v25', 'bluetooth'); T['bluetooth-priv']['de'] = ['privacy', 'Bluetooth']
for k in ['photo', 'sharesheet', 'shareoptions']: T[k] = pega('v11', k)
for k in ['mic', 'siri', 'sirireq']: T[k] = V51[k]
C = {'dot': json.load(open(TELAS + '/v51.json'))['cartoes']['dot']}
grava(55, T, C, titulo_resumo='Tracking & listening', rod='Do number 1 tonight',
      remendos={"settings": {"Apple Intelligence & Siri": {"l": "Siri", "go": "siri"}},
                "privacy": {"Microphone": {"go": "mic"}, "Bluetooth": {"go": "bluetooth-priv"}}})
