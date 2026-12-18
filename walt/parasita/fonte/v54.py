from pecas_telas import *
import json
T = {}
T['locservices'] = pega('v21', 'locservices')
for k in ['findmypeople', 'findmyperson', 'acct', 'signin', 'safetycheck', 'sharingpeople']: T[k] = pega('v19', k)
T['vpndm'] = {"title": "VPN & Device Management", "de": ["general", "VPN & Device Management"], "groups": [
  {"rows": [{"l": "VPN", "v": "Not Connected"}]},
  {"h": "Configuration Profile", "rows": [{"l": "Profile", "sub": "Phone Helper Service", "ic": "settings"}]}]}
T['msgsettings'] = {"title": "Messages", "de": ["apps", "Messages"], "groups": [
  {"rows": [{"l": "iMessage", "tog": 1}, {"l": "Send & Receive", "v": "2 Addresses"}, {"l": "Text Message Forwarding", "go": "msgfwd"}]}]}
T['msgfwd'] = {"title": "Text Message Forwarding", "de": ["msgsettings", "Text Message Forwarding"], "groups": [
  {"rows": [{"l": "Walt's iPad", "tog": 1}, {"l": "DESKTOP-7K2", "tog": 1}], "f": "Allow these devices to send and receive text messages from this iPhone."}]}
T['bluetooth'] = {"title": "Bluetooth", "de": ["settings", "Bluetooth"], "groups": [
  {"rows": [{"l": "Bluetooth", "tog": 1}], "f": "This iPhone is discoverable as “Walt's iPhone” while Bluetooth Settings is open."},
  {"h": "My Devices", "rows": [{"l": "Walt's Hearing Aids", "v": "Connected"}, {"l": "Ford Truck", "v": "Not Connected"}, {"l": "Kitchen Speaker", "v": "Not Connected"}, {"l": "Unknown Accessory", "v": "Not Connected"}]}]}
T['battery'] = pega('v36', 'battery'); T['cellular'] = pega('v41', 'cellular')
F = FUNDO
C = {
 "dot": json.load(open(TELAS + '/v51.json'))['cartoes']['dot'],
 "ccdot": {"titulo": "Who is using it?", "emo": "🎙️", "corpo": "Swipe down from the <b>top right</b>.<br>Control Center shows the app:<br><b style='color:#FF9F0A'>Microphone · Phone Helper</b>", "rod": "Don't know the app? Delete it.", "fundo": F},
 "airtag": {"titulo": "Item Found Moving With You", "emo": "📍", "corpo": "An unknown tracker is <b>traveling with you</b>.<br>Tap the alert → <b>Play Sound</b>.<br>Check your bag, coat, and car.", "rod": "Feel unsafe? Call the police, and bring the phone.", "fundo": F},
 "apps": {"titulo": "An app you didn't install?", "emo": "📱", "corpo": "Swipe left to the <b>App Library</b>.<br>Look for boring names:<br><b>System Service · Phone Helper</b>", "rod": "Didn't put it there? Press and hold → Delete App", "fundo": F},
 "msgs": {"tipo": "msgs", "titulo": "Codes you didn't ask for", "tag": "EXAMPLE", "msgs": [{"de": "Text Message", "txt": "Your Apple Account code is: 482 913. Don't share it with anyone."}, {"de": "Mail · Apple", "txt": "Password reset requested for your Apple Account."}], "rod": "Never share the code. Change your password.", "fundo": F},
}
grava(54, T, C, titulo_resumo='15 signs someone is tracking you', rod='Tonight: open Safety Check',
      remendos={"general": {"VPN & Device Management": {"go": "vpndm"}}, "apps": {"Messages": {"go": "msgsettings"}},
                "privacy": {"Safety Check": {"go": "safetycheck"}}, "locservices": {}})
