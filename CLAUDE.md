# AssetCrisol

Guía para agentes (Claude Code u otros; `AGENTS.md` remite acá). Pipeline local que convierte una imagen de
referencia en assets de juego: ComfyUI (imagen) → Pixal3D o TRELLIS.2 (malla, repintada con UltraTex) → Blender
headless (rig, pesos, animaciones, render) → hojas de sprites e iso → Godot. También objetos sin rig, vehículos y
kits de escenario. `README.md` es la doc de usuario (instalación, cada paso, opciones de `personaje.json`): leerlo
antes de cambios grandes y actualizarlo cuando cambie el comportamiento (y `CHANGELOG.md` > *Sin publicar*). Código,
comentarios y docs en español. **Docs bilingües**: cada `.md` para usuarios tiene su par en inglés (`README.en.md`,
`CHANGELOG.en.md`, `ROADMAP.en.md`, `CONTRIBUTING.en.md`, `demo/README.en.md`, `docs/*.en.md`, `docs/licenses.md`):
al cambiar uno, el otro en el mismo commit. Todo corre local: no proponer servicios pagos ni APIs en la nube.

## Reglas

- **Una generación por vez en la GPU** (aunque la otra sea de otra sesión u otro programa). `imagen`, `corregir`, `vistas`,
  `malla`, `ultratex`, `articulaciones` y `texturas` ya esperan solos (`herramientas/0_entorno/gpu.py`: candado entre
  `crisol`, cola de ComfyUI, procesos CUDA ajenos); con `--sin-esperar` salen con 3. Lanzarlos en background y esperar
  la notificación. `tests/humo.py` y Blender no pasan por esa cola: antes, `curl -s 127.0.0.1:8188/queue`
  (`queue_running`/`queue_pending` vacías) y `nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv`
  (un python de TRELLIS.2 = malla en curso). No cuentan ComfyUI con la cola vacía, Godot/Blender
  abiertos ni lo de `gpu_ignorar` (config: programas que viven en la GPU).
- **No elegir por el usuario** `imagen.elegida`, `malla.elegida`, `malla.ultratex.elegida` ni `texturas.<clave>.elegida`: mostrarle la hoja
  (`trabajo/imagen/candidatos.png`, `trabajo/candidatos.png`, `trabajo/malla/caras.png`, `revision.png`) y preguntar.
- **Mirar antes de dar por bueno** un resultado visual (frames del GIF con PIL). En humanoides nuevos, mostrar
  `trabajo/imagen/vistas.png` antes de la malla y `trabajo/revision.png` antes de darlo por terminado.
- No versionar datos generados (`personajes/`, `objetos/`, `escenarios/`, `movimientos/` de `datos_dir`) ni
  `config.json`; no sacarlos del `.gitignore`.
- Matar procesos por PID: `pkill -f <patrón>` puede matar al propio shell y `pgrep -f` en un `until` se encuentra a
  sí mismo y no termina.

## Correr

```bash
crisol corregir <n> --desde <seed|edit_k> --pedido "..."   # Qwen Edit sobre una candidata -> 2 candidatas edit_<k>
crisol <nuevo|imagen|vistas|malla|ultratex|guia|articulaciones|blender|sprites|retrato|iso|anclas|revisar|godot|todo> <n> [--referencia img] [--objeto|--vehiculo] [--instalar <proyecto>]
crisol nuevo <n> --receta <humanoide|chibi|robot|juguete|cuadrupedo|objeto|vegetacion|vehiculo|escenario> [--descripcion "..."]
crisol estado [<n>] [--json]                        # qué está hecho, qué quedó viejo, qué falta elegir
crisol deshacer <n> --paso <p> [--ver]              # borra lo que generó un paso (--ver: solo lo lista)
crisol renombrar <n> --nuevo <m>                    # carpeta, godot/ y .blend; lo instalado en un juego no cambia
crisol borrar <n> [--ver]; crisol papelera [--restaurar id] [--vaciar [ids]]   # <datos_dir>/.papelera/
crisol comparar <n>                                 # trabajo/candidatos.png de malla.candidatos
crisol luz <n> [--restaurar]                        # saca la luz pintada de modelo.glb sin repintar (con_luz/ = respaldo)
crisol refinar <n>                                  # (malla.refinar) Hi3D afina la forma + UltraTex la repinta
crisol <nuevo --escenario|texturas|tema> <n>
crisol rehacer <n1,n2,...|todos>                    # blender..revisar en lote
crisol metodo <n> [anim=kimodo|procedural ...]
crisol movimiento <anim> --prompt "..." [--duracion s] [--seed n]   # clips Kimodo (CPU)
crisol clip [<anim> --candidato <anim>_s<seed>_<i> [--desde s] [--hasta s] [--recomendado si|no] [--quitar]]
crisol mcp                                          # servidor MCP por stdio (herramientas/mcp)
crisol ui [--puerto 8190] [--host 0.0.0.0 [--token t]] [--no-abrir]   # UI web local (herramientas/ui)
```

