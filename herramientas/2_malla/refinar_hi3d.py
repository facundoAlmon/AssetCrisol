# Paso opcional de la malla (malla.refinar, `crisol refinar <n>`): Hi3D afina la forma de la malla del motor en
# ComfyUI (nodos Aero-Ex-ComfyUI-Hi3D) y después UltraTex la repinta. Corre con el python3 del sistema; ComfyUI hace
# todo. Hi3D devuelve solo geometría (millones de caras, en el marco de la malla de entrada): `diezmar.py` (Blender)
# la suelda y la baja a malla.refinar.caras.
# Probado (2026-12-08) con Pixal3D y TRELLIS.2: sin las dos pasadas de Remesh `solid` de ComfyUI la salida viene rota
# (parches, agujeros); con ellas sale de una pieza y sin capas internas. El bone heat no le da peso a ningún vértice:
# pipeline.cargar pone modelo.pesos_estanca en 0.01 cuando la malla está refinada.
import json, os, shutil, subprocess, sys, time, urllib.request, uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '1_imagen'))
import generar_imagen  # noqa: E402

MODELOS = ('hi3d_v1', 'hi3d_v1_int8')   # checkpoints/<modelo>.safetensors: el int8 pesa la mitad (~4,3 GB)
DINO, CLIP = 'dinov2-large.safetensors', 'clip-vit-large-patch14.safetensors'
RESOLUCIONES = ('512', '1024', '1536')   # Hi3D refina en cadena: cada etapa parte de la anterior


def opciones(op):
    """malla.refinar: true o {resolucion, seed, caras, pasos, modelo} -> valores efectivos."""
    op = op if isinstance(op, dict) else {}
    reso = str(op.get('resolucion', 1536))
    if reso not in RESOLUCIONES:
        sys.exit(f'[refinar] malla.refinar.resolucion: {reso} (hay {", ".join(RESOLUCIONES)})')
    modelo = op.get('modelo', MODELOS[0])
    if modelo not in MODELOS:
        sys.exit(f'[refinar] malla.refinar.modelo: {modelo} (hay {", ".join(MODELOS)})')
    return {'resolucion': reso, 'seed': int(op.get('seed', 42)), 'caras': int(op.get('caras', 100000)),
            'pasos': int(op.get('pasos', 25)), 'modelo': modelo}


def workflow(imagen, malla, prefijo, op):
    n = lambda c, **i: {'class_type': c, 'inputs': i}  # noqa: E731
    w = {
        'ckpt': n('Hi3DCheckpointLoader', ckpt_name=op['modelo'] + '.safetensors'),
        'dino': n('CLIPVisionLoader', clip_name=DINO),
        'clip': n('CLIPVisionLoader', clip_name=CLIP),
        'img': n('LoadImage', image=imagen),
        'fondo_m': n('LoadBackgroundRemovalModel', bg_removal_name='birefnet.safetensors'),
        'fondo': n('RemoveBackground', bg_removal_model=['fondo_m', 0], image=['img', 0]),
        'recorte': n('ImageCropToMask', images=['img', 0], masks=['fondo', 0], width=1024, height=1024,
                     pad_factor=1.2, grow_mask=0, background='#ffffff'),
        'cond': n('Hi3DConditioning', dino_vision=['dino', 0], clip_vision=['clip', 0], image=['recorte', 0]),
        # Load3D pide también las imágenes del visor del nodo: cualquiera sirve
        'malla': n('Load3D', model_file=f'3d/{malla}', width=1024, height=1024,
                   image={'image': imagen, 'mask': imagen, 'normal': imagen, 'recording': '', 'camera_info': {}}),
        'comp': n('Get3DComponents', model_3d=['malla', 6]),
    }
    actual = ['comp', 0]
    for i in (1, 2):   # dos pasadas de Remesh sólido: sin ellas Hi3D devuelve parches y agujeros
        w[f'remesh{i}'] = n('RemeshMesh', mesh=actual, resolution=1024, sign_mode='solid', **{
            'sign_mode.fill': 20.0, 'sign_mode.qef': False}, band=1.0, project_back=0.0, fix_poles=False,
            smooth_iters=0, drop_small_components=0.01, precluster_max_verts=20000000)
        actual = [f'remesh{i}', 0]
    for r in RESOLUCIONES[:RESOLUCIONES.index(op['resolucion']) + 1]:
        w[f'etapa{r}'] = n('Hi3DRefineStage', positive=['cond', 0], negative=['cond', 1], mesh=actual, resolution=r)
        w[f'muestreo{r}'] = n('Hi3DSampler', model=['ckpt', 0], positive=[f'etapa{r}', 0], negative=[f'etapa{r}', 1],
                              latent=[f'etapa{r}', 2], seed=op['seed'], steps=op['pasos'])
        w[f'deco{r}'] = n('VAEDecodeHi3D', samples=[f'muestreo{r}', 0], vae=['ckpt', 1])
        actual = [f'deco{r}', 0]
    w['guardar'] = n('SaveGLB', mesh=actual, filename_prefix=prefijo)
    return w


