# Saca de la textura de color base la luz que UltraTex pinta (sombreado de arriba, reflejos): sin esto Blender le
# suma su propia luz y la ropa se ve lustrada. Corre en Blender; lo llama retexturizar_ultratex.py después de cada
# repintado (malla.ultratex.sacar_luz). Escribe un PNG con la textura limpia; el GLB lo arma retexturizar_ultratex
# (cambia solo la imagen: la malla y las UV quedan como las dejó UltraTex).
# uso: blender -b --factory-startup -P luz_pintada.py -- <modelo.glb> <salida.png> <json con las opciones>
# Modelo: log(luminancia) = log(albedo de la zona) + SH2(normal)·c, con zonas por k-means sobre el color normalizado;
# el color se divide por exp(SH2(n)·c) (`fuerza`). Después, lo que queda más claro que `tope` veces la mediana de su
# zona (los reflejos) se baja hacia ese tope (`reflejos`: 0 no toca, 1 recorta). Las zonas salen solo
# del color y mezclan materiales: el blanco del ojo o un reflejo pálido en la piel caen en la del gris de un puño y su
# tope los volvía grises. Por eso se mira qué hay cerca en 3D (`corregir_zonas`, `referencia`).
import json, sys

import bpy
import numpy as np

POR_DEFECTO = {'fuerza': 1.0, 'reflejos': 1.0, 'tope': 1.12, 'zonas': 16}
MUY_CLARO = 1.6   # veces el tope de su zona: desde ahí un texel es sospechoso de ser el reflejo de otra
OTRO_MATERIAL = (1.7, 2.6)   # veces la mediana de su zona, en promedio en un lugar del cuerpo: de reflejo a otro material
LUM = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def sh2(n):
    """Armónicos esféricos de orden 2 sin el constante (8 términos)."""
    x, y, z = n[..., 0], n[..., 1], n[..., 2]
    return np.stack([x, y, z, x * y, y * z, x * z, x * x - y * y, 3 * z * z - 1], -1)


def hornear(ob, nt, lado, **que):
    """Un bake de Cycles (CPU, 1 muestra, con margen) a una imagen de floats: (lado, lado, 3)."""
    img = bpy.data.images.new('horneado', lado, lado, float_buffer=True)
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
    bpy.ops.object.bake(margin=16, use_clear=True, **que)
    out = np.array(img.pixels[:], dtype=np.float32).reshape(lado, lado, 4)[..., :3]
    nt.nodes.remove(nodo)
    bpy.data.images.remove(img)
    return out


def normales_horneadas(ob, nt, lado):
    """Normales de mundo por texel (bake NORMAL en el espacio del objeto)."""
    n = hornear(ob, nt, lado, type='NORMAL', normal_space='OBJECT') * 2 - 1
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


def cercania(pos, celdas=100, radio=2):
    """Para mirar qué hay cerca de cada texel en 3D (en la UV quedan pegadas piezas que en el cuerpo están lejos: el
    pelo al lado del antebrazo): devuelve suma(cuales, pesos), que suma `pesos` (o cuenta) de los texels `cuales` en
    una caja de ±radio celdas de alto/`celdas` alrededor de cada celda, y la celda de cada texel."""
    lo, hi = np.percentile(pos, 0.1, 0), np.percentile(pos, 99.9, 0)
    paso = (hi - lo).max() / celdas
    n = np.ceil((hi - lo) / paso).astype(int) + 1
    celda = np.ravel_multi_index(np.clip(((pos - lo) / paso).astype(np.int32), 0, n - 1).T, n)

    def suma(cuales, pesos=None):
        v = np.bincount(celda[cuales], pesos, minlength=n.prod()).reshape(n)
        for eje in range(3):
            s = np.concatenate([np.zeros_like(v.take([0], eje)), v.cumsum(eje)], eje)
            i = np.arange(n[eje])
            v = s.take(np.minimum(i + radio + 1, n[eje]), eje) - s.take(np.maximum(i - radio, 0), eje)
        return v.ravel()
    return suma, celda


