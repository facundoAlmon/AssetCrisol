#!/usr/bin/env python3
"""AssetCrisol: imagen -> modelo 3D -> rig/animación -> sprites -> Godot, todo con IA local. Ver README.md.

uso: crisol <paso> <personaje> [opciones]   (o python3 pipeline.py ...)

configuración: config.json junto a este archivo (copiar config.ejemplo.json) o la ruta en ASSETCRISOL_CONFIG.
Los personajes, objetos y escenarios viven en `datos_dir` de la config (por defecto, esta carpeta).

  nuevo    <n> [--receta r] [--descripcion "..."] [--referencia img]   crea personajes/<n>/ (u objetos/<n>/) con
                                    la receta del tipo (plantilla/recetas: humanoide, chibi, robot, juguete,
                                    objeto, vegetacion, vehiculo, escenario); --objeto/--vehiculo/--escenario = atajos
  imagen   <n>                      candidatas con ComfyUI (una por seed) -> elegir en personaje.json
  corregir <n> --desde <seed|edit_k> --pedido "..."   corrige una candidata con Qwen Edit (el pedido en inglés):
                                    2 candidatas nuevas edit_<k> (cand_edit_<k>.png), que se eligen como las otras
  vistas   <n>                      (Pixal3D 4 vistas) espalda y costados con Qwen -> trabajo/imagen/vistas.png,
                                    para revisarlas antes de la malla (la malla las reusa; borrar una para rehacerla)
  malla    <n>                      imagen elegida -> modelo.glb texturizado (Pixal3D / TRELLIS.2)
                                    con malla.candidatos: uno por candidato -> trabajo/candidatos.png (comparar)
  comparar <n>                      rehace trabajo/candidatos.png (una fila por candidato de malla, cámara iso)
  ultratex <n>                      vuelve a pintar la malla del motor con UltraTex (ComfyUI, FLUX.2 Klein)
  refinar  <n>                      (con malla.refinar) Hi3D afina la forma de la malla del motor y UltraTex la
                                    repinta (ComfyUI, ~5 min); la malla sin refinar queda en motor_sin_refinar.glb
  luz      <n> [--restaurar]        saca la luz pintada de la textura de modelo.glb (y de los candidatos de cara)
                                    sin volver a pintarlo (Blender, ~30 s c/u); el original queda en con_luz/
  guia     <n>                      renders con grilla + articulaciones para revisarlas
  articulaciones <n>                (humanoides) estima modelo.articulaciones con DWPose sobre los renders de guia
                                    (ComfyUI) y rehace guia.png para revisarlas; las anteriores quedan en
                                    modelo._articulaciones_previas
  blender  <n>                      rig + animaciones + frames + retrato (Blender headless)
                                    objetos: vista lateral + vistas isométricas
  sprites  <n>                      hoja + meta + preview.gif + retrato/frente
  retrato  <n>                      solo el retrato/frente (Blender + recorte de la imagen), sin rehacer frames
  iso      <n>                      personajes: animaciones en 8 direcciones isométricas (Blender + hojas)
  metodo   <n> [anim=kimodo|procedural ...]  método de cada animación (lista; con cambios, los guarda en
                                    personaje.json > animacion.metodos); después rehacer blender/iso/anclas
  movimiento <anim> --prompt "..." [--duracion s] [--seed n] [--muestras k]  clips candidatos con Kimodo
                                    (CPU, ~2,5 min) -> <datos_dir>/movimientos/candidatos/
  movimiento --borrar <anim>_s<seed>[_<i>]   borra candidatos (una muestra o la generación entera, con su hoja);
                                    los clips ya pasados a la biblioteca son copias y no cambian
  clip     [<anim> --candidato <anim>_s<seed>_<i> [--desde s] [--hasta s] [--recomendado si|no] [--quitar]]
                                    biblioteca de movimientos (sin <anim>: la lista y los candidatos): pasa un
                                    candidato a <datos_dir>/movimientos/ (biblioteca.json + <anim>.npz), cambia su
                                    ventana o si es el método por defecto; --quitar vuelve al del repo
  rehacer  <n1,n2,...|todos>        blender -> sprites -> iso -> anclas -> revisar de cada uno (para pasarles un
                                    cambio del rig o las animaciones); todos = personajes con malla (sin tmp_*);
                                    sigue si uno falla y al final lista los que fallaron
  revisar  <n>                      hoja de control (cabeza, codos, caminata iso de frente y de espalda, poses)
                                    -> trabajo/revision.png; después de sprites + iso
  godot    <n> [--instalar proyecto] exporta a <carpeta>/<n>/godot/ (y copia a un proyecto Godot)
  todo     <n> [--instalar proyecto] malla -> blender -> sprites -> godot (requiere imagen elegida)

  deshacer <n> --paso p [--ver]     borra lo que generó ese paso (con --ver solo lo lista); no toca el json ni
                                    las elecciones; ultratex vuelve a la malla del motor, articulaciones a las de antes
  renombrar <n> --nuevo m           cambia el nombre del asset (carpeta, godot/ y el .blend); lo instalado en un
                                    juego no se toca
  borrar   <n> [--ver]              mueve el asset a la papelera (<datos_dir>/.papelera/); --ver: solo dice cuánto ocupa
  papelera [--restaurar id] [--vaciar [id,...]]   lista la papelera, restaura un asset o la vacía (para siempre)
  estado   [<n>] [--json]           qué pasos están hechos, cuáles quedaron viejos y qué falta elegir (sin <n>: todos)
  doctor   [--json]                 revisa la instalación: qué falta, cómo arreglarlo y qué pasos quedan deshabilitados
  mcp                               servidor MCP por stdio para agentes (crear, estado, correr, ver, elegir...; con uv)
  ui       [--puerto 8190] [--host 0.0.0.0 [--token t]] [--no-abrir]
                                    UI web local en el navegador (herramientas/ui): crear, correr pasos, elegir,
                                    ver resultados y ajustar, sin terminal ni json (--host 0.0.0.0: la red local,
                                    con token; fijo con --token o CRISOL_UI_TOKEN)

escenarios (nuevo <n> --escenario -> escenarios/<n>/):
  texturas <n> [--solo piso,pared]  candidatas de cada textura (piso, camino, pared) -> elegir en escenario.json
  tema     <n>                      texturas elegidas -> repetibles + colores (trabajo/tema/, preview.png)

<n> se busca en personajes/, objetos/ y escenarios/ de datos_dir.
"""
import argparse, glob, json, os, shutil, subprocess, sys, time, urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
H = os.path.join(RAIZ, 'herramientas')
for sub in ('0_entorno', '1_imagen', '2_malla', '3_blender', '4_sprites', '5_godot', '6_escenario'):
    sys.path.insert(0, os.path.join(H, sub))
import salida   # noqa: E402 (códigos de salida y --json)

CONFIG = os.environ.get('ASSETCRISOL_CONFIG') or os.path.join(RAIZ, 'config.json')
if __name__ in ('__main__', 'pipeline') and sys.argv[1:2] == ['doctor']:   # antes de leer la config: la revisa él
    import doctor
    sys.exit(doctor.main(CONFIG, sys.argv[2:]))
if not os.path.exists(CONFIG):
    sys.exit(f'falta {CONFIG}: copiar config.ejemplo.json a config.json y completar las rutas (README > Instalación)')
with open(CONFIG) as f:
    CFG = json.load(f)
MCP_SDK = ('mcp==2.3.0', 'pillow==11.3.0')
if __name__ in ('__main__', 'pipeline') and sys.argv[1:2] == ['mcp']:   # servidor MCP por stdio (herramientas/mcp)
    if not shutil.which('uv'):
        sys.exit('crisol mcp necesita uv (pone el SDK de MCP): curl -LsSf https://astral.sh/uv/install.sh | sh')
    os.environ['CRISOL_PYTHON'] = sys.executable   # los pasos siguen con este python
    os.execvp('uv', ['uv', 'run', '--quiet', '--no-project', *(x for d in MCP_SDK for x in ('--with', d)),
                     'python', os.path.join(H, 'mcp', 'servidor.py')])
if __name__ in ('__main__', 'pipeline') and sys.argv[1:2] == ['ui']:   # UI web local (herramientas/ui)
    os.environ['CRISOL_PYTHON'] = sys.executable
    os.execv(sys.executable, [sys.executable, os.path.join(H, 'ui', 'servidor.py'), *sys.argv[2:]])
# dónde viven personajes/, objetos/, escenarios/ y movimientos/candidatos/ (relativo a la config)
DATOS = os.path.normpath(os.path.join(os.path.dirname(os.path.realpath(CONFIG)), CFG.get('datos_dir') or RAIZ))
os.environ['CRISOL_MOVIMIENTOS'] = os.path.join(DATOS, 'movimientos')   # biblioteca propia (metodos.py; Blender la hereda)


def _fusionar(base, encima):
    """dicts anidados: `encima` pisa a `base` clave por clave"""
    r = dict(base)
    for k, v in encima.items():
        r[k] = _fusionar(r[k], v) if isinstance(v, dict) and isinstance(r.get(k), dict) else v
    return r


def cargar_estilo(nombre):
    """estilos/<nombre>.json sobre estilos/animacion3d.json (el completo, con todos los valores por defecto)"""
    with open(os.path.join(RAIZ, 'estilos', 'animacion3d.json')) as f:
        est = json.load(f)
    ruta = os.path.join(RAIZ, 'estilos', f'{nombre}.json')
    if not os.path.exists(ruta):
        sys.exit(f'no existe estilos/{nombre}.json (hay: {", ".join(sorted(x[:-5] for x in os.listdir(os.path.join(RAIZ, "estilos"))))})')
    with open(ruta) as f:
        est = _fusionar(est, json.load(f))
    est['nombre'] = nombre
    return est


def tiempo_real_efectivo(propio):
    """El bloque tiempo_real (modelo para juego 3D, paso blender) de un asset: el suyo si lo tiene (`...` o null = no)
    y si no el de config.json (`"tiempo_real": false` lo apaga para todos los assets; un bloque, valores por defecto).
    Un bloque propio se fusiona sobre el de la config; `{}` en el asset lo prende aunque la config lo apague."""
    general = CFG.get('tiempo_real')
    if propio is ... or propio is None:   # null = como la config
        return general if general is not None else {}
    if isinstance(propio, dict) and isinstance(general, dict):
        return {**general, **propio}
    return propio


