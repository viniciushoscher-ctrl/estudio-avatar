"""Teste do InfiniteTalk (MeiGen, Apache-2.0, pelo ComfyUI-WanVideoWrapper do kijai) contra o LongCat:
põe na fila do ComfyUI do pod os primeiros ~TESTE_S s (padrão 60) de blocos 'gen' do vídeo, na ordem
('cheio' 832x480 com walt-rosto.png; 'meio' 512x576 com walt-retrato.png). O último bloco é cortado no fim
de uma frase. Cada bloco vira um MP4 v{NN}/<bloco>-it_00001-audio.mp4 (som original 48 kHz).
Pod com MOTOR=infinitetalk no setup_pod.sh. Uso: python fila_it.py NN pasta_saida_blocos2
Ajustes por env: TESTE_S=60, SAGE=1 (sageattn; senão sdpa), IT_SWAP=20 (blocos no CPU), IT_COR=disabled
(colormatch entre janelas: mkl, hm...), IT_PASSOS=6.
"""
import json, math, os, sys, uuid, wave
from pathlib import Path

FPS = 25
MODELO = "Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors"
IT = "Wan2_1-InfiniteTalk-Single_fp8_e4m3fn_scaled_KJ.safetensors"
LORA = "lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors"
NEG = ("bright tones, overexposed, static, blurred details, subtitles, style, works, paintings, images, static, overall gray, "
       "worst quality, low quality, JPEG compression residue, ugly, incomplete, extra fingers, poorly drawn hands, poorly drawn faces, "
       "deformed, disfigured, misshapen limbs, fused fingers, still picture, messy background, three legs, many people in the background, "
       "walking backwards")
TAM = {"cheio": (832, 480), "meio": (512, 576)}


def selecao(P, teste_s=None):
    """[(peça, segundos a gerar do começo do bloco)] cobrindo ~teste_s s; o último corta no fim de uma frase."""
    teste_s = float(teste_s or os.environ.get("TESTE_S", 60)); out = []; tot = 0.0
    for p in P["pecas"]:
        if p["tipo"] != "gen": continue
        dur = p["fim"] - p["ini"]; falta = teste_s - tot
        if falta < 8: break
        if dur > falta + 8:   # corta: fim da última frase que cabe (senão, no segundo exato)
            fins = [f["fim"] - p["ini"] for f in P.get("frases", []) if p["ini"] + 3 < f["fim"] <= p["ini"] + falta + 4]
            dur = max(fins) if fins else falta
        out.append((p, round(dur, 3))); tot += dur
    return out


