# Formato das telas do iPhone (vídeos 10–30)

Cada vídeo tem um `telas/vNN.json`. Ele soma (ou substitui, pelo mesmo id) as telas de `telas/comum.json`.
O `painel.py NN` lê o roteiro (`walt/videoNN/roteiro.txt`), casa cada marca `[a: ...]` com uma tela/rótulo daqui
e avisa tudo o que não encontrar. **Pronto = `python painel.py NN` sem nenhuma linha `AVISO`.**

Tudo em pixels nativos do iPhone (tela 1170×2532, modo escuro, iOS 26). O motor desenha linhas, ícones, chaves etc.
nas medidas reais (linha 156 px, ícone 87 px raio 20, texto Inter 51 px, cartão `#1C1C1E` raio 63, chave 186×84 `#34C759`).
Você só descreve o conteúdo.

## Arquivo
```json
{
 "telas":   { "<id>": { ...tela... } },
 "cartoes": { "<id>": { ...cartão... } },
 "remendos": { "settings": { "Wi-Fi": {"v": "Harper Home"} } },   // opcional: muda linhas de uma tela comum
 "fundo": "radial-gradient(...)"                                   // opcional: cor de fundo do palco (padrão roxo)
}
```

## Tela de lista (Ajustes e parecidas) — o padrão
```json
"analytics": {
  "title": "Analytics & Improvements",          // título da barra (centralizado)
  "de": ["privacy", "Analytics & Improvements"],// tela-mãe e a linha que abre esta (navegação automática)
  "hero": {"ic":"notifications","t":"Notifications","d":"Texto cinza…"}, // só telas de 1º nível dos Ajustes (General, Privacy…)
  "intro": "Texto cinza centralizado acima dos grupos",                   // opcional
  "navR": "Edit", "navL": "Cancel",                                       // opcionais
  "groups": [
    {"h": "Cabeçalho do grupo", "f": "Rodapé cinza. <a>Learn more…</a>", "l": "rótulo do grupo (opcional, para hl)",
     "rows": [ {"l": "Share iPhone Analytics", "tog": 1, "junto": ["Share With App Developers"]} ] }
  ]
}
```
Linha (`rows`): `l` rótulo (é o que o roteiro cita: `[a: hl Share iPhone Analytics]` precisa de uma linha com `l` igual, letra por letra),
`ic` ícone, `v` valor cinza à direita, `sub` subtítulo cinza embaixo, `tog` 1/0 = interruptor e estado inicial,
`ck` 1/0 = marca ✓ (as linhas com `ck` do mesmo grupo se excluem), `go` id da tela que a linha abre,
`blue`/`red` texto de botão (sem seta), `dis` 1 = apagada, `nochev` sem seta, `k` chave própria do interruptor (raro),
`junto` interruptores da mesma tela que mudam junto, `vk_on`/`vk_off` {"tela|Rótulo": "novo valor"} muda o `v` de outra linha,
`av` "WH" = avatar redondo com iniciais no lugar do ícone.
`hc`: no grupo, `"hc":"letra"` faz o cabeçalho de letra (A, B, C…) das listas alfabéticas; `"hc":"up"` cabeçalho antigo em MAIÚSCULAS.
Tela com `"idx": true` mostra o índice A–Z azul à direita; `"search": "Search Apps"` mostra a busca flutuante.

### Estado inicial
O estado inicial tem que bater com o roteiro: se o roteiro diz `[a: off X]`, X começa `"tog": 1` (verde); `[a: on X]` → começa `"tog": 0`.
O painel avisa "já está ligado/desligado" quando não bate. Se o roteiro mostra a mesma chave em telas diferentes, use a mesma chave `k`.

### Mais de uma tela-mãe / abrir sem deslizar
`"de": [["wifi","Harper Home"],["knownnet","Harper Home"]]` — o painel usa a mãe que está na tela (ou na pilha).
`"abre": "show"` — a tela entra sem a animação de empurrar (alternador de apps, Check In, telas cheias).
`check` também aplica `vk_on` da linha marcada (ex.: muda o valor "Notify" → "Ask" na tela-mãe).
`[a: hl X]` com um cartão aberto e X fora da tela: o cartão continua (não precisa de âncora invisível).

