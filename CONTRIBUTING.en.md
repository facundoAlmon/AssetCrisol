# Contributing to AssetCrisol

[Español](CONTRIBUTING.md)

Thanks for wanting to help. Issues and PRs are welcome in **English or Spanish**; code, comments and CLI messages
are in Spanish.

## Principles (not up for negotiation in a PR)
- **Everything local and open source**: no paid services or cloud APIs, neither for generating nor for testing.
- **The person decides**: image, mesh candidates and textures. Neither the UI, nor the MCP, nor an agent chooses for
  them.
- **One generation at a time on the GPU** (16 GB): a new step that generates calls `gpu.reservar`.
- Supported platform: Linux + NVIDIA 16 GB+. Others: PRs welcome, no official support for now.

## Before you start
- Installation: `./instalar.sh` or the Docker image (README > Automatic install). `crisol doctor` tells you if
  anything is missing.
- Read [CLAUDE.md](CLAUDE.md) even if you don't use an agent: it has the code map, the **contracts** that must not be
  broken (sheet order, iso directions, the Godot visual's API, bone names) and the problems already solved (and what
  was discarded: don't retry it without a new reason).
- For something big (a step, an engine, a format change), open an issue with the proposal first.
- Check the [ROADMAP](ROADMAP.en.md): whatever is there already has a planned path.

## Testing
Everything is tested locally (there is no CI):
- **Before every PR** that touches Blender, sprites, iso, Godot or scenery: `python3 tests/humo.py` (~3 min, uses the
  GPU to render: don't run it while a generation is going on) or `--rapido` (~1.5 min). It runs on a temporary copy
  of `ejemplos/`.
- Visual changes: look at the result (`preview.gif`, `preview_iso.gif`, `trabajo/revision.png`), not just that it
  doesn't fail. Put screenshots in the PR.
- `instalar.sh`: `--plan` on an existing installation (it must not touch anything) and, if what it installs changes,
  a clean installation with a test config (CLAUDE.md > Verificar cambios).
- Test with temporary data (another `datos_dir` in a test config), never on your own characters.

## What a PR has to include
- One thing per PR, with the why in the description.
- README **in Spanish and English** if the behavior changes, and CLAUDE.md if the map or a contract changes or there
  is a new gotcha. CHANGELOG under *Sin publicar*, and `CHANGELOG.en.md` under *Unreleased*: docs are bilingual, each `.md` with its `.en.md`.
- New animations go **at the end** of the sheet (`anim.TODAS`, `armar_iso.NOMBRES`, README).
- A new model: its license in `docs/licencias.md` and `licencias.MODELOS`, and its installation in `instalar.sh` and
  `doctor` (`MODELOS`/`NODOS`/`PASOS`).
- Nothing generated in the repo (`personajes/`, `objetos/`, `escenarios/`, `movimientos/` from `datos_dir`), nor
  `config.json`, nor model weights. Examples in `ejemplos/` only with reduced meshes (weld before the Decimate:
  CLAUDE.md > Malla).
- No third-party characters or brands in examples, screenshots or docs.

## License
AssetCrisol is GPL-3.0: whatever you contribute is published under that license.