def workflow(img, aud, prompt, w, h, n_quadros, prefixo, seed=2):
    """O wanvideo_2_1_14B_I2V_InfiniteTalk_example_03.json do WanVideoWrapper em formato API, sem o MelBandRoFormer
    (a voz já é limpa). Nomes dos inputs conferidos no código dos nodes (kijai, nov/2026)."""
    sage = os.environ.get("SAGE") == "1"
    return {
        "129": {"class_type": "WanVideoVAELoader", "inputs": {"model_name": "Wan2_1_VAE_bf16.safetensors", "precision": "bf16"}},
        "238": {"class_type": "CLIPVisionLoader", "inputs": {"clip_name": "clip_vision_h.safetensors"}},
        "138": {"class_type": "WanVideoLoraSelect", "inputs": {"lora": LORA, "strength": 1.0, "low_mem_load": False, "merge_loras": False}},
        "134": {"class_type": "WanVideoBlockSwap", "inputs": {"blocks_to_swap": int(os.environ.get("IT_SWAP", 20)), "offload_img_emb": False,
                                                              "offload_txt_emb": False, "use_non_blocking": True, "vace_blocks_to_swap": 0,
                                                              "prefetch_blocks": 1, "block_swap_debug": False}},
        "120": {"class_type": "MultiTalkModelLoader", "inputs": {"model": IT}},
        "122": {"class_type": "WanVideoModelLoader", "inputs": {"model": MODELO, "base_precision": "fp16_fast", "quantization": "disabled",
                                                                "load_device": "offload_device", "attention_mode": "sageattn" if sage else "sdpa",
                                                                "block_swap_args": ["134", 0], "lora": ["138", 0], "multitalk_model": ["120", 0]}},
        "284": {"class_type": "LoadImage", "inputs": {"image": img}},
        "281": {"class_type": "ImageResizeKJv2", "inputs": {"image": ["284", 0], "width": w, "height": h, "upscale_method": "lanczos",
                                                            "keep_proportion": "crop", "pad_color": "0, 0, 0", "crop_position": "center",
                                                            "divisible_by": 16, "device": "cpu"}},
        "291": {"class_type": "GetImageSizeAndCount", "inputs": {"image": ["281", 0]}},
        "237": {"class_type": "WanVideoClipVisionEncode", "inputs": {"clip_vision": ["238", 0], "image_1": ["291", 0], "strength_1": 1.0,
                                                                     "strength_2": 1.0, "crop": "center", "combine_embeds": "average",
                                                                     "force_offload": True, "tiles": 0, "ratio": 0.5}},
        "125": {"class_type": "LoadAudio", "inputs": {"audio": aud}},
        "300": {"class_type": "Wav2VecModelLoader", "inputs": {"model": "wav2vec2-chinese-base_fp16.safetensors", "base_precision": "fp16",
                                                               "load_device": "main_device"}},
        # num_frames = teto de quadros: corta o áudio nesse ponto (o bloco cortado do teste usa isso)
        "194": {"class_type": "MultiTalkWav2VecEmbeds", "inputs": {"wav2vec_model": ["300", 0], "audio_1": ["125", 0], "normalize_loudness": True,
                                                                   "num_frames": n_quadros, "fps": float(FPS), "audio_scale": 1.0,
                                                                   "audio_cfg_scale": 1.0, "multi_audio_type": "para"}},
        "241": {"class_type": "WanVideoTextEncodeCached", "inputs": {"model_name": "umt5-xxl-enc-bf16.safetensors", "precision": "bf16",
                                                                     "positive_prompt": prompt, "negative_prompt": NEG, "quantization": "disabled",
                                                                     "use_disk_cache": False, "device": "gpu"}},
        "192": {"class_type": "WanVideoImageToVideoMultiTalk", "inputs": {"vae": ["129", 0], "start_image": ["291", 0], "clip_embeds": ["237", 0],
                                                                          "width": ["291", 1], "height": ["291", 2], "frame_window_size": 81,
                                                                          "motion_frame": 9, "force_offload": False,
                                                                          "colormatch": os.environ.get("IT_COR", "disabled"), "tiled_vae": False,
                                                                          "mode": "infinitetalk", "output_path": ""}},
        "128": {"class_type": "WanVideoSampler", "inputs": {"model": ["122", 0], "image_embeds": ["192", 0], "text_embeds": ["241", 0],
                                                            "multitalk_embeds": ["194", 0], "steps": int(os.environ.get("IT_PASSOS", 6)),
                                                            "cfg": 1.0, "shift": 11.0, "seed": seed, "force_offload": True, "scheduler": "dpm++_sde",
                                                            "riflex_freq_index": 0, "denoise_strength": 1.0, "batched_cfg": False,
                                                            "rope_function": "comfy", "start_step": 0, "end_step": -1, "add_noise_to_samples": True}},
        "309": {"class_type": "WanVideoPassImagesFromSamples", "inputs": {"samples": ["128", 0]}},
        # som original 48 kHz (a saída de áudio do embeds é 16 kHz normalizada); trim_to_audio = -shortest: o vídeo para
        # no fim do áudio (sobra da última janela) e, no bloco cortado, o som para no fim do vídeo
        "131": {"class_type": "VHS_VideoCombine", "inputs": {"images": ["309", 0], "audio": ["125", 0], "frame_rate": FPS, "loop_count": 0,
                                                             "filename_prefix": prefixo, "format": "video/h264-mp4", "pix_fmt": "yuv420p",
                                                             "crf": 19, "save_metadata": True, "trim_to_audio": True, "pingpong": False,
                                                             "save_output": True}},
    }


def main():
    import comfy
    V, d = sys.argv[1], Path(sys.argv[2]); base = "http://127.0.0.1:8188"
    P = json.load(open(d / "pecas.json")); prompt = Path("/workspace/walt-prompt.txt").read_text(encoding="utf-8").strip()
    img = {"cheio": comfy.enviar(base, Path("/workspace/walt-rosto.png")), "meio": comfy.enviar(base, Path("/workspace/walt-retrato.png"))}
    for p, seg in selecao(P):
        if p["arquivo"] in os.environ.get("PULAR", "").replace(",", " ").split(): continue   # já baixados numa máquina anterior
        wav = d / "blocos" / f"{p['arquivo']}.wav"
        with wave.open(str(wav)) as w: dur = w.getnframes() / w.getframerate()
        seg = min(seg, dur); n = min(10000, math.ceil(seg * FPS))
        aud = comfy.enviar(base, wav); w, h = TAM[p["formato"]]
        wf = workflow(img[p["formato"]], aud, prompt, w, h, n, f"v{V}/{p['arquivo']}-it")
        r = json.loads(comfy.pedir(base + "/prompt", json.dumps({"prompt": wf, "client_id": uuid.uuid4().hex}).encode(),
                                   {"Content-Type": "application/json"}))
        if r.get("node_errors") or r.get("error"): sys.exit(json.dumps(r)[:1500])
        print("na fila (infinitetalk):", p["arquivo"], p["formato"], f"{seg:.0f} de {dur:.0f} s", f"{n} quadros", flush=True)


if __name__ == "__main__":
    main()