### Tela que é outra tela rolada
`"siri-suggest": {"alias": "aisiri", "rolar": "Suggestion Notifications"}`

## Ícones (`ic`)
- PNG reais recortados da gravação (87 px): `icones/*.png` — airplane, wifi, bluetooth, cellular, hotspot, battery, general, accessibility,
  camera, controlcenter, display, homescreen, search, siri, standby, wallpaper, notifications, sounds, focus, screentime, faceid, sos, privacy,
  gamecenter, icloud, wallet, apps, about, softwareupdate, storage, applecare, airdrop, airplay, pip, screencapture, carplay, autofill, bgrefresh,
  datetime, dictionary, fonts, keyboard, language, tv(desenhado), vpn, legal, transfer, location, tracking, calendars, contacts, files, health,
  homeapp, media, passkeys, photos, reminders, walletpriv, accessories, criticalmsg, localnet, microphone, motion, nearby, paired, research,
  speech, journaling, blocked, safetycheck, sensitive, analytics, advertising, appprivacy, wired, bgsecurity, sdp, lockdown.
- Apps do sistema (PNG 196 px reais, encolhidos): `apps/*.png` — appstore, books, calendar, camera, clock, mail, messages, music, notes,
  phone, photos, safari, settings, translate, weather.
- Desenhados (SVG no mesmo estilo): person, key, card, subs, family, findmy, siwa, iphone, recov, facetime, maps, passwords, shortcuts,
  magnifier, walletapp, fitness, actionbutton, tv, heartapp, hearing, captions, icloudkey, legacy, checkin.
- App de terceiro **fictício** (nunca marca real): `"L:CH:#E5484D"` = quadrado com as letras "CH" na cor dada.
- Telas de 1º nível com `hero`: `"hero":{"ic":"general",…}` usa `icones/hero-general.png` (180 px real) se existir (general, privacy), senão amplia o ícone.

