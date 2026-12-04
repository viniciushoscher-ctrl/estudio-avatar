#!/usr/bin/env python3
"""Fila do vídeo "Get Ready With Me, 1863" no ComfyUI do pod, controlada DAQUI (fora do pod) pelo proxy da RunPod.
Cada clipe é baixado assim que fica pronto. Não precisa de chave da API: o pod se apaga sozinho (vigia do boot_ltx.sh).

Uso:  POD=<id> python3 rodar_fila.py [--teste|--tudo] [--so P01,P04] [--seco] [--esperar] [--apagar-no-fim]
  --teste          piloto: P28 (o mais longo, vira 2 clipes), P18 (movimento, câmera caindo), P25 com _lipsync e P25 com o áudio inteiro
  --seco           não gera nada: monta e VALIDA todos os prompts (POST /prompt) e limpa a fila (ComfyUI local com pesos falsos)
  --esperar        espera o pod dizer PRONTO na porta 8000 antes de enfileirar (máx. 60 min)
  --apagar-no-fim  quando a fila acabar, manda o pod se apagar (arquivo APAGAR_AGORA.txt; o vigia remove o pod)
  Env: POD=<id> ou COMFY_URL=...  PULAR=P01,P02 (pula esses nomes)  TETO=2.00 (US$; para tudo se a projeção passar)
       PRECO_H=0.89 (US$/h do pod)  TE=<arquivo do text encoder> (reserva: gemma_3_12B_it_fp8_scaled.safetensors)
Saída: ./clipes/<nome>.mp4 e ./clipes/medicoes.csv (s de GPU por s de vídeo, por clipe)."""
import json, os, sys, time, uuid, math, zlib, subprocess, urllib.request, urllib.parse, urllib.error
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
import prompts
POD = os.environ.get('POD', '')
URL = os.environ.get('COMFY_URL') or (f'https://{POD}-8188.proxy.runpod.net' if POD else 'http://127.0.0.1:8188')
URL = URL.rstrip('/'); ST = f'https://{POD}-8000.proxy.runpod.net' if POD else None
MAXSEG = 15.0; TIMEOUT_CLIPE = 20 * 60
TETO = float(os.environ.get('TETO', '0') or 0); PRECO_H = float(os.environ.get('PRECO_H', '0.89'))
PULAR = set(os.environ.get('PULAR', '').replace(' ', ',').split(',')) - {''}
UA = {'User-Agent': 'Mozilla/5.0 fila-lincoln'}          # o proxy da RunPod recusa o User-Agent do Python (403)
BASE = json.load(open('ltx23_ia2v_api.json')); jobs = json.load(open('jobs.json'))
os.makedirs('clipes', exist_ok=True); os.makedirs('tmp_audio', exist_ok=True)
def diz(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

def http(url, data=None, ct='application/json', tries=6, timeout=120, raw=False):
    err = None
    for t in range(tries):
        try:
            h = dict(UA); h.update({'Content-Type': ct} if data is not None else {})
            r = urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=timeout).read()
            return r if raw else json.loads(r or b'{}')
        except urllib.error.HTTPError as e:
            if e.code == 400: raise                     # validação: não adianta repetir
            err = f'HTTP {e.code}'
        except Exception as e: err = repr(e)[:200]
        time.sleep(min(60, 5 * (t + 1)))
    raise RuntimeError(f'{url}: {err}')
def req(path, data=None, ct='application/json', **k): return http(URL + path, data, ct, **k)

