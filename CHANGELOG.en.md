# Changelog

[Español](CHANGELOG.md)

The changes in each version of AssetCrisol, newest first. Semantic versioning; while on 0.x, any version may change
the format of `personaje.json` or of the sheets (noted here).

## [Unreleased]

## [0.5.1] - 2026-12-25

Fixes the highlight filter, which in 0.5.0 turned the whites of the eyes gray on anything painted with UltraTex, and
new humanoids are now painted with UltraTex Modular. The Docker image is at `ghcr.io/facundoalmon/assetcrisol:0.5.1`.

### Changed
- The `humanoide` recipe paints with UltraTex Modular (`malla.ultratex.modular: true`): fewer streaks and stains on
  clothes and hair. Existing characters keep their json. It needs the UltraTex-ComfyUI-nodes nodes: on an install older
  than 0.5.0, run `./instalar.sh` (or turn it off in Settings > Mesh > *Paint with UltraTex Modular*, new).

### Added
- `gpu_ignorar` in `config.json`: programs that live on the GPU (speech recognition, for example) and don't count as a
  running generation. Without it, GPU steps waited for them forever; the waiting notice now mentions it.

### Fixed
- `sacar_luz` (and `crisol luz`) compared each point with everything of the same color on the body: it turned the
  whites of the eyes gray, stained the inside of the ears and left a gray streak on the forearm (they fell into the
  gray of a cuff). Now it looks at what is nearby on the model. On an asset already cleaned: `crisol luz <n>
  --restaurar` and `crisol luz <n>` (or `ultratex`, if it has no backup).
- UltraTex Modular failed without a display (Docker, a server) with `XOpenDisplay: cannot open display`. On an install
  without a display, run `./instalar.sh` again.
- An UltraTex error in ComfyUI said "Pixal3D failed"; now it names the node. If ComfyUI lost OpenGL from alternating
  UltraTex and UltraTex Modular, it says to close it and run the step again.

## [0.5.0] - 2026-12-25

More control over each step and more options for the mesh: fix a candidate image with a request, choose the face among
several repaints, edit the portrait and the weights from the UI, a trash bin, clothes without painted highlights and
three new options to try (Hi3D, VecShape and UltraTex Modular). The Docker image is at
`ghcr.io/facundoalmon/assetcrisol:0.5.0` (without VecShape, which is installed separately).

### Changed
- `instalar.sh` installs ComfyUI v0.47.5 (was v0.35). An existing install doesn't update itself:
  `git -C <comfyui_dir> pull` + `pip install -r requirements.txt` in its venv (tested with every step).
- UltraTex painted highlights: after each repaint the light it painted is removed from the texture (shading from
  above and highlights on the fabric; `malla.ultratex.sacar_luz`, on by default, `false` turns it off) and assets with
  `ultratex` render matte (the style's `render.rugosidad_ultratex`, 0.95; `moderno_juguete` keeps its shine). Clothes
  no longer look polished. Existing assets get the new roughness when `blender` is redone; the texture, with
  `crisol luz <n>` (removes the light from `modelo.glb` and the face candidates without repainting; `--restaurar`
  undoes it).
- The landing and the gallery show quadrupeds in their own card (the gray cat from the `cuadrupedo` recipe,
  `gato_acciones.gif` from `vitrina.py`).
- New props: the template's `pixal3d` candidate runs at 1024 instead of 1536 (14-44 % less Pixal3D time, similar
  quality on three props). Existing props keep their json.
