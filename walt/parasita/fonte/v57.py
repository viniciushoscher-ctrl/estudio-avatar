from pecas_telas import *
T = {}
for k in ['photos', 'photosapp', 'contacts', 'contactsapp', 'localnet', 'applist']: T[k] = pega('v25', k)
acha(T['applist'], 'Coupon Hunter')['go'] = 'pasteperm'
T['pasteperm'] = {"title": "Coupon Hunter", "de": ["applist", "Coupon Hunter"], "groups": [
  {"h": "Allow Coupon Hunter to Access", "rows": [{"l": "Location", "ic": "location", "v": "While Using"}, {"l": "Notifications", "ic": "notifications", "sub": "Banners, Sounds, Badges"}, {"l": "Background App Refresh", "ic": "bgrefresh", "tog": 1}]},
  {"h": "Paste from Other Apps", "rows": [{"l": "Ask", "ck": 0}, {"l": "Deny", "ck": 0}, {"l": "Allow", "ck": 1}]}]}
T['journaling'] = {"title": "Journaling Suggestions", "de": ["privacy", "Journaling Suggestions"], "groups": [
  {"rows": [{"l": "Discoverable by Others", "tog": 1}], "f": "Allow people nearby who have you in their contacts to be notified when you're with them, to improve their journaling suggestions."},
  {"h": "Journaling Suggestions", "rows": [{"l": "Prefer Suggestions with Others", "tog": 1}]}]}
C = {"report": {"titulo": "App Privacy Report", "emo": "📹", "corpo": "Coupon Hunter · <b>Photos</b> · 14 times<br>Word Garden · <b>Contacts</b> · 6 times<br>Daily Puzzles · <b>Location</b> · 31 times", "rod": "Like a security camera for your apps", "fundo": FUNDO}}
grava(57, T, C, titulo_resumo='6 scary privacy settings', rod='Do number 1 tonight',
      remendos={"privacy": {"Journaling Suggestions": {"go": "journaling"}}, "settings": {"Apps": {"go": "applist"}}})