def upload(fn, nome=None):
    b = uuid.uuid4().hex; name = nome or os.path.basename(fn)
    body = (f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode() \
        + open(fn, 'rb').read() + f'\r\n--{b}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{b}--\r\n'.encode()
    return req('/upload/image', body, f'multipart/form-data; boundary={b}')['name']

def split(a, sr, MAXSEG=MAXSEG, jan=60):
    if len(a) / sr <= MAXSEG: return [a]
    win = int(0.05 * sr); e = np.array([np.abs(a[i:i + win]).mean() for i in range(0, len(a) - win, win)])
    n = math.ceil(len(a) / sr / MAXSEG); out = []; start = 0
    for k in range(1, n):
        target = int(len(a) * k / n / win); lo = max(target - jan, 1); hi = min(target + jan, len(e) - 1)
        cut = lo + int(np.argmin(e[lo:hi])); out.append(a[start:cut * win]); start = cut * win
    out.append(a[start:]); return out

def segs(j, sufixo='', audio_inteiro=False):
    base = f"audio/{j['job']}"
    fn = base + '_lipsync.wav' if (os.path.exists(base + '_lipsync.wav') and not audio_inteiro) else base + '.wav'
    if not j['lines']:
        sr = 24000; a = np.zeros(int(j['dur'] * sr), np.float32)          # plano mudo: silêncio = boca fechada
    else:
        if not os.path.exists(fn): sys.exit(f'FALTA o áudio {fn} (plano falado)')
        a, sr = sf.read(fn, dtype='float32')
        if a.ndim > 1: a = a.mean(1)
    parts = split(a, sr); res = []
    for i, pa in enumerate(parts):
        d = math.ceil((len(pa) / sr + 0.3) * 3) / 3                       # múltiplo de 1/3 s -> 24*d+1 quadros (8k+1)
        if d > MAXSEG + 0.5: sys.exit(f"{j['job']}: pedaço de {d:.1f}s passa de 15 s")
        pa = np.concatenate([pa, np.zeros(int(round(d * sr)) - len(pa), np.float32)])
        name = j['job'] + sufixo + (f'_{i + 1}' if len(parts) > 1 else '')
        out = f'tmp_audio/{name}.wav'; sf.write(out, pa, sr); res.append((name, out, d))
    return res

def montar(job, name, img, aud, dur):
    p = json.loads(json.dumps(BASE))
    p['269']['inputs']['image'] = upload(img); p['276']['inputs']['audio'] = upload(aud)
    txt = prompts.prompt(job)
    if '_inteiro' in name:   # teste: áudio com as duas vozes -> cada um mexe a boca só na própria fala
        txt = txt.replace("Only the tall man's mouth moves clearly.", "His wife behind him says her short lines with her own lips clearly moving while he keeps his mouth closed, then he answers to the lens; each one's mouth moves only on their own words.")
    if '_r2' in name or '_r3' in name:   # refação pedida pelo revisor: outra semente (o nome muda) + boca sempre falando, sem risada
        base = name.split('_r2')[0].split('_r3')[0]
        extra = EXTRA.get(name) if '_r3' in name else EXTRA.get(base)
        txt += (' ' + extra) if extra else ''
        txt += " He never laughs and never grins widely; his lips keep moving in sync with every spoken word until the very last word, then close."
    p['340:319']['inputs']['value'] = txt
    p['340:331']['inputs']['value'] = float(dur)
    seed = zlib.crc32(name.encode()) % (2 ** 31)                           # semente fixa: refazer dá o mesmo clipe
    p['340:285']['inputs']['noise_seed'] = seed; p['340:286']['inputs']['noise_seed'] = seed + 1
    p['341']['inputs']['filename_prefix'] = f'grwm/{name}'
    if os.environ.get('TE'): p['340:318']['inputs']['text_encoder'] = os.environ['TE']
    return p

def nome_do_prompt(pr):
    try: return pr['341']['inputs']['filename_prefix'].split('/', 1)[1]
    except Exception: return None

def no_pod():
    """{nome: prompt_id} do que já está na fila ou no histórico do pod (para não pagar duas vezes depois de um reinício)."""
    q = req('/queue'); h = req('/history?max_items=500'); r = {}
    for item in q.get('queue_running', []) + q.get('queue_pending', []):
        n = nome_do_prompt(item[2]); r[n] = item[1]
    for pid, x in h.items():
        n = nome_do_prompt(x.get('prompt', [None, None, {}])[2])
        if n and x.get('status', {}).get('status_str') != 'error': r[n] = pid
    return r

def dur_mp4(fn):
    try:
        o = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,duration,width,height', '-of', 'json', fn],
                           capture_output=True, text=True).stdout
        s = json.loads(o)['streams']; v = [x for x in s if x['codec_type'] == 'video']; a = [x for x in s if x['codec_type'] == 'audio']
        return float(v[0]['duration']) if v and a else None
    except Exception: return None

def tempo_gpu(st):
    ini = fim = None
    for tipo, d in st.get('messages', []):
        if tipo == 'execution_start': ini = d.get('timestamp')
        if tipo in ('execution_success', 'execution_error', 'execution_interrupted'): fim = d.get('timestamp')
    return (fim - ini) / 1000 if ini and fim else None