- `crisol` (raíz del repo) importa `pipeline` y llama `main()`: es lo mismo que `python3 pipeline.py`; si no está
  en el PATH, `./crisol`. Los mensajes al usuario nombran `crisol <paso>`.
- Config: `config.json` junto a `pipeline.py` (de `config.ejemplo.json`) o `ASSETCRISOL_CONFIG`. `datos_dir`
  (relativo a la config) → `DATOS`, donde viven `personajes/`, `objetos/`, `escenarios/`. `<n>` se busca en los tres.
- `pipeline.py` corre con el python3 del sistema (Pillow); cada paso lanza su herramienta con su intérprete (venv de
  ComfyUI, de TRELLIS.2 —también rembg—, de Kimodo; Blender `-b --factory-startup`; Godot `--headless`).
  **No importar `bpy`/`torch` desde `pipeline.py`.**
- Duraciones: `imagen` ~20 s/seed (con referencia Qwen Image Edit; sin referencia Z-Image Turbo, el `imagen.motor`
  por defecto si la config tiene `modelos_imagen.zimage_unet`; con `motor: "flux2"`, FLUX.2 Dev ~3,5 min y llena
  16 GB), `malla` 3-6
  min y `ultratex` 1-6 min (en background, esperar la notificación), `blender` segundos a 1 min, `iso` ~25 s.
- Cada paso lee `<datos_dir>/<tipo>/<n>/personaje.json` y escribe en `<n>/trabajo/`; se puede re-correr aislado.
  Logs: `trabajo/malla/trellis2.log`, `trabajo/blender_<modo>.log` (cada línea con la hora: `0_entorno/sello.correr`
  sella desde el paso; lo que se revisa de la salida de Blender sale de `correr(..., guardar=True)`, sin sellar; un
  log nuevo, igual), `trabajo/imagen/comfyui.log` (sin hora: ComfyUI sigue vivo después del paso).
- **Estilo**: su `prompt` define la imagen (`generar_imagen.componer_prompt` desde `imagen.descripcion`; con
  `imagen.descripcion` presente, `imagen.prompt` se ignora) y su `render` solo Blender. `moderno` y `moderno_juguete`
  tienen el mismo prompt (cambiar entre ellos = rehacer `blender`/`sprites`/`iso`, no la imagen); `semirealista`
  cambia el prompt y comparte el render de `moderno`. `cargar()` fusiona `estilos/<estilo>.json` sobre `animacion3d.json` (base) en
  `pj['_estilo']`; un bloque `render` del json pisa al del estilo, y uno `prompt` (`render_personaje`/`render_objeto`, `tema`, `paleta`,
  `extra`; `""` la saca) a esas partes del prompt (Ajustes > *Prompt del estilo*). El `tema` de un estilo no nombra
  prendas ni materiales: todo asset los hereda ("denim" ponía jeans a todos). `blender()` escribe la config efectiva en
  `trabajo/_config.json`, que es lo que lee `blender_main.py`. Personas: `moderno`/`semirealista`;
  `moderno_juguete` solo para juguetes de plástico (en una persona la ropa sale lustrada: pasar a `moderno` y
  rehacer el render).
- Humanoides nuevos: README > *Qué mirar en cada paso (receta para humanoides)* (Pixal3D 4 vistas + UltraTex). Sin
  referencia: Z-Image para la idea → `crisol corregir <n> --desde <seed> --pedido "..."` (Qwen Edit, 2 candidatas
  `edit_<k>`, `trabajo/imagen/correcciones.json`) que saque piezas sueltas y ajuste la ropa.

## Mapa del código

`herramientas/` por paso. Intérprete: python3 del sistema salvo `generar_malla_trellis.py` (venv TRELLIS.2),
`generar_malla_vecshape.py` (venv VecShape, `vecshape_dir`),
`generar_movimiento.py` (venv Kimodo) y `blender_main`/`rig_lib`/`anim`/`kimodo_clip`/`vehiculo`/`luz_pintada`/`diezmar`
(Blender).
- `0_entorno/doctor.py` (`crisol doctor [--json]`): revisa config, rutas, venvs, nodos, modelos y GPU; corre antes
  de leer la config. `PASOS` (y `_necesita`, la revisión rápida antes de cada paso) dice qué necesita cada paso:
  actualizarlos al sumar un paso, modelo o nodo.
- `0_entorno/licencias.py` (`MODELOS`, sale de `docs/licencias.md`): bloque `licencias` del meta (sprites, iso),
  `trabajo/tema/licencias.json` y `trabajo/licencias.json` (vehículos). Al sumar un modelo, también ahí.