## Telas especiais
- **Tela inicial**: `"home": {"tipo":"home","apps":[["mail","Mail"],…16 apps],"dock":[["phone","Phone"],…4]}` (a de `comum.json` já existe; substitua se o vídeo precisar de outro app, ex. Magnifier). Os rótulos são os nomes embaixo do ícone (`[a: hl Health]`, `[a: hold Messages]`). `"menus": {"Messages": ["Edit Home Screen","Share App","!Remove App"]}` define o menu do toque longo (`!` = vermelho).
- **Tela bloqueada**: `"tipo":"lock"`, `"data"`, `"hora"`, `"notifs":[{"ic":"messages","t":"Messages","m":"texto da notificação","q":"now","l":"rótulo"}]`. Use para `[a: lockdemo X]`: crie a tela `lockdemo-X` (ex. `lockdemo-before1`). `[a: unlock]` → tela `unlock`; `[a: speakdemo]` → tela `speakdemo`. Essas telas podem ter `"eventos":[{"dt":1.5,"op":"tap","x":585,"y":1200,"d":0.6}]` (relativos ao início da fala).
- **App aberto pela tela inicial** (Fotos, Mail, Safari, Mensagens, Find My, Lupa…): tela com `"app": "Photos"` (nome do ícone na home). Se a tela de antes for a home, o painel toca o ícone e abre o app.
- **HTML livre** para telas de app que não são lista: `"html": "<div …>…</div>"` dentro do conteúdo rolável (começa em y=330, abaixo da barra), ou `"over"` para camadas fixas (barra inferior do Safari, botões). Pode misturar `html` com `groups`. Marque com `data-l="Rótulo"` tudo o que o roteiro cita (hl/tap/check), e `data-go="tela"` no mesmo elemento se o toque abre outra tela. Use px nativos, fonte Inter, cores do iOS escuro (#000 fundo, #1C1C1E cartões, #0A84FF azul, #8E8E93 cinza, #FF453A vermelho, #30D158 verde). Classes prontas: `.grp` cartão, `.row` linha, `.chat` + `.bub.in/.bub.out` balões do Mensagens, `.chat .when` data, `.mrow` (+`.unread`) linha do Mail com `<b>` remetente `<i>` assunto `<span>` prévia `<em>` hora, `.btnb` botão azul, `.glass` vidro, `.foto` foto grande. `"nonav": true` tira a barra de título; `"bg": "#xxx"` muda o fundo da tela.
- Nada pessoal: dono "Walt Harper", walt@example.com, Wi-Fi "Harper Home", filha "Mary", cidades/empresas genéricas. Sem bancos reais, sem marcas de apps de terceiros.

## Ações do roteiro → o que o painel faz
| Roteiro | Painel |
|---|---|
| `[a: go X]` | navega até a tela X: rola até a linha da tela-mãe (`de` ou `go`), toca e empurra; volta (pop) se X já está na pilha; `show` se for home/lock |
| `[a: root]` / `[a: back]` | volta aos Ajustes no topo / volta uma tela |
| `[a: home]` | tela inicial |
| `[a: hl X]` | rola até X e põe a caixa amarela pulsando até o fim da fala |
| `[a: on X]` / `[a: off X]` | rola, destaca, **zoom suave na linha**, toca, a chave muda de cor, zoom volta |
| `[a: check X]` | rola, destaca, zoom, toca, ✓ vai para X (e abre `go` se houver) |
| `[a: tap X]` | rola, destaca, toca; abre `go` da linha, ou o efeito em `"tapa": {"X": {"alert":{"t":"Título","m":"texto","b":["!Remove","Cancel"]}}}` (também `menu`, `go`, `vk`, `pass` + `"n": 4` para código de 4 dígitos) |
| `[a: hold X]` | toque longo + menu (`menus`) |
| `[a: card X]` / `[a: reveal N]` / `[a: stamp REAL]` | cartão X (de `cartoes`, ou `guide`/`qr` prontos); revela N itens; carimbo REAL/FAKE |
| `[p: #1  Título]` / `[p: Settings › …]` | faixa de título (a parte antes de dois espaços fica amarela) / caminho azul embaixo |
| `[qr]` | cartão do QR por ~7 s |

## Cartões (`cartoes`) — ocupam a metade direita inteira
- `{"tipo":"lista","titulo":"…","sub":"…","itens":[["Linha","detalhe verde"],…],"revelar":1,"num":false,"rod":"rodapé"}` — com `revelar` os itens aparecem com `[a: reveal N]`. Um item pode ter 3º campo = marcador (ex. "!").
- `{"tipo":"compara","titulo":"…","esq":{"t":"FAKE","itens":["…"],"cls":"bad"},"dir":{"t":"REAL","itens":["…"],"cls":"good"},"rod":"…"}`
- `{"tipo":"ba","titulo":"Before → After","revelar":1,"itens":[["Linha","detalhe","off"|"on" (depois)","on"|"off" (antes, padrão on)"]]}` — tabela com chaves verdes/cinzas.
- `{"tipo":"msgs","titulo":"…","tag":"EXAMPLE","msgs":[{"de":"Unknown · Text Message","txt":"…"},{"txt":"…","lado":"out"},{"txt":"…","lado":"ntf"}],"rod":"…"}` — balões de mensagem/notificação (golpes, exemplos).
- `{"titulo":"…","emo":"📞","corpo":"Texto grande com <b>destaque</b>","rod":"…"}` — cartão de texto.
- `{"tipo":"html","html":"…"}` — livre (1920×2160, fundo azul-escuro).
- Qualquer cartão aceita `"fundo": "linear-gradient(...)"`.
- `summary`: se o vídeo não definir, vira uma lista com os itens de `walt/videoNN/resumo.json`. Siga o que o `cenas.md` pede.

## Conferir
```
python painel.py NN                       # avisos (tempos estimados até chegar o pecas.json)
node foto.js eventos-vNN.json 40,95,300 foto-vNN   # fotos 1920x2160 nesses segundos
```
Os horários das telas saem de `eventos-vNN.json` (ops show/push/pop/card/tog).