def esperar(pid, name, d):
    t0 = time.time()
    while time.time() - t0 < TIMEOUT_CLIPE:
        try: h = req(f'/history/{pid}')
        except Exception as e: diz('aguardando (rede)', name, e); time.sleep(15); continue
        if pid in h:
            st = h[pid].get('status', {})
            if st.get('status_str') == 'error': diz('ERRO', name, json.dumps(st.get('messages'))[-1500:]); return None
            for o in h[pid].get('outputs', {}).values():
                for v in o.get('images', []) + o.get('videos', []) + o.get('gifs', []):
                    if not v['filename'].endswith('.mp4'): continue
                    q = urllib.parse.urlencode({'filename': v['filename'], 'subfolder': v['subfolder'], 'type': v['type']})
                    fn = f'clipes/{name}.mp4'
                    open(fn + '.part', 'wb').write(req(f'/view?{q}', raw=True, timeout=600)); os.replace(fn + '.part', fn)
                    dd = dur_mp4(fn)
                    if dd is None or abs(dd - d) > 0.6: diz('AVISO', name, 'duração', dd, 'esperado', d)
                    return tempo_gpu(st) or 0.0
            if st.get('completed'): diz('SEM SAÍDA', name); return None
        time.sleep(5)
    diz('TIMEOUT', name); req('/interrupt', b'{}'); return None

def apagar_pela_api(motivo):
    """Rede de segurança além do vigia: apaga o NOSSO pod pela API (chave só no ambiente) e confere."""
    diz('APAGANDO o pod pela API:', motivo)
    if not os.environ.get('RUNPOD_API_KEY'): diz('SEM RUNPOD_API_KEY aqui: apague com pod_lincoln.py apagar AGORA'); return
    import pod_lincoln; pod_lincoln.apagar()

def esperar_pronto():
    t0 = time.time(); ult = ''; viu_boot = False
    while time.time() - t0 < 3600:
        try: e = http(ST + '/estado.txt', raw=True, tries=1, timeout=20).decode(errors='replace').strip()
        except Exception: e = 'sem resposta (pod subindo)'
        if e != ult: diz('pod:', e); ult = e
        if e[:2] in ('1/', '2/', '3/', '4/', '5/') or e.startswith('PRONTO'): viu_boot = True
        if e.startswith('PRONTO'): return
        if e.startswith(('ERRO', 'GPU_RUIM', 'HOST_FRACO', 'APAGANDO')): apagar_pela_api(e); sys.exit('pod falhou: ' + e)
        if not viu_boot and time.time() - t0 > 600: apagar_pela_api('o boot não começou em 10 min'); sys.exit('boot não começou')
        time.sleep(20)
    apagar_pela_api('não ficou PRONTO em 60 min'); sys.exit('pod não ficou PRONTO em 60 min')

# ---------------- seleção ----------------
sel = None; extra = []
if '--teste' in sys.argv: sel = {'P28', 'P18', 'P25'}; extra = [('P25', '_inteiro')]
PILOTO = ['P28', 'P18', 'P25']
if '--tudo' in sys.argv: extra = [('P25', '_inteiro')]   # fila inteira, com os clipes do piloto na frente
if '--so' in sys.argv: sel = set(sys.argv[sys.argv.index('--so') + 1].split(','))
seco = '--seco' in sys.argv
fila = []
for j in jobs:
    vari = [('', False)] + [(suf, True) for jb, suf in extra if jb == j['job']]
    if sel and j['job'] not in sel: continue
    if j['job'] not in prompts.J: sys.exit(f"{j['job']} sem imagem em prompts.J")
    img = f"imagens/{prompts.J[j['job']][0]}.jpg"
    if not os.path.exists(img): sys.exit(f'FALTA {img}')
    for suf, inteiro in vari:
        for name, aud, d in segs(j, suf, inteiro):
            if name in PULAR: continue
            if not seco and os.path.exists(f'clipes/{name}.mp4') and dur_mp4(f'clipes/{name}.mp4'): continue
            fila.append((j['job'], name, img, aud, d))
TODOS = {}                                   # nome -> (job, img, audio, dur) de todos os pedaços (para refazer)
for j in jobs:
    if j['job'] not in prompts.J: continue
    for name, aud, d in segs(j): TODOS[name] = (j['job'], f"imagens/{prompts.J[j['job']][0]}.jpg", aud, d)
