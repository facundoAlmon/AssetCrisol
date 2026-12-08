# Blender (-b --factory-startup -P diezmar.py -- <entrada.glb> <salida.glb> <caras>): suelda (remove_doubles) y baja
# la malla a <caras> caras con Decimate. Para la salida de Hi3D (refinar_hi3d.py), que viene con millones de caras.
# Soldar antes del Decimate: sin eso se abren las costuras y `sacar_interior` borra media malla.
import sys

import bmesh
import bpy

entrada, salida, caras = sys.argv[sys.argv.index('--') + 1:][:3]
caras = int(caras)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=entrada)
mallas = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in mallas:
    o.select_set(True)
bpy.context.view_layer.objects.active = mallas[0]
if len(mallas) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bm = bmesh.new()
bm.from_mesh(ob.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.to_mesh(ob.data)
bm.free()
antes = len(ob.data.polygons)
if antes > caras:
    m = ob.modifiers.new('diezmar', 'DECIMATE')
    m.ratio = caras / antes
    bpy.ops.object.modifier_apply(modifier=m.name)
ob.data.validate()   # el Decimate deja caras degeneradas (el exportador avisaba "Mesh is not valid")
print(f'[refinar] {antes} -> {len(ob.data.polygons)} caras', file=sys.stderr)
bpy.ops.export_scene.gltf(filepath=salida, use_selection=True, export_format='GLB')
