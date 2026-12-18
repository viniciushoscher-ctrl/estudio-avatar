from pecas_telas import *
import json
T = {}
T['general'] = pega('v38', 'general'); T['swupdate'] = pega('v38', 'swupdate')
T['facepass'] = pega('v46', 'facepass')
r = acha(T['facepass'], 'Stolen Device Protection'); r['v'] = 'Off'; r['go'] = 'sdp'
T['sdp'] = {"title": "Stolen Device Protection", "de": ["facepass", "Stolen Device Protection"], "groups": [
  {"rows": [{"l": "Stolen Device Protection", "tog": 0, "vk_on": {"facepass|Stolen Device Protection": "On"}}], "f": "When iPhone is away from familiar locations, some actions and settings changes require Face ID, and a security delay applies to some changes. <a>Learn more…</a>"},
  {"h": "Require Security Delay", "rows": [{"l": "Away from Familiar Locations", "ck": 1}, {"l": "Always", "ck": 0}]}]}
T['display'] = pega('v36', 'display')
T['icloud'] = pega('v29', 'icloud'); T['icloudbackup'] = pega('v29', 'icloudbackup')
T['findmy'] = {"title": "Find My", "de": ["appleacct", "Find My"], "groups": [{"rows": [{"l": "Find My iPhone", "v": "On", "go": "findmyiphone"}]}, {"rows": [{"l": "Share My Location", "tog": 1}]}]}
T['findmyiphone'] = {"title": "Find My iPhone", "de": ["findmy", "Find My iPhone"], "groups": [
  {"rows": [{"l": "Find My iPhone", "tog": 1}], "f": "Locate, lock, or erase this iPhone and supported accessories. This iPhone cannot be erased and reactivated without your password."},
  {"rows": [{"l": "Find My network", "tog": 1}], "f": "Participating in the Find My network lets you locate this iPhone even when it’s offline."},
  {"rows": [{"l": "Send Last Location", "tog": 0}], "f": "Automatically send the location of this iPhone to Apple when the battery is critically low."}]}
T['sos'] = pega('v18', 'sos'); T['medicalid'] = pega('v18', 'medicalid'); acha(T['medicalid'], 'Show When Locked')['tog'] = 0
T['recovery'] = {"title": "Recovery Contacts", "de": ["signin", "Recovery Contacts"], "intro": "A recovery contact is someone you trust who can help you get back into your account if you ever forget your password.", "groups": [
  {"rows": [{"l": "Add Recovery Contact", "blue": 1}]}]}
T['phoneset'] = pega('v35', 'phoneset')
T['actionbutton'] = pega('v23', 'actionbutton')
T['battery'] = pega('v27', 'battery'); T['charging'] = pega('v27', 'charging')
T['battery']['groups'][0]['rows'].insert(0, {"l": "Battery Percentage", "tog": 0})
T['tracking'] = json.load(open(TELAS + '/v49.json'))['telas']['tracking']
T['notifications'] = pega('v14', 'notifications'); T['previews'] = pega('v14', 'previews')
T['olddevice'] = pega('v31', 'olddevice'); T['appleacct'] = pega('v31', 'appleacct')
grava(53, T, titulo_resumo='First 13 things to do', rod='Start with number 2',
      )
acha(T["appleacct"], "Find My")["go"] = "findmy"; grava(53, T, titulo_resumo="First 13 things to do", rod="Start with number 2")