- `0_entorno/salida.py`: códigos de salida (`falta_elegir` 4, `falta_paso` 5, GPU 3, falta instalar 6: `doctor.revisar_paso`) y `--json` de los pasos (stdout
  solo el JSON; prints y subprocesos a stderr). Los mensajes de los pasos siguen siendo `print`.
- `0_entorno/gpu.py`: `reservar(cfg, paso)` al empezar cada paso que genera (un paso nuevo de GPU tiene que llamarlo);
  `resolucion_malla` baja la resolución por defecto de la malla con menos de 16 GB (`vram_gb` de la config la pisa).
- `0_entorno/estado.py` (`crisol estado [<n>] [--json]`): pasos hechos/viejos (por fecha de la salida contra la del
  paso previo) y qué falta elegir; al sumar un paso o cambiar dónde escribe, actualizar su cadena. Cada `nota` (la de
  la terminal) va con un `aviso` `{id, ...datos}` que la UI dice en palabras (`aviso.<id>` de i18n, `comunes.textoAviso`):
  una nota nueva, con su `aviso` y su texto en es/en.
- `instalar.sh` (raíz, bash): instalación nativa por niveles. Commits fijados y tabla de modelos (`MODELOS_COMFY`,
  repo → nombre final) arriba: al sumar un modelo o nodo, también ahí (y en `doctor.MODELOS`/`NODOS`). `--plan` lo
  prueba sin instalar; con la config de esta PC reconoce lo instalado y no lo toca.
- `Dockerfile` + `docker/` (`entrypoint.sh`, `config.json` con las rutas de adentro): la imagen corre instalar.sh sin
  GPU (`CRISOL_CUDA_ARCH`); modelos en el volumen `/modelos`, datos en `/datos`, pasos como el dueño de `/datos`.
- `1_imagen/generar_imagen.py` + `*.recipe.json`: workflows con `comfy workflow apply` + modelos fijados (Qwen Edit,
  FLUX.2 Dev); Z-Image (`motor_texto`, `workflow_zimage`) en formato API armado en Python; hoja de contacto.
- `2_malla/`: `generar_malla_pixal3d.py` (workflow API armado en Python; modo `alinear`), `generar_malla_trellis.py`
  (venv TRELLIS.2; se relanza con `os.execv` tras un OOM), `retexturizar_ultratex.py` (`limpia.glb` + `sin_fondo.png`
  → `modelo.glb`; el del motor queda en `modelo_motor.glb`; `espalda`/`costados` con las vistas de Qwen; al final
  `sacar_luz` → `luz_pintada.py` en Blender, y `reemplazar_color_base` cambia solo la imagen del GLB; `malla.ultratex.modular` → `retexturizar_modular`, nodos UTX de
  UltraTex Modular),
  `generar_malla_vecshape.py` (`malla.motor: "vecshape"`, opcional: `instalar.sh --vecshape`; solo forma, exige
  `malla.ultratex`; sin flash-attn: shim con SDPA; licencia de FlashVDM con regiones, nunca por defecto),
  `refinar_hi3d.py` (`malla.refinar`/`crisol refinar`, entre el motor y UltraTex: Hi3D en ComfyUI → `diezmar.py` en
  Blender → `modelo_motor.glb`; la del motor en `motor_sin_refinar.glb`).
- `3_blender/`: `blender_main.py` (`construir` también exporta `trabajo/animado.glb` + `animado.json` para el visor 3D
  animado de la UI, `servidor.animado`; `construir` y `objeto` terminan con `exportar_tiempo_real` → `trabajo/tiempo_real/`
  (LODs con Decimate, huesos de Mixamo, `hornear_mapas` en Cycles CPU; bloque `tiempo_real`, con el de `config.json`
  por defecto: `pipeline.tiempo_real_efectivo`); modos `limpia`, `guia`, `construir`, `retrato`, `reves`, `comparar`, `iso`,
  `anclas`, `objeto`, `alinear`), `rig_lib.py` (`PLANTILLA`, estimación, rig, pesos, `cortar_puentes`), `anim.py`
  (`TODAS`, poses-dict `_pose`/`_poses`), `cuadrupedo.py` (receta `cuadrupedo`, `modelo.esqueleto`: `JERARQUIA`,
  `orientar`, `estimar_articulaciones` de la malla, rig con IK por pata y su `TODAS` de 8 animaciones con las carpetas
  del humanoide; sin DWPose ni Kimodo), `kimodo_clip.py` (NPZ → Action), `metodos.py` (procedural/kimodo por
  animación, `CUADROS`; sin bpy ni numpy: biblioteca del repo `movimientos/biblioteca.json` + la propia de
  `<datos_dir>/movimientos/` que escribe `crisol clip`, por `CRISOL_MOVIMIENTOS`, que Blender hereda; lee los `.npz`
  candidatos con zipfile), `generar_movimiento.py` (venv Kimodo), `articulaciones_pose.py`
  (DWPose), `dibujar_guia.py`, `vehiculo.py`.
