"""Derive a neutral, editable existing-campus master from the packed source.

Run with Blender 4.5 LTS. Keep the source geometry and remove planting
instances whose stems fall on the modelled carriageways.
The source is read-only. An existing output is never overwritten.
"""

import argparse
import hashlib
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from campus_info import READ_ME
from views import AERIALS, shot
from visit import BOOKMARKS, PASSES, TOUR

BASE = HERE.parent / "Thames_Valley_Park.blend"
TARGET = HERE.parent / "TVPDC.blend"
FPS = 24


def source_digest():
    with BASE.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def stills(scene):
    for ob in scene.objects:
        if "Bookmark" not in ob:
            continue
        index = ob["Bookmark"]
        name, caption, (at, aim, lens) = BOOKMARKS[index]
        ob.name = ob.data.name = f"View {index + 1} · {name}"
        ob["Caption"] = caption
        ob["Target"] = list(map(float, aim))
        ob.location = at
        ob.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        ob.data.lens = lens
        ob.data.sensor_fit = "HORIZONTAL" if index == 0 else "AUTO"
        ob.data.shift_y = -0.1 if index == 1 else 0


def retime(ob, start, end, first, last):
    """Move existing linear keys and handles. No new camera objects."""
    if ob.animation_data is None:
        return
    action = ob.animation_data.action
    slot = ob.animation_data.action_slot
    for layer in action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(slot)
            if not bag:
                continue
            for curve in bag.fcurves:
                for k in curve.keyframe_points:
                    a, b, c = k.handle_left.x, k.co.x, k.handle_right.x
                    scale = (last - first) / (end - start)
                    k.co.x = first + (b - start) * scale
                    k.handle_left.x = first + (a - start) * scale
                    k.handle_right.x = first + (c - start) * scale
                curve.update()


def tour(scene):
    cameras = {m.frame: m.camera for m in scene.timeline_markers}
    scene.timeline_markers.clear()
    grove = [ob for ob in scene.objects if ob.get("pack") == "filmGrove"]
    for ob in grove:
        ob.animation_data_clear()
    for index, (old, cut) in enumerate(zip(PASSES, TOUR, strict=True)):
        start, stop, title, *_ = cut
        old_start = 1 + (old - 1) * 5 * FPS
        ob = cameras.pop(old_start)
        first = 1 + round(start * FPS)
        last = 1 + round(stop * FPS)
        retime(ob, old_start, old_start + 5 * FPS, first, last)
        retime(ob.data, old_start, old_start + 5 * FPS, first, last)
        ob.name = ob.data.name = f"Tour {index + 1:02d} · {title}"
        ob["Start second"] = float(start)
        ob["Duration"] = float(stop - start)
        ob.data.shift_y = -0.1 if title == "On the water" else 0
        for owner in (ob, ob.data):
            if owner.animation_data:
                owner.animation_data.action.name = ob.name + " · 45 s"
        scene.timeline_markers.new(title, frame=first).camera = ob
        if not index:
            scene.camera = ob
        for tree in grove:
            tree.hide_render = tree.hide_viewport = title not in AERIALS
            for prop in ("hide_render", "hide_viewport"):
                tree.keyframe_insert(data_path=prop, frame=first)
    for camera in cameras.values():
        bpy.data.objects.remove(camera, do_unlink=True)


def static_vehicles(scene):
    for ob in list(scene.objects):
        if "Driving" in ob or "Hub" in ob or ob.get("pack") == "rolling" or ob.name.startswith("Gate test "):
            bpy.data.objects.remove(ob, do_unlink=True)
        elif "Drive" in ob:
            ob.animation_data_clear()
            ob.rotation_euler.x = 0
        elif "Indicator" in ob:
            tree = ob.data.materials[0].node_tree
            tree.animation_data_clear()
            shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
            for name in ("Base Color", "Emission Color"):
                shader.inputs[name].default_value = (0.98, 0.017, 0.029, 1)
    for col in list(bpy.data.collections):
        if col.name in ("Gate study", "On the road") and not col.all_objects:
            bpy.data.collections.remove(col)