def correr(cfg, w):
    url = cfg['comfyui_url']
    req = urllib.request.Request(url + '/prompt', method='POST', headers={'Content-Type': 'application/json'},
                                 data=json.dumps({'prompt': w, 'client_id': uuid.uuid4().hex}).encode())
    try:
        pid = json.load(urllib.request.urlopen(req))['prompt_id']
    except urllib.error.HTTPError as e:
        sys.exit('[refinar] ComfyUI rechazó el workflow:\n' + e.read().decode()[:3000])
    while True:
        time.sleep(5)
        h = json.load(urllib.request.urlopen(f'{url}/history/{pid}'))
        if pid in h:
            st = h[pid]['status']
            if st.get('status_str') == 'error':
                msgs = [m for m in st.get('messages', []) if m[0] == 'execution_error']
                sys.exit(f'[refinar] Hi3D falló en ComfyUI: {json.dumps(msgs)[:3000]}')
            return h[pid]['outputs']


def refinar(cfg, nombre, malla, imagen, salida, op):
    """malla (GLB del motor) + imagen (sin_fondo.png) -> salida: la forma de Hi3D soldada y con op['caras'] caras,
    sin textura (la pinta UltraTex)."""
    op = opciones(op)
    out = os.path.dirname(salida)
    generar_imagen.asegurar_servidor(cfg, out)
    entrada_img, entrada_glb = f'{nombre}_hi3d.png', f'{nombre}_hi3d.glb'
    os.makedirs(os.path.join(cfg['comfyui_dir'], 'input', '3d'), exist_ok=True)
    shutil.copy(imagen, os.path.join(cfg['comfyui_dir'], 'input', entrada_img))
    shutil.copy(malla, os.path.join(cfg['comfyui_dir'], 'input', '3d', entrada_glb))
    prefijo = f'gp_{nombre}_hi3d'
    w = workflow(entrada_img, entrada_glb, prefijo, op)
    with open(os.path.join(out, 'hi3d_api.json'), 'w') as f:
        json.dump(w, f, indent=1)
    print(f'[refinar] Hi3D hasta {op["resolucion"]} (seed {op["seed"]}, ~2-3 min)...', flush=True)
    t = time.time()
    salidas = correr(cfg, w)
    glbs = [x for v in salidas['guardar'].values() if isinstance(v, list) for x in v
            if isinstance(x, dict) and str(x.get('filename', '')).endswith('.glb')]
    if not glbs:
        sys.exit(f'[refinar] Hi3D no devolvió un GLB: {json.dumps(salidas["guardar"])[:500]}')
    crudo = os.path.join(cfg['comfyui_dir'], 'output', glbs[0].get('subfolder', ''), glbs[0]['filename'])
    print(f'[refinar] Hi3D listo en {time.time() - t:.0f} s; soldando y bajando a {op["caras"]} caras (Blender)...',
          flush=True)
    subprocess.run([cfg['blender'], '-b', '--factory-startup', '-P',
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), 'diezmar.py'), '--',
                    crudo, salida, str(op['caras'])], check=True, stdout=sys.stderr)
    os.remove(crudo)   # 8-12 M caras: cientos de MB en output/ de ComfyUI