- `4_sprites/`: `armar_tira.py` (`ANIMACIONES`, hoja, retrato), `armar_iso.py`, `armar_objeto.py`, `revisar.py`
  (`revision.png`; `revision_cerca.png` con las tomas de `blender_main.control_cerca`, `ZONAS_CERCA`), `aseprite.py` (`.json` estilo Aseprite junto a cada hoja), `posproceso.py` (color, nitidez, contorno del estilo), `vitrina.py` (gifs de `docs/vitrina/` y `proceso_1..5.jpg`
  de la landing, desde los ejemplos ya renderizados en datos_dir).
- `5_godot/`: `exportar_godot.py`, `exportar_objeto.py`, `sprite_personaje.gd`, `sprite_personaje_iso.gd`, `objeto_iso.gd`.
- `6_escenario/`: `texturas.py`, `repetible.py`, `tema.py`.
- `mcp/servidor.py` (`crisol mcp`, con `uv run` y el SDK fijado en `pipeline.MCP_SDK`): herramientas MCP sobre
  `crisol <paso> --json`; `elegir` solo con lo que dijo la persona. Al sumar un paso, también a su `PASOS`. Los pasos
  corren con el python que lanzó `crisol mcp` (`CRISOL_PYTHON`): desde un `uv run` no tiene Pillow (probarlo con
  `/usr/bin/python3 crisol mcp`).
- `0_entorno/deshacer.py` (`crisol deshacer <n> --paso p [--ver]`, `crisol renombrar <n> --nuevo m`, `crisol borrar`/`papelera`: `<datos_dir>/.papelera/`; la UI lo usa
  directo): qué deja cada paso por tipo (`_patrones`: al cambiar dónde escribe un paso, también ahí); nunca toca el json
  salvo `articulaciones` (vuelve a las previas); `ultratex` repone `modelo_motor.glb`. Renombrar cambia el nombre solo
  como tramo de ruta o nombre de archivo con extensión (las claves de los metas pueden llamarse como un asset).
- `0_entorno/operaciones.py`: lo común del MCP y la UI (correr/lanzar `crisol <paso> --json`, json del asset,
  `elegir` con las claves de elección, `ajustar` que no elige, `PASOS`).
- `ui/` (`crisol ui`, python3 del sistema, stdlib + Pillow): `servidor.py` (API JSON sobre la CLI y `estado.py`, SSE,
  miniaturas; Host local, o IP/nombre de la PC con `--host 0.0.0.0`, y Origin = Host; en la red, token para
  todo lo que no llega por loopback: `?token=` → cookie HttpOnly/SameSite=Strict `crisol_ui_<puerto>`, si no 401 con
  la página de `pagina_acceso`, que lee las claves `acceso.*` de i18n), `cola.py` (un paso por vez,
  `<datos_dir>/.crisol_ui/`, cancelar con `killpg`, duraciones medidas; al reabrir, un paso que siguió corriendo se
  espera por su PID; el log de cada paso pasa por `0_entorno/sello.py`, que le pone la hora a cada línea en otro
  proceso para que el paso no muera si se cierra la UI) y `web/` (Preact + htm vendorizados en `web/vendor/`, sin build; el visor 3D
  `componentes/visor3d.mjs` con three.js de `web/vendor/three/`, cargado recién al abrirlo; con `animaciones`
  (`servidor.animado`) reproduce `animado.glb` con `mixer.setTime` al ritmo de los sprites (`cuadroEn` →
  `tiempoDeCuadro`); la caja del encuadre se mide con la geometría en reposo, no con `setFromObject`; textos en
  `web/i18n/{es,en}.mjs` con las mismas claves). Un paso nuevo: a `operaciones.PASOS`, su nombre en i18n
  (`paso.<p>`, `pasodoc.<p>`), su ayuda larga (`web/i18n/ayuda_{es,en}.mjs`), su grupo del visor en
  `servidor.PASO_VISUAL` y, si no está en la cadena de `estado.py`, a `EXTRA` de `componentes/asset.mjs`.
  Los candidatos de malla en *Te toca elegir* son tarjetas (`DecisionMalla` de `asset.mjs`, datos de
  `servidor.opcion_malla`): vistas de `trabajo/comparar/<c>/<vista>.png` (las deja `pipeline.comparar_candidatos`) o,
  en vehículos, `tarjeta_<c>.png`/`revision_<c>_<vista>.png`.
  Juego 3D: `servidor.tiempo_real` (lods.json + pesos) → `Juego3D` de `asset.mjs` (Visor3D con `malla`=`_LOD<i>` y
  `alambre`) y la sección `juego3d` de `ajustes.mjs` (`tiempo_real: false` lo apaga; las claves en null = por defecto).
  `componentes/articulaciones.mjs` es el editor de articulaciones (sobre `trabajo/guia/{frente,costado}.png` con la
  cámara de `guia.json`; `servidor.guardar_articulaciones` escribe `modelo.articulaciones` + `_articulaciones_previas`,
  redibuja `guia.png` con `dibujar_guia` y marca `articulaciones.json` con `fuente: "a mano"`).
  `componentes/zonas.mjs`: el editor de `modelo.pesos_zonas` sobre la guía (`servidor.zonas_guia`/`guardar_zonas`,
  misma cámara que el de articulaciones).
  `componentes/retrato.mjs`: el editor del encuadre del retrato (`servidor.datos_retrato`/`guardar_retrato` →
  `retrato.caja.<fuente>`; `blender_main.retratos` y `armar_tira.recorte_imagen` la usan; con la imagen,
  `crisol retrato` no abre Blender).
  `componentes/movimientos.mjs` (listado por animación → `#/movimientos/<anim>`): el esqueleto animado de cada clip sale
  de `api/movimientos/esqueleto` (`metodos.esqueleto`, sin numpy); el de las procedurales, de
  `3_blender/movimientos/procedurales.json` (`python3 herramientas/3_blender/procedurales.py`, modo `esqueletos` de
  Blender sobre Cris: rehacerlo al tocar `anim.py`); Resultado > Animación es `ReproductorLateral` (`servidor.hoja_meta`).
  `componentes/candidatos.mjs` edita `malla.candidatos` con el formato de `pipeline.candidatos_malla` (lo que un
  candidato no pisa lo hereda del principal: solo escribe las claves que cambian) y nunca `malla.elegida`.
  Probar con `python3 tests/ui.py` (sin GPU) y mirar capturas (claro/oscuro, 390 px) antes de dar un cambio por bueno.
  Manual: `docs/ui.md` + `docs/ui.en.md`; sus capturas (`docs/ui/img/{es,en}/*.webp`) las saca `tests/capturas_ui.py`
  (Playwright + Chrome, sobre una UI con datos aparte; las capturas solo miran: corta si la cola cambia). Al cambiar
  una pantalla del manual, rehacer su captura (`--solo`).
