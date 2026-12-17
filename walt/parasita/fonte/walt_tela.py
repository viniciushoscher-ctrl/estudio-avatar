"""Põe uma tela do iPhone na tela verde de uma foto do Walt e recorta o fundo.
Uso: python3 walt_tela.py foto.jpg [tela.png|-] saida.png [--sem-recorte] [--escala 2]"""
import sys, numpy as np, cv2
from PIL import Image
args = sys.argv[1:]
foto, tela, out = args[:3]
esc = float(args[args.index('--escala') + 1]) if '--escala' in args else 2.0
img = cv2.imread(foto)
img = cv2.resize(img, None, fx=esc, fy=esc, interpolation=cv2.INTER_LANCZOS4)
if tela != '-':
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (40, 90, 90), (85, 255, 255))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    b, g, r = cv2.split(img); g = np.minimum(g.astype(int), np.maximum(r, b).astype(int) + 25).astype(np.uint8); img = cv2.merge([b, g, r])  # tira o verde das bordas
    cs = sorted([c for c in cs if cv2.contourArea(c) > 2000], key=lambda c: cv2.boundingRect(c)[0])
    telas = tela.split(',')
    for c, tela in zip(cs, telas):
      hull = cv2.convexHull(c)
      eps = 0.02 * cv2.arcLength(hull, True)
      q = cv2.approxPolyDP(hull, eps, True).reshape(-1, 2)
      if len(q) != 4:
          r = cv2.minAreaRect(hull); q = cv2.boxPoints(r)
      q = q.astype(np.float32)
      c0 = q.mean(0); ang = np.arctan2(q[:, 1] - c0[1], q[:, 0] - c0[0]); q = q[np.argsort(ang)]  # sentido horário (y para baixo)
      L = [np.linalg.norm(q[i] - q[(i + 1) % 4]) for i in range(4)]
      curtas = [i for i in range(4) if L[i] <= L[(i + 1) % 4]]
      i0 = min(curtas, key=lambda i: (q[i][1] + q[(i + 1) % 4][1]))  # lado curto de cima
      dst = np.array([q[(i0 + k) % 4] for k in range(4)], np.float32)
      # se a quina detectada é larga demais, garante retrato: lado curto = largura
      T = cv2.imread(tela)
      h, w = T.shape[:2]
      src = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)
      M = cv2.getPerspectiveTransform(src, dst)
      warp = cv2.warpPerspective(T, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_AREA)
      mc = np.zeros_like(m); cv2.drawContours(mc, [c], -1, 255, -1); mc = cv2.bitwise_and(mc, m)
      mk = cv2.dilate(mc, np.ones((5, 5), np.uint8), iterations=2)
      mk = cv2.GaussianBlur(mk, (3, 3), 0).astype(np.float32)[..., None] / 255
      img = (warp * mk + img * (1 - mk)).astype(np.uint8)
pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
if '--sem-recorte' not in args:
    from rembg import remove, new_session
    a = np.array(remove(pil, session=new_session('isnet-general-use')))[..., 3]
    duro = (a > 25).astype(np.uint8) * 255
    cs, _ = cv2.findContours(duro, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cheio = np.zeros_like(duro); cv2.drawContours(cheio, [max(cs, key=cv2.contourArea)], -1, 255, -1)
    cheio = cv2.erode(cheio, np.ones((3, 3), np.uint8))
    alfa = np.where(cv2.erode(cheio, np.ones((7, 7), np.uint8)) > 0, 255, np.minimum(cheio, np.maximum(a, cheio // 2))).astype(np.uint8)
    alfa = cv2.GaussianBlur(alfa, (3, 3), 0)
    pil.putalpha(Image.fromarray(alfa))
pil.save(out)
