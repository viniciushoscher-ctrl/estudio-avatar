# Brief: roteiros dos vídeos 10 a 30 do Walt (canal "Walter Harper Tips")

Canal de YouTube em INGLÊS que ensina iPhone a pessoas de 60+ nos EUA. Apresentador: Walter "Walt" Harper,
personagem fictício (avatar de IA), ~60 anos, calmo, caloroso, fala devagar, repete cada passo. Público: avós
americanos. Modelo viral: canal "Call Spencer!" (maior vídeo: "iPhone Users: Turn This OFF Immediately! (your
phone is listening)", 6,9 mi; "This iPhone Setting Should Be Illegal" 925 mil; "Apple Is Secretly Filling Your
iPhone Storage With AI" 446 mil; "Your Phone Gets Spam Calls Because Nobody Told You This!" 346 mil; "Apple Hid a
Document Scanner on Your iPhone" 239 mil; "If Your iPhone Has The App Store, Turn This OFF" 237 mil; "Do NOT Use
Your Camera Until You Change THIS Setting" 108 mil; "Every iPhone User NEEDS to Turn Off This New AI Setting (they
read your messages)" 102 mil) e "Spencer Knows!" ("Gmail Users: Turn This OFF Immediately! (Google AI scans your
email)" 2,2 mi; "If You Watch YouTube On TV, Turn This OFF Immediately!" 2 mi).

## Leia antes (modelo exato do formato)
- `walt/ref/video9-roteiro.txt` (último vídeo, fatos conferidos, ~1450 palavras, 64 linhas) — ESTE é o molde.
- `walt/ref/video5-roteiro.txt` (outro exemplo).

## Formato do `roteiro.txt` (uma linha = uma fala = um arquivo de áudio)
- Tags SÓ no começo da linha, depois o texto falado. Nunca tag no meio ou no fim. Nunca linha só com tag.
- `[w: fala-NNN]` = Walt aparece na câmera falando essa linha (lipsync no ComfyUI). Use os números da SUA faixa,
  em ordem, sem pular. Linha de Walt: no máximo 22 palavras (clipe ≤ 9 s).
- Sem `[w]` = narração (voz do Walt) por cima da tela do iPhone. Linha de narração: até ~40 palavras.
- `[a: ...]` ação na tela do iPhone: `go <tela>` (abre tela), `hl <texto>` (destaca item), `on <switch>`,
  `off <switch>`, `check <opção>`, `tap <botão>`, `back`, `root` (volta a Ajustes), `home` (tela inicial),
  `card <id>` (cartão gráfico), `reveal N` (recap revela até o item N), `lockdemo` etc. Use ids de tela
  curtos em inglês sem espaço (ex.: `go battery`).
- `[p: texto]` = legenda grande na tela (número do passo `#1  ...`, caminho `Settings › X › Y`).
- `[pausa: 5]` = 5 s parado para escrever (logo depois de "Pause here").
- `[qr]` = cartão do QR code ENORME (phonesecurityguide.gumroad.com). Vai numa linha `[w]`, perto dos 2 min
  (≈ 250–320 palavras desde o início). Fica curto: 1 linha de QR + 1 linha "take your time... Number two".
- `[quadro]` = Walt num quadro menor ao lado do cartão da apostila. `[end]` = última linha.
- `card summary` + `reveal N` no recap final.

