from pecas_telas import *
T = {}
T['display'] = pega('v36', 'display'); T['autolock'] = pega('v36', 'autolock')
T['battery'] = pega('v27', 'battery'); T['charging'] = pega('v27', 'charging')
T['battery']['groups'][0]['rows'].insert(0, {"l": "Battery Percentage", "tog": 0})
T['sounds'] = pega('v33', 'sounds'); T['keyfeedback'] = pega('v33', 'keyfeedback')
T['phoneset'] = pega('v35', 'phoneset')
T['wifi'] = pega('v16', 'wifi'); T['askjoin'] = pega('v16', 'askjoin'); T['airdrop'] = pega('v16', 'airdrop')
T['sos'] = pega('v18', 'sos'); T['medicalid'] = pega('v18', 'medicalid'); acha(T['medicalid'], 'Show When Locked')['tog'] = 0
T['accessibility'] = pega('v15', 'accessibility'); T['touch'] = pega('v23', 'touch')
T['backtap'] = pega('v23', 'backtap'); T['backtaplist'] = pega('v23', 'backtaplist')
grava(50, T, titulo_resumo='13 settings to change', rod='Do number 11 tonight')
