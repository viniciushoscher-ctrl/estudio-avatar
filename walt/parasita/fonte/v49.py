from pecas_telas import *
T = {}
T['analytics'] = pega('v10', 'analytics')
acha(T['analytics'], 'Improve Siri & Dictation')['tog'] = 1
T['advertising'] = {"title": "Apple Advertising", "de": ["privacy", "Apple Advertising"], "groups": [
  {"rows": [{"l": "Personalized Ads", "tog": 1}], "f": "Turning off Personalized Ads will limit Apple’s ability to deliver relevant ads to you. It may not decrease the number of ads you receive. <a>About Apple Advertising &amp; Privacy…</a>"},
  {"rows": [{"l": "View Ad Targeting Information"}]}]}
T['tracking'] = {"title": "Tracking", "de": ["privacy", "Tracking"], "groups": [
  {"rows": [{"l": "Allow Apps to Request to Track", "tog": 1}], "f": "Allow apps to ask to track your activity across other companies’ apps and websites. When this is off, all new app tracking requests are automatically denied. <a>Learn more…</a>"},
  {"l": "Apps that have asked", "rows": [{"l": "Coupon Hub", "ic": "L:CH:#E5484D", "tog": 1}, {"l": "Word Garden", "ic": "L:WG:#2E9E5B", "tog": 0}, {"l": "Daily Puzzles", "ic": "L:DP:#5B6CFF", "tog": 1}], "f": "Apps that have asked for permission to track your activity will appear here."}]}
T['locservices'] = pega('v21', 'locservices')
acha(T['locservices'], 'Weather')['go'] = 'loc-weather'
T['systemservices'] = pega('v21', 'systemservices')
r = acha(T['systemservices'], 'Significant Locations'); r['l'] = 'Significant Locations & Routes'; r['v'] = 'On'; r['go'] = 'sigloc'
T['sigloc'] = copy.deepcopy(EXTRA['sigloc']); T['sigloc']['de'] = ['systemservices', 'Significant Locations & Routes']
T['sigloc']['groups'][1]['l'] = 'Summary'
T['notifications'] = pega('v14', 'notifications'); T['previews'] = pega('v14', 'previews')
T['loc-weather'] = {"title": "Weather", "de": ["locservices", "Weather"], "groups": [
  {"h": "Allow Location Access", "rows": [{"l": "Never", "ck": 0}, {"l": "Ask Next Time Or When I Share", "ck": 0}, {"l": "While Using the App", "ck": 0, "vk_on": {"locservices|Weather": "While Using"}}, {"l": "While Using the App or Widgets", "ck": 0}, {"l": "Always", "ck": 1}], "f": "App explanation: “Your location is used to show local weather and send you alerts about severe weather where you are.”"},
  {"rows": [{"l": "Precise Location", "tog": 1}], "f": "Allows apps to use your specific location. With this setting off, apps can only determine your approximate location."}]}
T['facepass'] = pega('v46', 'facepass')
acha(T['facepass'], 'Siri')['tog'] = 1; acha(T['facepass'], 'Reply with Message')['tog'] = 1
grava(49, T, titulo_resumo='7 settings to turn off', rod='Do number 4 tonight')
