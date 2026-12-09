// Telas do iPhone (Ajustes, iOS 26) usadas nos vídeos do Walt.
// row: {l: rótulo, ic: [cor, glifo], v: valor, to: tela destino, tog: true/false, chk: true/false, red: botão vermelho, sub: texto menor}
// grupo: {h: cabeçalho, f: rodapé, rows: [...], cls: classe extra}
const C = {gray:'#8E8E93', blue:'#007AFF', red:'#FF3B30', green:'#34C759', orange:'#FF9500', purple:'#5856D6', indigo:'#5E5CE6', pink:'#FF2D55', teal:'#30B0C7', yellow:'#FFCC00', dark:'#1C1C1E'};
const TELAS = {
  settings: {titulo: 'Settings', grande: true, busca: true, perfil: true, grupos: [
    {rows: [{l:'Wi-Fi', ic:[C.blue,'◉'], v:'Home'}, {l:'Bluetooth', ic:[C.blue,'ᛒ'], v:'On'}, {l:'Cellular', ic:[C.green,'▮'],}, {l:'Battery', ic:[C.green,'▭']}]},
    {rows: [{l:'General', ic:[C.gray,'⚙'], to:'general'}, {l:'Accessibility', ic:[C.blue,'♿'], to:'accessibility'}, {l:'Camera', ic:[C.gray,'◎']}, {l:'Control Center', ic:[C.gray,'☰']}, {l:'Display & Brightness', ic:[C.blue,'☀']}, {l:'Home Screen & App Library', ic:[C.indigo,'▦']}, {l:'Search', ic:[C.gray,'⌕']}, {l:'Apple Intelligence & Siri', ic:[C.dark,'◐'], to:'siri'}, {l:'StandBy', ic:[C.dark,'◑']}, {l:'Wallpaper', ic:[C.teal,'✿']}]},
    {rows: [{l:'Notifications', ic:[C.red,'●'], to:'notifications'}, {l:'Sounds & Haptics', ic:[C.pink,'♪']}, {l:'Focus', ic:[C.indigo,'☾']}, {l:'Screen Time', ic:[C.indigo,'⧗']}]},
    {rows: [{l:'Face ID & Passcode', ic:[C.green,'☺']}, {l:'Emergency SOS', ic:[C.red,'SOS']}, {l:'Privacy & Security', ic:[C.blue,'✋'], to:'privacy'}]},
    {rows: [{l:'Game Center', ic:[C.pink,'◈']}, {l:'iCloud', ic:[C.blue,'☁'], to:'icloudphotos'}, {l:'Wallet & Apple Pay', ic:[C.dark,'▤']}]},
    {rows: [{l:'Apps', ic:[C.purple,'▦'], to:'apps'}]},
  ]},
  privacy: {titulo: 'Privacy & Security', voltar: 'Settings', grupos: [
    {rows: [{l:'Location Services', ic:[C.blue,'➤'], v:'On', to:'location'}, {l:'Tracking', ic:[C.orange,'⇢'], to:'tracking'}]},
    {rows: [{l:'Calendars', ic:[C.red,'▦']}, {l:'Contacts', ic:[C.gray,'☺']}, {l:'Files & Folders', ic:[C.blue,'▤']}, {l:'Health', ic:[C.pink,'♥']}, {l:'Microphone', ic:[C.orange,'◖'], to:'microphone'}, {l:'Photos', ic:[C.yellow,'✿']}, {l:'Speech Recognition', ic:[C.gray,'◍'], to:'speechrec'}, {l:'Camera', ic:[C.gray,'◎']}]},
    {rows: [{l:'Safety Check', ic:[C.blue,'☂']}, {l:'Sensitive Content Warning', ic:[C.blue,'◬'], v:'Off'}]},
    {rows: [{l:'Analytics & Improvements', ic:null, to:'analytics'}, {l:'Apple Advertising', ic:null, to:'ads'}], cls:'noicon'},
    {rows: [{l:'App Privacy Report', ic:null, to:'privacyreport'}], cls:'noicon'},
    {rows: [{l:'Lockdown Mode', ic:null, v:'Off'}], cls:'noicon'},
  ]},
  microphone: {titulo: 'Microphone', voltar: 'Privacy & Security', grupos: [
    {rows: [{l:'WhatsApp', ic:[C.green,'✆'], tog:true}, {l:'Coupons Daily', ic:[C.orange,'%'], tog:true}, {l:'FaceTime', ic:[C.green,'▶'], tog:true}, {l:'Puzzle Garden', ic:[C.green,'✿'], tog:true}, {l:'Voice Memos', ic:[C.dark,'◉'], tog:true}, {l:'Weather Plus', ic:[C.blue,'☁'], tog:true}, {l:'ShopSmart', ic:[C.red,'▤'], tog:false}], f:'Applications that have requested access to the microphone will appear here.'},
  ]},
  siri: {titulo: 'Apple Intelligence & Siri', voltar: 'Settings', grupos: [
    {h:'Siri Requests', rows: [{l:'Talk & Type to Siri', v:'"Siri" or "Hey Siri"', to:'talksiri'}, {l:'Siri Responses'}, {l:'Allow Siri When Locked', tog:true}, {l:'Language', v:'English (US)'}, {l:'Voice', v:'American (Voice 4)'}, {l:'Siri & Dictation History', to:'sirihistory'}, {l:'Messaging with Siri'}]},
    {h:'Suggestions', rows: [{l:'Suggest Apps Before Searching', tog:true}, {l:'Reset Hidden Suggestions'}, {l:'Allow Notifications', tog:true}]},
  ]},
  talksiri: {titulo: 'Talk & Type to Siri', voltar: 'Back', grupos: [
    {h:'Talk to Siri', rows: [{l:'"Siri" or "Hey Siri"', chk:true}, {l:'"Hey Siri"', chk:false}, {l:'Off', chk:false}], f:'Talk to Siri by saying "Siri" or "Hey Siri". You can also press and hold the side button.'},
    {rows: [{l:'Press Side Button for Siri', tog:true}]},
  ]},
  sirihistory: {titulo: 'Siri & Dictation History', voltar: 'Back', grupos: [
    {rows: [{l:'Delete Siri & Dictation History', blue:true}], f:'Delete Siri and Dictation interactions currently associated with this iPhone from Apple servers.'},
  ]},
  privacyreport: {titulo: 'App Privacy Report', voltar: 'Privacy & Security', grupos: [
    {h:'Data & Sensor Access', rows: [{l:'Coupons Daily', ic:[C.orange,'%'], sub:'Microphone, Location · 2 hours ago'}, {l:'Puzzle Garden', ic:[C.green,'✿'], sub:'Microphone, Contacts · Yesterday'}, {l:'Weather Plus', ic:[C.blue,'☁'], sub:'Location · 10 minutes ago'}, {l:'WhatsApp', ic:[C.green,'✆'], sub:'Microphone, Camera · Today'}]},
    {h:'App Network Activity', rows: [{l:'Coupons Daily', ic:[C.orange,'%'], sub:'41 domains'}, {l:'Puzzle Garden', ic:[C.green,'✿'], sub:'27 domains'}]},
    {rows: [{l:'Turn Off App Privacy Report', red:true}], cls:'plain'},
  ]},
  callblocking: {titulo: 'Call Blocking & Identification', voltar: 'Phone', grupos: [
    {h:'Allow these apps to block calls and provide caller ID', rows: [{l:'Carrier Spam Filter', ic:[C.red,'⛨'], tog:false}], f:'Apps from your phone company or the App Store that filter spam calls appear here after you install them.'},
    {rows: [{l:'Blocked Contacts'}]},
  ]},
  recents: {titulo: 'Recents', grande: true, grupos: [
    {rows: [{l:'(555) 301-7788', sub:'Unknown · Spam Likely', v:'9:12 AM', to:'info'}, {l:'Mary (daughter)', sub:'mobile', v:'8:40 AM'}, {l:'(555) 884-1290', sub:'Unknown', v:'Yesterday'}, {l:'Dr. Patel Office', sub:'work', v:'Yesterday'}, {l:'(555) 662-0415', sub:'Unknown', v:'Monday'}, {l:'Tom (grandson)', sub:'mobile', v:'Sunday'}]},
  ]},
  info: {titulo: '(555) 301-7788', voltar: 'Recents', grupos: [
    {rows: [{l:'Today 9:12 AM', sub:'Incoming call · 0 seconds'}]},
    {rows: [{l:'Send Message', blue:true}, {l:'Create New Contact', blue:true}, {l:'Add to Existing Contact', blue:true}]},
    {rows: [{l:'Block Caller', red:true}], cls:'plain'},
  ]},
  storage: {titulo: 'iPhone Storage', voltar: 'General', grupos: [
    {rows: [{l:'bar', html:'<div style="width:100%;padding:14px 0"><div style="display:flex;justify-content:space-between;font:600 17px Inter"><span>iPhone</span><span style=\"color:#8E8E93;font-weight:400\">121.4 GB of 128 GB used</span></div><div style="display:flex;height:22px;border-radius:6px;overflow:hidden;margin:10px 0 8px;background:#E5E5EA"><i style="width:38%;background:#FF9500"></i><i style="width:22%;background:#34C759"></i><i style="width:14%;background:#FF3B30"></i><i style="width:10%;background:#007AFF"></i><i style="width:11%;background:#8E8E93"></i></div><div style="font:400 13px Inter;color:#6D6D72">● Photos&nbsp; ● Messages&nbsp; ● Apps&nbsp; ● iOS&nbsp; ● System Data</div></div>'}]},
    {h:'Recommendations', rows: [{l:'Review Personal Videos', sub:'Save up to 18.6 GB', blue:true}, {l:'Review Large Attachments', sub:'Save up to 9.2 GB', blue:true}, {l:'Offload Unused Apps', sub:'Save up to 4.1 GB', blue:true}]},
    {rows: [{l:'Photos', ic:[C.yellow,'✿'], v:'46.2 GB'}, {l:'Messages', ic:[C.green,'✉'], v:'26.8 GB'}, {l:'Puzzle Garden', ic:[C.green,'✿'], v:'3.9 GB'}, {l:'Coupons Daily', ic:[C.orange,'%'], v:'1.2 GB'}, {l:'Maps', ic:[C.green,'➤'], v:'640 MB'}]},
  ]},
  videos: {titulo: 'Personal Videos', voltar: 'iPhone Storage', grupos: [
    {rows: [{l:'Pocket (by accident)', sub:'14 min · Jun 3', v:'4.8 GB'}, {l:'Fishing trip', sub:'21 min · Aug 12', v:'3.9 GB'}, {l:'Ceiling (by accident)', sub:'9 min · Mar 9', v:'2.6 GB'}, {l:"Emma's recital", sub:'11 min · May 20', v:'2.4 GB'}, {l:'Backyard birds', sub:'6 min · Apr 2', v:'1.7 GB'}], f:'Deleted videos stay in Recently Deleted for 30 days.'},
  ]},
  keepmsg: {titulo: 'Keep Messages', voltar: 'Messages', grupos: [
    {rows: [{l:'30 Days', chk:false}, {l:'1 Year', chk:false}, {l:'Forever', chk:true}]},
  ]},
  appstore: {titulo: 'App Store', voltar: 'Apps', grupos: [
    {h:'Automatic Downloads', rows: [{l:'Apps', tog:true}, {l:'App Updates', tog:true}]},
    {h:'Cellular Data', rows: [{l:'Automatic Downloads', tog:false}, {l:'App Downloads', v:'Ask If Over 200 MB'}]},
    {rows: [{l:'Video Autoplay', v:'On'}, {l:'In-App Ratings & Reviews', tog:true}]},
    {rows: [{l:'Offload Unused Apps', tog:false}], f:'Automatically remove unused apps, but keep all documents and data. Reinstalling the app will restore your data.'},
  ]},
  icloudphotos: {titulo: 'Photos', voltar: 'iCloud', grupos: [
    {rows: [{l:'Sync this iPhone', tog:true}]},
    {rows: [{l:'Optimize iPhone Storage', chk:false}, {l:'Download and Keep Originals', chk:true}], f:'If your iPhone is low on space, full-resolution photos and videos are replaced with smaller versions. Full versions stay in iCloud.'},
  ]},
  msglist: {titulo: 'Messages', grande: true, busca: true, grupos: [
    {rows: [{l:'USPS', sub:'usps-notice@mail-delivery.cc · Your package could not be delivered…', v:'7:58 AM', to:'scamtext'}, {l:'Mary (daughter)', sub:'See you Sunday! ❤️', v:'7:31 AM'}, {l:'E-ZPass', sub:'+63 917 555 0142 · Unpaid toll: $4.15. Pay today to avoid…', v:'Yesterday'}, {l:'+1 (415) 555-0199', sub:'Hi, is this Linda? Are we still on for dinner?', v:'Yesterday'}, {l:'28734', sub:'Your code is 551 902. Do not share it with anyone.', v:'Monday'}, {l:'Tom (grandson)', sub:'Thanks Grandpa!', v:'Sunday'}]},
  ]},
  scamtext: {titulo: 'usps-notice@mail-delivery.cc', voltar: 'Messages', grupos: [
    {rows: [{l:'bubble', html:'<div style="width:100%;padding:18px 0 6px"><div style="text-align:center;font:400 13px Inter;color:#8E8E93;margin-bottom:10px">Text Message · Today 7:58 AM</div><div style="background:#E9E9EB;border-radius:20px;padding:12px 16px;font:400 18px Inter;line-height:1.35;max-width:88%">USPS: Your package could not be delivered due to an incomplete address. Please update within 12 hours: <span style="color:#007AFF">usps-redelivery-help.com/track</span></div><div style="font:400 13px Inter;color:#8E8E93;margin:10px 4px 0">The sender is not in your contact list.</div></div>'}], cls:'plain'},
    {rows: [{l:'Report Junk', blue:true}], f:'Report Junk sends the sender and message to Apple and your carrier, and deletes it from this device.'},
  ]},
  weatherloc: {titulo: 'Weather', voltar: 'Location Services', grupos: [
    {h:'Allow Location Access', rows: [{l:'Never', chk:false}, {l:'Ask Next Time Or When I Share', chk:false}, {l:'While Using the App', chk:false}, {l:'Always', chk:true}], f:'App explanation: "Your location is used to show local weather."'},
    {rows: [{l:'Precise Location', tog:true}]},
  ]},
  sharemyloc: {titulo: 'Share My Location', voltar: 'Location Services', grupos: [
    {rows: [{l:'Share My Location', tog:true}], f:'Family members and friends you share your location with in Find My can see where you are.'},
    {h:'Sharing With', rows: [{l:'Mary (daughter)', sub:'Since 2023'}, {l:'Old phone (iPhone 8)', sub:'Since 2019'}]},
  ]},
  accessibility: {titulo: 'Accessibility', voltar: 'Settings', grupos: [
    {h:'Vision', rows: [{l:'VoiceOver', v:'Off'}, {l:'Zoom', v:'Off'}, {l:'Display & Text Size'}, {l:'Spoken Content'}]},
    {h:'Physical and Motor', rows: [{l:'Touch'}, {l:'Face ID & Attention'}, {l:'Voice Control', v:'Off'}, {l:'Side Button'}]},
    {h:'Hearing', rows: [{l:'Hearing Devices'}, {l:'Sound Recognition', v:'On', to:'soundrec'}, {l:'Audio & Visual'}, {l:'Subtitles & Captioning'}]},
  ]},
  soundrec: {titulo: 'Sound Recognition', voltar: 'Accessibility', grupos: [
    {rows: [{l:'Sound Recognition', tog:true}], f:'Your iPhone will continuously listen for certain sounds, and using on-device intelligence, will notify you when sounds may be recognized.'},
    {rows: [{l:'Sounds', v:'Doorbell, Baby Crying'}]},
  ]},
  speechrec: {titulo: 'Speech Recognition', voltar: 'Privacy & Security', grupos: [
    {rows: [{l:'WhatsApp', ic:[C.green,'✆'], tog:true}, {l:'Coupons Daily', ic:[C.orange,'%'], tog:true}, {l:'Notes Pro', ic:[C.yellow,'✎'], tog:true}], f:'Applications that have requested access to speech recognition will appear here.'},
  ]},
  analytics: {titulo: 'Analytics & Improvements', voltar: 'Privacy & Security', grupos: [
    {rows: [{l:'Share iPhone Analytics', tog:true}], f:'Help Apple improve its products and services by automatically sending daily diagnostic and usage data.'},
    {rows: [{l:'Share iCloud Analytics', tog:true}, {l:'Improve Health & Activity', tog:false}, {l:'Improve Siri & Dictation', tog:true}]},
    {rows: [{l:'Analytics Data', to:null}]},
  ]},
  location: {titulo: 'Location Services', voltar: 'Privacy & Security', grupos: [
    {rows: [{l:'Location Services', tog:true}], f:'Location Services uses GPS, Bluetooth, and Wi-Fi to determine your approximate location.'},
    {rows: [{l:'Location Alerts'}]},
    {rows: [{l:'Share My Location', to:'sharemyloc'}]},
    {rows: [{l:'Camera', ic:[C.gray,'◎'], v:'While Using'}, {l:'Maps', ic:[C.green,'➤'], v:'While Using'}, {l:'Photos', ic:[C.yellow,'✿'], v:'Never'}, {l:'Siri', ic:[C.dark,'◐'], v:'Ask'}, {l:'Weather', ic:[C.blue,'☁'], v:'Always', to:'weatherloc'}, {l:'Find My', ic:[C.green,'◉'], v:'While Using'}, {l:'System Services', ic:[C.gray,'⚙'], to:'sysservices'}]},
  ]},
  sysservices: {titulo: 'System Services', voltar: 'Location Services', grupos: [
    {rows: [{l:'Cellular Network Search', tog:true}, {l:'Compass Calibration', tog:true}, {l:'Emergency Calls & SOS', tog:true}, {l:'Find My iPhone', tog:true}, {l:'HomeKit', tog:true}, {l:'Location-Based Alerts', tog:true}, {l:'Networking & Wireless', tog:true}, {l:'Setting Time Zone', tog:true}, {l:'System Customization', tog:true}]},
    {rows: [{l:'Significant Locations & Routes', v:'On', to:'siglocs'}]},
    {h:'Product Improvement', rows: [{l:'iPhone Analytics', tog:true}, {l:'Routing & Traffic', tog:true}, {l:'Improve Maps', tog:true}]},
  ]},
  siglocs: {titulo: 'Significant Locations & Routes', voltar: 'System Services', grupos: [
    {rows: [{l:'Significant Locations & Routes', tog:true}], f:'Allow iPhone to learn places and routes significant to you. This data is stored on your device.'},
    {h:'Records', cls:'records', rows: [{l:'Home', sub:'214 visits · Today'}, {l:'Pharmacy', sub:'31 visits · Yesterday'}, {l:"Doctor's Office", sub:'12 visits · Nov 18'}, {l:'Church', sub:'48 visits · Sunday'}, {l:'Grocery Store', sub:'66 visits · Nov 22'}], cls2:'plain'},
    {rows: [{l:'Clear History…', red:true}], cls:'plain'},
  ]},
  ads: {titulo: 'Apple Advertising', voltar: 'Privacy & Security', grupos: [
    {rows: [{l:'Personalized Ads', tog:true}], f:'Turning off Personalized Ads will limit Apple’s ability to deliver relevant ads to you. It does not reduce the number of ads you receive.'},
    {rows: [{l:'View Ad Targeting Information'}]},
  ]},
  tracking: {titulo: 'Tracking', voltar: 'Privacy & Security', grupos: [
    {rows: [{l:'Allow Apps to Request to Track', tog:true}], f:'Allow apps to ask to track your activity across other companies’ apps and websites.'},
    {rows: [{l:'Coupons Daily', ic:[C.orange,'%'], tog:true}, {l:'Puzzle Garden', ic:[C.green,'✿'], tog:true}, {l:'Weather Plus', ic:[C.blue,'☁'], tog:false}]},
  ]},
  apps: {titulo: 'Apps', voltar: 'Settings', grupos: [
    {rows: [{l:'Default Apps', ic:[C.gray,'✓']}, {l:'Hidden Apps', ic:[C.gray,'◌']}]},
    {rows: [{l:'App Store', ic:[C.blue,'A'], to:'appstore'}, {l:'Books', ic:[C.orange,'▤']}, {l:'Calendar', ic:[C.red,'26']}, {l:'Camera', ic:[C.gray,'◎']}, {l:'Clock', ic:[C.dark,'◷']}, {l:'Contacts', ic:[C.gray,'☺']}, {l:'FaceTime', ic:[C.green,'▶']}, {l:'Files', ic:[C.blue,'▤']}, {l:'Health', ic:[C.pink,'♥']}, {l:'Mail', ic:[C.blue,'✉']}, {l:'Maps', ic:[C.green,'➤']}, {l:'Messages', ic:[C.green,'✉'], to:'messages'}, {l:'Music', ic:[C.pink,'♪']}, {l:'Notes', ic:[C.yellow,'✎']}, {l:'Phone', ic:[C.green,'✆'], to:'phone'}, {l:'Photos', ic:[C.yellow,'✿']}, {l:'Safari', ic:[C.blue,'◎']}, {l:'Weather', ic:[C.blue,'☁']}]},
  ]},
  phone: {titulo: 'Phone', voltar: 'Apps', grupos: [
    {rows: [{l:'My Number', v:'+1 (555) 010-2468'}]},
    {h:'Calls', rows: [{l:'Live Voicemail', tog:true}, {l:'Respond with Text'}, {l:'Call Forwarding'}, {l:'Call Waiting'}, {l:'Show My Caller ID'}]},
    {h:'Screening', rows: [{l:'Screen Unknown Callers', v:'Never', to:'screencallers'}, {l:'Call Blocking & Identification', to:'callblocking'}, {l:'Blocked Contacts'}]},
    {rows: [{l:'SMS/Call Reporting'}]},
  ]},
  screencallers: {titulo: 'Screen Unknown Callers', voltar: 'Phone', grupos: [
    {rows: [{l:'Never', chk:true}, {l:'Ask Reason for Calling', chk:false}, {l:'Silence', chk:false}], f:'Silence: calls from numbers not in your contacts are silenced and sent to voicemail. Callers in your contacts still ring.'},
  ]},
  notifications: {titulo: 'Notifications', voltar: 'Settings', grupos: [
    {h:'Display As', rows: [{l:'Stack', v:''}]},
    {rows: [{l:'Scheduled Summary', v:'Off'}, {l:'Show Previews', v:'Always', to:'previews'}, {l:'Screen Sharing', v:'Notifications Off'}]},
    {h:'Siri', rows: [{l:'Announce Notifications'}, {l:'Siri Suggestions'}]},
    {h:'Notification Style', rows: [{l:'Calendar', ic:[C.red,'26'], sub:'Banners, Sounds, Badges'}, {l:'Mail', ic:[C.blue,'✉'], sub:'Banners, Sounds, Badges'}, {l:'Messages', ic:[C.green,'✉'], sub:'Banners, Sounds, Badges'}]},
  ]},
  previews: {titulo: 'Show Previews', voltar: 'Notifications', grupos: [
    {rows: [{l:'Always', chk:true}, {l:'When Unlocked', chk:false}, {l:'Never', chk:false}]},
  ]},
  general: {titulo: 'General', voltar: 'Settings', grupos: [
    {rows: [{l:'About'}, {l:'Software Update'}]},
    {rows: [{l:'iPhone Storage', to:'storage'}]},
    {rows: [{l:'AirDrop'}, {l:'AirPlay & Continuity'}, {l:'Picture in Picture'}]},
    {rows: [{l:'AutoFill & Passwords'}, {l:'Background App Refresh', to:'bgrefresh'}, {l:'Date & Time'}, {l:'Dictionary'}, {l:'Fonts'}, {l:'Keyboard'}, {l:'Language & Region'}]},
    {rows: [{l:'VPN & Device Management'}]},
    {rows: [{l:'Legal & Regulatory'}]},
    {rows: [{l:'Transfer or Reset iPhone'}, {l:'Shut Down', blue:true}]},
  ]},
  bgrefresh: {titulo: 'Background App Refresh', voltar: 'General', grupos: [
    {rows: [{l:'Background App Refresh', v:'Wi-Fi & Cellular Data', to:'bgopts'}], f:'Allow apps to refresh their content when on Wi-Fi or cellular in the background.'},
    {rows: [{l:'Books', ic:[C.orange,'▤'], tog:true}, {l:'Coupons Daily', ic:[C.orange,'%'], tog:true}, {l:'Mail', ic:[C.blue,'✉'], tog:true}, {l:'Maps', ic:[C.green,'➤'], tog:true}, {l:'Puzzle Garden', ic:[C.green,'✿'], tog:true}, {l:'Weather', ic:[C.blue,'☁'], tog:true}]},
  ]},
  bgopts: {titulo: 'Background App Refresh', voltar: 'Back', grupos: [
    {rows: [{l:'Off', chk:false}, {l:'Wi-Fi', chk:false}, {l:'Wi-Fi & Cellular Data', chk:true}]},
  ]},
  messages: {titulo: 'Messages', voltar: 'Apps', grupos: [
    {h:'Allow Messages to Access', rows: [{l:'Siri & Search', ic:[C.dark,'◐']}, {l:'Notifications', ic:[C.red,'●'], sub:'Banners, Sounds, Badges'}]},
    {rows: [{l:'iMessage', tog:true}, {l:'Shared with You', v:'On'}, {l:'Show Contact Photos', tog:true}, {l:'Text Message Forwarding'}]},
    {rows: [{l:'Send Read Receipts', tog:false}, {l:'Send as Text Message', tog:true}, {l:'Show Subject Field', tog:false}]},
    {h:'Message History', rows: [{l:'Keep Messages', v:'Forever', to:'keepmsg'}]},
    {h:'Message Filtering', rows: [{l:'Screen Unknown Senders', tog:false}, {l:'Filter Spam', tog:true}], f:'Sort messages from people who are not in your contacts into a separate list.'},
  ]},
};
const HOME_APPS = [
  ['FaceTime',C.green,'▶'],['Calendar','#fff','26'],['Photos','#fff','✿'],['Camera',C.gray,'◎'],
  ['Mail',C.blue,'✉'],['Notes',C.yellow,'✎'],['Reminders','#fff','☰'],['Clock',C.dark,'◷'],
  ['Weather',C.blue,'☁'],['Maps',C.green,'➤'],['Health','#fff','♥'],['Wallet',C.dark,'▤'],
  ['App Store',C.blue,'A'],['Books',C.orange,'▤'],['Contacts',C.gray,'☺'],['Settings','#8E8E93','⚙'],
];