def clear_roads(scene):
    """Check the actual paving in the packed source, including outside the park."""
    paving={"Tarmac","Asphalt","Shell red","Road blocks","Bay pavers","City street"}
    points=[]
    faces=[]
    for ob in scene.objects:
        if ob.get("pack") not in {"terrain","valley"}:continue
        mesh=ob.data
        roads={i for i,m in enumerate(mesh.materials) if m.name in paving}
        if not roads:continue
        offset=len(points)
        basis=ob.matrix_world.copy()
        for v in mesh.vertices:
            x,y,_=basis@v.co
            points.append((x,y,0.))
        faces.extend(tuple(offset+i for i in t.vertices) for t in mesh.loop_triangles
                     if t.material_index in roads)
    assert faces
    network=BVHTree.FromPolygons(points,faces,all_triangles=True)
    removed=0
    for ob in scene.objects:
        key=ob.get("instancer","")
        if not key.startswith(("canopy-","cluster-","far-","hedge-","thicket-","reed-")):continue
        mesh=ob.data
        # These point meshes are in the same project coordinates as the
        # web placement arrays. Delete complete points with all attributes.
        assert mesh.users==1 and ob.matrix_world.is_identity
        margin=.015 if key.startswith(("hedge-","thicket-","reed-")) else .2
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bad=[v for v in bm.verts if network.find_nearest((v.co.x,v.co.y,0.),margin)[0] is not None]
        if bad:
            removed+=len(bad)
            bmesh.ops.delete(bm,geom=bad,context='VERTS')
            bm.to_mesh(mesh)
            mesh.update()
            ob.name=key+" × "+str(len(mesh.vertices))
        bm.free()
    scene["Planting points removed at roads"]=removed
    print("Cleared",removed,"planting points from existing paving",flush=True)


def relink_strip(scene):
    # Blender stores a second path on the sequencer strip, even when the
    # Sound datablock is packed. Recreate that strip with the relative path
    # while the source is open beside Assets, retaining its original audio.
    strips = scene.sequence_editor.strips
    old, = strips
    sound = old.sound
    name, channel, first = old.name, old.channel, int(old.frame_start)
    volume, waveform, duration = old.volume, old.show_waveform, old.frame_duration
    assert sound.packed_file and sound.filepath.startswith("//Assets/Audio/")
    strips.remove(old)
    new = strips.new_sound(name, sound.filepath, channel, first)
    if new.sound != sound:
        temporary = new.sound
        new.sound = sound
        assert temporary.users == 0
        bpy.data.sounds.remove(temporary)
    new.volume, new.show_waveform = volume, waveform
    assert new.frame_duration == duration


def pack_images():
    # A staged .blend lives away from Assets. Loading the same texture from
    # disk can create a second image beside the embedded campus copy.
    seen = {}
    for image in list(bpy.data.images):
        if image.source != "FILE":
            continue
        if not image.packed_file:
            image.pack()
            image.filepath_raw = bpy.path.relpath(image.filepath, start=str(HERE.parent))
        for entry in image.packed_files:
            entry.filepath = image.filepath
        key = (image.filepath, image.colorspace_settings.name, image.alpha_mode)
        shared = seen.setdefault(key, image)
        if image != shared:
            if image.packed_file.data != shared.packed_file.data:
                raise ValueError(f"Different texture contents for {image.filepath}")
            image.user_remap(shared)
            bpy.data.images.remove(image)


def workspace(scene):
    # Saving from Blender's background interpreter otherwise starts at its
    # default viewport near the origin, well below the overview camera.
    for screen in bpy.data.screens:
        if screen.name != "Layout":
            continue
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.clip_end = 12000
            space.camera = scene.camera
            space.shading.color_type = "MATERIAL"
            space.overlay.show_overlays = False
            region = space.region_3d
            region.view_distance = 230
            region.view_location = (0, 0, 3)
            region.view_rotation = scene.camera.rotation_euler.to_quaternion()
            region.view_perspective = "CAMERA"
            region.view_camera_zoom = 0

    # Drop the orphan camera datablocks before their animation tracks.
    for library in (bpy.data.cameras, bpy.data.actions):
        for item in list(library):
            if item.users == 0:
                library.remove(item)