def cargar(nombre):
    """personajes/<n>/personaje.json u objetos/<n>/objeto.json + su estilo -> configuración efectiva.
    pj['_objeto'] / pj['_escenario'] dicen cuál es, pj['_estilo'] trae el estilo; las escalas que el json deja en
    null salen del estilo."""
    for carpeta, archivo in CARPETAS:
        pdir = os.path.join(DATOS, carpeta, nombre)
        if os.path.exists(os.path.join(pdir, archivo)):
            with open(os.path.join(pdir, archivo)) as f:
                pj = json.load(f)
            pj['_dir'], pj['_objeto'], pj['_escenario'] = pdir, carpeta == 'objetos', carpeta == 'escenarios'
            est = pj['_estilo'] = cargar_estilo(pj.get('estilo') or CFG.get('estilo', 'animacion3d'))
            ut = (pj.get('malla') or {}).get('ultratex')
            if ut and est['render'].get('rugosidad_ultratex') is not None:
                # repintado con UltraTex: la luz ya viene en la textura, el render no le suma su reflejo
                est['render']['rugosidad'] = est['render']['rugosidad_ultratex']
            if pj.get('render'):   # retoques del render solo para este personaje u objeto (metal, rugosidad...)
                est['render'] = _fusionar(est['render'], pj['render'])
            if pj.get('prompt'):   # partes del prompt del estilo solo para este asset ("" la saca; null hereda)
                est['prompt'] = _fusionar(est['prompt'], {k: v for k, v in pj['prompt'].items()
                                                          if v is not None and not k.startswith('_')})
            if pj['_escenario']:
                return pdir, pj
            pj['tiempo_real'] = tiempo_real_efectivo(pj['tiempo_real'] if 'tiempo_real' in pj else ...)
            if (not pj['_objeto'] and 'pesos_estanca' not in pj.setdefault('modelo', {})
                    and os.path.exists(os.path.join(pdir, 'trabajo', 'malla', 'motor_sin_refinar.glb'))):
                # malla de Hi3D (refinar): con el bone heat directo ningún vértice recibía peso (2026-12-08)
                pj['modelo']['pesos_estanca'] = 0.01
            ppu, baldosa = est['escala']['px_por_unidad'], est['escala']['baldosa_px']
            iso = pj.setdefault('isometrico', {})
            if iso.get('baldosa_px') is None:
                iso['baldosa_px'] = baldosa
            if pj['_objeto']:
                lat = pj.setdefault('lateral', {})
                if lat.get('px_por_unidad') is None:
                    lat['px_por_unidad'] = ppu
            elif pj['sprites'].get('alto_en_pantalla_px') is None:
                pj['sprites']['alto_en_pantalla_px'] = round(pj['modelo']['altura'] * ppu)
            return pdir, pj
    sys.exit(f'no existe personajes/{nombre}/, objetos/{nombre}/ ni escenarios/{nombre}/ '
             f'(crear con: crisol nuevo {nombre} [--objeto | --escenario])')


CARPETAS = (('personajes', 'personaje.json'), ('objetos', 'objeto.json'), ('escenarios', 'escenario.json'))
PASOS_ESCENARIO = ('nuevo', 'texturas', 'tema')


def _tipo(pj):
    return 'escenario' if pj['_escenario'] else ('vehiculo' if pj.get('vehiculo') else 'objeto') if pj['_objeto'] \
        else 'personaje'


def paso_deshacer(nombre, paso, ver=False):
    import deshacer
    pdir, pj = cargar(nombre)
    if not paso:
        salida.salir(salida.USO, f'deshacer: falta --paso ({", ".join(deshacer.PASOS)})')
    try:
        lista = deshacer.que_borra(pdir, _tipo(pj), nombre, paso)
    except ValueError as e:
        salida.salir(salida.USO, f'[deshacer] {e}')
    extra = deshacer.extra(pdir, paso)
    if ver or not (lista or extra):
        print(f'[deshacer] {paso} de {nombre}: ' + ('nada que deshacer' if not (lista or extra) else 'borraría'))
        for r, b in lista:
            print(f'  {r} ({b / 1e6:.1f} MB)')
        if extra:
            print(f'  y {extra}')
        return
    pid = deshacer.ocupado(nombre)
    if pid:
        salida.salir(salida.ERROR, f'[deshacer] hay un crisol con {nombre} corriendo (pid {pid}): esperar a que termine')
    borrados, hecho = deshacer.deshacer(pdir, _tipo(pj), nombre, paso)
    print(f'[deshacer] {paso} de {nombre}: borré {len(borrados)} ' + ('ruta' if len(borrados) == 1 else 'rutas') +
          (f'; {hecho}' if hecho else ''))


def paso_renombrar(nombre, nuevo):
    import deshacer
    pdir, pj = cargar(nombre)
    if not nuevo:
        salida.salir(salida.USO, 'renombrar: falta --nuevo <nombre>')
    pid = deshacer.ocupado(nombre)
    if pid:
        salida.salir(salida.ERROR, f'[renombrar] hay un crisol con {nombre} corriendo (pid {pid}): esperar a que termine')
    try:
        destino = deshacer.renombrar(pdir, nombre, nuevo)
    except ValueError as e:
        salida.salir(salida.USO, f'[renombrar] {e}')
    print(f'[renombrar] {nombre} -> {nuevo} ({destino}). Lo que ya esté instalado en un juego sigue con el nombre '
          'viejo: reinstalarlo')


def paso_borrar(nombre, ver=False):
    import deshacer
    pdir, _ = cargar(nombre)
    b = deshacer.tamano(pdir)
    if ver:
        print(f'[borrar] {nombre} ocupa {b / 1e6:.1f} MB ({pdir}); `crisol borrar {nombre}` lo pasa a la papelera')
        return
    pid = deshacer.ocupado(nombre)
    if pid:
        salida.salir(salida.ERROR, f'[borrar] hay un crisol con {nombre} corriendo (pid {pid}): esperar a que termine')
    id_ = deshacer.a_papelera(DATOS, pdir)
    print(f'[borrar] {nombre} ({b / 1e6:.1f} MB) en la papelera como {id_}: `crisol papelera --restaurar {id_}` lo '
          'devuelve y `crisol papelera --vaciar` la vacía. Lo instalado en un juego no cambia')


def paso_papelera(restaurar=None, vaciar=None):
    import deshacer
    try:
        if restaurar:
            destino = deshacer.restaurar(DATOS, restaurar)
            print(f'[papelera] restaurado en {destino}')
            return
        if vaciar is not None:
            ids = [x for x in vaciar.split(',') if x] or None
            borrados = deshacer.vaciar(DATOS, ids)
            print(f'[papelera] borré para siempre {len(borrados)} '
                  f'({sum(b for _, b in borrados) / 1e6:.1f} MB)' + ''.join(f'\n  {i}' for i, _ in borrados))
            return
    except ValueError as e:
        salida.salir(salida.USO, f'[papelera] {e}')
    lista = deshacer.papelera(DATOS)
    print(f'[papelera] {len(lista)} en {os.path.join(DATOS, deshacer.PAPELERA)} '
          f'({sum(e["bytes"] for e in lista) / 1e6:.1f} MB)' + ''.join(
              f"\n  {e['id']:44s} {e['bytes'] / 1e6:8.1f} MB" for e in lista))


def paso_estado(nombre, como_json=False):
    import estado
    if nombre:
        pdir, pj = cargar(nombre)
        e = estado.estado(pdir, pj, nombre)
        print(json.dumps(e, indent=1, ensure_ascii=False) if como_json else estado.texto(e))
        return e
    todos = []
    for carpeta, archivo in CARPETAS:
        d = os.path.join(DATOS, carpeta)
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if os.path.exists(os.path.join(d, n, archivo)):
                pdir, pj = cargar(n)
                todos.append(estado.estado(pdir, pj, n))
    if como_json:
        print(json.dumps(todos, indent=1, ensure_ascii=False))
    for e in [] if como_json else todos:
        hechos = [p['paso'] for p in e['pasos'] if p['estado'] == 'hecho']
        pend = ', '.join(d['clave'] for d in e['decidir'])
        print(f'{e["nombre"]:24s} {e["tipo"]:9s} hasta {hechos[-1] if hechos else "-":9s} ' +
              (f'decidir {pend}' if pend else f'siguiente: {e["siguiente"]}' if e['siguiente'] else 'listo'))
    return todos


RECETAS_DIR = os.path.join(RAIZ, 'plantilla', 'recetas')
RECETAS = sorted(x[:-5] for x in os.listdir(RECETAS_DIR) if x.endswith('.json'))


def cargar_receta(receta):
    """plantilla/recetas/<receta>.json: `_base` (personaje | objeto | escenario, la plantilla que pisa), `_doc`,
    `_agregar_descripcion` (se suma al final de imagen.descripcion) y `_borrar` (claves con puntos a sacar)."""
    with open(os.path.join(RECETAS_DIR, f'{receta}.json')) as f:
        return json.load(f)


def carpeta_de_receta(receta):
    base = cargar_receta(receta)['_base']
    return next(i for i, (_, archivo) in enumerate(CARPETAS) if archivo == f'{base}.json')


def paso_nuevo(nombre, referencia=None, receta='humanoide', descripcion=None):
    r = cargar_receta(receta)
    carpeta, archivo = CARPETAS[carpeta_de_receta(receta)]
    escenario = carpeta == 'escenarios'
    if descripcion and escenario:
        salida.salir(salida.USO, 'nuevo: --descripcion no aplica a escenarios (cada textura tiene la suya en '
                                 'texturas.<clave>.descripcion)')
    pdir = os.path.join(DATOS, carpeta, nombre)
    if any(os.path.exists(os.path.join(DATOS, c, nombre)) for c, _ in CARPETAS):
        sys.exit(f'ya existe un personaje, objeto o escenario llamado {nombre}')
    with open(os.path.join(RAIZ, 'plantilla', archivo)) as f:
        cfg = json.load(f)
    agregar = r.pop('_agregar_descripcion', '')
    for clave in r.pop('_borrar', []):
        *ruta, ultima = clave.split('.')
        d = cfg
        for k in ruta:
            d = d.get(k, {})
        d.pop(ultima, None)
    del r['_base']
    cfg = _fusionar(cfg, r)   # su _doc pisa al de la plantilla
    cfg['_receta'] = receta
    if descripcion:
        cfg['imagen']['descripcion'] = descripcion
    if agregar:
        cfg['imagen']['descripcion'] += agregar
    os.makedirs(os.path.join(pdir, 'trabajo'))
    cfg_path = os.path.join(pdir, archivo)
    if escenario:
        if referencia:  # estilo y colores de las texturas (IP-Adapter); mejor con `recorte` por textura
            shutil.copy(referencia, os.path.join(pdir, 'referencia.png'))
            cfg['referencia'] = 'referencia.png'
    elif referencia:
        shutil.copy(referencia, os.path.join(pdir, 'referencia.png'))
        cfg['imagen']['referencia'] = 'referencia.png'
    else:
        # sin referencia: el prompt describe al personaje/objeto desde cero (Flux.2)
        cfg['imagen']['referencia'] = None
    with open(cfg_path, 'w') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    print(f'creado {carpeta}/{nombre}/ con la receta {receta}: {cfg["_doc"]}')
    if escenario:
        print(f'  -> editar {archivo} (texturas.<clave>.descripcion) y correr: crisol texturas {nombre}')
        return
    estilo = cfg.get('estilo') or CFG.get('estilo', 'animacion3d')
    if descripcion:
        print(f'  estilo {estilo} -> correr: crisol imagen {nombre}')
    else:
        print(f'  estilo {estilo} -> editar {archivo} (imagen.descripcion, o pasar --descripcion) y correr: '
              f'crisol imagen {nombre}')


ESPERAR_GPU = True   # --sin-esperar: salir con gpu.GPU_OCUPADA en vez de esperar


def reservar_gpu(paso):
    """Una generación por vez: espera a que la GPU esté libre (otro crisol, la cola de ComfyUI, TRELLIS.2 u otro
    proceso CUDA) y la reserva hasta que termine este proceso."""
    import gpu
    gpu.reservar(CFG, paso, ESPERAR_GPU)


def con_numpy():
    """Los pasos de escenarios usan numpy, que el python3 del sistema puede no tener: se relanza el mismo comando con
    el python del venv de ComfyUI (trae numpy y Pillow)."""
    try:
        import numpy  # noqa: F401
    except ImportError:
        py = os.path.join(CFG['comfyui_dir'], 'venv', 'bin', 'python')
        os.execv(py, [py, os.path.abspath(__file__)] + sys.argv[1:])