PEDIDOS = set(); EXTRA = {}
MAXR = float(os.environ.get('MAXR', '6'))    # refação em pedaços de no máx. ~6 s (as bocas congeladas começaram depois de ~5 s)
def refazer_novos():
    """refazer.txt: uma linha por clipe, "P01_1" ou "P01_1 | texto extra do prompt (inglês)".
    Cada um entra na fila como <nome>_r2 (ou _r2a, _r2b... cortado no ponto mais quieto, pedaços <= MAXR s)."""
    try: linhas = [x.strip() for x in open('refazer.txt').read().split('\n') if x.strip()]
    except FileNotFoundError: return []
    novos = []
    for ln in linhas:
        n, _, extra = (x.strip() for x in ln.partition('|'))
        if '_r2' in n and n not in TODOS and n.split('_r2')[0] in TODOS and os.path.exists(f'tmp_audio/{n}.wav'):
            # 2ª refação de um pedaço já refeito (ex.: P11A_r2a -> P11A_r3a): mesmo áudio, outra semente, sem cortar de novo
            rn = n.replace('_r2', '_r3')
            if extra: EXTRA[rn] = extra
            if rn in PEDIDOS or (os.path.exists(f'clipes/{rn}.mp4') and dur_mp4(f'clipes/{rn}.mp4')): continue
            job, img = TODOS[n.split('_r2')[0]][:2]; a, sr = sf.read(f'tmp_audio/{n}.wav', dtype='float32')
            PEDIDOS.add(rn); novos.append((job, rn, img, f'tmp_audio/{n}.wav', len(a) / sr)); continue
        if n not in TODOS: diz('refazer: nome desconhecido', n); continue
        if extra: EXTRA[n] = extra
        job, img, aud, d = TODOS[n]
        a, sr = sf.read(aud, dtype='float32')
        nz = np.nonzero(np.abs(a) > 1e-4)[0]; a = a[:nz[-1] + 1] if len(nz) else a      # tira o silêncio do enchimento
        partes = split(a, sr, MAXR, jan=25)   # corte quieto a até 1,25 s do ponto ideal: pedaços parecidos
        for i, pa in enumerate(partes):
            rn = n + '_r2' + (chr(97 + i) if len(partes) > 1 else '')
            if rn in PEDIDOS or (os.path.exists(f'clipes/{rn}.mp4') and dur_mp4(f'clipes/{rn}.mp4')): continue
            dd = math.ceil((len(pa) / sr + 0.3) * 3) / 3
            pa = np.concatenate([pa, np.zeros(int(round(dd * sr)) - len(pa), np.float32)])
            out = f'tmp_audio/{rn}.wav'; sf.write(out, pa, sr)
            PEDIDOS.add(rn); novos.append((job, rn, img, out, dd))
    return novos
if '--tudo' in sys.argv: fila.sort(key=lambda f: PILOTO.index(f[0]) if f[0] in PILOTO else len(PILOTO))   # estável: o resto mantém a ordem
fila += refazer_novos()   # refações sempre no FIM (o ComfyUI as põe no fim da fila; esperar por elas antes travaria os downloads)
if not fila: diz('nada a fazer: todos os clipes já estão em clipes/'); sys.exit(0)
if not seco and TETO <= 0: sys.exit('TETO é obrigatório (ex.: TETO=0.75 no piloto, TETO=2.00 na fila inteira)')
total = sum(f[4] for f in fila)
diz(len(fila), 'clipes;', round(total / 60, 2), 'min de vídeo; maior', max(f[4] for f in fila), 's;', URL)
if '--esperar' in sys.argv and ST: esperar_pronto()
req('/system_stats')

# ---------------- enfileira tudo de uma vez (pula o que o pod já tem) ----------------
ja = {} if seco else no_pod(); pids = []
for job, n, img, aud, d in fila:
    if n in ja: diz('já está no pod:', n); pids.append((n, ja[n], d)); continue
    try: pid = req('/prompt', json.dumps({'prompt': montar(job, n, img, aud, d), 'client_id': 'fila-lincoln'}).encode())['prompt_id']
    except urllib.error.HTTPError as e: diz('VALIDAÇÃO FALHOU', n, e.read().decode()[:1500]); continue
    pids.append((n, pid, d))
if seco:
    req('/queue', json.dumps({'clear': True}).encode()); req('/interrupt', b'{}')
    diz('SECO:', len(pids), 'de', len(fila), 'prompts aceitos pelo ComfyUI'); sys.exit(0 if len(pids) == len(fila) else 1)
diz('na fila:', len(pids))