- `docs/index.html`: la landing (GitHub Pages desde `main` `/docs`, con `.nojekyll`; https://facundoalmon.github.io/AssetCrisol/).
  Bilingüe en una página (`lang` + botón); los `.md` se enlazan en GitHub, no relativos. Usa `docs/vitrina/img/`
  (`vitrina.py`, `demo_godot.webp`, `ui_recorrido.mp4`) y `docs/ui/img/`. Mirarla en escritorio y a 390 px (sin
  scroll horizontal) antes de pushear: un push a `main` la publica.
- `demo/`: proyecto Godot 4.4+ (Cris en su taller iso: `taller.gd`, `cris.gd`, `detalle.gdshader`). `preparar.sh`
  renderiza los ejemplos y los instala con `godot --instalar` en `demo/`; esos assets no se versionan (`.gitignore` y
  `.dockerignore`). Probarla headless con un `-s` que la cargue y mueva a Cris.
- `estilos/*.json` (base `animacion3d`), `plantilla/{personaje,objeto,escenario}.json`, `ejemplos/`.
- `plantilla/recetas/*.json` (`crisol nuevo --receta`): `_base` (qué plantilla pisan), `_doc`, `_agregar_descripcion`,
  `_borrar`. Lo que se aprenda de un tipo de asset (un gotcha con arreglo por json) va a su receta y a la tabla del README.

## Contratos (cambiarlos rompe juegos o pasos siguientes)

- **Orden de la hoja** (`armar_tira.ANIMACIONES`): 0 idle, 1-8 caminata, 9-12 salto, 13+ las agregadas. Grilla de 13
  columnas, celdas seguidas (índice = fila × 13 + col): cambiar los cuadros de una corre las siguientes; el visual las
  busca por nombre (`frame_de`/`meta.json`). Animaciones nuevas **al final** (+ `anim.TODAS`, + `armar_iso.NOMBRES`, + README).
- **Iso**: direcciones `e,se,s,sw,w,nw,n,ne` (filas y sufijo `<anim>_<dir>`); cámara 30°; `baldosa_px` = ancho de 1×1.
- **API del visual**: `set_frame(frame, flip_h)` (+ `frame_de`, `retrato`, `frente`); hijo directo del
  `CharacterBody2D`; origen = los pies. La sombra nunca va en los sprites: la dibuja el `.gd`.
- **Huesos**: nombres de `rig_lib.PLANTILLA`, usados por `anim.py`; `.S` = lado +X, se espeja. Cuadrúpedos:
  `cuadrupedo.JERARQUIA` (otra cadena; `armar_tira` arma la hoja con las carpetas que haya, sin correr los índices).
- **Orientación**: frente -Y, pies en z=0, alto `modelo.altura`; al renderizar el rig rota 90° en Z (mira a +X), cámara a nivel.
- **Godot**: `godot/personajes/{_comun,<n>}/` replica `res://personajes/...`; `--instalar` conserva los `.import`
  (uid estable). Lo instalado se regenera, no se edita. No instalar en ningún proyecto sin que el usuario lo pida.
- **Escala**: render a `sprites.superresolucion`×, Sprite2D a 1/N con filtro lineal + mipmaps.
- **Vehículos**: `vehiculo.glb` con nodos `carroceria`, `rueda_di/dd/ti/td` (origen en el eje), trompa en +Z.

## Gotchas (síntoma → causa → qué hacer)

### Malla
- TRELLIS.2 necesita `transformers==4.57.1` (con 5.x: `DINOv3ViTModel has no attribute 'layer'`).
- TRELLIS.2 sale en cientos de piezas: se sacan las < 100 caras (objetos: solo migas < 10, máx. 10 %; nunca la
  mayor) y `rig_lib.pesos_de_piezas_sueltas` pesa las que quedan; sin eso el bone heat falla.
- **Capas escondidas** (cuerpo bajo la ropa + cara interior de la ropa): en reposo no se ven, al animar atraviesan
  (manchas oscuras, "agujeros"). Las borra `blender_main.sacar_interior` (rayos); diagnosticar con
  `show_backface_culling` y probar poses, no solo la caminata. En mallas de pocas caras agujerea.
- El glTF viene partido en las costuras UV: `importar()` suelda (`remove_doubles`); sin soldar, todo queda sin peso.
- OOM: tras uno la VRAM no se libera en el proceso (CuMesh avisa con `RuntimeError`, mirar `'out of memory' in
  str(e)`): por eso el relanzado a menor resolución. Objetos a 512. `max_num_tokens` no sirve.
- **La seed pesa mucho**: probar 2-3 seeds antes de tocar código. Color base en sRGB: si sale oscuro es la predicción.
  `TRELLIS_CRUDO=1` guarda el GLB con metal/rugosidad para diagnosticar.
- Caras chicas (~50 px en cuerpo entero) → TRELLIS las redondea y pinta manchas; otra seed no lo arregla: Pixal3D + UltraTex.
- Ojos agujereados (cráter del ojo tomado como interior) → `modelo.ojos` (`parche_ojos`). Lo editado en `<n>.blend`
  se pierde: todos los modos rearman desde `modelo.glb`.
- Pixal3D: mejor en caras y estampados; con 4 vistas el color es malo → UltraTex. El GLB trae normal/AO/metal: se deja
  solo el color base. `resolucion` 512 falla (usar 1024/1536); pocas `caras` → astillado; follaje no entra en 16 GB;
  autos en tres cuartos desde arriba salen astillados (TRELLIS.2 anda mejor). Cara derecha: `cabeza_arriba_grados` 0.
- Hi3D (`malla.refinar`): sin las dos pasadas de `RemeshMesh` `solid` antes de refinar sale con parches y agujeros.
  Su malla no recibe peso con el bone heat directo: `cargar` pone `modelo.pesos_estanca` 0.01 si existe
  `motor_sin_refinar.glb` y el json no lo trae. Pierde piezas finas (bigotes); a tamaño de sprite cambia poco.
- Vistas de Qwen: pueden copiar a la espalda lo del pecho o salir con el costado espejado: mirar `vista_*.png`.
- UltraTex solo mira `sin_fondo.png`: sin `espalda` inventa la espalda copiando el pecho. **Los ojos dependen de
  la seed de UltraTex**: con `malla.ultratex.seeds` (humanoide/chibi) `malla` deja `trabajo/malla/caras.png` y la
  persona elige `malla.ultratex.elegida` (`pipeline.caras_ultratex`, Blender modo `cara`). Mientras corre, `modelo.glb` es la malla del motor (no evaluar una `guia`).
  Ojos achinados en la imagen elegida → `crisol corregir` ("open the eyes wider"), no otra seed.
- UltraTex y UltraTex Modular (el de la receta `humanoide`) alternados en el mismo ComfyUI (uno, el otro y vuelta) →
  `cannot create program`: el primero guarda su contexto de OpenGL y Modular suelta el activo. Reiniciar ComfyUI.
- `sacar_luz` separa zonas solo por color: el blanco del ojo, el hueco de la oreja o un reflejo en la piel caían en el
  gris de un puño y salían grises; `corregir_zonas` y `referencia` miran las zonas cercanas en 3D (en la UV, no: quedan pegadas piezas lejanas).
- Cuadrúpedos: con Pixal3D (aun enderezada por `cuadrupedo.apoyar`) las patas casi no se mueven y se ve la capa de
  adentro → TRELLIS.2 (la receta; `malla` y `estado` avisan). Con una foto de referencia, Qwen copia la pose de la cabeza:
  si mira a la cámara, la malla queda con la cara de costado en todas las animaciones (`ENCUADRE_CUADRUPEDO`).
  `sacar_interior` borra media malla en Pixal3D de una vista (apagado ahí; la causa no está clara).
- Vegetación: hojas sueltas → cáscaras con agujeros; pedir masas lisas de follaje ("no individual leaves, solid
  silhouette"), `malla.fondo` `birefnet-general`, TRELLIS.2 a 512.
- Reducir caras de un GLB (p. ej. para versionar un ejemplo): soldar (`remove_doubles`) antes del Decimate; sin eso
  se abren las costuras UV y `sacar_interior` borra media malla. Comparar el `preview.png` antes y después.
- Vehículos: los prompts de `vistas` dicen "toy car" solo si `imagen.descripcion` nombra un auto
  (`generar_malla_pixal3d.nombre_vehiculo`); si no, el vehículo con su nombre de la descripción. Malla desde la cola en tres cuartos (`malla.vista: "atras"`). Buscar agujeros con Workbench +
  `show_backface_culling` y fondo verde.

### Rig, pesos y animación
- **Rodillas**: `rig_lib.angulo_polo` calibra el `pole_angle` probando (no es -90° fijo) y `rodilla_en_linea` lleva
  la rodilla al plano cadera-tobillo, siempre al menos `ADELANTO_RODILLA` adelante: con la pierna recta el IK la
  doblaba para atrás.
- Codos "de plastilina" → mezcla lineal a 110-135°, no los pesos: `modelo.preservar_volumen` (cuaterniones duales).
- Pesos que fallan: chibis redondos → `modelo.pesos: "distancia"`; robots en bloques → `modelo.pesos_rigidos`; pieza
  cerca de la mano con peso del antebrazo → `modelo.pesos_zonas`; modelo asimétrico sin hueso en un brazo → lado
  suelto (`upper_arm.R`...). Diagnóstico: render coloreado por hueso dominante en reposo y en poses. Detalle: README
  > *Cuando los pesos fallan*. Chibis con brazos fundidos al cuerpo: regenerar con brazos separados.
- Descartado, no reintentar: filtros de "hueso implausible"/visibilidad, devolver al cuerpo lo lejano de la mano,
  híbridos bone heat + distancia.
- `cortar_puentes` solo tapa agujeros < 12 cm (uno grande arma una lámina). `modelo.normales: true` solo si la fila
  de revés muestra caras de afuera borradas (en otros suma manchas).
- Articulaciones: las rebanadas fallan en casi todos (chibis, torso ancho) → `articulaciones` (DWPose) es un paso de
  la cadena de personajes antes de `blender` (`trabajo/guia/articulaciones.json` dice si DWPose pudo); en muñecos
  DWPose tampoco anda → cargarlas a mano mirando `guia.png`.
- Brazos (`anim._brazo`): girar en ejes del cuerpo, no del hueso (en pose A hace un cono). Pies: `tobillo_*` es
  respecto de la canilla; medir tras cambiar poses (rango ~ -30..+50).
- `cabeza_arriba_grados`: **negativo = levantar la cara**. Probar 2-3 valores renderizando el idle.
- Blender 5: Actions por capas/slots (usar `anim._fcurves()`); buscar nodos por `type`, no por nombre.
- Kimodo: `foot_contacts` del NPZ está mal (ciclo por altura del tobillo). Ejes y arriba, +z adelante, +x izquierda;
  alinear el reposo solo en brazos y muslo/canilla; rotación al rig `R @ G @ M.T` (no `R @ G @ R.T`). Gana en cuerpo
  entero (caminar, morir), pierde en golpes: elegir por animación. Los avisos `MISSING` del LoRA son normales.

### Imagen, escenarios y entorno
- Las recetas dejan los loaders en el primer valor del combo: `generar_imagen.py` fija los modelos (`modelos_imagen`).
- `comfy run` sin `--host`/`--port` va siempre al 8188 aunque `comfyui_url` diga otro: usar `generar_imagen.comfy_run`.
  (`workflow apply`/`set-widget` no lo necesitan: usan una copia guardada de los nodos.)
- Foto de referencia + estilo de dibujo → pedir "3D ... no outlines, not a 2D drawing" o sale plano con contorno.
- Escenarios: detalle **relativo al promedio en lineal** (se multiplica color × detalle × 2); detalle fino = ruido
  desde la cámara iso (`contraste` 0,5, formas grandes). Para sacar texturas de una imagen: IP-Adapter, no Qwen-Edit.
- Comparar RGBA canal por canal: `getbbox()` de una diferencia RGBA solo mira el alfa.
- README: un enlace a un título con tilde dentro de un bloque HTML (la fila centrada de arriba) no salta en GitHub
  (lo codifica `%C3%A1`): poner `<a name="ascii"></a>` antes del título y enlazar ahí (`#empezar`, `#guia-de-godot`).
- VRAM 16 GB: ComfyUI con Qwen ~12 GB; `paso_malla` hace `POST /free`. Cachés de modelos en `env_modelos`, no `~/.cache`.

### Instalación y Docker
- El disco del sistema de la PC de referencia es chico: la caché de `uv` (~15 GB por instalación) y los temporales de
  nvcc van a `--destino` (`UV_CACHE_DIR`, `TMPDIR`); nunca a `~/.cache`. Los MCP de Godot/Blender corren con `uvx`
  y bloquean `~/.cache/uv` (`uv cache prune` espera; limpiar por paquete con `uv cache clean --force <pkgs>`).
- `hf auth whoami` sale con 0 sin sesión y con error si el token es inválido: mirar el texto (`Not logged in`/`Invalid`)
  fuera de un pipe (con `pipefail`, el error de hf invierte un `! hf ... | grep`).
- Contenedor (corre como el dueño de `/datos`, no root): numba cachea junto a su código (`NUMBA_CACHE_DIR` al
  volumen), Triton compila C en el primer uso (`gcc` en la imagen), lo que el entrypoint crea en `/modelos` tiene que
  crearse después de bajar a ese usuario. Sin pantalla: Blender, UltraTex y UltraTex Modular por EGL (`NVIDIA_DRIVER_CAPABILITIES=all`);
  los dos nodos abren X11 y `instalar.sh` los parcha (`XOpenDisplay: cannot open display` = falta el parche; un nodo
  nuevo con moderngl, igual). En esta PC no se ve porque hay `DISPLAY`: solo aparece en el contenedor.
- Reconstruir la imagen cuando cambia `instalar.sh` tarda ~15 min y suma ~40 GB de caché de Docker: mirar `df` antes.

## Verificar cambios

- **Antes de commitear cambios de Blender, sprites, iso, Godot o escenarios**: `python3 tests/humo.py` (~3 min; usa la
  GPU para renderizar con EEVEE: no correrlo mientras hay una generación) o `--rapido` (~1,5 min). Datos temporales.
- Referencias: `cris` (personaje) y `caja` (objeto) en `ejemplos/`; copiarlos con `cp -r ejemplos/* <datos_dir>/`.
- Blender/animación: `crisol blender cris && crisol sprites cris` y mirar `preview.gif`; también `iso cris`
  → `preview_iso.gif` y poses (golpe, patada, brazos arriba). Celdas sueltas: recortar la hoja con `meta.json`.
- Objetos: `blender caja && sprites caja` → `preview.png`. Articulaciones: `guia <n>` → `trabajo/guia/guia.png`.
- Tras tocar rig/animaciones: `rehacer <n1,...>` y mirar cada `revision.png`.
- Godot: proyecto vacío temporal, `godot <n> --instalar <dir>` y un `-s script.gd` headless que instancie.
- Sin gastar minutos de malla: personaje temporal con `personaje.json` + `trabajo/malla/modelo.glb` copiados; borrarlo al terminar.
- `instalar.sh`: `--plan` con la config real (no tiene que tocar nada) y, si cambia la instalación, en limpio con una
  config de prueba (`ASSETCRISOL_CONFIG=<tmp>/config.json ./instalar.sh --destino <tmp> --nivel minimo --solo
  comfyui,trellis,blender,config`, ~20 min) y una `malla` de TRELLIS.2 con esa config.
- Docker: `docker build -t assetcrisol:prueba .` y correr `doctor`, `blender`/`sprites` y una `malla` con UltraTex
  Modular (`malla.ultratex.modular: true`; antes de cada versión: la 0.5.0 salió sin probarla y fallaba) montando los modelos de la PC en `/modelos/comfyui`, `/modelos/hf`, `/modelos/u2net` y `/modelos/dwpose`.
- **Publicar una versión** (solo cuando el usuario lo pide): `CHANGELOG` *Sin publicar* → `[x.y.z] - fecha` (y
  *Unreleased* de `CHANGELOG.en.md`) con un
  párrafo que nombre la imagen; commit `Versión x.y.z: CHANGELOG`; tag anotado `vx.y.z`; push con el tag;
  `docker/publicar.sh x.y.z` (a mano en zsh, `${I}:latest`: `$I:latest` aplica `:l` y sube a otro paquete; árbol limpio; construye acá y sube `:x.y.z` y `:latest` a GHCR, ~25 min); `gh release
  create vx.y.z --title x.y.z --notes-file <notas>` (`--latest`; las alfas iban con `--prerelease`).
