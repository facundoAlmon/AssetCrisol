# Roadmap

[Español](ROADMAP.md)

AssetCrisol is in development (0.x): the engine works and has been tested with dozens of characters and props, and
0.4.0 (2026-11-04) is the first version meant for anyone to install and use. This page tracks what is done and what is
left.

**Goal:** that anyone with Linux + a 16 GB NVIDIA card can generate visual assets for 2D, 2.5D and 3D games (animated
characters, props, vehicles, scenery) end to end, from an image or a description.
Two kinds of user, both first-class:
- **a person with basic design knowledge**, from a UI, without touching the terminal or json;
- **an AI agent** (Claude Code or another) driven by someone with no technical knowledge: the agent installs, runs the
  steps and shows the person what they have to decide.

## Principles
- **Everything local and open source** in the code (GPL-3.0). The models it uses have their own licenses: some do
  not allow commercial use; the default recipe puts quality first and **warns** when an asset comes from a
  non-commercial model (see [licenses](docs/licenses.md)).
- **The person decides**: image, mesh candidates, textures. Neither the UI nor an agent chooses for them.
- **One generation at a time on the GPU** (with 16 GB, two at once run out of memory or take 20 times longer).
- Code, comments and CLI in Spanish; README, landing and docs in Spanish and English.
- Supported platform: Linux + NVIDIA 16 GB+. Others: no support for now, PRs welcome.
- No telemetry. Semantic versioning + CHANGELOG.

**Order of work:** foundation → installation → CLI for agents → UI → 3D output and other engines → docs, landing and
launch (0.4.0). What comes next: closing what is pending from phase 7 (outreach, video with an agent, installation
from scratch) and the engine improvements.

## 1. Repo foundation
- [x] GPL-3.0 license (consistent with Blender: scripts that import `bpy` are considered GPL).
- [x] Engine published, without the legacy code from old engines (Hunyuan3D-2 and its texture touch-ups).
- [x] `config.ejemplo.json` + local `config.json` (or `ASSETCRISOL_CONFIG`); `datos_dir`: where
      `personajes/`, `objetos/`, `escenarios/` and `movimientos/candidatos/` live.
- [x] Comments, styles and templates without third-party character names or brands; base style `animacion3d`.
- [x] README (es/en), CLAUDE.md and AGENTS.md for the public repo.
- [x] `crisol` command (`crisol todo cris`) as the entry point to `pipeline.py`.
- [x] Versioned examples: Cris, her props, a box and two scenery sets (forest, workshop), tested with `tests/humo.py`.
- [x] Redo the example box with TRELLIS.2 (Z-Image seed 777, candidate trellis2, `modelo.alinear`).
- [x] Demo gif for the README's front page (`ejemplos/personajes/cris/demo_acciones.gif`; also `demo_paseo` and
      `demo_direcciones`).
- [x] Forest floor texture with a commercially licensed model (Z-Image Turbo).

## Cris, the protagonist
The young smith of the crucible: the example in the docs and tests, the logo and the protagonist of the landing page.
Chosen so as not to complicate the pipeline: a humanoid with normal proportions, fitted clothes (coveralls, gloves,
boots, goggles pushed up), short hair, arms apart, symmetrical. With each version she debuts what is new.
- [x] Character: Z-Image (no reference) → Qwen (cleanup) → views → Pixal3D 4 views + UltraTex (seed 2) → rig →
      review (back faces 0.2 %). In `ejemplos/personajes/cris`.
