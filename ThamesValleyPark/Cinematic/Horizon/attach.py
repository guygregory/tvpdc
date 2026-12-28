"""Load the HD horizon in the current Blender session for inspection.

Run from the directory containing the generated district folder, with the
packed campus .blend open. This script does not write to the .blend on disk.
"""

from pathlib import Path

import bpy
import numpy as np

s = bpy.context.scene
if not Path("district/Landforms.npz").is_file():
    raise FileNotFoundError("Run derive.py first and use its working directory")
if any(o.name.startswith("Beyond the valley · ") for o in s.objects):
    raise ValueError("The extended background is already in this scene")
# All coordinates remain in surveyed campus space. Leave all detailed
# geometry in the v1.0 shot and remove only its synthetic horizon belt.
belt = [
    o for o in s.objects if o.name.startswith("Horizon") and "Folds of the valley" in o.name
]
assert len(belt) == 1
for item in belt:
    item.hide_render = True


def color(t):
    a = np.array([int(t[i : i + 2], 16) / 255.0 for i in range(0, 6, 2)])
    c = np.where(a < 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return (*c, 1.0)


def install(name):
    a = np.load("district/" + name + ".npz")
    v = a["v"]
    f = a["f"]
    m = a["m"]
    me = bpy.data.meshes.new("Beyond the valley · " + name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(len(f), dtype="i4") * 3)
    for t in a["keys"]:
        material = bpy.data.materials.new("Outer " + name + " · " + str(t))
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = color(t)
        shader.inputs["Roughness"].default_value = 0.91
        me.materials.append(material)
    me.polygons.foreach_set("material_index", m.astype("i4"))
    if name in ("Landforms", "Woodland"):
        me.polygons.foreach_set("use_smooth", np.ones(len(f), dtype=bool))
    me.update(calc_edges=True)
    child = bpy.data.objects.new(me.name, me)
    s.collection.objects.link(child)
    print("ADDED", name, len(v), len(f), flush=True)


for layer in ("Landforms", "Neighbourhoods", "Woodland"):
    install(layer)
nodes = {n.label: n for n in s.node_tree.nodes}
nodes["Visibility range"].inputs[1].default_value = 0.000154
nodes["Falloff"].inputs[1].default_value = 1.34
nodes["Aerial perspective"].inputs[2].default_value = (0.283, 0.333, 0.397, 1.0)

s.frame_set(121)
s.view_layers[0].update()
