// Telas do iPhone fiel (iOS 26, modo escuro, pixels nativos 1170x2532) para os vídeos 5–8 do Walt.
// Formato do motor do vídeo 9: grupos {h, f, cls, rows:[...]}; linhas {l, ic, v, to, tog(bool), chk(bool), blue, red, sub, noic, nochev, html, msg}
// ic: nome de icones/*.png (ícones reais recortados), 'app:x' = apps/x.png (ícone real de app), ou um ícone desenhado (DRAWN).
// tog/chk viram chaves "tela|rótulo" no palco e no gerador de eventos.
const T = {
 settings:{title:'Settings',search:true,prof:true,groups:[
  {rows:[{l:'Airplane Mode',ic:'airplane',tog:false},{l:'Wi-Fi',ic:'wifi',v:'Home'},{l:'Bluetooth',ic:'bluetooth',v:'On'},{l:'Cellular',ic:'cellular'},{l:'Personal Hotspot',ic:'hotspot',v:'Off'},{l:'Battery',ic:'battery'}]},
  {rows:[{l:'General',ic:'general',to:'general'},{l:'Accessibility',ic:'accessibility'},{l:'Camera',ic:'camera'},{l:'Control Center',ic:'controlcenter'},{l:'Display & Brightness',ic:'display'},{l:'Home Screen & App Library',ic:'homescreen'},{l:'Search',ic:'search'},{l:'Siri',ic:'siri'},{l:'StandBy',ic:'standby'},{l:'Wallpaper',ic:'wallpaper'}]},
  {rows:[{l:'Notifications',ic:'notifications'},{l:'Sounds & Haptics',ic:'sounds'},{l:'Focus',ic:'focus'},{l:'Screen Time',ic:'screentime'}]},
  {rows:[{l:'Face ID & Passcode',ic:'faceid'},{l:'Emergency SOS',ic:'sos'},{l:'Privacy & Security',ic:'privacy',to:'privacy'}]},
  {rows:[{l:'Game Center',ic:'gamecenter'},{l:'iCloud',ic:'icloud',to:'icloudphotos'},{l:'Wallet & Apple Pay',ic:'wallet'}]},
  {rows:[{l:'Apps',ic:'apps',to:'apps'}]}]},
 general:{title:'General',groups:[
  {rows:[{l:'About',noic:1},{l:'Software Update',noic:1}]},
  {rows:[{l:'AppleCare & Warranty',noic:1},{l:'iPhone Storage',noic:1,to:'storage'}]},
  {rows:[{l:'AirDrop',noic:1},{l:'AirPlay & Continuity',noic:1},{l:'Picture in Picture',noic:1}]},
  {rows:[{l:'AutoFill & Passwords',noic:1},{l:'Background App Refresh',noic:1},{l:'Date & Time',noic:1},{l:'Dictionary',noic:1},{l:'Fonts',noic:1},{l:'Keyboard',noic:1},{l:'Language & Region',noic:1}]},
  {rows:[{l:'VPN & Device Management',noic:1}]}]},
 storage:{title:'iPhone Storage',groups:[
  {rows:[{l:'bar',html:'<div class="sbar"><div class="t"><span>iPhone</span><em>121.4 GB of 128 GB used</em></div><div class="b"><i style="width:38%;background:#FF9F0A"></i><i style="width:22%;background:#30D158"></i><i style="width:14%;background:#FF453A"></i><i style="width:10%;background:#0A84FF"></i><i style="width:11%;background:#8E8E93"></i></div><div class="k"><b style="color:#FF9F0A">●</b> Photos <b style="color:#30D158">●</b> Messages <b style="color:#FF453A">●</b> Apps <b style="color:#0A84FF">●</b> iOS <b style="color:#8E8E93">●</b> System Data</div></div>'}]},
  {h:'Recommendations',rows:[{l:'Review Personal Videos',noic:1,sub:'Save up to 18.6 GB',to:'videos'},{l:'Review Large Attachments',noic:1,sub:'Save up to 9.2 GB'},{l:'Offload Unused Apps',noic:1,sub:'Save up to 4.1 GB'}]},
  {rows:[{l:'Photos',ic:'app:photos',v:'46.2 GB'},{l:'Messages',ic:'app:messages',v:'26.8 GB'},{l:'Puzzle Garden',ic:'puzzle',v:'3.9 GB'},{l:'Coupons Daily',ic:'coupons',v:'1.2 GB'},{l:'Books',ic:'app:books',v:'640 MB'}]}]},
 videos:{title:'Personal Videos',groups:[
  {rows:[{l:'Pocket',noic:1,sub:'14 min · by accident · Jun 3',v:'4.8 GB',nochev:1},{l:'Fishing trip',noic:1,sub:'21 min · Aug 12',v:'3.9 GB',nochev:1},{l:'Ceiling',noic:1,sub:'9 min · by accident · Mar 9',v:'2.6 GB',nochev:1},{l:"Emma's recital",noic:1,sub:'11 min · May 20',v:'2.4 GB',nochev:1},{l:'Backyard birds',noic:1,sub:'6 min · Apr 2',v:'1.7 GB',nochev:1}],f:'Deleted videos stay in Recently Deleted for 30 days.'}]},
 apps:{title:'Apps',groups:[
  {rows:[{l:'Default Apps',ic:'defaults'},{l:'Hidden Apps',ic:'hidden'}]},
  {rows:[{l:'App Store',ic:'app:appstore',to:'appstore'},{l:'Books',ic:'app:books'},{l:'Calendar',ic:'calendar'},{l:'Camera',ic:'app:camera'},{l:'Clock',ic:'app:clock'},{l:'Contacts',ic:'contacts'},{l:'FaceTime',ic:'facetime'},{l:'Files',ic:'files'},{l:'Health',ic:'heart'},{l:'Mail',ic:'mail'},{l:'Maps',ic:'maps'},{l:'Messages',ic:'app:messages',to:'messages'},{l:'Music',ic:'app:music'},{l:'Notes',ic:'app:notes'},{l:'Phone',ic:'phone',to:'phone'},{l:'Photos',ic:'app:photos'},{l:'Safari',ic:'app:safari'},{l:'Translate',ic:'app:translate'},{l:'Weather',ic:'app:weather'}]}]},
 phone:{title:'Phone',groups:[
  {rows:[{l:'My Number',noic:1,v:'+1 (555) 010-2468',nochev:1}]},
  {h:'Calls',rows:[{l:'Live Voicemail',noic:1,tog:true},{l:'Respond with Text',noic:1},{l:'Call Forwarding',noic:1},{l:'Call Waiting',noic:1},{l:'Show My Caller ID',noic:1}]},
  {h:'Screening',rows:[{l:'Screen Unknown Callers',noic:1,v:'Never',to:'screencallers'},{l:'Call Blocking & Identification',noic:1,to:'callblocking'},{l:'Blocked Contacts',noic:1}]},
  {rows:[{l:'SMS/Call Reporting',noic:1}]}]},
 screencallers:{title:'Screen Unknown Callers',groups:[
  {rows:[{l:'Never',noic:1,chk:true},{l:'Ask Reason for Calling',noic:1,chk:false},{l:'Silence',noic:1,chk:false}],f:'Silence: calls from numbers not in your contacts are silenced and sent to voicemail, and appear in your call list. Callers in your contacts still ring.'}]},
 callblocking:{title:'Call Blocking & Identification',groups:[
  {h:'Allow these apps to block calls and provide caller ID',rows:[{l:'Carrier Spam Filter',ic:'shield',tog:false}],f:'Apps from your phone company or the App Store that filter spam calls appear here after you install them.'},
  {rows:[{l:'Blocked Contacts',noic:1}]}]},
 recents:{title:'Recents',big:'Recents',groups:[
  {rows:[{l:'(555) 301-7788',noic:1,sub:'Unknown · Spam Likely',v:'9:12 AM',red:1,info:1,to:'info'},{l:'Mary (daughter)',noic:1,sub:'mobile',v:'8:40 AM',info:1},{l:'(555) 884-1290',noic:1,sub:'Unknown',v:'Yesterday',info:1,red:1},{l:'Dr. Patel Office',noic:1,sub:'work',v:'Yesterday',info:1},{l:'(555) 662-0415',noic:1,sub:'Unknown',v:'Monday',info:1},{l:'Tom (grandson)',noic:1,sub:'mobile',v:'Sunday',info:1}]}]},
 info:{title:'',contact:'(555) 301-7788',groups:[
  {rows:[{l:'Today 9:12 AM',noic:1,sub:'Incoming call · 0 seconds',nochev:1}]},
  {rows:[{l:'Send Message',blue:1,noic:1,nochev:1},{l:'Create New Contact',blue:1,noic:1,nochev:1},{l:'Add to Existing Contact',blue:1,noic:1,nochev:1}]},
  {rows:[{l:'Share Contact',blue:1,noic:1,nochev:1}]},
  {rows:[{l:'Block Caller',red:1,noic:1,nochev:1}]}]},
 messages:{title:'Messages',groups:[
  {h:'Allow Messages to Access',rows:[{l:'Siri',ic:'siri'},{l:'Notifications',ic:'notifications',sub:'Banners, Sounds, Badges'}]},
  {rows:[{l:'iMessage',noic:1,tog:true},{l:'Shared with You',noic:1,v:'On'},{l:'Show Contact Photos',noic:1,tog:true},{l:'Text Message Forwarding',noic:1}]},
  {rows:[{l:'Send Read Receipts',noic:1,tog:false},{l:'Send as Text Message',noic:1,tog:true},{l:'Show Subject Field',noic:1,tog:false}]},
  {h:'Message History',rows:[{l:'Keep Messages',noic:1,v:'Forever',vkey:'keepv',to:'keepmsg'}]},
  {h:'Message Filtering',rows:[{l:'Screen Unknown Senders',noic:1,tog:false},{l:'Filter Spam',noic:1,tog:true}],f:'Sort messages from people who are not in your contacts into a separate list.'}]},
 keepmsg:{title:'Keep Messages',groups:[
  {rows:[{l:'30 Days',noic:1,chk:false},{l:'1 Year',noic:1,chk:false},{l:'Forever',noic:1,chk:true}]}]},
 appstore:{title:'App Store',groups:[
  {h:'Automatic Downloads',rows:[{l:'Apps',noic:1,tog:true},{l:'App Updates',noic:1,tog:true}]},
  {h:'Cellular Data',rows:[{l:'Automatic Downloads',noic:1,tog:false},{l:'App Downloads',noic:1,v:'Ask If Over 200 MB'}]},
  {rows:[{l:'Video Autoplay',noic:1,v:'On'},{l:'In-App Ratings & Reviews',noic:1,tog:true}]},
  {rows:[{l:'Offload Unused Apps',noic:1,tog:false}],f:'Automatically remove unused apps, but keep all documents and data. Reinstalling the app will restore your data.'}]},
 icloudphotos:{title:'Photos',groups:[
  {rows:[{l:'Sync this iPhone',noic:1,tog:true}]},
  {rows:[{l:'Optimize iPhone Storage',noic:1,chk:false},{l:'Download and Keep Originals',noic:1,chk:true}],f:'If your iPhone is low on space, full-resolution photos and videos are replaced with smaller versions. Full versions stay in iCloud.'}]},
 msglist:{title:'',big:'Messages',search:true,msgs:true,groups:[
  {rows:[{l:'USPS',msg:'usps-notice@mail-delivery.cc',sub:'Your package could not be delivered due to an incomplete address…',v:'7:58 AM',to:'scamtext',av:'?'},{l:'Mary (daughter)',sub:'See you Sunday! ❤️',v:'7:31 AM',av:'M'},{l:'E-ZPass',msg:'+63 917 555 0142',sub:'Unpaid toll: $4.15. Pay today to avoid a late fee…',v:'Yesterday',av:'?'},{l:'+1 (415) 555-0199',sub:'Hi, is this Linda? Are we still on for dinner?',v:'Yesterday',av:'?'},{l:'28734',sub:'Your code is 551 902. Do not share it with anyone.',v:'Monday',av:'?'},{l:'Tom (grandson)',sub:'Thanks Grandpa!',v:'Sunday',av:'T'}]}]},
 scamtext:{title:'',chat:'usps-notice@mail-delivery.cc',groups:[
  {rows:[{l:'bubble',html:'<div class="chat"><div class="when">Text Message · Today 7:58 AM</div><div class="bub">USPS: Your package could not be delivered due to an incomplete address. Please update within 12 hours: <span>usps-redelivery-help.com/track</span></div><div class="ns">The sender is not in your contact list.</div></div>'}]},
  {rows:[{l:'Report Junk',blue:1,noic:1,nochev:1}],f:'Report Junk sends the sender and message to Apple and your carrier, and deletes it from this device.'}]},
 privacy:{title:'Privacy & Security',groups:[
  {rows:[{l:'Location Services',ic:'location',v:'On',to:'location'},{l:'Tracking',ic:'tracking',to:'tracking'}]},
  {rows:[{l:'Calendars',ic:'calendar'},{l:'Contacts',ic:'contacts'},{l:'Files & Folders',ic:'files'},{l:'Health',ic:'heart'},{l:'Microphone',ic:'mic'},{l:'Photos',ic:'app:photos'},{l:'Speech Recognition',ic:'speech'},{l:'Camera',ic:'camera'}]},
  {rows:[{l:'Safety Check',ic:'safety'},{l:'Sensitive Content Warning',ic:'sensitive',v:'Off'}]},
  {rows:[{l:'Analytics & Improvements',noic:1},{l:'Apple Advertising',noic:1}]},
  {rows:[{l:'App Privacy Report',noic:1}]},
  {rows:[{l:'Lockdown Mode',noic:1,v:'Off'}]}]},
 tracking:{title:'Tracking',groups:[
  {rows:[{l:'Allow Apps to Request to Track',noic:1,tog:true}],f:'Allow apps to ask to track your activity across other companies’ apps and websites.'},
  {rows:[{l:'Coupons Daily',ic:'coupons',tog:true},{l:'Puzzle Garden',ic:'puzzle',tog:true},{l:'Weather Plus',ic:'app:weather',tog:false}]}]},
 location:{title:'Location Services',groups:[
  {rows:[{l:'Location Services',noic:1,tog:true}],f:'Location Services uses GPS, Bluetooth, and crowd-sourced Wi-Fi hotspot and cell tower locations to determine your approximate location.'},
  {rows:[{l:'Location Alerts',noic:1}]},
  {rows:[{l:'Share My Location',noic:1,to:'sharemyloc'}]},
  {rows:[{l:'Camera',ic:'app:camera',v:'While Using'},{l:'Maps',ic:'maps',v:'While Using'},{l:'Photos',ic:'app:photos',v:'Never'},{l:'Siri',ic:'siri',v:'Ask'},{l:'Weather',ic:'app:weather',v:'Always',vkey:'weatherv',to:'weatherloc'},{l:'Find My',ic:'findmy',v:'While Using'},{l:'System Services',ic:'general',to:'sysservices'}]}]},
 weatherloc:{title:'Weather',groups:[
  {h:'Allow Location Access',rows:[{l:'Never',noic:1,chk:false},{l:'Ask Next Time Or When I Share',noic:1,chk:false},{l:'While Using the App',noic:1,chk:false},{l:'Always',noic:1,chk:true}],f:'App explanation: “Your location is used to show local weather.”'},
  {rows:[{l:'Precise Location',noic:1,tog:true}]}]},
 sharemyloc:{title:'Share My Location',groups:[
  {rows:[{l:'Share My Location',noic:1,tog:true}],f:'Family members and friends you share your location with in Find My can see where you are.'},
  {h:'Sharing With',rows:[{l:'Mary (daughter)',noic:1,sub:'Since 2023'},{l:'Old phone',noic:1,sub:'iPhone 8 · Since 2019'}]}]},
 sysservices:{title:'System Services',groups:[
  {rows:[{l:'Cellular Network Search',noic:1,tog:true},{l:'Compass Calibration',noic:1,tog:true},{l:'Emergency Calls & SOS',noic:1,tog:true},{l:'Find My iPhone',noic:1,tog:true},{l:'HomeKit',noic:1,tog:true},{l:'Location-Based Alerts',noic:1,tog:true},{l:'Networking & Wireless',noic:1,tog:true},{l:'Setting Time Zone',noic:1,tog:true},{l:'System Customization',noic:1,tog:true}]},
  {rows:[{l:'Significant Locations & Routes',noic:1,v:'On',to:'siglocs'}]},
  {h:'Product Improvement',rows:[{l:'iPhone Analytics',noic:1,tog:true},{l:'Routing & Traffic',noic:1,tog:true},{l:'Improve Maps',noic:1,tog:true}]}]},
 siglocs:{title:'Significant Locations & Routes',groups:[
  {rows:[{l:'Significant Locations & Routes',noic:1,tog:true}],f:'Allow iPhone to learn places and routes significant to you. This data is stored on your device and encrypted.'},
  {h:'Records',cls:'records',rows:[{l:'Home',noic:1,sub:'214 visits · Today'},{l:'Pharmacy',noic:1,sub:'31 visits · Yesterday'},{l:"Doctor's Office",noic:1,sub:'12 visits · Nov 18'},{l:'Church',noic:1,sub:'48 visits · Sunday'},{l:'Grocery Store',noic:1,sub:'66 visits · Nov 22'}]},
  {rows:[{l:'Clear History…',red:1,noic:1,nochev:1}]}]},
};
// tela inicial: só apps do sistema (nada do celular de quem gravou)
const HOME_APPS=[['app:clock','Clock'],['app:camera','Camera'],['app:notes','Notes'],['app:weather','Weather'],['app:books','Books'],['app:appstore','App Store'],['app:translate','Translate'],['heart','Health'],['app:photos','Photos'],['maps','Maps'],['mail','Mail'],['settings','Settings']];
const DOCK=[['phone','Phone'],['app:safari','Safari'],['app:messages','Messages'],['app:music','Music']];
// tela que cada app abre
const APP_TELA={settings:'Settings',recents:'Phone',msglist:'Messages'};
if(typeof module!=='undefined') module.exports={T,HOME_APPS,DOCK,APP_TELA};
