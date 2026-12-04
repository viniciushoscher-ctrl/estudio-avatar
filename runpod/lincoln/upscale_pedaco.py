#!/usr/bin/env python3
"""Upscale 4K de UM pedaço 896x512 (Real-ESRGAN realesr-general-x4v3, BSD-3, via spandrel), só CPU.
896x512 x4 = 3584x2048 -> lanczos 3840x2194 -> corte central 3840x2160.
Codificação igual em todos os pedaços (H.264 High, 24 fps, GOP 48, CRF 18 com teto de 20 Mb/s) para juntar com -c copy.
Uso: python upscale_pedaco.py entrada.mp4 saida.mp4"""
import os,sys,subprocess,time,urllib.request,torch
from spandrel import ModelLoader
src,dst=sys.argv[1],sys.argv[2]; W,H=896,512
PTH='realesr-general-x4v3.pth'
if not os.path.exists(PTH):
    urllib.request.urlretrieve('https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth',PTH)
torch.set_num_threads(os.cpu_count())
m=ModelLoader().load_from_file(PTH).model.eval()
dec=subprocess.Popen(['ffmpeg','-loglevel','error','-i',src,'-vf',f'scale={W}:{H}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W*4}x{H*4}','-r','24','-i','-',
    '-vf','scale=3840:-2:flags=lanczos,crop=3840:2160','-c:v','libx264','-preset','medium','-crf','18','-maxrate','20M','-bufsize','40M',
    '-profile:v','high','-level','5.1','-g','48','-keyint_min','48','-sc_threshold','0','-pix_fmt','yuv420p','-r','24','-an',dst],stdin=subprocess.PIPE)
n=W*H*3; k=0; t0=time.time()
with torch.inference_mode():
    while True:
        buf=dec.stdout.read(n)
        if len(buf)<n: break
        x=torch.frombuffer(bytearray(buf),dtype=torch.uint8).view(1,H,W,3).permute(0,3,1,2).float()/255
        y=m(x).clamp(0,1).mul(255).round().byte().permute(0,2,3,1).contiguous().numpy()
        enc.stdin.write(y.tobytes()); k+=1
        if k%50==0: print(f'{k} quadros, {(time.time()-t0)/k:.2f} s/quadro',flush=True)
enc.stdin.close(); assert enc.wait()==0 and dec.wait()==0
print('PRONTO',dst,k,'quadros',round(time.time()-t0),'s')