def corregir_zonas(lin, cuales, lab, suma, celda, K, tope):
    """Texels de `cuales` mucho más claros que su zona (se iban a oscurecer: `MUY_CLARO`) cuyo color es el de una zona
    que está cerca, con o sin blanco encima (c = a·m + b): son de esa otra (un reflejo en la piel, el hueco de la
    oreja). Va a la que lo explica con menos blanco, y si tiene blanco pierde el blanco y conserva la luminancia. Un
    gris de verdad no da esa mezcla (a ~ 0) y queda. Modifica lin y lab; devuelve cuántos."""
    color = np.array([np.median(lin[cuales[lab == k]], 0) if (lab == k).any() else np.ones(3) for k in range(K)])
    total = np.maximum(sum(suma(lab == k) for k in range(K)), 1)
    lum, lum_zona = lin[cuales] @ LUM, color @ LUM
    cand = np.flatnonzero(lum > MUY_CLARO * tope * lum_zona[lab])
    c, lc = lin[cuales[cand]], lum[cand]
    cc = c - c.mean(1, keepdims=True)
    mejor, blanco = np.full(len(cand), -1, np.int32), np.ones(len(cand), np.float32)
    for k in range(K):
        m = color[k]
        mc = m - m.mean()
        if (mc ** 2).sum() < 1e-4:   # zona gris: cualquier gris sería "su reflejo"
            continue
        a = cc @ mc / (mc ** 2).sum()
        b = c.mean(1) - a * m.mean()
        resto = np.linalg.norm(c - a[:, None] * m - b[:, None], axis=1) / (np.linalg.norm(c, axis=1) + 1e-6)
        parte = (suma(lab == k) / total)[celda[cand]]
        si = ((lab[cand] != k) & (parte > 0.08) & (a > 0.15) & (b > -0.03) & (lc > 0.35 * lum_zona[k])
              & (lc < 3 * lum_zona[k]) & (resto < 0.08) & (np.abs(b) / lc < blanco))
        mejor[si], blanco[si] = k, (np.abs(b) / lc)[si]
    si = mejor >= 0
    lab[cand[si]] = mejor[si]
    si &= blanco > 0.1
    cand, k = cand[si], mejor[si]
    lin[cuales[cand]] = color[k] * (lum[cand] / (lum_zona[k] + 1e-6))[:, None]
    return int((mejor >= 0).sum())


def referencia(lum, lab, suma, celda, K):
    """El tono contra el que se mide un reflejo: la mediana de su zona o, donde esa zona es en ese lugar del cuerpo
    mucho más clara que en el resto, su promedio de ahí: es otro material del mismo color (el blanco del ojo, que
    cae en la zona del gris de un puño), no un reflejo."""
    ref = np.empty(len(lab), np.float32)
    for k in range(K):
        si = np.flatnonzero(lab == k)
        if not si.size:
            continue
        med = np.median(lum[si])
        local = (suma(si, lum[si]) / np.maximum(suma(si), 1))[celda[si]]
        desde, hasta = OTRO_MATERIAL
        peso = np.clip((local / med - desde) / (hasta - desde), 0, 1)   # gradual: un corte dejaba bloques en los brillos
        ref[si] = med + (local - med) * peso
    return ref


def limpiar(px, nrm, pos, op):
    """px: color sRGB (H, W, 3) en 0..1; nrm y pos: normales y posiciones (H, W, 3). Devuelve el color sRGB sin la luz pintada."""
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
        suma, celda = cercania(pos.reshape(-1, 3)[cuales])
        n_corr = corregir_zonas(lin, cuales, lab, suma, celda, K, op['tope'])
        print(f'[luz] texels que eran de otra zona: {n_corr / cuales.size * 100:.1f} % de la textura')
        lo = lin[cuales] @ LUM + 1e-4
        exceso = lo / referencia(lo, lab, suma, celda, K)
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
    pos = hornear(ob, nt, lado, type='POSITION')
    nrm, pos = (m[np.arange(H) * lado // H][:, np.arange(W) * lado // W] for m in (nrm, pos))
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    px[..., :3] = limpiar(px[..., :3], nrm, pos, op)
    px[..., 3] = 1.0
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = a[1]
    img.file_format = 'PNG'
    img.save()
    print(f'[luz] listo: {a[1]}')


main()
