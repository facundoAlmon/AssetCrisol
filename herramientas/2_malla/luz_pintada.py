# Saca de la textura de color base la luz que UltraTex pinta (sombreado de arriba, reflejos): sin esto Blender le
# suma su propia luz y la ropa se ve lustrada. Corre en Blender; lo llama retexturizar_ultratex.py después de cada
# repintado (malla.ultratex.sacar_luz). Escribe un PNG con la textura limpia; el GLB lo arma retexturizar_ultratex
# (cambia solo la imagen: la malla y las UV quedan como las dejó UltraTex).
# uso: blender -b --factory-startup -P luz_pintada.py -- <modelo.glb> <salida.png> <json con las opciones>
# Modelo: log(luminancia) = log(albedo de la zona) + SH2(normal)·c, con zonas por k-means sobre el color normalizado;
# el color se divide por exp(SH2(n)·c) (`fuerza`). Después, lo que queda más claro que `tope` veces la mediana de su
# zona (los reflejos) se baja hacia ese tope (`reflejos`: 0 no toca, 1 recorta).
import json, sys

import bpy
import numpy as np

POR_DEFECTO = {'fuerza': 1.0, 'reflejos': 1.0, 'tope': 1.12, 'zonas': 16}
LUM = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def sh2(n):
    """Armónicos esféricos de orden 2 sin el constante (8 términos)."""
    x, y, z = n[..., 0], n[..., 1], n[..., 2]
    return np.stack([x, y, z, x * y, y * z, x * z, x * x - y * y, 3 * z * z - 1], -1)


def normales_horneadas(ob, nt, lado):
    """Normales de mundo por texel (Cycles, bake NORMAL en el espacio del objeto, con margen), lado x lado."""
    img = bpy.data.images.new('normales', lado, lado, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    nodo = nt.nodes.new('ShaderNodeTexImage')
    nodo.image = img
    nt.nodes.active = nodo
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 1
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.bake(type='NORMAL', normal_space='OBJECT', margin=16, use_clear=True)
    n = np.array(img.pixels[:], dtype=np.float32).reshape(lado, lado, 4)[..., :3] * 2 - 1
    nt.nodes.remove(nodo)
    bpy.data.images.remove(img)
    n = n @ np.array(ob.matrix_world.to_3x3(), dtype=np.float32).T
    return n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-6)


def zonas(lin, lum, cuales, centros):
    """Índice de la zona más cercana de cada texel de `cuales` (de a bloques: 16 M de texels no entran de una)."""
    out = np.empty(cuales.size, np.int32)
    for s in range(0, cuales.size, 1_000_000):
        t = cuales[s:s + 1_000_000]
        f = np.concatenate([lin[t] / lum[t, None], 0.3 * np.log(lum[t])[:, None]], 1)
        out[s:s + 1_000_000] = ((f[:, None] - centros[None]) ** 2).sum(2).argmin(1)
    return out


def limpiar(px, nrm, op):
    """px: color sRGB (H, W, 3) en 0..1; nrm: normales (H, W, 3). Devuelve el color sRGB sin la luz pintada."""
    H, W, _ = px.shape
    lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4).reshape(-1, 3)
    lum = lin @ LUM + 1e-4
    n = nrm.reshape(-1, 3)
    valido = np.isfinite(n).all(1) & (np.abs(n).sum(1) > 0.5)
    usar = np.flatnonzero(valido & (lum > 0.003))
    if usar.size < 1000:
        print('[luz] casi sin texels con normal: queda como está')
        return px
    rng = np.random.default_rng(0)
    muestra = rng.choice(usar, min(200_000, usar.size), replace=False)
    feat = np.concatenate([lin[muestra] / lum[muestra, None], 0.3 * np.log(lum[muestra])[:, None]], 1)
    K = int(op['zonas'])
    centros = feat[rng.choice(len(feat), K, replace=False)]
    for _ in range(25):
        lab = ((feat[:, None] - centros[None]) ** 2).sum(2).argmin(1)
        centros = np.array([feat[lab == k].mean(0) if (lab == k).any() else centros[k] for k in range(K)])
    X = np.concatenate([np.eye(K)[lab], sh2(n[muestra])], 1)
    y = np.log(lum[muestra])
    bien = np.ones(len(y), bool)
    for _ in range(3):   # robusta: sin los residuos grandes (reflejos, costuras)
        coef, *_ = np.linalg.lstsq(X[bien], y[bien], rcond=None)
        r = y - X @ coef
        bien = np.abs(r) < 2.5 * np.std(r[bien])
    som = sh2(n) @ coef[K:]
    som -= np.median(som[valido])
    print(f'[luz] sombreado pintado: {np.round(coef[K:], 3).tolist()}')
    lin = lin * np.where(valido, np.exp(-op['fuerza'] * np.clip(som, -1.5, 1.5)), 1.0)[:, None]
    if op['reflejos'] > 0:
        cuales = np.flatnonzero(valido & (lum > 0.003))
        lab = zonas(lin, lin @ LUM + 1e-4, cuales, centros)
        lo = lin[cuales] @ LUM + 1e-4
        med = np.array([np.median(lo[lab == k]) if (lab == k).any() else 1.0 for k in range(K)])
        exceso = lo / med[lab]
        tope = op['tope']
        nuevo = np.where(exceso > tope, tope + (exceso - tope) * (1 - op['reflejos']), exceso)
        lin[cuales] *= (nuevo / np.maximum(exceso, 1e-6))[:, None]
        print(f'[luz] reflejos bajados en {(exceso > tope).mean() * 100:.1f} % de la textura')
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055).reshape(H, W, 3)


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    op = {**POR_DEFECTO, **json.loads(a[2])}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a[0])
    ob = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
    nt = ob.data.materials[0].node_tree
    img = next(n for n in nt.nodes if n.type == 'TEX_IMAGE').image
    W, H = img.size
    lado = max(512, W // 2)
    nrm = normales_horneadas(ob, nt, lado)
    nrm = nrm[np.arange(H) * lado // H][:, np.arange(W) * lado // W]
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    px[..., :3] = limpiar(px[..., :3], nrm, op)
    px[..., 3] = 1.0
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = a[1]
    img.file_format = 'PNG'
    img.save()
    print(f'[luz] listo: {a[1]}')


main()
