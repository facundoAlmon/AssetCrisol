# Demo: Cris's workshop

[Español](README.md)

A small Godot 4 project with AssetCrisol's examples: Cris walks around her workshop in isometric view, among the
furnace, the anvil, the crucible, the toolbox and the hammer, on the floor and walls of the `taller` theme. It shows
how what comes out of AssetCrisol is used in a game.

![Cris walks, runs and punches in her isometric workshop](../docs/vitrina/img/demo_godot.webp)

## Running it

The assets are not in the repo (they are the steps' output): `preparar.sh` builds them from `ejemplos/` and installs
them here. You need AssetCrisol installed (the minimum level is enough: it only renders with Blender, no AI) and
Godot 4.4 or newer, with its path in `config.json` (`godot`): `--instalar` uses it to import.

```bash
cd demo
./preparar.sh               # ~5 min: blender, sprites and iso for Cris and her props, the workshop theme, godot --instalar here
godot --path .              # (the `godot` path in your config.json) or open project.godot in the editor
```

If the examples are not in your `datos_dir`, `preparar.sh` copies them from `ejemplos/` (it does not overwrite the
ones already there).

| key | |
|---|---|
| arrows or WASD | walk (Shift: run) |
| J / K / L | punch / kick / arms up |
| Space | jump |

## How it is made

- `taller.gd` builds the scene: the floor and the walls are polygons with the theme's detail textures and its color
  (`detalle.gdshader`: color × detail × 2 in linear, README > *Scenery*); the props are their `*_iso.tscn`
  (`StaticBody2D` with the footprint as collision) and everything goes in a node with `y_sort_enabled`, because each
  thing's origin is its base.
- `cris.gd` is a `CharacterBody2D` with `cris_iso.tscn` inside: it passes the animation and the on-screen direction to
  `set_animacion(nombre, velocidad)`, and the visual picks the closest of the 8. The visual draws the shadow.
- 1 unit = 1 meter and a 1×1 tile is 128 px wide (the style's `baldosa_px`).
- The theme's textures are read as images (preparar.sh copies them without going through the importer): it works in
  the editor and when running it, but exporting the demo would require importing them and loading them with `load()`
  (Godot warns about it when running).
