# Motor do iPhone fiel (vídeo 9 do Walter Harper Tips)

Por que o iPhone do vídeo 9 saiu igual ao aparelho, e como repetir nos próximos vídeos.

## O segredo, em 4 regras
1. **Desenhar em pixels nativos do iPhone, não em "tamanho de slide".** A tela é um `div` de **1170×2532 px**, a resolução real do aparelho. Todas as medidas vêm de uma **gravação de tela real** (iOS 26, modo escuro). O celular inteiro é escalado de uma vez (`transform: scale`). **Nunca escale ícone ou fonte separadamente**: foi isso que deixou os ícones pequenos antes.
2. **Ícones reais, nada de símbolos.** Os 27 ícones dos Ajustes (`icones/*.png`) e os ícones de apps do sistema (`apps/*.png`) foram **recortados da gravação real**, em 87×87 e 196×196 px nativos. Os que não aparecem na gravação (Find My, Saúde, pessoa, chave…) são SVG desenhados no mesmo estilo: quadrado arredondado de 87 px com raio de 20.
3. **Medidas exatas tiradas da gravação** (px nativos):
   - linha: **156 px** de altura; com subtítulo: 196;
   - ícone: **87 px**, raio 20, x = 89 da tela (41 dentro do cartão);
   - texto: Inter **51 px**, cor `#fff`, começando em x = 218 (170 dentro do cartão); valor à direita: `#98989F`, termina 116 px antes da borda;
   - cartão (grupo): margem lateral **48 px**, raio **63 px**, fundo `#1C1C1E`; separador 2 px `#38383A` começando no texto; espaço entre grupos: 108 px;
   - fundo `#000`; título da barra: 52 px seminegrito, centralizado em y ≈ 208; botão voltar do iOS 26: círculo de vidro de 132 px;
   - interruptor do iOS 26: **186×84 px**; botão branco em pílula de 114×76; ligado `#34C759`, desligado `#39393D`;
   - cabeçalho de seção: 39 px, maiúsculas, `#8E8E93`, x = 96; rodapé: 39 px `#8E8E93`;
   - barra de status: hora "9:41" 53 px, Dynamic Island 376×110, barra de início 420×15.
4. **Nada do celular de quem gravou aparece.** O dono vira "Walt Harper" (avatar "WH"), e Wi-Fi, contatos e e-mail são fictícios (walt@example.com). Não usar a tela inicial real (bancos, widgets com a cidade): a tela inicial é montada só com apps do sistema.

## Como roda
- `palco9.html`: o palco da **metade direita (1920×2160)**. Fundo roxo, faixa de título `[p:]` no topo, iPhone com ~90% da altura. As telas ficam em `T = {settings, facepass, stolen, appleacct, findmy, findmyiphone, signin, recovery, medicalid}`, como grupos e linhas (`{l, ic, v, tog, chk, blue, red, sub, noic}`). Também tem: senha com teclado, folha de opções, tela bloqueada + Central de Controle, tela inicial e os cartões (QR, livro 3D da apostila, plano "se sumir", resumo).
- **A renderização é determinística por tempo:** `window.iniciar(eventos, resumo)` e `window.render(t)` refazem o estado no segundo t. Assim cada quadro sai igual, e dá para renderizar em vários processos ao mesmo tempo.
- Eventos (`gerar_eventos.py` gera a partir dos tempos reais de cada frase do áudio):
  - telas: `show`, `push`/`pop` (transição de 0,4 s), `scroll` (até uma linha `l`), `tap` (círculo de toque), `hl` (caixa amarela pulsando), `focus` (**zoom suave de ~30% na linha antes de mexer no interruptor**), `tog` (interruptor muda de cor);
  - marcações e textos: `chk`, `vk`, `pill`/`crumb` (faixa de título), `card`, `reveal`, `lost`;
  - telas especiais: `pass`, `sheet`, `lock`, `cc`, `ccplane`, `home`.
- O celular **nunca fica parado**: ~3% de zoom em ciclos de 14 s e ~14 px de deriva. A faixa de título some durante o zoom.
- `render.js`: Playwright (Chromium) tira um JPEG por quadro, a 30 fps, e manda direto para o ffmpeg, sem gravar imagens no disco. 2 processos em paralelo ≈ 0,2 s por quadro. 7,5 min de painel ≈ 25 min.
- `foto.js`: fotos de conferência em momentos escolhidos. **Sempre compare com um quadro da gravação real** antes de renderizar.

## Para um vídeo novo
1. Faça uma gravação de tela real (iOS 26/27) percorrendo **as telas do roteiro**. Tire as medidas e recorte ícones novos se aparecerem.
2. Acrescente as telas novas em `T` (mesmo formato) e confira cada uma lado a lado com o print real.
3. Escreva o `gerar_eventos.py` do vídeo: um bloco por frase do roteiro, com os tempos de `linha-do-tempo.json`.
4. `node render.js eventos.json ini fim 30 painel.mp4`, dividido em 2 ou mais partes.
5. Montagem 4K: metade esquerda Walt (corte seco nas emendas, alternando enquadramento aberto/fechado para esconder o pulo), metade direita o painel. Abertura e encerramento com o Walt em tela cheia. Veja `montar9.py`.

## Vídeos 10 em diante: motor genérico (`palco.html` + `painel.py` + `telas/`)
- `palco.html`: o mesmo palco, mas **as telas vêm de dados** (`telas/comum.json` + `telas/vNN.json`, formato em `telas/FORMATO.md`).
  Ganhou: cartão grande do topo das telas de 1º nível (General, Privacy… como no iOS 26), cabeçalhos de seção no estilo do iOS 26,
  telas de app em HTML, tela inicial e bloqueada por dados, alerta, menu de toque longo, cartões genéricos (lista, compara, antes/depois,
  mensagens, texto) e carimbo REAL/FAKE.
- Ícones novos recortados da mesma gravação real: 48 de General e Privacy & Security (`icones/`), os grandes de General/Privacy
  (`icones/hero-*.png`) e Mail, Calendar, Settings, Phone da tela inicial (`apps/`, sem os balões de notificação).
- `painel.py NN`: lê `walt/videoNN/roteiro.txt`, os horários de `walt/videoNN/pecas.json` e as telas, gera `eventos-vNN.json`
  e avisa o que não casar (rótulo que não existe na tela, chave que já está no estado pedido…). Sem `pecas.json`, usa tempos estimados.
  - `python painel.py NN --pecas p.json --render` → `painel-vNN.mp4` + `painel-vNN.json` (o painel começa em `ini` s da trilha).
  - `python painel.py NN --teste 20` → render curto; `node foto.js eventos-vNN.json 40,95 foto` → fotos; `node compara.js eventos-vNN.json privacy x.png` → tela nativa sem moldura, para pôr ao lado de um print real.
- **GitHub Actions** (`.github/workflows/walt-painel.yml`, grátis, repo público): roda sozinho quando um `walt/videoNN/pecas.json`
  é enviado por push (ou à mão: Actions → "Walt painel iPhone" → vídeo). 4 partes em paralelo, junta e publica
  `painel-vNN.mp4` e `painel-vNN.json` na Release `walt-videoNN-painel`. Nunca renderizar o vídeo inteiro no PC (disco C: cheio).
