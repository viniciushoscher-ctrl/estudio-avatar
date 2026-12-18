from pecas_telas import *
T = {}
T['siri'] = {"title": "Siri", "de": ["settings", "Siri"], "groups": [
  {"rows": [{"l": "Requests", "v": "“Siri” or “Hey Siri”", "go": "sirireq"}, {"l": "Language", "v": "English (United States)"}, {"l": "Voice", "v": "American (Voice 4)"}, {"l": "Responses"}]},
  {"rows": [{"l": "My Information", "v": "Walt Harper"}]},
  {"h": "Visual Intelligence", "rows": [{"l": "Automatic Visual Look Up", "tog": 1}]},
  {"rows": [{"l": "Excluded Apps", "v": "None"}], "f": "Siri, Search, and suggestions won’t use the apps you add here."},
  {"h": "Suggestions", "rows": [{"l": "Allow Notifications", "tog": 1}, {"l": "Show in App Library", "tog": 1}, {"l": "Show When Sharing", "tog": 1}, {"l": "Show Listening Suggestions", "tog": 1}]}]}
T['sirireq'] = {"title": "Requests", "de": ["siri", "Requests"], "groups": [
  {"h": "Listen for", "rows": [{"l": "“Siri” or “Hey Siri”", "ck": 1}, {"l": "“Hey Siri”", "ck": 0}, {"l": "Off", "ck": 0, "vk_on": {"siri|Requests": "Off"}}], "f": "Siri can be activated when you say “Siri” or “Hey Siri.”"},
  {"rows": [{"l": "Press Side Button for Siri", "tog": 1}]}]}
T['analytics'] = pega('v10', 'analytics')
g = T['analytics']['groups'][1]['rows']
acha(T['analytics'], 'Improve Siri & Dictation')['tog'] = 1
g.insert(2, {"l": "Improve Siri & Apple Intelligence", "tog": 1})
T['mic'] = {"title": "Microphone", "de": ["privacy", "Microphone"], "groups": [
  {"rows": [{"l": "Coupon Hub", "ic": "L:CH:#E5484D", "tog": 1}, {"l": "Daily Puzzles", "ic": "L:DP:#5B6CFF", "tog": 1}, {"l": "FaceTime", "ic": "facetime", "tog": 1}, {"l": "Hearing Helper", "ic": "L:HH:#2E9E5B", "tog": 1}, {"l": "Shopping Pal", "ic": "L:SP:#F59E0B", "tog": 1}, {"l": "Voice Memos", "ic": "L:VM:#3A3A3C", "tog": 1}, {"l": "Weather Radar Pro", "ic": "L:WR:#0A84FF", "tog": 1}],
   "f": "Applications that have requested access to the microphone will appear here."}]}
T['speech'] = {"title": "Speech Recognition", "de": ["privacy", "Speech Recognition"], "groups": [
  {"rows": [{"l": "Notes Plus", "ic": "L:NP:#FFCC00", "tog": 1}, {"l": "Shopping Pal", "ic": "L:SP:#F59E0B", "tog": 1}],
   "f": "Apps that have requested access to speech recognition will appear here. Speech recognition may send recordings to Apple to process your requests."}]}
F = FUNDO
C = {
 "dot": {"tipo": "html", "fundo": F, "html": "<div style='position:absolute;left:160px;right:160px;top:520px;height:380px;border-radius:190px;background:#000;border:14px solid #2c2c2e'><div style='position:absolute;left:120px;top:110px;font:600 130px Inter;color:#fff'>9:41</div><div style='position:absolute;left:600px;top:100px;width:420px;height:150px;border-radius:75px;background:#111'></div><div style='position:absolute;left:1070px;top:140px;width:70px;height:70px;border-radius:35px;background:#FF9500;box-shadow:0 0 0 22px rgba(255,149,0,.25)'></div></div><div style='position:absolute;left:0;right:0;top:1060px;text-align:center;font:800 120px Inter;color:#FF9F0A'>Orange dot</div><div style='position:absolute;left:0;right:0;top:1230px;text-align:center;font:500 80px Inter;color:#fff'>= the microphone is on</div>"},
 "dotgreen": {"tipo": "html", "fundo": F, "html": "<div style='position:absolute;left:160px;right:160px;top:520px;height:380px;border-radius:190px;background:#000;border:14px solid #2c2c2e'><div style='position:absolute;left:120px;top:110px;font:600 130px Inter;color:#fff'>9:41</div><div style='position:absolute;left:600px;top:100px;width:420px;height:150px;border-radius:75px;background:#111'></div><div style='position:absolute;left:1070px;top:140px;width:70px;height:70px;border-radius:35px;background:#30D158;box-shadow:0 0 0 22px rgba(48,209,88,.25)'></div></div><div style='position:absolute;left:0;right:0;top:1060px;text-align:center;font:800 120px Inter;color:#30D158'>Green dot</div><div style='position:absolute;left:0;right:0;top:1230px;text-align:center;font:500 80px Inter;color:#fff'>= the camera is on</div>"},
 "ccdot": {"titulo": "Who is listening?", "emo": "🎙️", "corpo": "Swipe down from the <b>top right</b>.<br>At the top of Control Center:<br><b style='color:#FF9F0A'>Microphone · Coupon Hub</b>", "rod": "Then turn that app off in Settings › Privacy & Security › Microphone", "fundo": F},
}
grava(51, T, C, titulo_resumo='Your phone is listening', rod='Do number 3 tonight',
      remendos={"settings": {"Apple Intelligence & Siri": {"l": "Siri", "go": "siri"}},
                "privacy": {"Microphone": {"go": "mic"}, "Speech Recognition": {"go": "speech"}}})
