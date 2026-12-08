# Operaciones de alto nivel sobre la CLI (`crisol <paso> <n> --json`), comunes al servidor MCP (herramientas/mcp) y
# a la UI web (herramientas/ui): correr un paso y leer su JSON, lanzarlo en segundo plano a archivos, encontrar el json
# de un asset, anotar lo que eligió la persona y ajustar valores. Solo stdlib: lo importan el python del sistema y el
# de `uv run` del MCP.
import json, os, shutil, subprocess, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PIPELINE = os.path.join(RAIZ, 'pipeline.py')
PY = os.environ.get('CRISOL_PYTHON', 'python3')   # el del sistema: `crisol mcp` y `crisol ui` lo pasan
PASOS = ('imagen', 'vistas', 'malla', 'refinar', 'ultratex', 'luz', 'guia', 'articulaciones', 'blender', 'sprites', 'retrato', 'iso',
         'anclas', 'revisar', 'godot', 'comparar', 'texturas', 'tema', 'todo')


def crisol(*args, timeout=120, env=None):
    """crisol <args> --json y espera: (dict del JSON o None, stderr)."""
    r = subprocess.run([PY, PIPELINE, *args, '--json'], capture_output=True, text=True, timeout=timeout, env=env)
    try:
        return json.loads(r.stdout), r.stderr
    except ValueError:
        return None, (r.stdout + r.stderr)[-3000:]


def lanzar(args, base, env=None, sello=False, **kw):
    """crisol <args> --json en segundo plano: el JSON a `base`.json y lo demás a `base`.log (a archivos: un pipe lleno
    trabaría el paso). Con sello=True, cada línea del log con su hora (sello.py, en otro proceso que lee del paso y
    termina con él). Devuelve el Popen del paso."""
    with open(base + '.json', 'w') as out, open(base + '.log', 'w') as err:
        if not sello:
            return subprocess.Popen([PY, PIPELINE, *args, '--json'], stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                                    env=env, **kw)
        proc = subprocess.Popen([PY, PIPELINE, *args, '--json'], stdout=out, stderr=subprocess.PIPE,
                                stdin=subprocess.DEVNULL, env=env, **kw)
        subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sello.py')],
                         stdin=proc.stderr, stdout=err, start_new_session=True)
        proc.stderr.close()
        return proc


def json_del_asset(datos, carpetas, nombre):
    """Ruta del personaje.json / objeto.json / escenario.json de `nombre` (pipeline.DATOS, pipeline.CARPETAS)."""
    for carpeta, archivo in carpetas:
        ruta = os.path.join(datos, carpeta, nombre, archivo)
        if os.path.exists(ruta):
            return ruta
    raise ValueError(f'no existe {nombre} en personajes/, objetos/ ni escenarios/ de {datos}')


def leer(ruta):
    with open(ruta) as f:
        return json.load(f)


def guardar(ruta, cfg):
    with open(ruta, 'w') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write('\n')


def poner(cfg, clave, valor):
    """cfg['a']['b'] = valor para la clave 'a.b' (crea los bloques que falten)."""
    *ruta, ultima = clave.split('.')
    d = cfg
    for k in ruta:
        d = d.setdefault(k, {})
        if not isinstance(d, dict):
            raise ValueError(f'{clave}: {k} no es un bloque')
    d[ultima] = valor


def clave_de_eleccion(clave):
    """Las elecciones de la persona: imagen.elegida, malla.elegida, malla.ultratex.elegida (la cara de UltraTex),
    texturas.<clave>.elegida."""
    return clave in ('imagen.elegida', 'malla.elegida', 'malla.ultratex.elegida') or \
        (clave.startswith('texturas.') and clave.endswith('.elegida') and clave.count('.') == 2)


def copiar_candidato(t, n):
    """trabajo/malla_<n> → trabajo/malla, anotado en trabajo/malla/candidato.txt (estado.py lo compara con
    malla.elegida). Con la fecha de ahora: copytree deja la del candidato y los pasos siguientes no quedaban viejos."""
    actual = os.path.join(t, 'malla')
    shutil.rmtree(actual, ignore_errors=True)
    shutil.copytree(os.path.join(t, f'malla_{n}'), actual)
    for f in os.listdir(actual):
        os.utime(os.path.join(actual, f))
    with open(os.path.join(actual, 'candidato.txt'), 'w') as f:
        f.write(n + '\n')


def _candidato_en_trabajo(t):
    try:
        with open(os.path.join(t, 'malla', 'candidato.txt')) as f:
            return f.read().strip() or None
    except OSError:
        return None


def elegir(ruta, clave, valor):
    """Anota lo que ELIGIÓ LA PERSONA en el json de `ruta`. Devuelve el valor guardado (una seed queda como int).
    Con malla.elegida, si ese candidato ya está generado, lo copia a trabajo/malla en el momento (lo mismo que hacía
    después `crisol malla`, que tardaba en arrancar por la cola de GPU y parecía que iba a generar de nuevo)."""
    if not clave_de_eleccion(clave):
        raise ValueError('clave: imagen.elegida, malla.elegida, malla.ultratex.elegida o texturas.<clave>.elegida')
    v = int(valor) if isinstance(valor, str) and valor.lstrip('-').isdigit() else valor
    cfg = leer(ruta)
    poner(cfg, clave, v)
    guardar(ruta, cfg)
    if clave == 'malla.elegida':
        t = os.path.join(os.path.dirname(ruta), 'trabajo')
        if os.path.exists(os.path.join(t, f'malla_{v}', 'modelo.glb')) and _candidato_en_trabajo(t) != str(v):
            copiar_candidato(t, str(v))
    if clave == 'malla.ultratex.elegida':   # el repintado de esa seed pasa a ser trabajo/malla/modelo.glb
        m = os.path.join(os.path.dirname(ruta), 'trabajo', 'malla')
        if os.path.exists(os.path.join(m, f'ultratex_s{v}.glb')):
            shutil.copy(os.path.join(m, f'ultratex_s{v}.glb'), os.path.join(m, 'modelo.glb'))
            if os.path.exists(os.path.join(m, f'ultratex_vistas_s{v}.png')):
                shutil.copy(os.path.join(m, f'ultratex_vistas_s{v}.png'), os.path.join(m, 'ultratex_vistas.png'))
    return v


def ajustar(ruta, cambios):
    """Cambia valores con claves de puntos; las elecciones no (van con `elegir`)."""
    if any(k.endswith('.elegida') for k in cambios):
        raise ValueError('las elecciones de la persona van con `elegir`')
    cfg = leer(ruta)
    for k, v in cambios.items():
        poner(cfg, k, v)
    guardar(ruta, cfg)