## Estrutura obrigatória (igual ao vídeo 9)
1. GANCHO (~30 s): 3 a 4 linhas `[w]`. Primeira frase = o medo/problema concreto e verdadeiro, específico do
   tema, em cena (ex.: "A stranger watches you type your passcode at the coffee shop..."). NUNCA cumprimento
   ("Hi", "Hello", "Walt here"). Promete o número de ajustes e um motivo para ficar até o fim ("stay to the end,
   number four is the one most people miss"). Sem pausa.
2. Logo depois: `[a: go settings] [p: #1 ...] Number one. Open Settings. That's the gray icon with the gear.`
   (ou o app certo, se o passo 1 não for em Ajustes).
3. 4 a 5 passos numerados + 1 bônus. Em cada passo: caminho tocado devagar, "Let me say that again. Settings. X. Y.",
   `[p: Settings › X › Y] Pause here...`, `[pausa: 5] ...`, o que o ajuste faz em palavras simples, o porquê.
4. QR perto dos 2 min (ver acima). CTA da apostila no meio (3 a 4 linhas `[w]` com `card guide` e `[quadro]`):
   "The Phone Security Guide", "a workbook you print at home, for iPhone and for Android", "The link is in the
   first comment, and at the top of the description." NUNCA chamar de ebook/e-book. Não prometer o que a
   apostila não tem (ela tem: 38 páginas, 45 métodos, caminho completo e caixinha para marcar em cada passo,
   página "Your Phone May Look Different", plano de 6 passos contra spam, checklist "After Every Update").
5. Walt aparece ~15 a 22 vezes no total (gancho, reações curtas "There you go...", CTA, recap, fim).
6. Recap: `card summary` + `reveal 5`, 2 linhas `[w]`. Pergunta para comentários ("Tell me below... I read every
   comment."). Fim `[w: ...] [end]` "...I'm Walt. Take care of yourself." (varie um pouco).
7. Total: 1450 a 1650 palavras faladas (= 10 a 12 min na voz lenta do Walt). 60 a 75 linhas.

## Regras de texto (vira áudio de TTS)
- Inglês americano simples, frases curtas, tom de avô paciente, um pouco de humor gentil. Nada de jargão.
- Escreva para o ouvido: "dot com", "seven, seven, two, six"; nada de "&", "%", "/", "→", emojis ou abreviações
  no texto falado (só dentro de `[p: ...]`). Escreva "iPhone", "Face ID", "Wi-Fi", "AirDrop" normalmente.
- Retenção: abrir laços ("number four is the one most people miss"), micro-ganchos a cada ~60 s, reações do
  Walt, "If your screen looks a little different, that's alright".
- Walt NÃO alega credenciais reais (nada de "30 anos como técnico", "eu trabalhei na Apple"). Pode contar
  situações genéricas ("a lot of people", "my neighbor asked me") com moderação.
- NADA inventado: caminhos e nomes de ajustes têm de existir no iOS 26 (iPhone 17, iOS atual). A partir do
  iOS 18 muitos ajustes de apps ficam em Settings › Apps › <app>. Na dúvida, confira em support.apple.com
  (WebSearch/WebFetch) e diga "On newer iPhones..." / "On some models...". Sem números/estatísticas
  inventados. Fatos sobre golpes: só gerais e verdadeiros.
- Não repetir temas já feitos: 1 localização/Significant Locations, 2 Gmail, 3 ajustes que voltam após
  atualização, 4 o iPhone escuta (microfone, Siri ouvindo, anúncios personalizados, App Tracking, App Privacy
  Report, Sound Recognition, ponto laranja), 5 ligações de golpe, 6 armazenamento cheio, 7 mensagens de golpe,
  8 lugares que o iPhone guarda, 9 roubo de celular (Stolen Device Protection, código de 6 dígitos, acesso com
  tela bloqueada/Central de Controle, Find My, Recovery Contact, Ficha Médica). Pode citar "in my earlier video".

## Arquivos a criar em `walt/videoNN/` (NN = 10..30)
1. `roteiro.txt` — o roteiro no formato acima.
2. `resumo.json` — os 5 itens do recap: `[["Item","Estado"], ...]` (como o vídeo 9).
3. `cenas.md` — para o agente que monta o vídeo e roda o ComfyUI:
   - Tabela "Cenas": `| linha | tipo (WALT câmera / WALT quadro / TELA / CARTÃO / QR) | tela/cartão | o que aparece e o que acontece | legenda |`,
     uma linha por linha do roteiro (número da linha = posição no roteiro.txt, começando em 1).
   - Seção "Telas": cada id de tela usado em `go <tela>`: título da tela no iPhone, lista de itens na ordem real
     (com switches e estado inicial), o que muda. Fiel ao iOS 26 (vidro "Liquid Glass", texto tamanho real).
   - Seção "Cartões": conteúdo de cada `card <id>`.
   - Seção "Walt": lista das falas `fala-NNN` com o texto e a emoção/gesto (ex.: "sério, leve aceno").
4. `youtube.md` — Título principal no molde "[Público] Users: ... ! (medo concreto em minúsculas)" com frase
   própria (nunca idêntico ao do Spencer), 45–80 caracteres; 2 títulos alternativos para teste A/B; texto da
   thumbnail (1–3 palavras vermelhas enormes) e o que a tela circulada mostra; descrição (1º parágrafo entrega a
   promessa; linha do link `🖨️ The Phone Security Guide — the print-at-home phone workbook:
   phonesecurityguide.gumroad.com (coupon WALT10)`; "(Link also on my channel page, under About.)"; aviso "Not
   affiliated with Apple. Walt is an AI-presented character. Menus vary by iPhone model and iOS version: if you
   can't find a setting, type its name in the Settings search bar."); capítulos estimados (⏱️ Chapters, ~135
   palavras por minuto); seção `📚 Sources` com as páginas oficiais da Apple (support.apple.com) que confirmam
   cada passo, com URL; primeiro comentário fixado; 15 tags.

## Qualidade
Objetivo: cada vídeo passar de 1 milhão de views. Medo concreto e verdadeiro no gancho e no título, benefício
claro, passos que a pessoa consegue seguir, ritmo calmo mas sem enrolação. Releia o roteiro inteiro em voz alta
mentalmente antes de terminar; conte as palavras (`wc -w` sem as tags) e as linhas.
