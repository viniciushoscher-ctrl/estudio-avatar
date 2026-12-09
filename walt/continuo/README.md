# Walt em tomada única (vídeos novos)

Problema (comentários "AI slop", 12/2026): cada fala do Walt era um clipe LongCat separado. Todo clipe nasce da mesma
foto, parado ~0,6 s, então a emenda entre falas virava corte seco ou pulo de pose; a montagem alternava zoom 1,12x
para disfarçar, o que deixava cara de "picotado". Fusão/morph já foi reprovada (mãos fantasmas).

Solução: **uma aparição do Walt = um único clipe**. Todas as falas seguidas dele (ex.: o gancho inteiro de ~30 s)
viram UM áudio, e o LongCat gera esse áudio inteiro de uma vez. O caderno já faz continuação trecho a trecho
(93 quadros, 13 de condição) com a foto como âncora de identidade (`ref_latent`, `ref_img_index=10`,
`mask_frame_range=3`), então o Walt se mexe sem parar do começo ao fim e não existe emenda nenhuma.

## Regra do Vinicius (09/12)
Sempre fala longa, e cada continuação parte do **último quadro** do clipe anterior, nunca volta à foto. O caderno
faz isso dentro da aparição (trecho a trecho) e entre aparições: só a 1ª aparição do vídeo parte da foto; a 2ª parte do
último quadro da 1ª, e assim por diante (salvo como `apN.ultimo.png`). Nomear as aparições em ordem (ap01, ap02...).
A âncora de identidade (`ref_latent`) é a da 1ª aparição e fica igual na corrente toda, para o rosto não derivar.

## Passo a passo para cada vídeo novo
1. Gerar as falas como sempre (uma .wav por fala, voz conferida).
2. Para cada aparição (falas `[w]` seguidas no roteiro), juntar:
   `python walt/continuo/juntar_audio.py walt/continuo/videoNN/apN.wav fala-a.wav fala-b.wav ...`
   (corta silêncios, pausa natural de 0,45 s com ruído de sala, 0,5 s de entrada que a montagem corta, -16 LUFS;
   grava `apN.json` com onde cada fala começa).
3. Colab (conta do plano, A100): abrir `colab/walt_longcat_continuo.ipynb`, ajustar `FALAS_DIR` para a pasta do
   vídeo e Executar tudo. Saída: MyDrive/walt-clipes/continuo/ e download no computador. Custo medido no plano
   (sem gasto extra): ~45 s de GPU por 1 s de Walt.
4. Na linha do tempo, a aparição entra como UMA fala `[w]` com o áudio `apN.wav` (a narração usa esse mesmo áudio,
   para os lábios baterem). `montar_fiel.py` funciona igual: bloco de 1 item = sem troca, sem zoom alternado.
5. 4K: `motor/boca_cor.py` + ffmpeg lanczos/unsharp, como antes.

## Limite
Aparição longa demais pode perder o rosto (teste de 26/11: 82 s emendados degradou depois de ~20 s, sem a âncora
atual). A amostra do gancho do vídeo 5 (33 s) é o teste disso. Se degradar, dividir só em pausas longas do roteiro
e cobrir a troca com a tela do iPhone (corte para a tela é natural, não parece pulo).