# ---------------- baixa um por um, mede, projeta o custo ----------------
med = open('clipes/medicoes.csv', 'a'); falhas = []; gs = vs = 0.0; parou = False
t0 = float(os.environ.get('T0_POD') or time.time())   # hora em que o pod foi criado: a projeção conta o tempo já pago
def poe_refazer():
    for job, n, img, aud, d in refazer_novos():
        try:
            pids.append((n, req('/prompt', json.dumps({'prompt': montar(job, n, img, aud, d), 'client_id': 'fila-lincoln'}).encode())['prompt_id'], d))
            fila.append((job, n, img, aud, d)); diz('REFAZER na fila:', n)
        except Exception as e: diz('não enfileirou a refação', n, e)
for i, (n, pid, d) in enumerate(pids):   # a lista cresce com as refações pedidas durante a fila
    poe_refazer()
    g = esperar(pid, n, d)
    if g is None: falhas.append(n); continue
    gs += g; vs += d; med.write(f'{n},{d:.2f},{g:.1f},{g / d:.2f}\n'); med.flush()
    falta = sum(x[2] for x in pids[i + 1:]); proj = (time.time() - t0 + falta * gs / max(vs, 1e-6)) / 3600 * PRECO_H
    diz(f'{n} ok  {g:.0f}s GPU / {d:.1f}s = {g / d:.1f} s/s  ({i + 1}/{len(pids)})  falta ~{falta * gs / max(vs, 1e-6) / 60:.0f} min de GPU (estimativa)')
    if TETO and i >= 2 and proj > TETO:
        diz(f'PARANDO: projeção da fila US${proj:.2f} passa do teto US${TETO:.2f} (estimativa). Limpando a fila.')
        req('/queue', json.dumps({'clear': True}).encode()); falhas += [x[0] for x in pids[i + 1:]]; parou = True; break
if falhas and not parou:                     # uma nova tentativa (semente diferente) para os que falharam
    diz('tentando de novo 1 vez:', ','.join(falhas)); de_novo = []
    for job, n, img, aud, d in fila:
        if n not in falhas: continue
        p = montar(job, n, img, aud, d); p['340:285']['inputs']['noise_seed'] += 7; p['340:286']['inputs']['noise_seed'] += 7
        try: de_novo.append((n, req('/prompt', json.dumps({'prompt': p, 'client_id': 'fila-lincoln'}).encode())['prompt_id'], d))
        except Exception as e: diz('não reenfileirou', n, e)
    for n, pid, d in de_novo:
        g = esperar(pid, n, d)
        if g is not None:
            falhas.remove(n); gs += g; vs += d; med.write(f'{n},{d:.2f},{g:.1f},{g / d:.2f}\n'); med.flush(); diz(n, 'ok na 2ª tentativa')
ESPERA = float(os.environ.get('ESPERA_REVISOR', '0'))   # min parados esperando o revisor pedir refações (pod ligado = custo)
if ESPERA and not parou:
    diz(f'fila acabou; espero o revisor até {ESPERA:.0f} min (refazer.txt) ou revisao_ok.txt')
    fim_espera = time.time() + ESPERA * 60
    while time.time() < fim_espera and not os.path.exists('revisao_ok.txt'):
        k = len(pids); poe_refazer()
        for n, pid, d in pids[k:]:
            g = esperar(pid, n, d)
            if g is None: falhas.append(n); continue
            gs += g; vs += d; med.write(f'{n},{d:.2f},{g:.1f},{g / d:.2f}\n'); med.flush(); diz(f'{n} ok (refação) {g:.0f}s GPU')
            fim_espera = max(fim_espera, time.time() + 3 * 60)
        if (time.time() - t0) / 3600 * PRECO_H > TETO: diz('PARANDO a espera: passou do teto'); break
        time.sleep(15)
diz('FIM.', len(pids) - len(falhas), 'ok; falhas:', ','.join(falhas) or 'nenhuma', f'; média {gs / max(vs, 1e-6):.1f} s de GPU por s')
if '--apagar-no-fim' in sys.argv:
    try:
        open('tmp_audio/APAGAR_AGORA.txt', 'w').write('fim')
        upload('tmp_audio/APAGAR_AGORA.txt'); diz('pedido de apagar enviado ao pod (o vigia remove em até 30 s)')
    except Exception as e: diz('não consegui avisar o pod:', e)
    time.sleep(45); apagar_pela_api('fim da fila (confirmação)')
sys.exit(1 if falhas else 0)