- [x] Props: crucible, anvil, hammer, smelting furnace, toolbox. In `ejemplos/objetos/`.
- [x] The logo's crucible: the molten metal does not glow (no engine paints it incandescent): `render.emisivo` in
      Blender (mask by the texture's color). Left, if needed: a halo (compositor glare).
- [x] Vehicle: Cris's pickup truck (vehicle recipe). In `ejemplos/objetos/camioneta`.
- [x] Scenery: the workshop (stone floor, path and brick wall; Z-Image Turbo). In `ejemplos/escenarios/taller`.

## 2. Requirements and installation (humans and agents)
- [x] Explicit requirements (README > Detailed requirements): GPU, driver/CUDA, RAM, disk per level, time of each step
      on the reference card. Left: testing other distributions.
- [x] **Docker image** (`Dockerfile`, `docs/docker.en.md`): instalar.sh in the build, no models (a volume filled by
      `docker run ... modelos`), runs as the owner of `/datos`. Tested: Blender, TRELLIS.2 + UltraTex (EGL).
- [x] Published on GHCR (`ghcr.io/facundoalmon/assetcrisol`, public): `0.1.0-alpha.1` + `latest`, with
      `docker/publicar.sh` (built here: 23 GB don't fit in GitHub's free runners).
- [x] Native `instalar.sh`: external repos at pinned commits, venvs with `uv`, TRELLIS.2 extensions compiled for the
      GPU, models with `hf download`; recognizes what is already installed and can be re-run. Tested clean with the
      full level (2026-10-28, 44 min): image with Z-Image and with Qwen, mesh with TRELLIS.2 + UltraTex + Pixal3D,
      Blender and sprites.
- [x] Levels (`--nivel`): **minimum** ComfyUI (Qwen Image Edit, Z-Image Turbo) + TRELLIS.2 + Blender; **full**
      + Pixal3D, UltraTex (FLUX.2 Klein), DWPose and scenery; `--flux2` adds FLUX.2 Dev.
- [x] Kimodo in `instalar.sh` (`--kimodo`; the text encoder comes from NousResearch's Llama 3 mirror, no token).
- [x] Gated models (DINOv3, FLUX.2 Klein): `instalar.sh` asks for the token and says which one still needs to be
      accepted.
- [x] `crisol doctor`: paths, versions, VRAM, ComfyUI nodes and models; what is missing, how to fix it and which steps
      end up disabled. Readable and `--json`.
- [x] `docs/licencias.md` (and `docs/licenses.md`): component → license → which step uses it → whether it allows
      commercial use.

## 3. CLI for agents
- [x] `--json` in every step (generated files, what to look at, state afterwards), exit codes (3 GPU busy, 4 choice
      pending, 5 step missing), no interactive questions.
- [x] `crisol estado [<n>]`: which steps are done, which became stale and what is left to decide.
- [x] GPU queue inside the pipeline: before generating it checks other `crisol` processes, ComfyUI and the GPU, and
      waits (or exits with `--sin-esperar`).
- [x] Recipes per asset type (`crisol nuevo --receta`: humanoid, chibi, robot, toy, prop, vegetation, vehicle,
      scenery) that build the json on their own; `--descripcion` without editing the json.
- [x] License notices in each asset's meta (which models made it, whether it is fit for sale).
- [x] MCP server (`crisol mcp`) with the high-level operations (recipes, create, status, run/wait, view, choose,
      adjust), which returns the images so they can be shown to the person.

## 4. UI
- [x] Local web served by the pipeline itself (`crisol ui`: opens in the browser; no accounts or cloud), on top of the
      CLI.
- [x] Guided flow: reference or description → type and style → gallery of candidates to choose from → result viewer
      (gif, iso by direction, portrait, review sheet). Export = the `godot` step (without `--instalar`).
- [x] Job queue with progress and estimated time (durations measured on the PC); logs one click away.
- [x] Asset library (thumbnails, status, redo a step or in batch).
- [x] Common settings without json (seed, style, height, animations and their method); the json stays as advanced
      mode.
- [x] 3D viewer for the `.glb` (three.js): the result and the mesh candidates side by side.
- [x] Mesh candidates from the UI (engine, seed, resolution, UltraTex repaints; redo one).
- [x] `crisol ui --host 0.0.0.0` (the local network); the queue picks up the step that kept running with the UI
      closed.
- [x] Token for `--host 0.0.0.0` (cookie after opening the URL with `?token=`; from 127.0.0.1, no token).
- [x] Time in the step logs (`trellis2.log`, `blender_<modo>.log`; not `comfyui.log`: ComfyUI stays alive).
- [x] Mesh candidates as cards with an image (one view per candidate, saved by `comparar`).
- [x] Move a Kimodo clip to the motion library from the UI (`crisol clip`, own library in
      `<datos_dir>/movimientos/`).

Bugs seen while testing the UI (2026-10-28):
- [x] Canceling a job that used ComfyUI did not free the (ComfyUI) queue.
- [x] Prop: changing the chosen mesh and redoing `sprites` does not use the new mesh.
- [x] The log of the running step shows nothing until it finishes (seen in `imagen`).
- [x] The mesh candidates sheet always says "trellis (elegida)", even when the chosen one is another.
- [x] Settings: after changing the image seed, the save button stays grayed out.
- [x] The queue's estimated times are nowhere near how long the steps take.
- [x] "Look at this before moving on" shows up even after choosing (`Mirar` in `asset.mjs` shows the last thing a step
      asked to look at for an hour, without checking whether anything is left to decide).

Requested improvements (2026-10-28):
- [x] On the phone, collapsible sections (today you have to scroll a lot).
- [x] Numbered steps and results (same number for the step and its result) and the result tabs in that order.
- [x] What each step does, in plain sight (short help next to the step).
- [x] Undo a step: deletes what it generated.
- [x] Joint editor (move them on `guia.png`).
- [x] Joints: they almost always come out wrong and work after recalculating; recalculate on its own in the step (see
      why the first one fails).
- [x] Rename an asset.
- [x] Export: choose which files and download them in a zip.
- [x] Choose the sprites' resolution.
- [x] Clear the queue history (all of it or the selection).
- [x] Recipe for quadrupeds (dog, cat, horse, cow...): its own skeleton (`cuadrupedo.py`), joints estimated from the
      mesh and 8 procedural animations.

Review of animations and motions (2026-11-04):
- [x] Motions was hard to understand: steps in plain sight, animated skeleton per variant (also for candidates without
      a PNG sheet), trimming by marking an instant, which characters use each clip; it was missing from the phone's
      bar.
- [x] Settings > Animations: the «kimodo» button disabled with no explanation on animations without a clip.
- [x] Result > Animation: the gif with all 15 animations together and unreadable names → the animated sheet, one at a
      time.

Bugs seen while putting together the UI manual (2026-11-04):
- [x] Number fields (height, seeds, a clip's duration and trim) rebuilt the text halfway through typing: "1.65" ended
      up 651. Now they keep the text while typing (`EntradaNumero` in `comunes.mjs`).
- [x] With the image candidates in view, Result said "Run the first step".
- [x] "Look at this before moving on" repeated the candidates from *Your call* as thumbnails, and wide
      sheets (views) became unreadable in a 120 px square.
- [x] Choosing a mesh candidate left 3D mesh "Outdated" and the button said *Next: 3D mesh*: it looked like it would
      generate again (minutes) when it only copies the chosen one. Now `operaciones.elegir` copies it when choosing.
- [x] Weight zones from the UI: draw the `modelo.pesos_zonas` boxes on the guide (today only the json). The
      manual's explorer needed it (hands touching the trouser pockets).
- [x] Each step's status uses the terminal's language ("imagen.elegida = 777 no existe, pero la malla ya está",
      "sin trabajo/imagen/vistas.png"): put it in words for someone who doesn't know the json (the examples show it).
      In English, that detail and the style descriptions (in New) come out in Spanish. The examples say "4
      candidata(s) en trabajo/imagen/candidatos.png" even though that file is not included.

Motions, second round (2026-11-04):
- [x] List/detail per animation (in the sheet's order): in the detail, what is current (procedural and library clip),
      generate with that animation already chosen, its candidates and the characters that use it. Today you have to
      scroll a lot and the animations get mixed up.
- [x] Preview of the procedural ones: skeleton of the base rig per animation (Blender once → versioned json, same
      format as `metodos.esqueleto`) to compare them with the Kimodo clips. Editing them from the UI, no: they are
      code (`anim.py`); for another motion, Kimodo.
- [x] Delete Kimodo candidates (one variant or the whole generation: `.npz` + skeleton sheet), with confirmation.
      Today only library clips can be removed and the candidates pile up. No risk for the characters: `crisol clip`
      copies the `.npz` to the library. Also in the CLI (`crisol movimiento --borrar <anim>_s<seed>[_<i>]`).

Image (2026-11-04):
- [x] Correct a candidate image: a text request ("more heavyset", "green eyes", "a spot on the back") → Qwen Edit on
      that image, with the prompt "Keep this exact image… Only make these changes…" built automatically. The
      corrections are new candidates (`edit_<k>`, they can be chained, they are chosen by name with `imagen.elegida`)
      that record which image they came from and the request; they don't overwrite the originals or touch
      `descripcion`/`referencia`. Also in the CLI and the MCP (`crisol corregir <n> --desde <seed|edit_k> --pedido
      "..."`). Replaces the README's manual recipe (`base_<seed>.png` + an editing `imagen.prompt`).

Library (2026-11-05):
- [x] Delete an asset: to a trash (`<datos_dir>/.papelera/<tipo>/<n>_<fecha>/`), with Restore and Empty in the UI;
      confirmation with how much space it takes. Not if it has steps in the queue; what is installed in a game is not
      touched. CLI `crisol borrar <n> [--ver]` (in `deshacer.py`, next to rename); not in the MCP.

Result (2026-11-05):
- [x] Portrait editor in Result > Portrait: image/model source and a 4:5 frame that can be dragged and enlarged or
      shrunk over the whole source, with a preview of the crop. Saves `retrato.caja` (fractions of the source, one per
      source; Automatic deletes it). Image: a direct crop of `sin_fondo.png`, without Blender; model: the box goes to
      the camera and the portrait is redone (seconds). Warns if the crop gets enlarged (blurry) and if the image box
      became stale because the chosen image changed (`estado`). Same pattern as the joint editor.

## 5. 3D output and other engines
- [x] Character as a GLB with rig and animations (the same as the sprites): `trabajo/animado.glb`, also in `crisol
      ui`'s 3D viewer.
- [x] Polygons for real time + LODs, keeping UVs and weights: `trabajo/tiempo_real/<n>.glb` (LOD0, for Godot) and
      `<n>_lods.glb` (one skeleton with `<n>_LOD0..2`; characters 20/10/5 k triangles with rig and animations, props
      10/5/2 k; 2048 texture). Left: vehicles (separate parts) and texture seams in the lowest LOD.
- [x] Close-up review: what does not show in a sprite (elbows, clothes clipping through, texture seams):
      `trabajo/revision_cerca.png` from the `revisar` step.
- [x] Compatible skeleton in `tiempo_real/`: Mixamo names (Unity Humanoid, Unreal, Godot's automatic mapping) or
      `SkeletonProfileHumanoid` ones (`tiempo_real.huesos`), without the IK helper bones (no fingers or face). Left:
      testing it inside Unity and Unreal (they are not on this PC).
- [x] Complete materials in `tiempo_real/`: normals baked from the whole mesh to each LOD, ORM (roughness, metal and,
      with `"ao"`, occlusion) and emission, from what the style builds with nodes (`tiempo_real.mapas`).
- [x] Sprites for other engines: sheet + Aseprite/TexturePacker-style json (Unity, Phaser, Defold...).

## 6. Robustness
- [x] Smoke test without generation (`tests/humo.py`): `blender` → `sprites` → `iso` → `revisar` → `godot` for Cris,
      the box, `tema` for the forest and the workshop, and it instantiates the scenes in an empty Godot project
      (~3 min).
- [x] Clear errors when a tool or a model is missing, instead of a traceback.
- [x] Settings according to the detected VRAM: the mesh resolution (`gpu.resolucion_malla`, `vram_gb`). Left: testing
      it on a 12 GB card.

## 7. Documentation, landing and launch
- [x] Showcase of the examples (`docs/vitrina/`, images with `herramientas/4_sprites/vitrina.py`), for the landing.
- [x] Landing on GitHub Pages: what it does, before/after gallery, requirements, "start here" for people and agents.
      https://facundoalmon.github.io/AssetCrisol/ (`docs/index.html`, bilingual; Pages from `main` `/docs`).
- [x] `crisol ui` manual (`docs/ui.md`, `docs/ui.en.md`) with screenshots that are redone with `tests/capturas_ui.py`
      (Playwright on the installed Chrome; es/en, light/dark, phone).
- [ ] Bilingual docs: installation, first asset, recipes per type, `personaje.json` and styles reference, known
      issues, license questions. Today everything is in the README (es/en), the UI manual and `docs/licencias.md`;
      left to decide whether it moves to separate pages (on the site) or stays like this.
- [x] Godot demo: `demo/` (Cris walking around the iso workshop among her props; `preparar.sh` installs the examples).
- [x] Short video of the UI (`docs/vitrina/img/ui_recorrido.mp4`, on the landing): recorded with Chrome's screencast.
- [ ] Short video with an agent (Claude Code choosing together with the person): recorded after the launch; the
      landing marks it as pending in the MCP section.
- [ ] Clean test: install from scratch (Docker and native) following only the docs, once a person and once an agent
      with no context. The first part done with an agent (2026-11-04, on this installation: plan, doctor, examples,
      demo, manual): 13 doc findings, fixed except these:
  - [x] `instalar.sh --plan` with everything installed warns that the destination has no room for ~135 GB and that it
        will fill in paths in config.json, even though it will not install or change anything; it does not list the
        DWPose or rembg models.
  - [ ] The real installation from scratch is still missing (Docker and native, on another PC or an empty disk).
- [x] CONTRIBUTING, issue templates (with `crisol doctor --json`), CHANGELOG. Issues in Spanish or English.
- [x] First version for real use: `v0.4.0` (2026-11-04; the earlier ones were alphas), with its Docker image.
- [ ] Launch post (es/en) and outreach (Reddit, Show HN, itch.io, gamedev communities, ComfyUI and Godot Discords);
      after that, a devlog per version. The drafts are written (outside the repo); left: publishing them.

## Engine improvements (in parallel)
- [x] UltraTex with the side views (`malla.ultratex.costados`, optional).
- [x] Crop with margin before TRELLIS.2 (`malla.margen`, optional).
- [x] Image without reference with Z-Image Turbo (seconds, Apache-2.0) + Qwen to clean it up.
- [ ] Kimodo: decide whether `correr` becomes recommended. Candidates for breathe, hurt, roll and throw done
      (2026-11-13): picked `rodar_s1_1`, `lanzar_s1_0` and `herido_s1_2` (datos_dir library, not recommended); breathe
      stays procedural (the clips barely move). Still to decide whether they go into the repo library.
- [ ] Kimodo, translation: wrist on punches, arms closing on wide torsos, adapting to chibis.
- [ ] Joints for dolls/toys (DWPose doesn't detect them): Qwen views or Make-It-Animatable v2.
- [ ] Separate the structure seed from the shape seed in TRELLIS.2 too.
- [x] Props' `pixal3d` candidate at 1024 instead of 1536 (2026-11-04, toolbox, hammer and anvil: Pixal3D 100/60/80 s
      versus 180/70/120 s, similar quality; the flaws of one sample go away with another seed). Not tested on the
      chest.
- [ ] Weights with SkinTokens/Puppeteer, only if the current options stop being enough.
- [x] Knee always a little ahead of the hip-ankle line (with DWPose on straight legs the IK bent it backwards when
      crouching).
- [x] UltraTex candidates: the face (cross-eyes, eyeliner) changes a lot with `malla.ultratex.seed`; generate 2-3
      seeds and build a sheet of close-up faces to choose from, like the mesh candidates.
- [x] Painted highlights: UltraTex bakes the lights of its views into the texture (clothes that look polished). They
      are removed from the texture (`malla.ultratex.sacar_luz`: shading by surface normal + clipped highlights) and the
      render is matte (`render.rugosidad_ultratex` 0.95). Tested on Cris (2026-11-13); removing the light from the
      image with Qwen before UltraTex was ruled out (it removes little and changes the face). For models already
      painted: `crisol luz` (also in the UI and the MCP).
- [x] Light streaks on clothes where UltraTex joins two views with different lighting (Cris's thighs when waving and
      punching): almost gone with UltraTex Modular (2026-12-25), now the default in the `humanoide` recipe. The gray
      streak on the forearm came from `sacar_luz` (it took the highlight for the gray of the cuff): fixed. With the
      usual UltraTex (chibis and the rest) the streaks on clothes remain.
- [ ] UltraTex Modular: thin line on the back of the arm where two cameras meet (it is in the raw texture, not from
      `sacar_luz`).
- [ ] Clothes: layers that clip through each other at the sides (a T-shirt under a vest), the opening of wide trousers
      when lifting the leg and rigid plates that cross each other in punches (robots).
- [x] New animation: wave (hand up, facing front), procedural, at the end of the sheet. Kimodo clip chosen
      (`saludar_s1_2`, in datos_dir's library, 2026-11-05); left to decide whether it moves to the repo's library.
- [x] Vehicles that are not cars: the `vistas` prompts and the back view say "toy car" (tail lights, spoiler) and Qwen
      turns a wagon into a car; build them from the prop's description.
- [ ] Hands: always open (the rig has no fingers); evaluate a fist by shape or simple finger bones.
- [x] Doubtful options (2026-12-10). **Decided without you (to review):** characters' `modelo.simetria`, removed (no
      asset used it; it mirrored mesh and UVs and broke one-sided details; the vehicles' one stays);
      `render.oscuro_brillante` stays and is documented for making visors and glasses shine on matte UltraTex assets
      (no style or asset uses it yet: not tested on an UltraTex one).

## New models to evaluate (PixelArtistry repos, 2026-12-08)
None of them generates from scratch: Hi3D and Direct3D-V3 refine the engine's mesh (geometry only, 8-12 M faces at
1536) and UltraTex repaints it as today. They would fit as an optional `malla.refinar` sub-step (`motor`,
`resolucion`) between the engine and `ultratex`, with welding + Decimate before Blender.
- [x] Update ComfyUI to the latest version (Hi3D needs ≥ 0.42; it was on 0.35): v0.47.5 in `instalar.sh`'s
      `COMFYUI_COMMIT` (2026-12-08). The Docker image includes it since 0.5.0.
- [x] Full test of the generator after updating ComfyUI (2026-12-08, temporary data with the examples): `imagen` (Qwen
      Edit on Cris, Z-Image on the crate), `corregir`, `vistas`, `malla` with Pixal3D and with TRELLIS.2 (with the
      `ultratex` and `pixal3d` candidates), `ultratex`, `articulaciones`, `blender` → `godot`, `texturas`/`tema` and
      `tests/humo.py`: everything works, no code changes. Not tested: UltraTex's face sheet (several seeds).
- [x] **Hi3D** (Aero-Ex/Aero-Ex-ComfyUI-Hi3D, pure Python nodes; int8 weights ~4.3 GB + DINOv2 + CLIP; Hi3D Open
      License: commercial use allowed, outputs are free): try it on existing TRELLIS.2 `modelo_motor.glb` files (a
      humanoid, a quadruped, a plant), with and without the two Remesh passes, at 1024 and 1536. Check whether the
      inner layers and loose pieces go away (`sacar_interior`, `cortar_puentes`), whether arms fuse with the body
      where they touch, and whether it invents detail that changes the face. Then: Decimate + UltraTex + `blender` and
      `revision.png`.
      First test (2026-12-08, Cris from Pixal3D, the cook and the cat from TRELLIS.2; ComfyUI 0.47.5, fp16): the
      512→1024→1536 chain takes 2-2.5 min and uses ~7.7 GB. **Without the two `solid` Remesh passes the mesh comes out
      broken** (patches, holes, legs falling apart at 1536). With Remesh: a single piece; on Cris `sacar_interior`
      removes 2.6 k faces instead of 117 k and the cross-sections show no double layers. More faithful to the image on
      faces (Cris's open eyes, the cook's beard; the engine's had an open mouth); the cat loses its whiskers. With
      direct bone heat **every vertex ends up without weight**: it works with `modelo.pesos_estanca: 0.01`. Full Cris
      (Decimate to 100 k, `ultratex`, `blender`, `iso`, `revisar`): `revision.png` on par with the current one, with
      the face in the front render a bit more sunken around the eyes. Then, full runs (with `pesos_estanca` both rigs
      work): the TRELLIS.2 cat (`sacar_interior` removes 3 faces; it loses almost all its whiskers, one stays on one
      side) and a TRELLIS.2 kid with printed clothes, against the same UltraTex repaint without Hi3D: hair in strands
      and a more detailed face, almost the same at sprite size. Provisional conclusion: it improves the mesh (inner
      layers, pieces), not so much the sprite. Still to decide whether it goes in as an option (`malla.refinar`) and
      with which defaults; tests in `Utilidades/pruebas_hi3d/` (outside the repo). It went in as an optional step (2026-12-08):
      `malla.refinar` / `crisol refinar`, chain up to 1536, 100 thousand faces, `pesos_estanca` 0.01.
- [x] Hi3D, what was left to test (2026-12-10, temporary data): `malla` from scratch with `refinar` on Cris (Pixal3D
      4 views 70 s + Hi3D 135 s + UltraTex; `pesos_estanca` set itself, 0 unweighted, inside-out 0.2 %, comparable
      `revision.png`); `malla.candidatos` with `desde` + `refinar` on the crate (two refined candidates and `comparar`);
      `diezmar.py` with `validate()` without exporter warnings; `tests/humo.py` fine. Prop (the crate): it works, but
      Hi3D takes 5-7 min (16 M faces) and UltraTex paints the wood more orange and streaky: not worth it on simple
      props. int8 checkpoint: `malla.refinar.modelo: "hi3d_v1_int8"` (new); on the crate it comes out almost the same
      and ~30 % faster. **Decided without you (to review):** int8 stays an option, not the default (tested on one prop
      only, not on characters), and `instalar.sh` does not download it. The Docker image includes the node
      since 0.5.0 (the weights, with `crisol modelos`).
- [ ] **Direct3D-V3** (DreamTechAI, MIT): more faithful to the image (faces) and faster than Hi3D. The ComfyUI nodes
      are Windows-only: on Linux, the original code in its own venv (torch 2.14 + CUDA 13, flash-attn, two CUDA
      extensions) and DINOv3 ViT-H+ (gated). Works best with a "clay" image (try Qwen Edit). Only if Hi3D changes the
      faces too much.
- [x] **VecShape** (DreamTechAI) as a third engine (2026-12-10): `malla.motor: "vecshape"`, optional
      (`instalar.sh --vecshape`, ~25 GB). Tested on Cris, the cook and the cat: ~55 s and 8.2 GB per mesh, one piece,
      faces closer to the image than Pixal3D 4 views and TRELLIS.2 (open eyes, closed mouth), keeps the whiskers; full
      Cris (`ultratex` → `revisar`): weights without `pesos_estanca` (0 unweighted vertices), inside-out 0.2 % like the
      current one, comparable `revision.png`. License: integrated with a warning (the user's decision); the license
      meta warns about it. **Decided without you (to review):** (1) its own venv with a `flash_attn` shim over torch's
      attention, not the ComfyUI node (which needs flash-attn in ComfyUI's venv, and there is no wheel for torch 2.14
      + CUDA 13); (2) it requires `malla.ultratex` (it outputs no color) and ignores `resolucion` (candidates inherit
      Pixal3D's); `pasos` 50; (3) it is in no recipe or template: only as a candidate or a hand-set engine; (4) it only
      installs with driver ≥ 580 (torch cu130); (5) the Docker image does not include it. Still to test: a prop,
      vegetation, a full quadruped, vehicles.
- [x] **UltraTex Modular** (Mstafa-awad/UltraTex-ComfyUI-nodes, GPL-3.0) integrated as `malla.ultratex.modular`
      (2026-12-10). Cris: with Qwen's back and sides, the grey of the cuffs smears onto the forearm and the cheek gets
      stains; with the back only it beats the current one (smooth skin, golden goggles as in the image, clean thighs
      and forearms) and in 75 s instead of ~4 min. Cook (TRELLIS.2): even texture and a correct back (the rear 45°
      views tint the shirt but the bake doesn't carry it over). Works on Linux with the usual fp8 models (the GGUFs of
      its workflows aren't needed). **Decided without you (to review):** (1) optional (since 2026-12-25,
      the default in `humanoide`: see below); (2) `refine_denoise` 0.35, 2048, 10 views, 4 steps (its README); albedo only (no
      metal/roughness pass); (3) `costados` is honored as before, documented as "leave it off"; (4) without a
      display it needs EGL, like the usual one: `instalar.sh` takes care of it (0.5.1); (5) the FLUX.2 Klein base 9B license (reviewed
      on 2026-12-25) allows commercial use of the outputs, but running the model for a revenue-generating activity
      needs a paid license; `docs/licenses.md` still lists it as non-commercial.
      **Default in the `humanoide` recipe** (2026-12-25, the user's decision): compared with the usual one on four
      humanoids, better on all four; the face candidates (`seeds`) work. Left: a chibi, a quadruped, a prop.
- [x] Views on a single sheet (PixelArtistry-Pixal3D-Multiview): its side-view wording (exactly 90°, one eye visible,
      far arm hidden, camera orbiting a static character) was tested with Qwen Edit on five characters whose side views
      came out three-quarter (2026-12-10, seeds 7 and 11, same seed with both prompts): they come out almost the same
      as now (the seed matters more than the wording); on one, worse. **Discarded** (decided without you: to review);
      the test code was not kept. The 4096×1024 sheet needs Qwen Image 2.1 (research license): not tested. For a
      three-quarter side view: another `malla.seed_vistas`.
- [ ] Separate head (PixelArtistry-Split-Character): crop the head, isolate it with Qwen Edit, generate it with
      TRELLIS.2 (not Pixal3D: it changes the camera per part) and replace it on the body. For small faces and
      portraits; fitting it is the hard part.
- Discarded from those repos: WTiVo, LODTailor and Bake Forger (Windows binaries, see Discarded), RGBMoCap (Windows,
  research licenses), the RunPod cloud and the agent with a paid plan.

## Ideas for later
- Animation from a video with MoCapAnything V2 (any skeleton, MIT): tested on 2026-11-04 with a quadruped and a
  humanoid; it runs locally (~10 GB of GPU) but copies the kind of motion and not the motion itself (worse than the
  quadrupeds' procedural walk and than Kimodo), and it removes the background with RMBG-1.4 (non-commercial). Wait for
  a better version.
- Community gallery of styles and recipes.
- Times measured on other cards (12 GB, 24 GB) to extend the requirements with data.
- Responsible use notice: intellectual property of third-party characters and photos of real people.

## Discarded (and why)
- **CI on GitHub Actions**: everything is tested locally (`tests/humo.py` before every PR); the free runners have no
  GPU and the project does not depend on external services.
- **Retexturing with TRELLIS.2's texture pipeline**: it comes out darker and blurrier than UltraTex.
- **Pixal3D with two three-quarter views** (vehicles): the cameras are not consistent and ghosts appear.
- **TRELLIS.2 at 1536**: the remesh does not fit in 16 GB; simplifying first it comes out clean but no better than
  1024.
- **Mesh2Motion, UniRig, RigNet, MagicArticulate, AniGS**: either the fitting is manual, or SkinTokens/Puppeteer beat
  them, or they don't give a rigged mesh.
- **Rigify, Auto-Rig Pro, Voxel Heat Diffuse, Rokoko**: manual or paid.
- **3D Print Toolbox, LODTailor, quad remeshing**: they don't detect the inner layers or are not needed to render
  sprites (the 3D output will need polygon reduction: see phase 5).
- **Automatic filters for "implausible" weights** and bone heat + distance blends: they flag thousands of good
  vertices or leave the chibis' arms like flippers. Chibis with arms fused to the body are regenerated with arms apart.

## Third-party licenses
The repo does not distribute models. Summary (details in [`docs/licenses.md`](docs/licenses.md)): TRELLIS.2,
Pixal3D, rembg and BiRefNet MIT; Qwen Image Edit and Z-Image Turbo Apache-2.0; FLUX.2 Dev (optional) and FLUX.2 Klein
non-commercial; DINOv3 with its own license (gated); Kimodo: code Apache-2.0, weights NVIDIA Open Model License
(commercial).