- `crisol ui` > Motions: a list per animation (in the sheet's order, with its default method, clip and variants not
  yet moved) and each one's detail: the procedural one next to the library clip, generate with that animation already
  chosen, its variants (which can now be deleted) and which characters use it. The skeleton of the procedural ones
  comes from `herramientas/3_blender/movimientos/procedurales.json` (built by `herramientas/3_blender/procedurales.py`
  with Cris's rig: redo it when changing `anim.py`).

### Added
- `malla.ultratex.modular`: paints with UltraTex Modular (UTX nodes from Mstafa-awad/UltraTex-ComfyUI-nodes,
  GPL-3.0): 10 cameras, Qwen's back view as its camera's guide picture and a bake that keeps the best camera; ~1-2.5
  min. Optional (no recipe uses it); `instalar.sh` (full level), `doctor` and the licenses know about it.
- VecShape as a third mesh engine (`malla.motor: "vecshape"`, optional: `./instalar.sh --vecshape`, ~25 GB): the
  shape in ~1 min (~8 GB of VRAM) from a single image, without color (it needs `malla.ultratex`). Tested on Cris, a
  cook and a cat: a face closer to the image than Pixal3D 4 views and TRELLIS.2, a single piece, and bone heat works
  without `pesos_estanca`. It runs in its own venv without `flash-attn` (it uses torch's attention). Part of its code
  comes from FlashVDM (Tencent), whose license does not apply in the EU, the UK or South Korea: the license meta warns
  about it and it is never the default engine. `doctor`, licenses and the UI (mesh candidates) know about it.
- `malla.refinar` and `crisol refinar <n>`: Hi3D (Aero-Ex-ComfyUI-Hi3D nodes, Hi3D Open License, commercial use
  allowed) refines the engine's mesh shape before UltraTex: it comes out in one piece, without inner layers or loose
  pieces and with a face closer to the image (~3 min, ~8 GB of VRAM). It needs `malla.ultratex` (Hi3D gives no
  color); the engine's mesh stays in `motor_sin_refinar.glb` and `crisol deshacer <n> --paso refinar` brings it back.
  With the refined mesh `modelo.pesos_estanca` defaults to 0.01. `malla.refinar.modelo: "hi3d_v1_int8"` uses the int8
  checkpoint (half the size and faster; downloaded by hand). `instalar.sh` (full level, +~11 GB), `doctor`,
  licenses, the UI (Settings > Mesh and the *Refine mesh* button) and the MCP know about it.
- Weight zones from `crisol ui` (Result > Guide > *Weight zones*): the `modelo.pesos_zonas` boxes are drawn and
  dragged over the guide's front and side renders, with each one's bone; when saving it offers to redo the rig.
- UltraTex face candidates: with `malla.ultratex.seeds` (the `humanoide` and `chibi` recipes come with `[1, 2, 3]`),
  `malla` repaints with each seed (`trabajo/malla/ultratex_s<seed>.glb`) and builds `caras.png` with each one's head
  from the front (Blender, `cara` mode). The person chooses with `malla.ultratex.elegida` (also in *Your call* in
  `crisol ui` and with the MCP's `elegir`), which copies that repaint to `modelo.glb` without generating again. Adds
  1-6 min per seed to the mesh of new characters; existing ones keep their json.
- Vehicles that are not cars: if `imagen.descripcion` does not name a car, Qwen's views name the vehicle with the
  description and don't ask for tail lights or a spoiler (a wagon came out turned into a car). Cars keep the previous
  prompts. The `vehiculo` recipe says "whole vehicle visible" instead of "whole car visible".
- Portrait editor in `crisol ui` (Result > Portrait > *Edit the framing*): a 4:5 frame over the background-free image
  or over the model's front render, which can be dragged and enlarged, with a preview. Saves `retrato.caja.<fuente>`
  (fractions of the source; *Automatic* deletes it) and redoes the portrait: with the image it only crops (no Blender,
  under a second), with the model the box goes to the camera. Warns if the crop will look blurry and, in `crisol
  estado`, if the box belongs to a different chosen image. `retrato.json` stores the framing of `frente.png`.
- Fix a candidate image: `crisol corregir <n> --desde <seed|edit_k> --pedido "..."` (and *Fix* on each candidate in
  `crisol ui`, and the MCP's `corregir` tool) passes the request to Qwen Edit on that image ("Keep this exact image…
  Only make these changes…") and produces 2 new `edit_<k>` candidates (`cand_edit_<k>.png`), which are chosen like the
  others (`imagen.elegida: "edit_<k>"`) and can be chained. It does not overwrite the originals; the request and where
  each one came from stay in `trabajo/imagen/correcciones.json`. Replaces the manual `base_<seed>.png` recipe.
- Trash: `crisol borrar <n>` (and the bin next to the name in `crisol ui`) moves the asset to
  `<datos_dir>/.papelera/<carpeta>/<n>_<fecha>/`; `crisol papelera` lists it, `--restaurar <id>` brings it back and
  `--vaciar [<ids>]` deletes for good. In the UI, Library > Trash. Not while the asset has steps in the queue.
- `crisol movimiento --borrar <anim>_s<seed>[_<i>]`: deletes Kimodo candidates (one sample, or the whole generation
  with its skeleton sheet); the library clips are copies and don't change. Also in the UI (Motions).
- Quadrupeds with single-view Pixal3D: `malla` straightens them on their four legs (`cuadrupedo.apoyar`) and
  `blender` does not remove their hidden layers; before, they came out tilted like the camera and without a single
  weighted vertex. `modelo.alinear` (straighten the single-view Pixal3D mesh) now also applies to characters: on by
  default for props and quadrupeds, off for humanoids; a checkbox in Settings > Model in `crisol ui`.
- Quadrupeds: a warning that Pixal3D is not recommended (even straightened, the mesh animates badly: legs that barely
  move, the inner layer showing; with TRELLIS.2 the same animal animates well). `malla`, `crisol estado` and the UI
  say it when the chosen mesh is from Pixal3D, as do the README and the recipe.
- Quadrupeds: the image framing asks for the head turned like the body (with "head up looking forward" and a
  reference photo, Qwen left the animal looking at the camera and the mesh with its face sideways in every
  animation), and the portrait comes from the model's render (`retrato.fuente: "modelo"` by default): the crop of the
  three-quarter image landed on the back.
- `retrato.zoom` (1 by default): more than 1 zooms the portrait in, for wings, backpacks or high collars that widen
  the area above the neck and left the head small. Also in Settings > Sprites in `crisol ui`.
- `saludar` animation (`wave`, 7 frames): the near hand raised, side to side; at the end of the sheet (86-92) and in
  the iso's 8 directions. Procedural for now (`metodos.CUADROS` already accepts it for a Kimodo clip).
- Mesh according to VRAM: with less than 16 GB (`nvidia-smi`, or `vram_gb` in the config), without
  `malla.resolucion` it starts at 512 in TRELLIS.2 and at 1024 in Pixal3D instead of waiting for the OOM; `doctor`
  warns about it. Not tested on such a card.

### Removed
- `modelo.simetria` on characters (it mirrored one side of the mesh and texture onto the other): no asset used it, and
  it broke one-sided details and poses that are not symmetric. A json that has it is ignored. The vehicles'
  `simetria` (`vehiculo.simetria`) stays the same.

### Fixed
- Renaming, undoing or deleting an asset said "hay un crisol con <n> corriendo" if a step was running for an asset
  with the same name in another `datos_dir` (another config): now only `crisol` processes with the same config count.
- `instalar.sh --plan` with everything installed no longer warns that ~135 GB are missing or that it will fill in
  `config.json`: it says what it would change in the config (or that it is complete) and lists the weights that DWPose
  and rembg download on first use.
- UI: the status of each step and each choice is told in words ("made before the last change in 3D mesh", "the mesh
  is already done") instead of paths and json keys; in English too, as is the style description in *New* (it came
  out in Spanish). `crisol estado --json` adds `aviso` (`{id, ...datos}`) next to each `nota`.
- Choosing a mesh candidate (UI or MCP) copies it to `trabajo/malla` right away: 3D mesh was left "Outdated" and the
  button said *Next: 3D mesh*, as if it were going to generate again.
- README: link to the website and the manual at the top; "Empezá acá" and the Godot badge didn't jump (anchors with
  an accent in the centered block: now `#empezar` and `#guia-de-godot`); the Blender badge pointed to a section that
  doesn't exist.

## [0.4.0] - 2026-11-04

The first version to use without being part of the project: a UI manual with screenshots, the landing on GitHub
Pages, a Godot demo and the documentation reviewed by an agent that followed it with no context. The Docker image is
at `ghcr.io/facundoalmon/assetcrisol:0.4.0`.

### Added
- **`crisol ui` manual** ([docs/ui.en.md](docs/ui.en.md), [es](docs/ui.md)): a character end to end, seeing the
  result, what to do when something goes wrong, settings, other asset types, motions, export and licenses, with
  screenshots in Spanish and English. `tests/capturas_ui.py` redoes them (Playwright on the installed Chrome).

- Landing on GitHub Pages (https://facundoalmon.github.io/AssetCrisol/, `docs/index.html`): what it does, Cris step
  by step (`vitrina.py` builds `proceso_1..5.jpg`), what you can make, the Godot demo, the three ways to use it (the
  UI with a video of a walkthrough, an agent over MCP with a sample conversation and the CLI with `--json` and its
  codes), requirements, installation and licenses, in Spanish and English.

- **Godot demo** (`demo/`): Cris walks around her isometric workshop among her props, with the floor and walls of the
  `taller` theme; `demo/preparar.sh` installs the examples with `godot --instalar`.

### Fixed
- `crisol ui`: number fields (height, seeds, a clip's duration and trim) were rebuilt halfway through typing and
  "1.65" ended up 651.
- `crisol ui`, Export > *Source files*: includes the reference image named in the json (`base_<seed>.png`), not just
  a `referencia.png`.
- `crisol ui`: while the image is still to be chosen, Result no longer says "Run the first step"; "Look at this
  before moving on" does not repeat the candidates from *Your call* and shows wide sheets (views) full width.
- README: broken internal anchors, the repo structure, numpy for `tema`, `anclas` and `guia` in the examples' batch,
  `tema.colores: false` and Godot 4.4 or newer.

## [0.3.0-alpha.1] - 2026-11-04

Models for 3D games (LODs, Mixamo bones, baked materials), quadrupeds, the close-up review and clearer Motions in
`crisol ui`. The Docker image is at `ghcr.io/facundoalmon/assetcrisol:0.3.0-alpha.1`.

### Added
- **Models for real time**: `blender` also leaves in `trabajo/tiempo_real/` the reduced mesh (collapse Decimate, which
  keeps UVs and weights) at 20 k, 10 k and 5 k triangles for characters (with the rig and the animations) and at
  10 k, 5 k and 2 k for props, with the texture at 2048 px: `<n>.glb` (only LOD0, for Godot, which builds its own
  LODs) and `<n>_lods.glb` (one skeleton with the meshes `<n>_LOD0..2`, for Unity and Unreal), plus `lods.json`. It
  is adjusted with the json's `tiempo_real` block (`false` turns it off). In `crisol ui`, Result > 3D game (one LOD at
  a time, in wireframe if asked), Settings > 3D game and Export > 3D game. Humanoid bones come out with Mixamo names
  (Unity Humanoid, Unreal, Godot's automatic mapping) or, with `tiempo_real.huesos: "godot"`, those of
  `SkeletonProfileHumanoid`; without the IK helper bones. Baked materials (Cycles on CPU): a normal map per LOD with
  the relief of the whole mesh, ORM with the style's roughness and metal, emission and, with `tiempo_real.mapas`
  `"ao"`, ambient occlusion. `"tiempo_real": false` in `config.json` turns it off for every asset (~20-25 MB and
  ~10 s less per asset in `blender`).
- **Close-up review** (`revisar` step): `trabajo/revision_cerca.png` with elbows, shoulders, knees, hips and face up
  close in the poses that bend them the most, from the front and the side, textured and with the inside showing in
  magenta (clothes clipping through, plasticine elbows, texture seams); for quadrupeds, legs and face. In `crisol ui`,
  next to the review sheet.
- **Quadrupeds** (`crisol nuevo <n> --receta cuadrupedo`): dogs, cats, horses... with their own skeleton
  (`modelo.esqueleto: "cuadrupedo"`: four legs with IK, neck, head and tail), joints estimated from the mesh (no
  DWPose; the animal turns on its own to face forward) and 8 procedural animations (idle, step, jump, breathe,
  gallop, bite, hurt and die) with the humanoid's names and frames. The image comes out three-quarter and from the
  side; the mesh, with TRELLIS.2 + UltraTex. `crisol ui`'s joint editor understands them.
- `prompt` block in an asset's json (`render_personaje`/`render_objeto`, `tema`, `paleta`, `extra`): overrides those
  parts of the style's prompt for that asset only (`""` removes it). In `crisol ui`, Settings > *Style prompt*, with
  the resulting prompt.

### Changed
- `crisol ui`, **Motions**: the steps in plain sight (generate, look and trim, library, redo), the variants grouped by
  generation with the animated skeleton (also old candidates without a skeleton sheet) and trimming by marking an
  instant; each clip says which characters use it. It is in the phone's bar.
- `crisol ui`, **Result > Animation**: the animated side sheet, one animation at a time (before, the gif with all of
  them together and unreadable names). **Settings > Animations**: the method can only be chosen where there is a
  Kimodo clip (before, the «kimodo» button was disabled with no explanation) and the iso animations all come checked.
- The example `caja` was redone with TRELLIS.2 (before it was from Hunyuan3D-2, the old engine).
- The sprite sheet only has the animations that were rendered (the ones present keep their order and, with idle,
  walk and jump, indices 0-12).
- The `tema` of `moderno`, `moderno_juguete` and `semirealista` no longer says "casual clothes, ... denim": characters
  almost always came out in jeans. `medieval` and `futurista` name the world's materials but not the clothes (no
  "armor panels"). Assets already made change only when `imagen` is redone.
- The vehicles' back view (`vistas`) no longer asks for a spoiler.

## [0.2.0-alpha.1] - 2026-10-29

The UI in the browser (`crisol ui`), with the joint editor and the animated character in 3D, and `crisol
deshacer`/`crisol renombrar`. The Docker image is at `ghcr.io/facundoalmon/assetcrisol:0.2.0-alpha.1`.

### Added
- **Animated 3D** in `crisol ui`: the character with its rig in the 3D viewer, with the chosen animation in step with
  the sheets. `blender` exports `trabajo/animado.glb` (mesh + rig + one animation per action, baked IK) and
  `animado.json` (the time of each sprite frame); the `.glb` also comes out in Export > 3D model. A bar to go to a
  frame.
- `crisol ui`'s 3D viewers: on the phone two fingers zoom and pan the camera (before they rotated), a double tap or
  double click focuses on the touched point, and full screen (on the iPhone, over the whole page).
- **Joint editor** in `crisol ui` (Result > Guide > Edit joints): drag the skeleton's points over the front and side
  renders (or move them with the arrow keys), with undo. Saves `modelo.articulaciones` (the previous ones in
  `_articulaciones_previas`), redraws `guia.png` without Blender and marks the step as done by hand, so Rig and
  animations is left to redo.
- `crisol deshacer <n> --paso <p> [--ver]`: deletes what a step generated (with `--ver`, only lists it), without
  touching the json or the choices; `ultratex` goes back to the engine's mesh and `articulaciones` to the previous
  ones. `crisol renombrar <n> --nuevo <m>`: the folder, `godot/<tipo>/<n>/` (files, `res://` paths and names in scenes
  and metas; the `.import` files are deleted) and the `.blend`. Both refuse if a step of that asset is running. In
  `crisol ui`: **Undo** next to each step's status (with the list of what it deletes before confirming) and the pencil
  next to the name.
- **UI in the browser** (`crisol ui`, local at `127.0.0.1:8190`, no new dependencies): asset library, create with a
  reference or a description, the chain of steps with run/redo, the candidates to choose from (and to change a
  choice), result viewer with the iso player by direction, common settings without json (and the full json as
  advanced mode), a queue of steps one at a time with estimated time, live log and cancel, Kimodo motions and the
  installation check. 3D viewer for the `.glb` (vendored three.js) in the result and to compare the mesh candidates
  side by side. In Spanish and English, light and dark theme, also on the phone (README > Start here > In the
  browser). `tests/ui.py` tests it without a GPU.
- **Mesh candidates** editor in the UI (Settings > Mesh): engine, seed and resolution of each one (also the main one),
  UltraTex repaints `desde` another one, which ones are already generated and **Redo** one (deletes its
  `trabajo/malla_<c>/` and puts 3D mesh in the queue).
- `crisol ui --host 0.0.0.0`: the UI from another PC or the phone on the same network, with a token: on startup it
  prints `http://<ip>:<puerto>/?token=...` (random on each startup, or fixed with `--token` / `CRISOL_UI_TOKEN`).
  Opening that URL sets a cookie (HttpOnly, SameSite=Strict) and the URL is left without the token; without it, the
  page asks for the token and the API, the events, the thumbnails and the files return 401. From the same PC
  (127.0.0.1) it is not needed.
- The logs have the time at the start of each line (`14:03:27 ...`): those of the steps the UI launches,
  `trabajo/malla/trellis2.log` and `trabajo/blender_<modo>.log` (progress bars, on each update; in Blender, stdout
  and stderr are interleaved in the order they came out). `comfyui.log` still has no time.
- `crisol ui`: in *Your call* the mesh candidates are cards, one per candidate, with its render (all in the same
  view, chosen at the top; for vehicles, the card and the `blender` views, cropped to the center), how it is made
  (engine, seed, resolution, UltraTex), whether it is already generated, **View in 3D** inside the card and **Choose
  this one**. Older meshes, without their own views, show the sheet until **Compare meshes** is run (which no longer
  shows up for vehicles). `crisol comparar` saves each view of each candidate in `trabajo/comparar/<c>/<vista>.png`.
- `crisol clip`: own motion library in `<datos_dir>/movimientos/` (`biblioteca.json` + `<anim>.npz`, on top of the
  repo's, which is not touched). Moves a candidate from `crisol movimiento` (`--candidato <anim>_s<seed>_<i>`),
  changes the window (`--desde`/`--hasta`) or whether it is the default method (`--recomendado si|no`), also on a
  repo clip, and `--quitar` goes back to the repo's. In `crisol ui` > Motions: each sample's row of skeletons, moving
  it to the library, choosing whether it is the default method, removing it and using it on a character, without json.
- **Recipes per type**: `crisol nuevo <n> --receta humanoide|chibi|robot|juguete|objeto|vegetacion|vehiculo|escenario`
  builds the json with what works for each type (`plantilla/recetas/`); `--descripcion` fills in `imagen.descripcion`
  without editing the json. `--objeto`, `--vehiculo` and `--escenario` remain as shortcuts.
- **MCP server** (`crisol mcp`, over stdio, with `uv`): `recetas`, `crear`, `estado`, `correr`/`esperar`, `ver`,
  `elegir`, `ajustar` and `doctor`, with the images to show to the person (README > For AI agents).
- `instalar.sh --kimodo`: Kimodo for `crisol movimiento` (~19 GB, on CPU, no Hugging Face token).
- `crisol doctor` checks `uv` (optional, for `crisol mcp`).
- `CONTRIBUTING.md`, issue templates (bug with `crisol doctor --json`, proposal) and this CHANGELOG.

### Changed
- `crisol ui`: **Export** in the Files and logs tab: groups of files to check (with how many there are and how much
  they weigh) and a zip with what is checked (`GET /api/assets/<n>/zip?grupos=...`). The asset routes only accept
  valid names (no `..`). On the phone, the tab no longer goes off screen with long log names.
- `crisol ui`, Settings > Sprites: the size of the sprites without json (besides the on-screen height, the sheet's
  quality, the tile and the iso's quality; for props, also the scale and the quality of the side view), with what
  comes out in the game and what is rendered in view while it changes.
- `crisol ui`: the steps are numbered and have their short help in plain sight (before, only on mouse hover); the
  viewer's tabs carry the number of the step that left each result, in that order. The queue history can be cleared
  (all of it or what is checked, with their logs). On the phone, the steps (with how many are done and which one is
  next), the settings groups and the history collapse. **More**, next to each step, opens a longer help: what it
  does, what to look at, what to try if it goes wrong and its README section (`web/i18n/ayuda_{es,en}.mjs`).
- `crisol ui` warns when its code changed on disk (for example, after a `git pull`) and it needs a restart: the new
  page against the old server asked for routes that didn't exist (clearing the history gave an error with just
  "historial"). A 400 for something that doesn't exist now says "no existe: ...".
- `plantilla/vehiculo.json` moved to `plantilla/recetas/vehiculo.json`.
- `instalar.sh` tested clean with the full level (44 min, ~138 GB).
- Pixal3D times for props (README): the `pixal3d` candidate at 1536 takes 1-8 min depending on the volume.

### Fixed
- `crisol ui`: the iso player, in animations without a loop (punch, kick, jump...), after the first pass kept
  jumping between frames 0 and 1.
- `crisol ui`: "Look at this before moving on" kept showing up after choosing (the image, the mesh or the textures
  the step asked to look at).
- The joints came out wrong the first time and worked "after recalculating": the first were the ones estimated by
  slices (without `modelo.articulaciones`), and the second, DWPose (`crisol articulaciones`), which was not in the
  chain (in `crisol ui`, a separate button). Now `articulaciones` is a step in the characters' chain, before `guia`
  and `blender` (`crisol todo` runs it if there are no joints); it records the result in
  `trabajo/guia/articulaciones.json` and `crisol estado` says if DWPose couldn't. `blender` becomes stale if the
  joints are newer.
- With `--json` (the steps the UI launches) the step's messages and the output of its python subprocesses stayed in
  a buffer and the log showed up only at the end (seen in `imagen`): now they are written right away.
- Changing `malla.elegida` and redoing what follows used the previous mesh: `trabajo/malla` remains the copied
  candidate until `malla` is run again (which copies, doesn't regenerate), and `crisol estado` considered it done.
  Now it marks `malla` as stale if `trabajo/malla` is not the chosen one (recorded in `trabajo/malla/candidato.txt`),
  and the copy carries the current date, so `blender` and what follows become stale.
- Canceling a step in `crisol ui` (or Ctrl+C in the terminal) left its job in ComfyUI's queue, generating with the
  step already dead and blocking the next one. Now, when cutting, the step that reserved the GPU removes its pending
  jobs from ComfyUI's queue and interrupts the running one (`gpu.vaciar_comfyui`).
- `crisol ui`: the estimated time for `imagen`, `malla`, `iso` and `texturas` was the median of previous runs,
  without looking at how much work they had (Z-Image with 1 seed versus Qwen with 3; a mesh with 3 candidates versus
  one that only copies). Now it is measured per unit (seed, candidate still to generate, animation, texture) and per
  engine, and multiplied by those of the new job (`servidor.carga`). Until there are measurements like that, the
  previous median is used.
- `crisol ui`, Settings: when typing the seeds, Save stayed grayed out until leaving the field.
- `crisol ui`: when reopening it with a step that kept running, it was left "interrupted" and the next one in the
  queue started on top of it; now it waits for it. On the phone, swiping vertically over the 3D viewer scrolls the
  page (rotating is sideways). When comparing meshes in 3D, "Choose this one" showed up twice.
- The mesh candidates sheet (`trabajo/candidatos.png`, and `revision.png` for vehicles) marked "(elegida)" on the
  last row even when the chosen one was another; now it marks only the one in `malla.elegida`.
- `crisol metodo` (and Settings > Animations) offers kimodo also for clips without `_nota`.
- `instalar.sh` accepted a Hugging Face session with an expired or invalid token; now it asks for login.
- With `comfyui_url` on a port other than 8188, the image with a reference, the views, Pixal3D and the textures with
  FLUX.2 looked for ComfyUI on 8188 (`comfy run` without `--host`/`--port`).

## [0.1.0-alpha.1] - 2026-10-28

First public version: the complete engine, the installation (native and Docker) and the CLI for agents. The Docker
image is at `ghcr.io/facundoalmon/assetcrisol:0.1.0-alpha.1`.

### Added
- Pipeline image → mesh → rig and animations → sprites and iso → Godot, for characters, props, vehicles and scenery
  kits. Image with Qwen Image Edit (with a reference) or Z-Image Turbo (without a reference; FLUX.2 Dev optional);
  mesh with Pixal3D (4 views) or TRELLIS.2, repainted with UltraTex.
- Versioned examples: Cris (the protagonist), her props, her pickup truck, a box and two scenery sets (forest and
  workshop).
- `instalar.sh` (minimum and full levels, `--flux2`, `--plan`) and Docker image (`docker/publicar.sh`).
- `crisol doctor`, `crisol estado`, `--json` in every step, exit codes, GPU queue and clear errors (code 6 if
  something from the installation is missing, 5 if a previous step is missing).
- License notices in each asset's meta and `docs/licencias.md`.
- Sheets with an Aseprite-style `.json` for other engines; `render.emisivo`; showcase of the examples.
- `tests/humo.py`: smoke test without generation (~3 min).

[Unreleased]: https://github.com/facundoAlmon/AssetCrisol/compare/v0.5.1...main
[0.5.1]: https://github.com/facundoAlmon/AssetCrisol/releases/tag/v0.5.1
[0.5.0]: https://github.com/facundoAlmon/AssetCrisol/releases/tag/v0.5.0
[0.4.0]: https://github.com/facundoAlmon/AssetCrisol/releases/tag/v0.4.0
[0.3.0-alpha.1]: https://github.com/facundoAlmon/AssetCrisol/releases/tag/v0.3.0-alpha.1
[0.2.0-alpha.1]: https://github.com/facundoAlmon/AssetCrisol/releases/tag/v0.2.0-alpha.1
[0.1.0-alpha.1]: https://github.com/facundoAlmon/AssetCrisol/releases/tag/v0.1.0-alpha.1