def paso_texturas(nombre, solo=None):
    con_numpy()
    import texturas
    pdir, pj = cargar(nombre)
    reservar_gpu('texturas')
    texturas.main(CFG, nombre, pj, solo.split(',') if solo else None)


def paso_tema(nombre):
    con_numpy()
    import tema
    pdir, pj = cargar(nombre)
    tema.main(pj)
    anotar_licencias(pj, os.path.join(pdir, 'trabajo', 'tema', 'licencias.json'))   # tema.json queda como lo lee el juego


def paso_imagen(nombre):
    import generar_imagen
    pdir, pj = cargar(nombre)
    reservar_gpu('imagen')
    generar_imagen.main(CFG, nombre, pj)


def imagen_elegida(pdir, pj):
    seed = pj['imagen'].get('elegida')
    if seed is None:
        salida.falta_elegir('falta elegir la imagen: poné la seed en personaje.json > imagen.elegida '
                            '(o el nombre de un archivo de la carpeta del personaje); mirar trabajo/imagen/candidatos.png')
    for p in (os.path.join(pdir, 'trabajo', 'imagen', f'cand_{seed}.png'), os.path.join(pdir, str(seed))):
        if os.path.isfile(p):
            return p
    sys.exit(f'no encuentro la imagen elegida ({seed})')


