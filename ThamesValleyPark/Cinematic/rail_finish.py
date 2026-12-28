"""Configure the steel handrails for the second aerial shot in memory.

Run after opening Thames_Valley_Park.blend in Blender 4.5. The eight rail
meshes share Steel with many unrelated fixtures. Only these material slots
receive a satin finish, so the rails keep their geometry, colour and shadows.
Use this for frames 121 to 240 alone. Do not save over the packed project.
"""
import bpy


def set_rail_finish(scene):
    steel = bpy.data.materials['Steel']
    slots = [slot for obj in scene.objects
             if obj.name.startswith('B4 · ') and
             obj.name.endswith((' · Sunbreaks and railing', ' · Handrails and nosings'))
             for slot in obj.material_slots if slot.material == steel]
    if len(slots) != 8:
        raise ValueError(f'Expected eight Building 4 rail slots, found {len(slots)}')
    brushed = steel.copy()
    brushed.name = 'Building 4 · Brushed steel for the aerial view'
    bsdf = next(node for node in brushed.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    # At this distance a tubular rail is only a fraction of a pixel wide.
    # Widen the reflected sun lobe so one sample cannot fill a window with glare.
    bsdf.inputs['Roughness'].default_value = .55
    brushed.roughness = .55
    for slot in slots:
        slot.material = brushed
    return brushed


if __name__ == '__main__':
    scene = bpy.context.scene
    scene.frame_set(121)
    scene.frame_start = 121
    scene.frame_end = 240
    set_rail_finish(scene)
