from pecas_telas import *
import json
V49 = json.load(open(TELAS + '/v49.json'))['telas']
T = {'locservices': V49['locservices'], 'sigloc': V49['sigloc']}
nomes = ["Alerts & Shortcuts Automations", "Apple Pay Merchant Identification", "Cell Network Search", "Compass Calibration", "Device Management", "Emergency Calls & SOS", "Find My iPhone", "HomeKit", "Motion Calibration & Distance", "Networking & Wireless", "Satellite Connection", "Setting Time Zone", "Share My Location", "Suggestions & Search", "System Customization", "Wi-Fi Calling"]
T['systemservices'] = {"title": "System Services", "de": ["locservices", "System Services"], "groups": [
  {"rows": [{"l": n, "tog": 1} for n in nomes] + [{"l": "Significant Locations & Routes", "tog": 1}]},
  {"h": "Product Improvement", "rows": [{"l": "iPhone Analytics", "tog": 1}, {"l": "Routing & Traffic", "tog": 1}, {"l": "Improve Maps", "tog": 1}], "f": "Allow Apple to use your frequent location information to improve Maps. <a>About Improve Maps &amp; Privacy…</a>"},
  {"rows": [{"l": "Status Bar Icon", "tog": 0}], "f": "Show the Location Services icon in the status bar when the services above request your location."}]}
F = FUNDO
C = {"pile1": {"titulo": "Pile 1", "emo": "🔕", "corpo": "<b>Safe to turn OFF</b><br>Your phone works the same", "fundo": F},
     "pile2": {"titulo": "Pile 2", "emo": "🚑", "corpo": "<b>Leave these ON</b><br>They help in an emergency", "fundo": F},
     "pile3": {"titulo": "Pile 3", "emo": "🤔", "corpo": "<b>It depends on you</b>", "fundo": F},
     "arrow": {"titulo": "The little arrow", "emo": "➤", "corpo": "Next to the time:<br><b>a system service just checked where you are</b>", "rod": "Settings › Privacy & Security › Location Services › System Services › Status Bar Icon", "fundo": F}}
grava(56, T, C, titulo_resumo='System Services, sorted', rod='Do pile 1 tonight')
