#!/usr/bin/env python3
"""4K de UM pedaço 896x512, só CPU, tudo open source:
1) Real-ESRGAN realesr-general-x4v3 (BSD-3) x4 -> 3584x2048 -> lanczos 3840x2194 -> corte 3840x2160;
2) GFPGAN v1.4 (Apache-2.0) nos rostos (olhos e pele), mistura PESO com o original para não ficar 'cara de IA'.
Detecção/colagem dos rostos: facexlib (MIT). Codificação igual em todos os pedaços para juntar com -c copy.
Uso: python upscale_pedaco.py entrada.mp4 saida.mp4"""
import os,sys,subprocess,time,urllib.request,torch,numpy as np,cv2
from spandrel import ModelLoader
from facexlib.utils.face_restoration_helper import FaceRestoreHelper
src,dst=sys.argv[1],sys.argv[2]; W,H=896,512; PESO=float(os.environ.get('PESO','0.6'))
D=os.path.abspath('pesos'); os.makedirs(D,exist_ok=True)
for nm,url in [('realesr-general-x4v3.pth','https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth'),
               ('GFPGANv1.4.pth','https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth')]:
    if not os.path.exists(f'{D}/{nm}'): urllib.request.urlretrieve(url,f'{D}/{nm}')
torch.set_num_threads(os.cpu_count())
sr=ModelLoader().load_from_file(f'{D}/realesr-general-x4v3.pth').model.eval()
gf=ModelLoader().load_from_file(f'{D}/GFPGANv1.4.pth').model.eval()
fh=FaceRestoreHelper(1,face_size=512,crop_ratio=(1,1),det_model='retinaface_resnet50',save_ext='png',use_parse=True,device='cpu',model_rootpath=D)
def rosto(img):
    fh.clean_all(); fh.read_image(img); fh.get_face_landmarks_5(only_center_face=False,resize=640,eye_dist_threshold=20); fh.align_warp_face()
    if not fh.cropped_faces: return img
    for f in fh.cropped_faces:
        x=torch.from_numpy(f[:,:,::-1].copy()).permute(2,0,1).float().div(255).unsqueeze(0)*2-1
        y=gf(x); y=y[0] if isinstance(y,(tuple,list)) else y
        o=((y[0].clamp(-1,1)+1)/2*255).round().byte().permute(1,2,0).numpy()[:,:,::-1]
        fh.add_restored_face(cv2.addWeighted(np.ascontiguousarray(o),PESO,f,1-PESO,0))
    fh.get_inverse_affine(None); return fh.paste_faces_to_input_image(upsample_img=img)
dec=subprocess.Popen(['ffmpeg','-loglevel','error','-i',src,'-vf',f'scale={W}:{H}','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
enc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','3840x2160','-r','24','-i','-',
    '-c:v','libx264','-preset','medium','-crf','18','-maxrate','20M','-bufsize','40M',
    '-profile:v','high','-level','5.1','-g','48','-keyint_min','48','-sc_threshold','0','-pix_fmt','yuv420p','-r','24','-an',dst],stdin=subprocess.PIPE)
n=W*H*3; k=0; t0=time.time()
with torch.inference_mode():
    while True:
        buf=dec.stdout.read(n)
        if len(buf)<n: break
        f=np.frombuffer(buf,np.uint8).reshape(H,W,3)
        x=torch.from_numpy(f[:,:,::-1].copy()).permute(2,0,1).unsqueeze(0).float()/255
        y=sr(x).clamp(0,1).mul(255).round().byte()[0].permute(1,2,0).numpy()[:,:,::-1]
        y=cv2.resize(np.ascontiguousarray(y),(3840,2194),interpolation=cv2.INTER_LANCZOS4)[17:17+2160]
        y=rosto(np.ascontiguousarray(y))
        enc.stdin.write(np.ascontiguousarray(y).tobytes()); k+=1
        if k%25==0: print(f'{k} quadros, {(time.time()-t0)/k:.2f} s/quadro',flush=True)
enc.stdin.close(); assert enc.wait()==0 and dec.wait()==0
print('PRONTO',dst,k,'quadros',round(time.time()-t0),'s')
