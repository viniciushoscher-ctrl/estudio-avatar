# Vídeos 10 a 30 do Walt: o que está pronto e como usar no ComfyUI

Tudo aqui é para o agente que roda o ComfyUI (LongCat-Video-Avatar 1.6) em GPU alugada por hora.
Roteiro, cenas, falas e **áudio já prontos**: você não precisa gerar voz. Só baixar, gerar o Walt falando e montar.

## Onde está cada coisa

| O quê | Onde |
|---|---|
| Roteiro (uma linha = uma fala = um wav) | `walt/videoNN/roteiro.txt` (branch `claude/project-thread-xbmxc5`) |
| Cenas, telas do iPhone, cartões e falas do Walt com emoção/gesto | `walt/videoNN/cenas.md` |
| Título, títulos A/B, thumbnail, descrição com 📚 Sources, capítulos, comentário fixado, tags | `walt/videoNN/youtube.md` |
| Itens do recap final (cartão `summary`) | `walt/videoNN/resumo.json` |
| **Áudio** (todas as linhas, narração e Walt) | Release `walt-videoNN-audio` → `walt-videoNN-audio.zip` |
| Ouvir o vídeo inteiro em sequência | Release `walt-videoNN-audio` → `previa.mp3` |
| Conferência da voz linha a linha | Release `walt-videoNN-audio` → `relatorio.md` e `manifest.json` |
| Temas e faixas de falas 10–30 | `walt/ref/temas-10-30.md` |

Baixar (repositório público, sem login):

```bash
V=10
curl -L -o walt-video$V-audio.zip https://github.com/viniciushoscher-ctrl/estudio-avatar/releases/download/walt-video$V-audio/walt-video$V-audio.zip
unzip walt-video$V-audio.zip -d video$V
```

Dentro do zip:

- `linhas/fala-NNN.wav` — **uma por linha do roteiro** (NNN = número da linha, começando em 001). Mesmo padrão
  que o `runpod/blocos.py` (branch `claude/walt-video9`) espera: `python runpod/blocos.py roteiro.txt linhas/ saida/`.
- `walt/fala-XXX.wav` — só as linhas em que o Walt aparece na câmera (`[w: fala-XXX]`), com o número da fala.
  É o mesmo arquivo da linha correspondente em `linhas/`, só com o nome da fala.
- `manifest.json` — para cada linha: tipo (`walt` ou `narracao`), fala, tags (`[a: ...]`, `[p: ...]`, `[qr]`...),
  texto, duração, o que o Whisper ouviu, semelhança com a voz aprovada, tom, rouquidão e DNSMOS.
- `relatorio.md` — resumo da conferência e as linhas reprovadas (deve estar vazio no fim).
- `roteiro.txt`, `cenas.md`, `youtube.md`, `resumo.json` — cópia do repositório no momento do áudio.

Formato do áudio: wav mono 48 kHz, -16 LUFS, 0,25 s de silêncio antes e depois de cada linha.

## A voz (igual em todos os vídeos)

Voz 3 aprovada do Walt: Qwen3-TTS (Apache-2.0) clonando `vozes/walt-c` + 50% do timbre de `vozes/walt-b`,
tom -0,7 semitom, ritmo 0,88, Resemble Enhance, EQ leve, 48 kHz, -16 LUFS. É o mesmo processo dos vídeos 4 a 9
(narração e falas do Walt saem do mesmo modelo, então a dicção é a mesma do começo ao fim).
Cada linha teve 8 tentativas, escolhida a mais parecida com `vozes/walt-aprovada-longa.wav` e sem erro de texto;
as reprovadas na conferência foram refeitas com 16 tentativas.

Conferência (`walt/audio/pacote.py`): reprova a linha se o Whisper ouvir texto diferente do roteiro
(erro > 0,12), se a semelhança de locutor (ECAPA) ficar abaixo de 0,60, rouquidão (fry) acima de 0,12,
DNSMOS abaixo de 3,3, ou tom mais de 2 semitons longe da mediana do vídeo.

**Para refazer linhas** (ex.: depois de mudar o texto): edite `roteiro.txt`, faça push e rode
*Actions › Walt áudio › Run workflow* com `video` = NN e `linhas` = "3 17 40". O resto do pacote é mantido
e a Release é atualizada. Se mudar o número de linhas do roteiro, rode o vídeo inteiro (linhas vazio).

## Como gerar o vídeo

1. **Walt na câmera (ComfyUI/LongCat):** para cada `walt/fala-XXX.wav`, um clipe partindo SEMPRE da foto original
   do Walt na oficina (bancada de madeira, janela, prateleiras, jaqueta azul-marinho "WALT"; foto walt-07,
   `canal-walt/walt-avatar/fotos-originais` nos arquivos do projeto; ou a mesma imagem usada no vídeo 9,
   `avatares/walt-rosto.png` com o prompt `avatares/walt-prompt.txt` na branch `claude/walt-video9`).
   Cada fala tem no máximo ~9 s; nunca gerar um clipe longo emendado (o rosto deriva depois de ~20 s).
   `runpod/comfy.py <pod> <imagem> <fala.wav> <saida.mp4>` (branch `claude/walt-video9`).
   Falas do Walt seguidas (gancho, CTA, recap): emendar com troca seca no quadro mais parecido, **nunca fusão**
   (fusão duplica as mãos).
2. **Telas do iPhone:** usar o **motor do iPhone fiel do vídeo 9**, em `walt/motor-iphone/` (leia
   `README-MOTOR-IPHONE.md`): tela em pixels nativos 1170×2532 escalada inteira, ícones reais recortados da gravação,
   medidas exatas do iOS 26, dono fictício "Walt Harper". O `cenas.md` de cada vídeo tem a seção **Motor do iPhone**
   com as telas novas que faltam em `T`, as telas do vídeo 9 reaproveitadas, os ícones que faltam e a tabela
   "ação do roteiro → evento do motor" (`show/push/pop/scroll/tap/hl/focus/tog/chk/card/reveal/pill/crumb`).
   Resumo de todos os vídeos: `walt/motor-iphone/TELAS-NOVAS-10-30.md` (gerado por `telas_novas.py`).
   Para cada vídeo: gravar a tela real, acrescentar as telas novas em `T`, conferir lado a lado com o print real,
   escrever o `gerar_eventos.py` do vídeo com os tempos do áudio, `node render.js eventos.json ini fim 30 painel.mp4`.
3. **Montagem:** 0,45 s entre linhas, mais `[pausa: N]` segundos antes da linha marcada. `[qr]` = cartão do QR
   ENORME para phonesecurityguide.gumroad.com (`canal-walt/qr-card-4k.png`), curto, só durante aquela fala e a
   seguinte. `[quadro]` = Walt num quadro menor ao lado do cartão da apostila. `[p: ...]` = legenda grande.
   Abertura: o gancho do Walt (~30 s) sem pausas nem transições visíveis e logo "Number one. Open Settings".
4. **Saída:** 16:9, 4K (3840×2160), 10 a 12 min. Igualar o som dos clipes do LongCat ao da narração
   (`walt-voz-verificacao`: medir bandas; o áudio do clipe deve ser o próprio wav da fala, não o reamostrado).
5. **YouTube:** tudo em `youtube.md`. Postagem: um vídeo por dia, 10h de Nova York, agendado.

## Status

Ver a tabela de status em `walt/ref/status-10-30.md` (atualizada a cada lote).