def inspect(scene):
    bpy.context.view_layer.update()
    for path in bpy.utils.blend_paths(absolute=False, packed=True):
        assert path.startswith("//") and ".." not in Path(path).parts, path
    for image in bpy.data.images:
        if image.source == "FILE":
            assert image.packed_file and all(p.filepath == image.filepath for p in image.packed_files), image.name
    strip, = scene.sequence_editor.strips
    assert strip.sound.packed_file and strip.frame_duration == scene.frame_end
    assert not any("Driving" in ob or "Hub" in ob or ob.get("pack") == "rolling" for ob in scene.objects)
    assert not any(ob.name.startswith("Gate test ") for ob in scene.objects)
    assert len([ob for ob in scene.objects if "Bookmark" in ob]) == len(BOOKMARKS)
    assert len(scene.timeline_markers) == len(TOUR)
    barriers = [ob for ob in scene.objects if "Drive" in ob]
    assert len(barriers) == 2
    assert all(ob.animation_data is None for ob in barriers)
    assert all(
        ob.data.materials[0].node_tree.animation_data is None for ob in scene.objects if "Indicator" in ob
    )
    assert len([ob for ob in scene.objects if ob.get("pack") == "filmGrove"]) > 0
    for cut in TOUR:
        start, end, title, *_ = cut
        for ratio in (0, 0.5, 0.9):
            scene.frame_set(1 + round(FPS * (start + ratio * (end - start))))
            camera = scene.camera
            at, aim, lens = shot(cut, ratio)
            assert camera.name.endswith(title), camera.name
            assert (camera.location - Vector(at)).length < 0.03, (title, ratio, camera.location, at)
            assert abs(camera.data.lens - lens) < 0.02, (title, ratio, camera.data.lens, lens)
            forward = camera.rotation_euler.to_matrix() @ Vector((0, 0, -1))
            assert forward.dot((Vector(aim) - Vector(at)).normalized()) > 0.99999
            assert all(abs(ob.rotation_euler.x) < 1e-6 for ob in barriers)
            assert all(
                ob.hide_render == (title not in AERIALS)
                for ob in scene.objects
                if ob.get("pack") == "filmGrove"
            )
    scene.frame_set(1)
    parked = sum(
        len(ob.data.vertices) if "instancer" in ob else 1
        for ob in scene.objects
        if ob.get("instancer", ob.get("linked", "")).startswith(("Saloon-", "Hatch-", "Estate-"))
    )
    assert parked == 241, parked
    print(
        f"Checked {len(scene.objects)} objects, {parked} parked cars, two fixed arms and {len(TOUR)} tour cameras."
    )


def build(target):
    if target.exists() or target == BASE or target.suffix != ".blend":
        raise ValueError(f"Use a new Blender output path to preserve existing edits: {target}")
    digest = source_digest()
    bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=False)
    scene = bpy.context.scene
    scene.frame_set(1)
    scene.name = "TVPDC · Existing campus"
    scene["Source SHA256"] = digest
    scene["Scenario"] = "Existing"
    scene["Site"] = "Thames Valley Park, Reading"
    next(c for c in bpy.data.collections if c.name.startswith("01 | Building 1")).name = "01 | Building 1"
    # Keep the existing physical signs in context. Use neutral material names.
    for material in bpy.data.materials:
        if material.name.startswith("MS "):
            material.name = "Sign inlay " + material.name[3:]
    for note in bpy.data.texts:
        note.name = "Start here · TVPDC"
        note.clear()
        note.write(READ_ME)
    stills(scene)
    static_vehicles(scene)
    clear_roads(scene)
    tour(scene)
    relink_strip(scene)
    pack_images()
    scene.frame_set(1)
    workspace(scene)
    inspect(scene)
    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
    assert source_digest() == digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=TARGET)
    parser.add_argument("--check", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    target = args.out.resolve()
    if not args.check:
        build(target)
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False)
    bpy.context.window.scene=bpy.data.scenes["TVPDC · Existing campus"]
    assert bpy.context.scene["Source SHA256"] == source_digest()
    inspect(bpy.context.scene)


if __name__ == "__main__":
    main()
