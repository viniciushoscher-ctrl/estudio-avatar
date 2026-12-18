from pecas_telas import *
import json
T = {}
T['display'] = pega('v36', 'display')
T['liquidglass'] = {"title": "Liquid Glass", "de": ["display", "Liquid Glass"], "groups": [
  {"rows": [{"l": "Clear", "ck": 1}, {"l": "Tinted", "ck": 0, "vk_on": {"display|Liquid Glass": "Tinted"}}], "f": "Choose your preferred look for Liquid Glass. Clear is more transparent, revealing the content beneath. Tinted increases opacity and adds more contrast."}]}
T['mapsapp'] = {"title": "Maps", "de": ["apps", "Maps"], "groups": [
  {"h": "Allow Maps to Access", "rows": [{"l": "Location", "ic": "location", "v": "While Using", "go": "maps-loc"}, {"l": "Siri", "ic": "siri"}, {"l": "Notifications", "ic": "notifications", "sub": "Banners, Sounds"}]},
  {"rows": [{"l": "Preferred Type of Travel", "v": "Driving"}]}]}
T['maps-loc'] = {"title": "Location", "de": ["mapsapp", "Location"], "groups": [
  {"h": "Allow Location Access", "rows": [{"l": "Never", "ck": 0}, {"l": "Ask Next Time Or When I Share", "ck": 0}, {"l": "While Using the App or Widgets", "ck": 1}, {"l": "Always", "ck": 0}]},
  {"rows": [{"l": "Precise Location", "tog": 1}]},
  {"rows": [{"l": "Visited Places", "tog": 1}], "f": "Maps can remember places you visit so you can easily find them later. Visited places are end-to-end encrypted and can’t be read by Apple."}]}
T['notifs'] = pega('v10', 'notifs'); T['summarize'] = pega('v10', 'summarize')
T['analytics'] = json.load(open(TELAS + '/v51.json'))['telas']['analytics']
T['siri'] = json.load(open(TELAS + '/v51.json'))['telas']['siri']
T['siri']['groups'][3]['rows'].insert(0, {"l": "App Access", "go": "siriapps"})
T['siriapps'] = pega('v10', 'siriapps'); T['siriapps']['de'] = ['siri', 'App Access']; T['siriapps']['title'] = 'App Access'
acha(T['siriapps'], 'Harbor Bank')['go'] = 'siriapp-bank'
T['siriapp-bank'] = pega('v10', 'siriapp-messages'); T['siriapp-bank']['title'] = 'Harbor Bank'; T['siriapp-bank']['de'] = ['siriapps', 'Harbor Bank']
r = acha(T['display'], 'Bold Text'); 
T['display'].setdefault('groups', []).append({"rows": [{"l": "Liquid Glass", "v": "Clear", "go": "liquidglass"}]})
v10 = json.load(open(TELAS + '/v10.json'))
C = {"summarywrong": {"tipo": "msgs", "titulo": "When the summary gets it wrong", "tag": "EXAMPLE", "msgs": [{"de": "Mary · Messages", "txt": "I'm fine, Dad! But the car isn't. Fender bender in the lot. Call you tonight ❤️"}, {"txt": "Summary: Car accident; will call tonight", "lado": "ntf"}], "rod": "Turn summaries off, read the real words", "fundo": FUNDO},
     "clearvisited": {"titulo": "Clear the old list", "emo": "🗺️", "corpo": "Open <b>Maps</b> › <b>Places</b><br>› <b>Visited Places</b><br>Scroll down › <b>Clear History</b>", "rod": "Turning it off doesn't erase what's already there", "fundo": FUNDO}}
grava(52, T, C, titulo_resumo='6 new settings to turn off', rod='Do number 2 tonight',
      remendos={"settings": {"Apple Intelligence & Siri": {"l": "Siri", "go": "siri"}, "Notifications": {"go": "notifs"}}, "apps": {"Maps": {"go": "mapsapp"}}})