def liberar_vram_comfyui():
    try:  # descarga los modelos de ComfyUI sin cerrarlo (TRELLIS.2 necesita la VRAM)
        req = urllib.request.Request(CFG['comfyui_url'] + '/free', method='POST',
                                     data=json.dumps({'unload_models': True, 'free_memory': True}).encode(),
                                     headers={'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=10)
        time.sleep(3)
        print('[malla] VRAM de ComfyUI liberada')
    except Exception:
        pass


def paso_corregir(nombre, desde, pedido):
    import generar_imagen
    pdir, pj = cargar(nombre)
    if pj['_escenario']:
        salida.salir(salida.USO, '[corregir] es para personajes y objetos (en escenarios, otra seed de la textura)')
    if desde is None:
        salida.salir(salida.USO, '[corregir] falta --desde <seed|edit_k> (la candidata a corregir)')
    if not (pedido or '').strip():
        salida.salir(salida.USO, '[corregir] falta --pedido "..." (qué cambiar, en inglés)')
    if not os.path.isfile(os.path.join(pdir, 'trabajo', 'imagen', f'cand_{desde}.png')):
        salida.salir(salida.USO, f'[corregir] no existe la candidata {desde} (trabajo/imagen/cand_{desde}.png)')
    reservar_gpu('corregir')
    generar_imagen.corregir(CFG, nombre, pj, desde, pedido)


def paso_vistas(nombre):
    """Solo las vistas de Qwen de Pixal3D 4 vistas + hoja frente/espalda/costados para revisarlas."""
    pdir, pj = cargar(nombre)
    m = pj['malla']
    if not pj.get('vehiculo') and (m.get('motor') != 'pixal3d' or not m.get('vistas')):
        sys.exit('vistas: solo con malla.motor = "pixal3d" y malla.vistas = true, o en un vehículo')
    img = imagen_elegida(pdir, pj)
    reservar_gpu('vistas')
    import generar_malla_pixal3d
    from PIL import Image, ImageDraw
    dir_img = os.path.join(pdir, 'trabajo', 'imagen')
    rutas = generar_malla_pixal3d.generar_vistas(CFG, nombre, pj, img, dir_img)
    pares = [('elegida' if 'front' in rutas or pj.get('vehiculo') else 'front', img)] + \
        [(v, rutas[v]) for v in ('front', 'back', 'left', 'right', 'atras') if v in rutas]
    ims = [(v, Image.open(r).convert('RGB')) for v, r in pares]
    ims = [(v, i.resize((int(i.width * 600 / i.height), 600))) for v, i in ims]
    hoja = Image.new('RGB', (sum(i.width for _, i in ims), 600), 'white')
    x = 0
    for v, i in ims:
        hoja.paste(i, (x, 0)); ImageDraw.Draw(hoja).text((x + 8, 8), v, fill='black'); x += i.width
    hoja.save(os.path.join(dir_img, 'vistas.png'))
    if pj.get('vehiculo'):
        print(f'[vistas] {os.path.join(dir_img, "vistas.png")}: el mismo auto, entero y con la cola bien dibujada '
              f'(si no, borrar la vista y rehacer, o cambiar malla.seed_vistas)')
        return
    print(f'[vistas] {os.path.join(dir_img, "vistas.png")}: la espalda no debe repetir lo del pecho; left mira al '
          f'borde izquierdo y right al derecho (si no, espejar o borrar y rehacer)')


def paso_revisar(nombre):
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        sys.exit('revisar: es para personajes')
    import revisar
    blender('reves', pdir, pj)   # poses con el interior de la malla en magenta -> trabajo/reves/
    print(f'[revisar] {revisar.revisar(pdir, nombre)}')


def paso_rehacer(lista):
    if lista == 'todos':
        d = os.path.join(DATOS, 'personajes')
        nombres = sorted(n for n in os.listdir(d) if not n.startswith(('tmp_', 'Old'))
                         and os.path.exists(os.path.join(d, n, 'trabajo', 'malla', 'modelo.glb')))
    else:
        nombres = [n for n in lista.split(',') if n]
    fallas = []
    for i, n in enumerate(nombres, 1):
        print(f'[rehacer] {i}/{len(nombres)} {n}', flush=True)
        t = time.time()
        try:
            for paso in (paso_blender, paso_sprites, paso_iso, paso_anclas, paso_revisar):
                paso(n)
        except (SystemExit, Exception) as e:
            fallas.append((n, paso.__name__, str(e)[-300:]))
            print(f'[rehacer] {n}: falló en {paso.__name__}: {str(e)[-300:]}', flush=True)
            continue
        print(f'[rehacer] {n} listo ({time.time() - t:.0f} s): trabajo/revision.png', flush=True)
    print(f'[rehacer] {len(nombres) - len(fallas)}/{len(nombres)} bien' +
          ''.join(f'\n  {n}: {p} ({e})' for n, p, e in fallas))
    if fallas:
        salida.salir(salida.ERROR, f'[rehacer] fallaron: {", ".join(n for n, _, _ in fallas)}')


def candidatos_malla(pj):
    """malla.candidatos (personaje, objeto o vehículo): [(nombre, pj del candidato)], el principal (nombre = su motor)
    primero y el elegido (malla.elegida) al final. Cada candidato pisa claves de malla; `desde: <otro>` reusa la malla
    de ese otro candidato (sin volver a generarla) y solo le aplica lo suyo (p. ej. ultratex). None si no hay
    candidatos."""
    m = pj['malla']
    if not m.get('candidatos'):
        return None
    base = {k: v for k, v in m.items() if k not in ('candidatos', 'elegida')}
    lista = [(m.get('motor', 'trellis2'), base)] + [(n, dict(base, **c)) for n, c in m['candidatos'].items()]
    elegida = m.get('elegida', lista[0][0])
    if elegida not in dict(lista):
        sys.exit(f'[malla] malla.elegida = {elegida!r} no es ningún candidato ({", ".join(n for n, _ in lista)})')
    salida = []
    for n, mc in sorted(lista, key=lambda x: x[0] == elegida):
        pjc = json.loads(json.dumps(pj))
        pjc['malla'] = mc
        salida.append((n, pjc))
    return salida


def copiar_candidato(t, n):
    """trabajo/malla_<n> → trabajo/malla (operaciones.copiar_candidato: elegir en la UI o el MCP también lo copia)."""
    import operaciones
    operaciones.copiar_candidato(t, n)


def paso_malla(nombre):
    pdir, pj = cargar(nombre)
    imagen_elegida(pdir, pj)   # que no espere la GPU para después salir por falta de elegir
    reservar_gpu('malla')
    lista = candidatos_malla(pj)
    if not lista:
        return generar_malla(pdir, pj, nombre)
    t = os.path.join(pdir, 'trabajo')
    actual = os.path.join(t, 'malla')
    for n, pjc in sorted(lista, key=lambda x: 'desde' in x[1]['malla']):   # los `desde` después de su base
        dst = os.path.join(t, f'malla_{n}')
        if os.path.exists(os.path.join(dst, 'modelo.glb')):
            print(f'[malla] candidato {n}: ya está (borrar trabajo/malla_{n} para rehacerlo)')
            continue
        print(f'[malla] candidato {n}', flush=True)
        shutil.rmtree(actual, ignore_errors=True)
        desde = pjc['malla'].get('desde')
        if desde:
            shutil.copytree(os.path.join(t, f'malla_{desde}'), actual)
            sin_refinar = os.path.join(actual, 'motor_sin_refinar.glb')
            if os.path.exists(sin_refinar) and not pjc['malla'].get('refinar'):   # la base estaba refinada: esta no
                shutil.move(sin_refinar, os.path.join(actual, 'modelo_motor.glb'))
            if os.path.exists(os.path.join(actual, 'modelo_motor.glb')):
                shutil.copy(os.path.join(actual, 'modelo_motor.glb'), os.path.join(actual, 'modelo.glb'))
            if pjc['malla'].get('refinar') and not os.path.exists(sin_refinar):
                liberar_vram_comfyui()
                refinar_malla(pdir, pjc, nombre)
            if pjc['malla'].get('ultratex'):
                liberar_vram_comfyui()
                retexturizar_ultratex(pdir, pjc, nombre)
        else:
            generar_malla(pdir, pjc, nombre)
        shutil.copytree(actual, dst)
    elegida = lista[-1][0]
    copiar_candidato(t, elegida)
    if pj.get('vehiculo'):
        print(f'[malla] candidatos listos; trabajo/malla = {elegida}. Correr `blender` para compararlos')
    else:
        print(f'[malla] candidatos listos; trabajo/malla = {elegida}')
        comparar_candidatos(pdir, lista, pj['malla'].get('elegida'))


VISTAS_COMPARAR = ('s', 'se', 'e', 'n', 'w')   # frente, tres cuartos, los dos costados y espalda, cámara iso (30°)


def paso_comparar(nombre):
    pdir, pj = cargar(nombre)
    lista = candidatos_malla(pj)
    if not lista or pj.get('vehiculo'):
        sys.exit('comparar: es para personajes y objetos con malla.candidatos (los vehículos comparan en `blender`)')
    comparar_candidatos(pdir, lista, pj['malla'].get('elegida'))


def comparar_candidatos(pdir, lista, elegida=None):
    """trabajo/candidatos.png: una fila por candidato de malla (el elegido último, marcado solo si `elegida`, la
    malla.elegida del json, lo nombra: sin elegir no se marca ninguno) con la malla tal como la importa `blender`
    (soldada, sin interior, ojos) vista con la cámara iso desde VISTAS_COMPARAR. Cada vista también
    queda sola en trabajo/comparar/<candidato>/<vista>.png (con alfa, misma escala en todos: las tarjetas de `crisol
    ui`). Elegir con malla.elegida y correr `malla` de nuevo (no regenera: copia el elegido a trabajo/malla)."""
    from PIL import Image, ImageDraw
    t = os.path.join(pdir, 'trabajo')
    lista = [(n, pjc) for n, pjc in lista if os.path.exists(os.path.join(t, f'malla_{n}', 'modelo.glb'))]
    filas = []
    for n, pjc in lista:
        pjc['_glb'] = os.path.join(t, f'malla_{n}', 'modelo.glb')
        pjc['_vistas_comparar'] = VISTAS_COMPARAR
        blender('comparar', pdir, pjc)
        filas.append((n, [Image.open(os.path.join(t, 'comparar', f'{v}.png')).convert('RGBA') for v in VISTAS_COMPARAR]))
    cajas = [im.getchannel('A').getbbox() for _, ims in filas for im in ims]
    caja = [f(c[k] for c in cajas if c) for k, f in enumerate((min, min, max, max))]   # la misma en todas: misma escala
    caja = (caja[0] - 12, caja[1] - 24, caja[2] + 12, caja[3] + 12)
    alto = 360
    ancho = round((caja[2] - caja[0]) * alto / (caja[3] - caja[1]))
    hoja = Image.new('RGB', (ancho * len(VISTAS_COMPARAR), alto * len(filas)), (120, 120, 120))
    for j, (n, ims) in enumerate(filas):
        dc = os.path.join(t, 'comparar', n)
        os.makedirs(dc, exist_ok=True)
        for i, (v, im) in enumerate(zip(VISTAS_COMPARAR, ims)):
            im = im.crop(caja).resize((ancho, alto), Image.LANCZOS)
            hoja.paste(im, (i * ancho, j * alto), im)
            im.save(os.path.join(dc, f'{v}.png'))
        ImageDraw.Draw(hoja).text((8, j * alto + 6), n + ('  (elegida)' if n == elegida else ''), fill='white')
    hoja.save(os.path.join(t, 'candidatos.png'))
    print(f'[comparar] mirar {os.path.join(t, "candidatos.png")} y elegir con malla.elegida')


def generar_malla(pdir, pj, nombre):
    img = imagen_elegida(pdir, pj)
    if pj.get('vehiculo') and pj['malla'].get('vista'):   # vehículo con TRELLIS.2: la malla sale de una vista de Qwen
        img = os.path.join(pdir, 'trabajo', 'imagen', f'vista_{pj["malla"]["vista"]}.png')
        if not os.path.exists(img):
            salida.falta_paso(f'[malla] falta {img}: correr antes `crisol vistas {nombre}`')
    liberar_vram_comfyui()
    m = pj['malla']
    env = dict(os.environ, **CFG['env_modelos'])
    out = os.path.join(pdir, 'trabajo', 'malla')
    os.makedirs(out, exist_ok=True)
    if m.get('motor') == 'pixal3d':  # en ComfyUI (no hay log aparte: lo de ComfyUI queda en su consola)
        if pj['modelo'].get('esqueleto') == 'cuadrupedo':
            print(AVISO_PIXAL3D_CUADRUPEDO, flush=True)
        import generar_malla_pixal3d
        generar_malla_pixal3d.generar(CFG, nombre, pdir, pj, img, out)
        cmd = None
        if not pj.get('vehiculo') and not m.get('vistas') and alinear_pixal3d(pj):
            # de una vista sale en el marco de la cámara (el cofre: 21° inclinado, 56° girado; un gato de tres cuartos
            # desde arriba, cruzado y con las patas de atrás en el aire): se endereza el GLB mismo, que es lo que copia
            # el juego; el de la cámara queda en pixal3d_camara.glb
            shutil.copy(os.path.join(out, 'modelo.glb'), os.path.join(out, 'pixal3d_camara.glb'))
            blender('alinear', pdir, pj)
    elif m.get('motor', 'trellis2') == 'trellis2':
        cwd = CFG['trellis2_dir']
        log = os.path.join(out, 'trellis2.log')
        import gpu
        reso = gpu.resolucion_malla(CFG, m, 'trellis2', pj['_objeto'])  # objetos macizos: 1024 no entra en 16 GB
        cmd = [os.path.join(cwd, 'venv', 'bin', 'python'), os.path.join(H, '2_malla', 'generar_malla_trellis.py'),
               img, out, str(m['caras']), str(reso), str(m['seed']), str(m.get('textura_px', 2048)),
               str(m.get('alfa_min', 0)), '1',
               '10' if pj['_objeto'] else '100']  # pedacitos sueltos a sacar: los objetos no llevan rig (hojas)
        env['PYTHONPATH'] = cwd
        env['TRELLIS_FONDO'] = m.get('fondo', 'u2net')  # modelo de rembg: birefnet-general recorta mejor follaje
        env['TRELLIS_MARGEN'] = str(m.get('margen') or '')  # recorte cuadrado a la máscara con margen (p. ej. 1.1)
        print(f'[malla] TRELLIS.2 (forma + textura, ~2-5 min; log: {log})')
    elif m.get('motor') == 'vecshape':   # solo la forma: la pinta UltraTex
        if not m.get('ultratex'):
            salida.salir(salida.USO, '[malla] VecShape deja solo la forma, sin color: hace falta malla.ultratex para '
                                     'pintarla')
        cwd = CFG.get('vecshape_dir')
        if not cwd:
            salida.salir(salida.FALTA_INSTALAR, '[malla] VecShape no está instalado: ./instalar.sh --vecshape '
                                                '(vecshape_dir en config.json)')
        log = os.path.join(out, 'vecshape.log')
        cmd = [os.path.join(cwd, 'venv', 'bin', 'python'), os.path.join(H, '2_malla', 'generar_malla_vecshape.py'),
               img, out, str(m['caras']), str(m['seed']), str(m.get('pasos', 50)),
               '10' if pj['_objeto'] else '100']
        env['VECSHAPE_DIR'] = cwd
        print(f'[malla] VecShape (forma, ~1 min; log: {log})')
    else:
        sys.exit(f'[malla] motor desconocido: {m.get("motor")} (pixal3d | trellis2 | vecshape)')
    if cmd:
        import sello   # cada línea del log con su hora
        codigo, _ = sello.correr(cmd, log, cwd=cwd, env=env)
        if codigo or not os.path.exists(os.path.join(out, 'modelo.glb')):
            sys.exit(f'[malla] falló, ver {log}')
    for viejo in ('modelo_motor.glb', 'motor_sin_refinar.glb'):  # eran de la malla anterior
        if os.path.exists(os.path.join(out, viejo)):
            os.remove(os.path.join(out, viejo))
    borrar_caras_ultratex(out)   # los repintados de la malla anterior
    if m.get('refinar'):
        refinar_malla(pdir, pj, nombre)
    if m.get('ultratex'):
        retexturizar_ultratex(pdir, pj, nombre)
    print('[malla] listo:', os.path.join(out, 'modelo.glb'))


# dos gatos (2026-11): con Pixal3D las patas casi no se movían y al animar se veía la capa de adentro; los mismos
# gatos con TRELLIS.2 animan bien
AVISO_PIXAL3D_CUADRUPEDO = ('[malla] aviso: Pixal3D no se recomienda en cuadrúpedos: la malla anima mal (patas que casi '
                            'no se mueven, capas de adentro que se ven). Usar TRELLIS.2 (malla.motor "trellis2", el de '
                            'la receta cuadrupedo)')


def alinear_pixal3d(pj):
    """modelo.alinear: enderezar la malla de Pixal3D de una vista. Por defecto sí en objetos y cuadrúpedos (su imagen
    es de tres cuartos desde arriba) y no en humanoides (de frente a nivel ya sale derecho)."""
    return pj['modelo'].get('alinear', pj['_objeto'] or pj['modelo'].get('esqueleto') == 'cuadrupedo')


def retexturizar_ultratex(pdir, pj, nombre):
    """Pinta de nuevo la malla del motor (modelo_motor.glb) con UltraTex: limpia (soldada, sin interior) ->
    6 vistas con FLUX.2 Klein -> modelo.glb. malla.ultratex: true o {"seed", "resolucion", "giro", "espalda",
    "costados", "denoise_espalda", "sacar_luz", "modular"} (modular: UltraTex Modular, ver retexturizar_modular; giro: segunda pasada con las cámaras giradas, para los costados; espalda: la de atrás sale de
    trabajo/imagen/vista_back.png de Qwen en vez de inventarla; costados: ídem vista_left/right.png; sacar_luz: la luz
    que UltraTex pinta en la textura, fuera — `luz_pintada.py`; false la deja)."""
    import retexturizar_ultratex as ut
    out = os.path.join(pdir, 'trabajo', 'malla')
    motor, modelo = os.path.join(out, 'modelo_motor.glb'), os.path.join(out, 'modelo.glb')
    if os.path.exists(motor):
        shutil.copy(motor, modelo)
    else:
        shutil.copy(modelo, motor)
    blender('limpia', pdir, pj)
    op = pj['malla'].get('ultratex')
    op = op if isinstance(op, dict) else {}
    espalda = None
    if op.get('espalda'):
        espalda = os.path.join(pdir, 'trabajo', 'imagen', 'vista_back.png')
        if not os.path.exists(espalda):
            salida.falta_paso('[ultratex] espalda: falta trabajo/imagen/vista_back.png (crisol vistas, con malla.vistas)')
    costados = None
    if op.get('costados'):
        costados = {v: os.path.join(pdir, 'trabajo', 'imagen', f'vista_{v}.png') for v in ('left', 'right')}
        for r in costados.values():
            if not os.path.exists(r):
                salida.falta_paso(f'[ultratex] costados: falta trabajo/imagen/{os.path.basename(r)} (crisol vistas, con '
                         f'malla.vistas)')
    seeds = seeds_ultratex(pj)
    if len(seeds) > 1:
        caras_ultratex(pdir, pj, nombre, seeds, lambda s, glb: ut.retexturizar(
            CFG, nombre, os.path.join(out, 'limpia.glb'), os.path.join(out, 'sin_fondo.png'), glb, s,
            op.get('resolucion', 1024), pj['malla'].get('textura_px', 4096), op.get('giro', 0), espalda,
            op.get('denoise_espalda', 0.6), costados, op.get('sacar_luz', {}), op.get('modular')))
    else:
        ut.retexturizar(CFG, nombre, os.path.join(out, 'limpia.glb'), os.path.join(out, 'sin_fondo.png'), modelo,
                        seeds[0], op.get('resolucion', 1024), pj['malla'].get('textura_px', 4096),
                        op.get('giro', 0), espalda, op.get('denoise_espalda', 0.6), costados, op.get('sacar_luz', {}),
                        op.get('modular'))
    if op.get('modular'):
        print('[ultratex] mirar trabajo/malla/ultratex_vistas.png (las 10 cámaras de Modular); la malla del motor quedó '
              'en modelo_motor.glb')
        return
    if espalda:
        print('[ultratex] mirar trabajo/malla/ultratex_espalda.png (inventada | la de Qwen encajada)')
    if costados:
        print('[ultratex] mirar trabajo/malla/ultratex_costados.png (inventados | los de Qwen encajados; arriba el '
              'costado derecho)')
    print('[ultratex] mirar trabajo/malla/ultratex_vistas.png; la malla del motor quedó en modelo_motor.glb')


def refinar_malla(pdir, pj, nombre):
    """malla.refinar (true o {resolucion, seed, caras, pasos}): Hi3D afina la forma de la malla del motor
    (refinar_hi3d.py, ComfyUI) -> modelo_motor.glb, sin textura: la pinta UltraTex (hace falta malla.ultratex). La
    del motor queda en motor_sin_refinar.glb: refinar de nuevo parte de ella, no de una ya refinada."""
    import refinar_hi3d
    if pj.get('vehiculo'):
        salida.salir(salida.USO, '[refinar] no está probado en vehículos (Hi3D funde las ruedas con la carrocería)')
    if not pj['malla'].get('ultratex'):
        salida.salir(salida.USO, '[refinar] Hi3D deja solo la forma, sin color: hace falta malla.ultratex para pintarla')
    out = os.path.join(pdir, 'trabajo', 'malla')
    crudo, motor, modelo = (os.path.join(out, f) for f in ('motor_sin_refinar.glb', 'modelo_motor.glb', 'modelo.glb'))
    if not os.path.exists(crudo):
        shutil.copy(motor if os.path.exists(motor) else modelo, crudo)
    sin_fondo = os.path.join(out, 'sin_fondo.png')
    if not os.path.exists(sin_fondo):
        salida.falta_paso('[refinar] falta trabajo/malla/sin_fondo.png: correr antes `malla`')
    liberar_vram_comfyui()
    refinar_hi3d.refinar(CFG, nombre, crudo, sin_fondo, motor, pj['malla']['refinar'])
    shutil.copy(motor, modelo)
    liberar_vram_comfyui()   # UltraTex (FLUX.2 Klein) necesita la VRAM que dejó Hi3D
    print('[refinar] listo: modelo_motor.glb es la forma de Hi3D; la del motor quedó en motor_sin_refinar.glb')


def paso_refinar(nombre):
    """Rehace el refinado (Hi3D) y el repintado (UltraTex) sobre la malla del motor ya generada, sin regenerarla."""
    pdir, pj = cargar(nombre)
    if not pj['malla'].get('refinar'):
        salida.salir(salida.USO, f'[refinar] {nombre}: poner malla.refinar en true (o {{"resolucion": 1536, "caras": '
                                 f'100000}}) en el json; después `malla` también lo hace')
    if pj['malla'].get('candidatos'):
        salida.salir(salida.USO, '[refinar] con malla.candidatos, refinar es parte de cada candidato: borrar '
                                 'trabajo/malla_<c> y correr `malla`')
    out = os.path.join(pdir, 'trabajo', 'malla')
    if not os.path.exists(os.path.join(out, 'modelo.glb')):
        salida.falta_paso('[refinar] falta trabajo/malla/modelo.glb: correr antes `malla`')
    reservar_gpu('refinar')
    borrar_caras_ultratex(out)
    shutil.rmtree(os.path.join(out, 'con_luz'), ignore_errors=True)
    refinar_malla(pdir, pj, nombre)
    retexturizar_ultratex(pdir, pj, nombre)
    print('[refinar] rehacer blender, sprites, iso y anclas (modelo.pesos_estanca va en 0.01 si el json no dice otra cosa)')


def seeds_ultratex(pj):
    """Las seeds de UltraTex: malla.ultratex.seeds (candidatos de cara, para elegir con malla.ultratex.elegida) o
    [malla.ultratex.seed]. Con malla.candidatos, una sola (la elección de cara es de trabajo/malla)."""
    op = pj['malla'].get('ultratex')
    op = op if isinstance(op, dict) else {}
    seeds = [int(s) for s in op.get('seeds') or []] if not pj['malla'].get('candidatos') else []
    return list(dict.fromkeys(seeds)) or [op.get('seed', 1)]


def borrar_caras_ultratex(out):
    for pat in ('ultratex_s*.glb', 'ultratex_vistas_s*.png', 'cara_s*.png', 'caras.png'):
        for r in glob.glob(os.path.join(out, pat)):
            os.remove(r)


def caras_ultratex(pdir, pj, nombre, seeds, pintar):
    """Candidatos de cara: un repintado por seed (trabajo/malla/ultratex_s<seed>.glb; los que ya están no se rehacen),
    la cara de cerca de cada uno (cara_s<seed>.png, Blender) y la hoja caras.png. modelo.glb = el elegido
    (malla.ultratex.elegida, o la primera seed hasta que la persona elija)."""
    from PIL import Image, ImageDraw
    out = os.path.join(pdir, 'trabajo', 'malla')
    for s in seeds:
        glb = os.path.join(out, f'ultratex_s{s}.glb')
        if os.path.exists(glb):
            print(f'[ultratex] seed {s}: ya está (`crisol ultratex` los rehace todos)')
            continue
        print(f'[ultratex] seed {s} ({seeds.index(s) + 1} de {len(seeds)})', flush=True)
        pintar(s, glb)
        if os.path.exists(os.path.join(out, 'ultratex_vistas.png')):
            shutil.copy(os.path.join(out, 'ultratex_vistas.png'), os.path.join(out, f'ultratex_vistas_s{s}.png'))
        pjc = json.loads(json.dumps(pj))
        pjc['_glb'], pjc['_cara'] = glb, os.path.join(out, f'cara_s{s}.png')
        blender('cara', pdir, pjc)
    caras = [(s, Image.open(os.path.join(out, f'cara_s{s}.png')).convert('RGBA')) for s in seeds]
    lado = 420
    hoja = Image.new('RGB', (lado * len(caras), lado), (120, 120, 120))
    for i, (s, im) in enumerate(caras):
        im = im.resize((lado, lado), Image.LANCZOS)
        hoja.paste(im, (i * lado, 0), im)
        ImageDraw.Draw(hoja).text((i * lado + 8, 6), f'seed {s}', fill='white')
    hoja.save(os.path.join(out, 'caras.png'))
    op = pj['malla']['ultratex']
    elegida = op.get('elegida', seeds[0])
    if elegida not in seeds:
        print(f'[ultratex] malla.ultratex.elegida = {elegida} no está en seeds: queda {seeds[0]}')
        elegida = seeds[0]
    usar_cara_ultratex(out, elegida)
    print(f'[ultratex] mirar trabajo/malla/caras.png (los ojos cambian con la seed) y elegir con malla.ultratex.elegida'
          f'; modelo.glb = seed {elegida}' + ('' if 'elegida' in op else ' hasta que elijas'))


def usar_cara_ultratex(out, seed):
    shutil.copy(os.path.join(out, f'ultratex_s{seed}.glb'), os.path.join(out, 'modelo.glb'))
    v = os.path.join(out, f'ultratex_vistas_s{seed}.png')
    if os.path.exists(v):
        shutil.copy(v, os.path.join(out, 'ultratex_vistas.png'))


def paso_ultratex(nombre):
    pdir, pj = cargar(nombre)
    if not os.path.exists(os.path.join(pdir, 'trabajo', 'malla', 'modelo.glb')):
        salida.falta_paso('[ultratex] falta trabajo/malla/modelo.glb: correr antes `malla`')
    reservar_gpu('ultratex')
    liberar_vram_comfyui()
    borrar_caras_ultratex(os.path.join(pdir, 'trabajo', 'malla'))   # pintar de nuevo: todas las seeds
    shutil.rmtree(os.path.join(pdir, 'trabajo', 'malla', 'con_luz'), ignore_errors=True)   # respaldos de `luz`: viejos
    retexturizar_ultratex(pdir, pj, nombre)


def paso_luz(nombre, restaurar=False):
    """Saca la luz pintada (`sacar_luz`) de la textura de un modelo ya hecho, sin volver a pintarlo: modelo.glb y
    los candidatos de cara ultratex_s<seed>.glb que no la tengan sacada. El original de cada uno queda en
    trabajo/malla/con_luz/; restaurar=True los devuelve."""
    import retexturizar_ultratex as ut
    pdir, pj = cargar(nombre)
    out = os.path.join(pdir, 'trabajo', 'malla')
    respaldo = os.path.join(out, 'con_luz')
    if restaurar:
        if not os.path.isdir(respaldo):
            salida.salir(salida.USO, f'[luz] {nombre}: no hay nada para restaurar (trabajo/malla/con_luz/)')
        for f in sorted(os.listdir(respaldo)):
            shutil.move(os.path.join(respaldo, f), os.path.join(out, f))
            print(f'[luz] {f}: vuelve el de antes, con la luz pintada')
        os.rmdir(respaldo)
        print(f'[luz] rehacer blender, sprites, iso y anclas de {nombre}')
        return
    glbs = [os.path.join(out, 'modelo.glb')] + sorted(glob.glob(os.path.join(out, 'ultratex_s*.glb')))
    glbs = [g for g in glbs if os.path.exists(g)]
    if not glbs:
        salida.falta_paso('[luz] falta trabajo/malla/modelo.glb: correr antes `malla`')
    op = (pj['malla'].get('ultratex') or {}) if isinstance(pj['malla'].get('ultratex'), dict) else {}
    op = op.get('sacar_luz', {})
    if op is False or op is None:
        op = {}
        print('[luz] malla.ultratex.sacar_luz está en false (no se saca al repintar); acá se saca igual porque se pidió')
    if not pj['malla'].get('ultratex'):
        print('[luz] aviso: este modelo no está repintado con UltraTex; la limpieza está pensada para esa textura')
    hechos = 0
    for g in glbs:
        if ut.luz_sacada(g) is not None:
            print(f'[luz] {os.path.basename(g)}: ya tiene la luz sacada')
            continue
        os.makedirs(respaldo, exist_ok=True)
        if not os.path.exists(os.path.join(respaldo, os.path.basename(g))):
            shutil.copy2(g, respaldo)
        ut.sacar_luz(CFG, g, op)
        hechos += 1
    if hechos:
        print(f'[luz] listo ({hechos} modelo(s); los originales en trabajo/malla/con_luz/, `crisol luz {nombre} '
              f'--restaurar` los devuelve). Rehacer blender, sprites, iso y anclas de {nombre}')


def blender(modo, pdir, pj):
    # Blender lee la configuración efectiva (json del personaje/objeto + estilo), no el json crudo
    with open(os.path.join(pdir, 'trabajo', '_config.json'), 'w') as f:
        json.dump(pj, f, indent=1, ensure_ascii=False)
    import sello   # el log con la hora de cada línea; lo que se revisa abajo es la salida sin sellar
    codigo, salida = sello.correr([CFG['blender'], '-b', '--factory-startup', '--python',
                                   os.path.join(H, '3_blender', 'blender_main.py'), '--', modo, pdir],
                                  os.path.join(pdir, 'trabajo', f'blender_{modo}.log'), guardar=True)
    for l in salida.splitlines():
        if l.startswith('[blender]') or 'Error' in l or 'OK' in l:
            print(l)
    if codigo or f'{modo.upper()} OK' not in salida:
        sys.exit(f'[blender] falló, ver trabajo/blender_{modo}.log')


def paso_guia(nombre):
    import dibujar_guia
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        sys.exit('[guia] los objetos no tienen esqueleto: correr `blender` y mirar trabajo/render/')
    blender('guia', pdir, pj)
    print('[guia]', dibujar_guia.dibujar(os.path.join(pdir, 'trabajo', 'guia')))
    if not pj['modelo'].get('articulaciones'):
        print('[guia] articulaciones ESTIMADAS. Si están bien, no hace falta nada. Para ajustarlas: `crisol ui` >\n'
              '       Resultado > Guía > Editar articulaciones, o copiá trabajo/guia/guia.json > articulaciones a\n'
              '       personaje.json > modelo.articulaciones y editalas.')


def paso_articulaciones(nombre):
    """DWPose sobre los renders de la guía -> modelo.articulaciones. Va en la cadena de los personajes antes de la
    guía: sin articulaciones, `blender` las estima por rebanadas, que fallan en casi todos (torso ancho, cabezones).
    El resultado queda anotado en trabajo/guia/articulaciones.json (estado.py: hecho aunque DWPose no haya podido)."""
    import articulaciones_pose, generar_imagen
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        sys.exit('[articulaciones] los objetos no tienen esqueleto')
    if pj['modelo'].get('esqueleto') == 'cuadrupedo':
        sys.exit('[articulaciones] DWPose es para humanoides: en un cuadrúpedo `blender` las estima de la malla; '
                 'revisarlas con `crisol guia` (y corregirlas en crisol ui > Guía > Editar articulaciones)')
    reservar_gpu('articulaciones')
    blender('guia', pdir, pj)
    generar_imagen.asegurar_servidor(CFG, os.path.join(pdir, 'trabajo'))
    gdir = os.path.join(pdir, 'trabajo', 'guia')
    J, motivo = articulaciones_pose.estimar(CFG, nombre, gdir, pj['modelo']['altura'])
    with open(os.path.join(gdir, 'articulaciones.json'), 'w') as f:
        json.dump({'fuente': 'estimadas' if motivo else 'dwpose', 'motivo': motivo}, f, ensure_ascii=False)
    if motivo:
        quedan = 'las de antes' if pj['modelo'].get('articulaciones') else 'las estimadas por rebanadas'
        print(f'[articulaciones] no se pudieron estimar ({motivo}): quedan {quedan}; revisar guia.png y, si están '
              'mal, cargarlas a mano')
        paso_guia(nombre)
        return
    ruta = os.path.join(pdir, 'personaje.json')
    with open(ruta) as f:
        crudo = json.load(f)
    if crudo['modelo'].get('articulaciones'):
        crudo['modelo']['_articulaciones_previas'] = crudo['modelo']['articulaciones']
    crudo['modelo']['articulaciones'] = J
    with open(ruta, 'w') as f:
        json.dump(crudo, f, indent=2, ensure_ascii=False)
    print('[articulaciones] estimadas con DWPose (trabajo/guia/pose_frente.png): revisarlas en guia.png')
    paso_guia(nombre)


VISTAS_VEHICULO = ('juego', 'tres_cuartos', 'costado', 'arriba')
VISTAS_VEHICULO_CENTRO = ('juego', 'tres_cuartos')   # el auto ocupa el centro: recortar para verlo grande


def recorte_centro(im):
    """La mitad central de una vista de vehículo (VISTAS_VEHICULO_CENTRO), para verlo grande en hojas y tarjetas."""
    W, H = im.size
    return im.crop((W // 4, H // 5, W * 3 // 4, H * 4 // 5))


def paso_blender(nombre):
    pdir, pj = cargar(nombre)
    if pj.get('vehiculo'):   # el juego usa vehiculo.glb: las licencias van aparte
        blender_vehiculo(pdir, pj)
        return anotar_licencias(pj, os.path.join(pdir, 'trabajo', 'licencias.json'))
    blender('objeto' if pj['_objeto'] else 'construir', pdir, pj)


def blender_vehiculo(pdir, pj):
    """Sin candidatos: vehiculo.glb + revision.png. Con candidatos: arma cada uno (vehiculo_<c>.glb,
    revision_<c>_<vista>.png) y deja vehiculo.glb / revision_<vista>.png del elegido (va último: el .blend es el suyo);
    revision.png = una fila por candidato."""
    t = os.path.join(pdir, 'trabajo')
    lista = candidatos_malla(pj)
    if not lista:
        blender('vehiculo', pdir, pj)
        recortar_tarjeta(t)
        return hoja_vehiculo(t, [None])
    lista = [(n, pjc) for n, pjc in lista if os.path.exists(os.path.join(t, f'malla_{n}', 'modelo.glb'))]
    for n, pjc in lista:
        print(f'[vehiculo] candidato {n}', flush=True)
        copiar_candidato(t, n)
        blender('vehiculo', pdir, pjc)
        recortar_tarjeta(t)
        shutil.copy(os.path.join(t, 'vehiculo.glb'), os.path.join(t, f'vehiculo_{n}.glb'))
        shutil.copy(os.path.join(t, 'tarjeta.png'), os.path.join(t, f'tarjeta_{n}.png'))
        for v in VISTAS_VEHICULO:
            shutil.copy(os.path.join(t, f'revision_{v}.png'), os.path.join(t, f'revision_{n}_{v}.png'))
    hoja_vehiculo(t, [n for n, _ in lista], elegida=pj['malla'].get('elegida'))


def recortar_tarjeta(t, ancho=512):
    """trabajo/tarjeta.png: el render de la tarjeta (vehiculo.tarjeta) recortado al auto, `ancho` px (tamaño de tarjeta
    para un selector)."""
    from PIL import Image
    im = Image.open(os.path.join(t, 'tarjeta_render.png')).convert('RGBA')
    im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox())
    im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS).save(os.path.join(t, 'tarjeta.png'))


def hoja_vehiculo(t, candidatos, elegida=None):
    """trabajo/revision.png: sin candidatos ([None]) las cuatro vistas en 2x2; con candidatos una fila por cada uno
    (el nombre arriba a la izquierda, el elegido marcado)."""
    from PIL import Image, ImageDraw
    if candidatos == [None]:
        ims = [Image.open(os.path.join(t, f'revision_{v}.png')).convert('RGB') for v in VISTAS_VEHICULO]
        w, h = ims[0].size
        hoja = Image.new('RGB', (2 * w, 2 * h))
        for i, (v, im) in enumerate(zip(VISTAS_VEHICULO, ims)):
            hoja.paste(im, ((i % 2) * w, (i // 2) * h))
            ImageDraw.Draw(hoja).text(((i % 2) * w + 8, (i // 2) * h + 8), v, fill='black')
    else:
        w, h = 480, 270
        hoja = Image.new('RGB', (4 * w, len(candidatos) * h))
        for j, n in enumerate(candidatos):
            for i, v in enumerate(VISTAS_VEHICULO):
                im = Image.open(os.path.join(t, f'revision_{n}_{v}.png')).convert('RGB')
                if v in VISTAS_VEHICULO_CENTRO:
                    im = recorte_centro(im)
                hoja.paste(im.resize((w, h)), (i * w, j * h))
            ImageDraw.Draw(hoja).text((8, j * h + 8), n + ('  (elegida)' if n == elegida else ''), fill='black')
    hoja.save(os.path.join(t, 'revision.png'))
    print(f'[vehiculo] {os.path.join(t, "vehiculo.glb")}; mirar {os.path.join(t, "revision.png")}')


def paso_iso(nombre):
    import armar_iso
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        sys.exit('[iso] los objetos ya salen en isométrico con `blender` + `sprites`')
    blender('iso', pdir, pj)
    d = os.path.join(dir_godot(pdir), 'personajes', nombre, 'iso')
    armar_iso.armar(pdir, nombre, pj, d)
    anotar_licencias(pj, os.path.join(d, f'{nombre}_iso_meta.json'))


def paso_anclas(nombre):
    """Huesos por cuadro de las animaciones iso (sin renderizar) -> trabajo/iso/anclas.json."""
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        sys.exit('[anclas] los objetos no tienen esqueleto')
    blender('anclas', pdir, pj)
    print('[anclas]', os.path.join(pdir, 'trabajo', 'iso', 'anclas.json'))


def paso_metodo(nombre, cambios):
    """Lista con qué método sale cada animación (y el recomendado); `anim=metodo` lo cambia en personaje.json."""
    import armar_iso, metodos
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        sys.exit('[metodo] los objetos no tienen animaciones')
    bib = metodos.biblioteca()
    if cambios:
        ruta = os.path.join(pdir, 'personaje.json')
        with open(ruta) as f:
            crudo = json.load(f)
        elegidos = crudo.setdefault('animacion', {}).setdefault('metodos', {})
        for c in cambios:
            anim_, _, m = c.partition('=')
            if anim_ not in armar_iso.NOMBRES:
                sys.exit(f'[metodo] {anim_}: no es una animación ({", ".join(armar_iso.NOMBRES)})')
            elegidos[anim_] = m
            if m == metodos.recomendado(anim_, bib):
                del elegidos[anim_]          # el recomendado es el de por defecto: no hace falta guardarlo
            try:
                metodos.metodo(anim_, {'metodos': {anim_: m}}, bib)   # valida (método y clip)
            except ValueError as e:
                sys.exit(f'[metodo] {e}')
        if not elegidos:
            del crudo['animacion']['metodos']
        with open(ruta, 'w') as f:
            json.dump(crudo, f, indent=2, ensure_ascii=False)
            f.write('\n')
        pj['animacion'] = crudo['animacion']
    for anim_ in armar_iso.NOMBRES:
        m, rec = metodos.metodo(anim_, pj['animacion'], bib), metodos.recomendado(anim_, bib)
        c = bib.get(anim_) or {}
        nota = c and (c.get('_nota') or c.get('prompt') or c['clip'])   # la UI mira el "kimodo:" para ofrecerlo
        print(f'  {anim_:14s} {m:10s}' + ('' if m == rec else f' (recomendado: {rec})') +
              (f'  kimodo: {nota}' if nota else ''))
    if cambios:
        print(f'[metodo] guardado en personaje.json; rehacer: blender, sprites, iso, anclas {nombre}')


def paso_movimiento(anim_, prompt, duracion, seed, muestras):
    """Clips candidatos con Kimodo (en la CPU: no compite con la GPU). Elegir una muestra mirando la hoja de
    esqueletos y pasarla a la biblioteca con `crisol clip <anim> --candidato <anim>_s<seed>_<i>`."""
    import armar_iso
    if anim_ not in armar_iso.NOMBRES:
        sys.exit(f'[movimiento] {anim_}: no es una animación ({", ".join(armar_iso.NOMBRES)})')
    if not prompt:
        sys.exit('[movimiento] falta --prompt (en inglés, p. ej. "A person walks forward at a normal pace.")')
    kd = CFG['kimodo_dir']
    env = dict(os.environ, **CFG['env_modelos'], CUDA_VISIBLE_DEVICES='', TEXT_ENCODER_DEVICE='cpu',
               MOVIMIENTOS_CANDIDATOS=os.path.join(DATOS, 'movimientos', 'candidatos'),
               TEXT_ENCODER_MODE='local', TEXT_ENCODERS_DIR=os.path.join(kd, 'text_encoders'))
    subprocess.run([os.path.join(kd, 'venv', 'bin', 'python'), os.path.join(H, '3_blender', 'generar_movimiento.py'),
                    anim_, prompt, '--duracion', str(duracion), '--seed', str(seed), '--muestras', str(muestras)],
                   env=env, check=True)
    print(f'[movimiento] para usar una muestra: crisol clip {anim_} --candidato {anim_}_s{seed}_<i> '
          '[--desde s --hasta s] [--recomendado si]')


def paso_borrar_movimiento(cual):
    """Borra candidatos de `crisol movimiento`: <anim>_s<seed>_<i> (una muestra; la hoja queda si hay otras de esa
    generación) o <anim>_s<seed> (todas las muestras y la hoja). La biblioteca tiene su copia: no cambia."""
    import metodos
    d = os.path.join(DATOS, 'movimientos', 'candidatos')
    try:
        borrados = metodos.borrar_candidatos(d, cual.removesuffix('.npz'))
    except ValueError as e:
        salida.salir(salida.USO, f'[movimiento] {e}')
    print(f'[movimiento] borré {len(borrados)}: {", ".join(borrados)}')


def _segundos(v, opcion):
    """--desde/--hasta: None (no cambiar), '' (borrar) o segundos."""
    if v is None or v == '':
        return v
    try:
        x = float(v.replace(',', '.'))
    except ValueError:
        x = -1
    if x < 0:
        sys.exit(f'[clip] --{opcion} {v!r}: segundos desde el inicio del clip (o "" para borrarlo)')
    return x


def paso_clip(anim_, candidato, desde, hasta, recomendado, quitar):
    """La biblioteca de movimientos propia (<datos_dir>/movimientos, metodos.py): pasar un candidato de `crisol
    movimiento` (copia el .npz como <anim>.npz y lo anota en biblioteca.json), cambiar la ventana (desde/hasta) o si
    es el método por defecto (recomendado) de un clip, o quitarlo (vuelve el del repo, si hay). Sin <anim>, lista."""
    import metodos
    propia = os.path.join(DATOS, 'movimientos')
    cand_dir = os.path.join(propia, 'candidatos')
    if not anim_:
        bib = metodos.biblioteca()
        for a_ in metodos.CUADROS:
            c = bib.get(a_)
            if not c:
                print(f'  {a_:14s} (sin clip)')
                continue
            v = f"  {c.get('desde', 'inicio')}-{c.get('hasta', 'fin')} s" if 'desde' in c or 'hasta' in c else ''
            print(f"  {a_:14s} {c['_origen']:12s} {c['clip']:16s} {'recomendado' if c.get('recomendado') else '-':12s}{v}")
        cands = metodos.candidatos(cand_dir)
        print(f'[clip] {len(cands)} candidatos en {cand_dir}' + ''.join(
            f"\n  {c['id']:24s} {c.get('duracion', '?')} s  {c.get('prompt', '')}" for c in cands))
        return
    if anim_ not in metodos.CUADROS:
        sys.exit(f'[clip] {anim_}: no puede salir de un clip ({", ".join(metodos.CUADROS)})')
    desde, hasta = _segundos(desde, 'desde'), _segundos(hasta, 'hasta')
    if recomendado not in (None, 'si', 'no'):
        sys.exit('[clip] --recomendado: si o no')
    ruta = os.path.join(propia, 'biblioteca.json')
    antes = open(ruta).read() if os.path.exists(ruta) else None
    crudo = metodos.leer(propia) or {
        '_doc': 'Biblioteca propia de clips de Kimodo (la escribe `crisol clip`; README > Animaciones: dos métodos). '
                'Una entrada con clip reemplaza a la del repo; sin clip, cambia sus campos (null borra uno).'}
    e = crudo.get(anim_)
    npz = os.path.join(propia, f'{anim_}.npz')
    if quitar:
        if not e:
            sys.exit(f'[clip] {anim_}: no está en la biblioteca propia ({ruta})')
        del crudo[anim_]
    elif candidato:
        candidato = candidato.removesuffix('.npz')
        m, origen = metodos.CANDIDATO.match(candidato), os.path.join(cand_dir, candidato + '.npz')
        if not m or not os.path.isfile(origen):
            sys.exit(f'[clip] no existe el candidato {candidato} en {cand_dir} (`crisol clip` los lista)')
        info = metodos.info_clip(origen)
        if not info:
            sys.exit(f'[clip] {origen}: no se puede leer (¿un .npz de `crisol movimiento`?)')
        previa = metodos.biblioteca().get(anim_) or {}
        e = {'clip': f'{anim_}.npz',
             'recomendado': recomendado == 'si' if recomendado else bool(previa.get('recomendado')),
             'desde': desde or None, 'hasta': hasta or None,
             'candidato': candidato, 'prompt': info.get('prompt'), 'duracion': info.get('duracion'),
             'seed': int(m[2]), 'muestra': int(m[3])}
        if desde == 0:
            e['desde'] = 0.0
        crudo[anim_] = {k: v for k, v in e.items() if v is not None}
    else:
        if desde is None and hasta is None and recomendado is None:
            sys.exit('[clip] nada que cambiar: --candidato, --desde, --hasta, --recomendado o --quitar')
        if anim_ not in metodos.biblioteca():
            sys.exit(f'[clip] {anim_}: no hay clip; pasar uno con --candidato')
        e = dict(e or {})
        for k, v in (('desde', desde), ('hasta', hasta),
                     ('recomendado', None if recomendado is None else recomendado == 'si')):
            if v == '' and e.get('clip'):
                e.pop(k, None)          # entrada propia: borrar es sacar la clave
            elif v == '':
                e[k] = None             # sobre la del repo: null la tapa
            elif v is not None:
                e[k] = v
        crudo[anim_] = e
    os.makedirs(propia, exist_ok=True)
    with open(ruta, 'w') as f:
        json.dump(crudo, f, indent=2, ensure_ascii=False)
        f.write('\n')
    c = metodos.biblioteca().get(anim_)
    if c:   # la ventana, con la entrada como quedó: si no sirve, se vuelve atrás
        d_, h_, dur = c.get('desde'), c.get('hasta'), c.get('duracion')
        if (d_ is not None and h_ is not None and h_ <= d_) or (dur and any(x is not None and x > dur for x in (d_, h_))):
            if antes is None:
                os.remove(ruta)
            else:
                with open(ruta, 'w') as f:
                    f.write(antes)
            sys.exit(f'[clip] ventana {d_ if d_ is not None else "inicio"}-{h_ if h_ is not None else "fin"} s: '
                     f'tiene que ir de menos a más y caber en el clip ({dur} s)')
    if candidato:
        shutil.copy2(origen, npz)
    elif quitar and e.get('clip') == f'{anim_}.npz' and os.path.exists(npz):
        os.remove(npz)
    if c:
        print(f"[clip] {anim_}: {metodos.ruta_clip(c)} ({c['_origen']})" +
              (', recomendado: método por defecto' if c.get('recomendado') else ', para quien lo elija') +
              (f", ventana {c.get('desde', 'inicio')}-{c.get('hasta', 'fin')} s" if 'desde' in c or 'hasta' in c else ''))
    else:
        print(f'[clip] {anim_}: sin clip (sale procedural)')
    print(f'[clip] guardado en {ruta}; rehacer blender, sprites, iso y anclas de los personajes que usan el clip '
          '(`crisol metodo <n>` dice con qué sale cada animación)')


def anotar_licencias(pj, ruta):
    """Suma `licencias` (qué modelos hicieron el asset y si permiten uso comercial) al json `ruta` (el meta) o lo
    crea."""
    import licencias
    lic = licencias.del_asset(pj, CFG)
    d = {}
    if os.path.exists(ruta):
        with open(ruta) as f:
            d = json.load(f)
    d['licencias'] = lic
    with open(ruta, 'w') as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    print(f'[licencias] {licencias.texto(lic)}')


def dir_godot(pdir):
    return os.path.join(pdir, 'godot')


def paso_sprites(nombre):
    import armar_tira
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        import armar_objeto
        meta = armar_objeto.armar(pdir, nombre, pj, os.path.join(dir_godot(pdir), 'objetos', nombre))
        anotar_licencias(pj, os.path.join(dir_godot(pdir), 'objetos', nombre, f'{nombre}_meta.json'))
        return meta
    meta = armar_tira.armar(pdir, nombre, pj, os.path.join(dir_godot(pdir), 'personajes', nombre))
    anotar_licencias(pj, os.path.join(dir_godot(pdir), 'personajes', nombre, f'{nombre}_meta.json'))
    print('[sprites] preview:', os.path.join(pdir, 'preview.gif'))
    return meta


def paso_retrato(nombre):
    import armar_tira
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        sys.exit('[retrato] los objetos no tienen retrato')
    r = os.path.join(pdir, 'trabajo', 'retrato')
    glb = os.path.join(pdir, 'trabajo', 'malla', 'modelo.glb')
    al_dia = all(os.path.exists(os.path.join(r, x)) and os.path.getmtime(os.path.join(r, x)) >= os.path.getmtime(glb)
                 for x in ('frente.png', 'retrato.png', 'retrato.json'))
    if armar_tira.fuente(pj) == 'imagen' and (pj.get('retrato', {}).get('caja') or {}).get('imagen') and al_dia:
        print('[retrato] recorte de la imagen con retrato.caja.imagen: sin Blender')   # el frente ya está
    else:
        blender('retrato', pdir, pj)
    dg = os.path.join(dir_godot(pdir), 'personajes', nombre)
    os.makedirs(dg, exist_ok=True)
    mp = os.path.join(dg, f'{nombre}_meta.json')
    meta = json.load(open(mp)) if os.path.exists(mp) else None
    armar_tira.retratos(pdir, nombre, pj, dg, meta if meta is not None else {})
    if meta is not None:
        with open(mp, 'w') as f:
            json.dump(meta, f, indent=1)
    print('[retrato]', os.path.join(dg, f'{nombre}_retrato.png'))


def paso_godot(nombre, instalar=None):
    import exportar_godot
    pdir, pj = cargar(nombre)
    if pj['_objeto']:
        import exportar_objeto
        exportar_objeto.exportar(nombre, dir_godot(pdir))
        if instalar:
            exportar_godot.instalar(nombre, dir_godot(pdir), os.path.abspath(instalar), CFG.get('godot'), 'objetos')
        return
    with open(os.path.join(dir_godot(pdir), 'personajes', nombre, f'{nombre}_meta.json')) as f:
        meta = json.load(f)
    exportar_godot.exportar(nombre, dir_godot(pdir), meta)
    if os.path.exists(os.path.join(dir_godot(pdir), 'personajes', nombre, 'iso', f'{nombre}_iso_meta.json')):
        exportar_godot.exportar_iso(nombre, dir_godot(pdir))
    if instalar:
        exportar_godot.instalar(nombre, dir_godot(pdir), os.path.abspath(instalar), CFG.get('godot'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paso', choices=['nuevo', 'imagen', 'corregir', 'vistas', 'revisar', 'rehacer', 'malla', 'refinar', 'ultratex', 'luz', 'guia', 'articulaciones', 'blender', 'sprites', 'retrato',
                                     'iso', 'anclas', 'godot', 'todo', 'comparar', 'texturas', 'tema', 'metodo', 'movimiento', 'clip', 'estado',
                                     'deshacer', 'renombrar', 'borrar', 'papelera'])
    ap.add_argument('personaje', nargs='?', help='personaje, objeto o escenario (en `movimiento`, la animación)')
    ap.add_argument('cambios', nargs='*', help='paso metodo: anim=kimodo|procedural')
    ap.add_argument('--prompt', help='paso movimiento: descripción del movimiento (en inglés)')
    ap.add_argument('--duracion', type=float, default=4.0, help='paso movimiento: segundos (máx. 10)')
    ap.add_argument('--seed', type=int, default=1, help='paso movimiento')
    ap.add_argument('--muestras', type=int, default=3, help='paso movimiento: variantes de la semilla')
    ap.add_argument('--candidato', help='paso clip: <anim>_s<seed>_<i> de movimientos/candidatos (lo pasa a la biblioteca)')
    ap.add_argument('--desde', help='paso clip: segundo del clip donde empieza la animación ("" lo borra); paso corregir: la candidata (seed o edit_<k>)')
    ap.add_argument('--hasta', help='paso clip: segundo donde termina ("" lo borra)')
    ap.add_argument('--recomendado', choices=['si', 'no'], help='paso clip: si = método por defecto de esa animación')
    ap.add_argument('--quitar', action='store_true', help='paso clip: sacarlo de la biblioteca propia')
    ap.add_argument('--referencia', help='imagen de referencia (paso nuevo)')
    ap.add_argument('--receta', choices=RECETAS,
                    help='paso nuevo: tipo de asset (plantilla/recetas/<receta>.json, con su _doc); por defecto humanoide')
    ap.add_argument('--descripcion', help='paso nuevo: imagen.descripcion (qué es, en inglés); la receta le suma su parte')
    ap.add_argument('--objeto', action='store_true', help='paso nuevo: = --receta objeto')
    ap.add_argument('--vehiculo', action='store_true', help='paso nuevo: = --receta vehiculo (README > Vehículos)')
    ap.add_argument('--escenario', action='store_true', help='paso nuevo: = --receta escenario')
    ap.add_argument('--solo', metavar='CLAVES', help='paso texturas: solo estas (p. ej. piso,pared); las demás quedan')
    ap.add_argument('--paso', dest='deshacer_paso', metavar='PASO', help='paso deshacer: cuál')
    ap.add_argument('--ver', action='store_true', help='paso deshacer: solo listar lo que borraría')
    ap.add_argument('--nuevo', help='paso renombrar: el nombre nuevo')
    ap.add_argument('--pedido', help='paso corregir: qué cambiar (en inglés)')
    ap.add_argument('--restaurar', metavar='ID', nargs='?', const='',
                    help='paso papelera: <carpeta>/<n>_<fecha> (de `crisol papelera`); paso luz: sin ID, vuelven los '
                         'modelos con la luz pintada')
    ap.add_argument('--vaciar', nargs='?', const='', metavar='IDS', help='paso papelera: borrar para siempre (todo o esos ids)')
    ap.add_argument('--borrar', metavar='CANDIDATO', help='paso movimiento: <anim>_s<seed>[_<i>] (candidatos a borrar)')
    ap.add_argument('--instalar', metavar='PROYECTO_GODOT', help='copiar el resultado a este proyecto Godot')
    ap.add_argument('--json', action='store_true',
                    help='salida en JSON por stdout (lo demás va a stderr): ok, código, archivos escritos, qué mirar y '
                         'el estado del asset después del paso')
    ap.add_argument('--sin-esperar', action='store_true',
                    help='pasos de GPU: si está ocupada, salir con código 3 en vez de esperar')
    a = ap.parse_args()
    atajos = [r for r, si in (('objeto', a.objeto), ('vehiculo', a.vehiculo), ('escenario', a.escenario)) if si]
    if len(atajos) + bool(a.receta) > 1:
        ap.error('nuevo: una sola receta (--receta, --objeto, --vehiculo o --escenario)')
    a.receta = a.receta or (atajos[0] if atajos else 'humanoide')
    global ESPERAR_GPU
    ESPERAR_GPU = not a.sin_esperar
    if a.paso == 'estado':
        return paso_estado(a.personaje, a.json)
    if not a.personaje and a.paso not in ('clip', 'papelera') and not (a.paso == 'movimiento' and a.borrar):
        ap.error(f'{a.paso}: falta el nombre')
    if a.paso in ('texturas', 'tema'):
        con_numpy()   # se relanza con otro python: antes de redirigir la salida
    if a.json:
        estado_de = None
        if a.paso not in ('movimiento', 'clip', 'rehacer', 'borrar', 'papelera'):
            import estado
            n_despues = a.nuevo if a.paso == 'renombrar' else a.personaje

            def estado_de():
                return estado.estado(*cargar(n_despues), n_despues)
        salida.correr_json(a.paso, a.personaje, carpetas_del_paso(a), lambda: ejecutar(a), estado_de)
    if os.environ.get('CRISOL_TRAZA'):
        return ejecutar(a)
    try:
        ejecutar(a)
    except Exception as e:  # noqa: BLE001 (un error que el paso no previó: mensaje corto + traceback en un log)
        import tempfile, traceback
        carpetas = [c for c in carpetas_del_paso(a) if os.path.isdir(os.path.join(c, 'trabajo'))]
        log = os.path.join(carpetas[0], 'trabajo', f'error_{a.paso}.log') if len(carpetas) == 1 else \
            os.path.join(tempfile.gettempdir(), f'crisol_error_{a.paso}.log')
        with open(log, 'w') as f:
            traceback.print_exc(file=f)
        salida.salir(salida.ERROR, f'[{a.paso}] error inesperado: {type(e).__name__}: {e}\n'
                                   f'  traceback en {log} (CRISOL_TRAZA=1 lo muestra acá); `crisol doctor` revisa la '
                                   f'instalación y `crisol estado {a.personaje}` qué pasos faltan')


def carpetas_del_paso(a):
    """Dónde escribe el paso (para listar los archivos que dejó con --json)."""
    if a.paso in ('borrar', 'papelera'):
        return []
    if a.paso == 'movimiento':
        return [os.path.join(DATOS, 'movimientos', 'candidatos')]
    if a.paso == 'clip':
        return [os.path.join(DATOS, 'movimientos')]
    if a.paso == 'nuevo':
        return [os.path.join(DATOS, CARPETAS[carpeta_de_receta(a.receta)][0], a.personaje)]
    if a.paso == 'rehacer':
        d = os.path.join(DATOS, 'personajes')
        return [d] if a.personaje == 'todos' else [os.path.join(d, n) for n in a.personaje.split(',') if n]
    return [os.path.join(DATOS, c, a.personaje) for c, _ in CARPETAS if os.path.isdir(os.path.join(DATOS, c, a.personaje))]


def revisar_instalacion(a):
    """Antes del paso: ¿la instalación tiene lo que este paso necesita con la config de este asset? Si no, sale con
    salida.FALTA_INSTALAR diciendo qué falta y cómo arreglarlo (en vez de fallar a mitad de camino)."""
    import doctor
    pj = {} if a.paso in ('nuevo', 'movimiento', 'clip', 'rehacer', 'estado') else cargar(a.personaje)[1]
    faltan = doctor.revisar_paso(CFG, a.paso, pj, instalar=bool(a.instalar))
    if faltan:
        salida.salir(salida.FALTA_INSTALAR, f'[{a.paso}] a la instalación le falta:\n' + '\n'.join(
            f"  ✘ {f['nombre']}: {f['detalle']}" + (f"\n      → {f['arreglo']}" if f['arreglo'] else '') for f in faltan) +
            '\n  (`crisol doctor` revisa todo)')


def revisar_previos(paso, nombre):
    """La salida del paso anterior que `paso` lee: si no está, sale con salida.FALTA_PASO nombrando qué correr."""
    if paso in ('nuevo', 'movimiento', 'clip', 'rehacer', 'estado', 'imagen', 'corregir', 'texturas', 'tema', 'metodo', 'todo', 'malla',
                'vistas', 'comparar', 'ultratex'):
        return   # sin entrada de un paso anterior, o ya lo revisan ellos (imagen elegida, modelo.glb, vistas)
    pdir, pj = cargar(nombre)
    t = os.path.join(pdir, 'trabajo')
    g = os.path.join(dir_godot(pdir), 'objetos' if pj['_objeto'] else 'personajes', nombre)
    necesita = {'sprites': [('blender', os.path.join(t, 'render', 'render.json') if pj['_objeto'] else
                             os.path.join(t, f'{nombre}.blend'))],
                'revisar': [('sprites', os.path.join(g, f'{nombre}_meta.json')),
                            ('iso', os.path.join(g, 'iso', f'{nombre}_iso_meta.json'))],
                'godot': [('sprites', os.path.join(g, f'{nombre}_meta.json'))]
                }.get(paso, [('malla', os.path.join(t, 'malla', 'modelo.glb'))])   # guia, blender, iso, anclas...
    for previo, ruta in necesita:
        if not os.path.exists(ruta):
            salida.falta_paso(f'[{paso}] falta {os.path.relpath(ruta, pdir)}: correr antes `crisol {previo} {nombre}`')


def ejecutar(a):
    es_escenario = bool(a.personaje) and os.path.exists(os.path.join(DATOS, 'escenarios', a.personaje, 'escenario.json'))
    if a.cambios and a.paso != 'metodo':
        salida.salir(salida.USO, f'{a.paso}: argumentos de más: {" ".join(a.cambios)}')
    if a.paso in ('deshacer', 'renombrar'):
        return paso_deshacer(a.personaje, a.deshacer_paso, a.ver) if a.paso == 'deshacer' else \
            paso_renombrar(a.personaje, a.nuevo)
    if a.paso == 'borrar':
        return paso_borrar(a.personaje, a.ver)
    if a.paso == 'papelera':
        return paso_papelera(a.restaurar, a.vaciar)
    if a.paso == 'movimiento' and a.borrar:
        return paso_borrar_movimiento(a.borrar)
    if a.paso not in ('nuevo', 'movimiento', 'clip') and es_escenario != (a.paso in PASOS_ESCENARIO):
        salida.salir(salida.USO, f'{a.paso}: es un paso de {"personajes y objetos" if es_escenario else "escenarios"}')
    revisar_instalacion(a)
    revisar_previos(a.paso, a.personaje)
    if a.paso == 'nuevo':
        paso_nuevo(a.personaje, a.referencia, a.receta, a.descripcion)
    elif a.paso == 'texturas':
        paso_texturas(a.personaje, a.solo)
    elif a.paso == 'tema':
        paso_tema(a.personaje)
    elif a.paso == 'imagen':
        paso_imagen(a.personaje)
    elif a.paso == 'corregir':
        paso_corregir(a.personaje, a.desde, a.pedido)
    elif a.paso == 'vistas':
        paso_vistas(a.personaje)
    elif a.paso == 'rehacer':
        paso_rehacer(a.personaje)
    elif a.paso == 'revisar':
        paso_revisar(a.personaje)
    elif a.paso == 'malla':
        paso_malla(a.personaje)
    elif a.paso == 'comparar':
        paso_comparar(a.personaje)
    elif a.paso == 'ultratex':
        paso_ultratex(a.personaje)
    elif a.paso == 'refinar':
        paso_refinar(a.personaje)
    elif a.paso == 'luz':
        paso_luz(a.personaje, a.restaurar is not None)
    elif a.paso == 'guia':
        paso_guia(a.personaje)
    elif a.paso == 'articulaciones':
        paso_articulaciones(a.personaje)
    elif a.paso == 'blender':
        paso_blender(a.personaje)
    elif a.paso == 'sprites':
        paso_sprites(a.personaje)
    elif a.paso == 'retrato':
        paso_retrato(a.personaje)
    elif a.paso == 'iso':
        paso_iso(a.personaje)
    elif a.paso == 'anclas':
        paso_anclas(a.personaje)
    elif a.paso == 'metodo':
        paso_metodo(a.personaje, a.cambios)
    elif a.paso == 'movimiento':
        paso_movimiento(a.personaje, a.prompt, a.duracion, a.seed, a.muestras)
    elif a.paso == 'clip':
        paso_clip(a.personaje, a.candidato, a.desde, a.hasta, a.recomendado, a.quitar)
    elif a.paso == 'godot':
        paso_godot(a.personaje, a.instalar)
    elif a.paso == 'todo':
        paso_malla(a.personaje)
        pj = cargar(a.personaje)[1]
        if not pj['_objeto'] and not pj['modelo'].get('articulaciones') and pj['modelo'].get('esqueleto') != 'cuadrupedo':
            paso_articulaciones(a.personaje)
        paso_blender(a.personaje); paso_sprites(a.personaje)
        paso_godot(a.personaje, a.instalar)


if __name__ == '__main__':
    main()
