# Paso 2 con VecShape (DreamTechAI): imagen -> forma 3D, sin textura (la pinta UltraTex: malla.ultratex). Corre con el
# venv de VecShape (<vecshape_dir>/venv; pipeline.py lo lanza con config.json > env_modelos: caché de HuggingFace para
# DINOv2 y BiRefNet).
# uso: <venv>/bin/python generar_malla_vecshape.py <imagen> <dir_salida> <caras> <seed> <pasos> [caras_min]
# Salida: sin_fondo.png (BiRefNet, o el alfa de la imagen si lo trae) y modelo.glb (una sola superficie cerrada de
# marching cubes, bajada a <caras> con pyfqmr, en el marco de TRELLIS.2: +Y arriba, frente +Z, ~1 de alto).
# Pesos: <vecshape_dir>/pesos (instalar.sh) o, si no está, wushuang98/VecShape de la caché de HuggingFace.
# Licencia: el código de VecShape es MIT, salvo dos partes de FlashVDM (atención por regiones del decodificador y la
# grilla jerárquica) con la licencia comunitaria de Tencent Hunyuan FlashVDM, que no vale en la UE, el Reino Unido ni
# Corea del Sur (docs/licencias.md).
import importlib.machinery
import os
import sys
import time
import types

os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch
import torch.nn.functional as F
import trimesh
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar_malla_trellis import CARAS_MIN, sin_sueltos


def flash_attn_sdpa():
    """VecShape llama a flash_attn_func(q, k, v) (B, L, H, D). Sin flash-attn instalado (no hay rueda para torch 2.14 +
    CUDA 13 y compilarlo lleva horas) se usa la atención de torch: mismo resultado, ~igual de rápido en la RTX 4080."""
    try:
        import flash_attn  # noqa: F401
        return
    except ImportError:
        pass

    def flash_attn_func(q, k, v, dropout_p=0.0, softmax_scale=None, causal=False, **_):
        o = F.scaled_dot_product_attention(q.transpose(1, 2), k.transpose(1, 2), v.transpose(1, 2),
                                           dropout_p=dropout_p, is_causal=causal, scale=softmax_scale)
        return o.transpose(1, 2)

    # un módulo con __spec__ (transformers lo busca con find_spec); sin metadata de paquete, transformers no lo da
    # por instalado y no intenta usarlo para DINOv2
    mod = types.ModuleType('flash_attn')
    mod.__spec__ = importlib.machinery.ModuleSpec('flash_attn', None)
    mod.flash_attn_func, mod.__version__ = flash_attn_func, 'sdpa'
    sys.modules['flash_attn'] = mod


def main():
    img_path, out = sys.argv[1], sys.argv[2]
    caras, seed, pasos = (int(a) for a in sys.argv[3:6])
    caras_min = int(sys.argv[6]) if len(sys.argv) > 6 else CARAS_MIN
    os.makedirs(out, exist_ok=True)
    flash_attn_sdpa()
    from vecshape import VecShapePipeline

    pesos = os.path.join(os.environ.get('VECSHAPE_DIR', ''), 'pesos')
    origen = pesos if os.path.isfile(os.path.join(pesos, 'model_index.json')) else 'wushuang98/VecShape'
    t = time.time()
    pipe = VecShapePipeline.from_pretrained(origen).to('cuda')
    print(f'[malla] VecShape cargado ({time.time() - t:.0f} s, {origen})', flush=True)

    imagen = Image.open(img_path)
    if imagen.mode == 'RGBA' and imagen.getchannel('A').getextrema()[0] < 250:
        sin_fondo = imagen   # ya viene recortada
    else:
        sin_fondo = pipe.remove_background(imagen.convert('RGB'))   # BiRefNet, el mismo que usa VecShape adentro
    sin_fondo.save(os.path.join(out, 'sin_fondo.png'))

    t = time.time()
    torch.cuda.reset_peak_memory_stats()
    # con RGBA VecShape usa el alfa y los colores bien (con RGB cambia rojo por azul, a propósito, para igualar su
    # inferencia original): la forma casi no cambia
    m = pipe(sin_fondo, seed=seed, num_inference_steps=pasos, target_faces=caras if caras >= 10000 else None)
    print(f'[malla] forma en {time.time() - t:.0f} s, pico de VRAM {torch.cuda.max_memory_allocated() / 2**30:.1f} GB',
          flush=True)
    del pipe
    torch.cuda.empty_cache()

    malla = trimesh.Trimesh(m.vertices, m.faces, process=False)
    if malla.volume < 0:   # sale del revés (normales para adentro): Blender y UltraTex la verían al revés
        malla.invert()
    malla = sin_sueltos(malla, caras_min)
    # al marco de TRELLIS.2 (centrada, el lado más largo ~1): VecShape sale en [-1, 1]
    malla.apply_translation(-malla.bounds.mean(axis=0))
    malla.apply_scale(0.98 / malla.extents.max())
    malla.export(os.path.join(out, 'modelo.glb'))
    print(f'[malla] {len(malla.faces)} caras, estanca: {malla.is_watertight}', flush=True)
    print('[malla] listo:', os.path.join(out, 'modelo.glb'), flush=True)


if __name__ == '__main__':
    main()
