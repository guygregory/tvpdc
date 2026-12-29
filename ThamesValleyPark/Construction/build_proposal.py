"""Build or check the packed multi-scene TVPDC master with Blender 4.5.

The design is assembled next to the existing campus in a fresh file.
Objects common to multiple scenarios are linked, not copied. No original
model, environmental asset or hand-edited output is overwritten.
"""
import argparse
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from finishes_blender import generate
from mesh_packs import Assembler
from prepare_tvpdc import workspace, source_digest, inspect, pack_images, FPS
from study_views import BOOKMARKS, TOUR
from views import shot

FOLDER=HERE/'.work'/'proposal'
BEFORE='TVPDC · Existing campus'
NOTE='TVPDC · Model index.json'
MUSIC='thames-valley-blueprint.mp3'
TRACK=HERE.parents[1]/'docs'/'assets'/MUSIC
START='''THAMES VALLEY PARK DATA CENTRE     /     INDEPENDENT STUDY

Use the Scene menu to compare the two illustrative power layouts, each
with vertical fins or horizontal louvres, the submitted height envelopes,
and the existing campus. The two illustrations are alternatives. No final
layout, finish, planning decision or endorsement is implied.

Open 00 · Study cameras to select a still. Frames 1–1080 follow six short
passes. The browser opens on the first view, with playback paused.
The proposed visit uses Thames Valley Blueprint. The existing campus
uses Synergy in Motion. The cooling bank impellers turn at an illustrative
120 rpm using scene time. Their geometry is shared across 288 placements.
Groups are shared between scenes. The layer and source drawing appear
in each group's custom properties. Duplicate before making a local change.
11 · Shared site works and planting holds the IP-0001 landscape for both
illustrations. Only the eastern turning area has alternative trees.
20 | Thames floodplain / Horizon contains surveyed relief and simplified
roof and canopy profiles, shared by all scenes for distant views.
12 | Approaches and links is exclusive to the existing campus. The two
links meet the rear paving. The B1, B2 and B4 approach grades and closed
shutters are illustrative, based on mapped roads and a rear photograph.

Grid north is +Y. Metres. OSGB36, origin E 474700 N 174200, Z 42 m ODN.
The platform elevations are 42.50 and 45.00 m ODN. Heights include plant.
See proposal/alignment/model.md for reconstruction choices. Office and
plant details, charging posts, the lodge and pressure station bases,
landscape and occupancy are illustrative. Colours in the parameter scene
distinguish height zones. The lower strip on the electrical roof records
the difference between IP-0103 and the submitted height drawings.

The existing master, CC credits and geographical data are documented
in the accompanying repository. Map data © OpenStreetMap contributors.
LiDAR © Environment Agency. See the source register for attribution.
'''

def folder(name,parent=None,colour=0):
    group=bpy.data.collections.new(name)
    if parent:parent.children.link(group)
    if colour:group.color_tag='COLOR_%02d'%colour
    return group

def viewpoint(collection,label,pose):
    cam=bpy.data.cameras.new(label)
    cam.sensor_width=36.
    cam.sensor_fit='HORIZONTAL'
    cam.clip_start=.12
    cam.clip_end=12000.
    cam.passepartout_alpha=1.
    obj=bpy.data.objects.new(label,cam)
    collection.objects.link(obj)
    locate(obj,pose)
    return obj

def locate(obj,pose):
    at,aim,lens=pose
    obj.location=at
    rot=(Vector(aim)-Vector(at)).to_track_quat('-Z','Y')
    obj.rotation_euler=rot.to_euler('XYZ',obj.rotation_euler)
    obj.data.lens=lens
    obj['Target']=list(map(float,aim))

def cameras():
    coll=folder('00 · Study cameras',colour=4)
    stills=folder('Views · Study',coll)
    for i,(name,caption,pose) in enumerate(BOOKMARKS):
        cam=viewpoint(stills,f'Study {i+1:02} · {name}',pose)
        cam['Bookmark']=i
        cam['Caption']=caption
    passes=folder('Tour · Study',coll)
    track=[]
    for i,cut in enumerate(TOUR):
        start,end,title,*_=cut
        first=1+round(start*FPS);frames=round((end-start)*FPS)
        cam=viewpoint(passes,f'Pass {i+1:02} · {title}',shot(cut,0))
        for offset in range(0,frames+1,3):
            locate(cam,shot(cut,offset/frames))
            cam.keyframe_insert('location',frame=first+offset)
            cam.keyframe_insert('rotation_euler',frame=first+offset)
            cam.data.keyframe_insert('lens',frame=first+offset)
        track.append((first,title,cam))
    return coll,track

def drive_rotors(tree,rpm):
    # Add frame-relative spin to each point's baked initial Z angle. Avoid
    # hundreds of object actions or Python drivers in the distributed file.
    tree.name='Cooling · axial impellers'
    inst=next(n for n in tree.nodes if n.type=='INSTANCE_ON_POINTS')
    rotation=inst.inputs['Rotation']
    phase=rotation.links[0].from_socket
    def node(kind,x,y):
        obj=tree.nodes.new(kind);obj.location=(x,y);return obj
    time=node('GeometryNodeInputSceneTime',-1020,-440)
    angle=node('ShaderNodeMath',-820,-440)
    angle.operation='MULTIPLY_ADD'
    angle.label=f'{rpm} rpm · radians from frame 1'
    step=rpm*math.tau/(60*FPS)
    angle.inputs[1].default_value=step
    angle.inputs[2].default_value=-step
    axis=node('ShaderNodeCombineXYZ',-610,-440)
    spin=node('ShaderNodeVectorMath',-404,-415)
    spin.operation='ADD'
    tree.links.new(time.outputs['Frame'],angle.inputs[0])
    tree.links.new(angle.outputs[0],axis.inputs['Z'])
    tree.links.new(phase,spin.inputs[0])
    tree.links.new(axis.outputs[0],spin.inputs[1])
    tree.links.new(spin.outputs[0],rotation)


def campus_importer(before,add):
    def material(name):
        return bpy.data.materials.get(name) or generate(name)
    importer=Assembler(FOLDER,add,material,validate=True)
    for obj in before.objects:
        if 'prototype' in obj:importer.prototypes[obj['prototype']]=obj
        if 'instancer' in obj:
            importer.groups[obj['instancer']]=next(m.node_group for m in obj.modifiers if m.type=='NODES')
    return importer

def build_layers(before,meta):
    collections={}
    def collection(path):
        if path not in collections:
            parent,_,label=path.rpartition(' / ')
            collections[path]=folder(label,collection(parent))
        return collections[path]
    def add(name,data,path):
        obj=bpy.data.objects.new(name,data)
        if path.startswith('99 | Mesh library / '):
            source=collection(path.split(' / ',1)[1]+' / 99 · Rotor source')
            source.hide_render=source.hide_viewport=True
            source.objects.link(obj)
        else:collection(path).objects.link(obj)
        return obj
    importer=campus_importer(before,add)
    result={}
    for tag,settings in meta['layers'].items():
        pack=json.loads((FOLDER/tag/'index.json').read_text())
        pack['tag']=tag
        name=pack['root']
        assert name==settings['name'] and name not in collections
        c=collections[name]=folder(name,colour={'proposed':4,'parameters':3,'kv33':5,
            'kv132':6,'fins':2,'louvres':2,'illustration':7}[settings['mode']])
        c['Source']=settings['source']
        c['Layer']=tag
        for entry in pack['meshes']:importer.geometry(pack,entry)
        for entry in pack['instances']:importer.placements(pack,entry)
        for obj in c.all_objects:
            obj['scheme']=settings['mode']
            obj['Source']=settings['source']
        result[tag]=c
    rotor=meta['rotor']
    drive_rotors(importer.groups[rotor['prototype']],rotor['rpm'])
    return result

def campus_access(before):
    """Cut the original triangles in place in the existing scene only.

    The retained proposal grounds have already been built independently
    from the unmodified source. Check the face order before applying a cut.
    """
    tag='campus-access'
    cut=np.load(FOLDER/tag/'cut.npz')
    remove,centres=cut['remove'],cut['centres']
    def key(x,y):return round(float(x),3),round(float(y),3)
    shifts={key(x,y):z for x,y,z in cut['anchors']}
    found=set()
    offset=count=bridges=0
    for ob in list(before.objects):
        section=ob.get('section','')
        if section.startswith('Linkways / Bridge'):
            mesh=ob.data
            bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.meshes.remove(mesh)
            bridges+=1
            continue
        if ob.get('instancer','').startswith(('canopy-','street')):
            for v in ob.data.vertices:
                k=key(v.co.x,v.co.y)
                if k in shifts:
                    v.co.z+=shifts[k]
                    found.add(k)
            ob.data.update()
            continue
        if ob.get('pack')=='terrain':
            n=len(ob.data.polygons)
            assert n==len(ob.data.loop_triangles)
            indices=np.flatnonzero(remove[offset:offset+n])
            offset+=n
            if not len(indices):continue
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            bm.faces.ensure_lookup_table()
            faces=[bm.faces[int(i)] for i in indices]
            xyz=[list(ob.matrix_basis @ face.calc_center_median()) for face in faces]
            assert np.allclose(xyz,centres[count:count+len(faces)],atol=.0001,rtol=0)
            count+=len(faces)
            bmesh.ops.delete(bm,geom=faces,context='FACES')
        elif section=='Roads / Precast kerbs':
            # Each separately cast unit in civil.py has eight vertices.
            xyz=np.empty((len(ob.data.vertices),3),'f')
            ob.data.vertices.foreach_get('co',xyz.ravel())
            x,y,_=(xyz.reshape(-1,8,3).mean(axis=1)+np.array(ob.location)).T
            discard=np.zeros(len(x),bool)
            for fx,fy,c,s,left,back,right,front in cut['kerbs']:
                u=c*(x-fx)+s*(y-fy)
                v=c*(y-fy)-s*(x-fx)
                discard|=(u>left)&(u<right)&(v>back)&(v<front)
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            bm.verts.ensure_lookup_table()
            verts=[bm.verts[int(i)] for i in np.flatnonzero(discard.repeat(8))]
            bmesh.ops.delete(bm,geom=verts,context='VERTS')
        else:continue
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
    assert offset==len(remove) and count==len(centres) and bridges==3
    assert found==shifts.keys(),shifts.keys()-found

    root=folder('12 | Approaches and links',before.collection,colour=5)
    groups={}
    def add(name,data,path):
        if path not in groups:groups[path]=folder(path.split(' / ')[-1],root)
        obj=bpy.data.objects.new(name,data)
        groups[path].objects.link(obj)
        return obj
    importer=campus_importer(before,add)
    pack=json.loads((FOLDER/tag/'index.json').read_text())
    pack['tag']=tag
    for entry in pack['meshes']:
        obj=importer.geometry(pack,entry)
        obj['pack']='terrain' if entry['name'].startswith('Ground /') else 'court'
    for entry in pack['instances']:importer.placements(pack,entry)
    for obj in root.all_objects:
        if 'instancer' in obj:obj['pack']='trees'
        obj['Existing access']=True
        obj['Source']='Mapped campus roads and rear photograph. Grades and finishes illustrative.'


def horizon(before):
    """Replace the old unmeasured backdrop in the common floodplain collection."""
    old,=[ob for ob in before.objects if ob.get('section')=='Horizon / Folds of the valley']
    group,=old.users_collection
    original=old.data
    bpy.data.objects.remove(old,do_unlink=True)
    bpy.data.meshes.remove(original)
    image=bpy.data.images.load(str(HERE/'Data/horizon.webp'))
    finish=bpy.data.materials.new('Reading · Distant landscape')
    finish['web_finish']='Distant green'
    finish.use_nodes=True
    nodes=finish.node_tree.nodes
    shader=nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=.98
    paint=nodes.new('ShaderNodeTexImage')
    paint.image=image
    paint.location=(-580,220)
    for src,dest in (('Color','Base Color'),('Alpha','Alpha')):
        finish.node_tree.links.new(paint.outputs[src],shader.inputs[dest])

    data=np.load(HERE/'Data/horizon.npz')
    verts,uv,faces=data['vertices'],data['uv'],data['faces']
    ground=int(data['ground'])
    for detail,(title,tris) in enumerate((('Surveyed relief',faces[:ground]),
                                          ('Distant tree and roof profiles',faces[ground:]))):
        selected,indices=np.unique(tris,return_inverse=True)
        mesh=bpy.data.meshes.new(title)
        mesh.from_pydata(verts[selected].tolist(),[],indices.reshape(-1,3).tolist())
        mesh.uv_layers.new().uv.foreach_set('vector',uv[tris].ravel())
        mesh.materials.append(finish)
        mesh.update()
        obj=bpy.data.objects.new(title,mesh)
        obj['pack']='horizon'
        obj['detail']=detail
        obj['section']='Horizon / '+title
        obj['Source']='Environment Agency composite LiDAR, OpenStreetMap contributors. Simplified distant view.'
        obj.visible_shadow=False
        group.objects.link(obj)


def shared_collections(before,meta):
    groups=[c for c in before.collection.children
            if c.name.startswith(('04 | ','05 | ','20 | ','21 | ','22 | ','99 | '))]
    common=folder('21 · Surroundings, fountain and sun',colour=4)
    for obj in before.objects:
        # The neighbouring-building collection also contains linked cars.
        # Use only its base meshes. Retained placements are in dc-kept-court.
        if (obj.type=='LIGHT' or obj.get('Fountain') or
                (obj.get('pack')=='neighbours' and not ('linked' in obj or 'instancer' in obj))):
            common.objects.link(obj)
    return [common,*groups]

def scene_for(before,name,options,groups,tracks):
    scene=bpy.data.scenes.new('TVPDC · '+name)
    for key in ('Site','Source SHA256','Datum','Credit','Summer foliage'):
        if key in before:scene[key]=before[key]
    scene['Scenario']=name
    scene['Layout'],scene['Facade']=options
    scene['Status']='Independent visual study of an outline application'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='METERS'
    scene.world=before.world
    scene.render.engine='CYCLES'
    for obj,src,keys in (
        (scene.render,before.render,('resolution_x','resolution_y','resolution_percentage','fps','fps_base')),
        (scene.cycles,before.cycles,('samples','max_bounces','diffuse_bounces','glossy_bounces',
            'transmission_bounces','transparent_max_bounces','use_denoising','use_adaptive_sampling')),
        (scene.view_settings,before.view_settings,('view_transform','look','exposure'))):
        for key in keys:setattr(obj,key,getattr(src,key))
    scene.frame_start=1;scene.frame_end=1080
    scene.render.filepath='//Renders/TVPDC-'
    for group in groups:scene.collection.children.link(group)
    for first,title,obj in tracks:
        scene.timeline_markers.new(title,frame=first).camera=obj
    scene.camera=tracks[0][2]
    scene.frame_set(1)
    return scene

def allowed(options):
    mode,facade=options
    return {'proposed','parameters'} if mode=='parameters' else {'proposed','illustration',mode,facade}

def attach_music(scenes):
    # The sequencer strip and Sound have independent resource paths.
    # Share one packed MP3 across all proposed scenes.
    track=None
    for scene in scenes:
        strip=scene.sequence_editor_create().strips.new_sound(
            'Thames Valley Blueprint','//Assets/Audio/'+MUSIC,1,1)
        if track is None:
            track=strip.sound
            track.pack()
        elif strip.sound!=track:
            duplicate=strip.sound
            strip.sound=track
            assert duplicate.users==0
            bpy.data.sounds.remove(duplicate)
        assert 0<=strip.frame_duration-scene.frame_end<=2
        strip.frame_final_duration=scene.frame_end
        strip.volume=.802
        strip.show_waveform=True
        scene.sync_mode='AUDIO_SYNC'


def build(base,target):
    if target.exists() or target.suffix!='.blend':
        raise ValueError('Choose a new .blend path to protect existing model edits.')
    # Stage the external resource beside a read-only copy so Blender stores
    # portable //Assets paths regardless of the source and target folders.
    with tempfile.TemporaryDirectory(dir=FOLDER) as tmp:
        stage=Path(tmp)
        audio=stage/'Assets'/'Audio'
        audio.mkdir(parents=True)
        shutil.copyfile(TRACK,audio/MUSIC)
        shutil.copyfile(base,stage/'base.blend')
        bpy.ops.wm.open_mainfile(filepath=str(stage/'base.blend'),load_ui=False)
        assemble(target)

def assemble(target):
    before=bpy.data.scenes[BEFORE]
    assert len(bpy.data.scenes)==1 and before['Source SHA256']==source_digest()
    before.frame_set(1)
    meta=json.loads((FOLDER/'study.json').read_text())
    print('Importing proposal packs',flush=True)
    campus_access(before)
    layers=build_layers(before,meta)
    horizon(before)
    shared=shared_collections(before,meta)
    gallery,track=cameras()
    scenes=[]
    for name,options in meta['scenes'].items():
        groups=[layers[k] for k,v in meta['layers'].items() if v['mode'] in allowed(options)]
        scenes.append(scene_for(before,name,options,[gallery,*groups,*shared],track))
    attach_music(scenes)
    note=bpy.data.texts.new(NOTE)
    note.write(json.dumps(meta,ensure_ascii=False,indent=1))
    welcome=bpy.data.texts.get('Start here · TVPDC') or bpy.data.texts.new('Start here · TVPDC')
    welcome.clear()
    welcome.write(START)
    pack_images()
    bpy.context.window.scene=scenes[0]
    scenes[0].frame_set(1)
    bpy.context.view_layer.update()
    workspace(scenes[0])
    target.parent.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    print('Packed',target,flush=True)


def mesh_max(obj):
    a=np.empty((len(obj.data.vertices),3),dtype='f')
    obj.data.vertices.foreach_get('co',a.ravel())
    return float(a[:,2].max()+obj.location.z)

def check_rotors(scene,rotor):
    # Verify the evaluated, saved node group, including the 45 s loop.
    def angles(frame):
        scene.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        return np.array([p.matrix_world.to_euler().z for p in graph.object_instances
                         if p.is_instance and p.parent and
                         p.parent.original.get('instancer')==rotor['prototype']])
    first=angles(1)
    assert len(first)==288
    for frame in (2,scene.frame_end+1):
        step=rotor['rpm']*math.tau*(frame-1)/(60*FPS)
        delta=angles(frame)-first-step
        assert np.abs(np.remainder(delta+math.pi,math.tau)-math.pi).max()<.0002
    scene.frame_set(1)

def check(target):
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    meta=json.loads(bpy.data.texts[NOTE].as_string())
    before=bpy.data.scenes[BEFORE]
    assert len(bpy.data.scenes)==6 and before['Source SHA256']==source_digest()
    assert len(bpy.data.sounds)==2 and before.sequence_editor.strips[0].sound.filepath.endswith('.wav')
    assert bpy.context.scene.get('Layout')=='kv33' and bpy.context.scene.get('Facade')=='fins'
    check_rotors(bpy.context.scene,meta['rotor'])
    for media in [*bpy.data.sounds,*(im for im in bpy.data.images if im.source=='FILE')]:
        assert media.packed_file and media.filepath.startswith('//'),(media.name,media.filepath)
    bpy.context.window.scene=before
    bpy.context.view_layer.update()
    inspect(before)
    distance={ob for ob in before.objects if ob.get('pack')=='horizon'}
    assert len(distance)==2 and all(not ob.visible_shadow for ob in distance)
    assert all({ob for ob in scene.objects if ob.get('pack')=='horizon'}==distance for scene in bpy.data.scenes)
    assert not any(ob.get('section')=='Horizon / Folds of the valley' for ob in before.objects)
    access={ob['section'] for ob in before.objects if ob.get('Existing access')}
    assert all(f'Undercrofts / B{i} shutter' in access for i in (1,2,4))
    assert all(f'Linkways / B{i}–B{i+1} retaining face' in access for i in (1,2))
    assert not any(ob.get('section','').startswith('Linkways / Bridge') for ob in before.objects)
    for name,options in meta['scenes'].items():
        scene=bpy.data.scenes['TVPDC · '+name]
        bpy.context.window.scene=scene
        bpy.context.view_layer.update()
        assert scene['Layout']==options[0] and scene['Facade']==options[1]
        strip,=scene.sequence_editor.strips
        assert strip.sound.packed_file.data==TRACK.read_bytes()
        assert strip.frame_final_duration==scene.frame_end and strip.frame_final_start==1
        banks=[o for o in scene.objects if o.get('instancer')==meta['rotor']['prototype']]
        assert sum(len(o.data.vertices) for o in banks)==(0 if options[0]=='parameters' else 288)
        assert scene.world==before.world and scene.camera and len(scene.timeline_markers)==6
        assert sum('Bookmark' in ob for ob in scene.objects)==len(BOOKMARKS)
        active={key for key,v in meta['layers'].items() if v['mode'] in allowed(options)}
        rooms={obj['section'] for obj in scene.objects if obj.get('pack')=='dc-halls'
               and obj.get('detail')==2 and 'Data hall' in obj.get('section','')}
        expected={f'IP-010{n%3} · Data hall {n+1:02}' for n in range(12)}
        assert rooms==(set() if options[0]=='parameters' else expected)
        present=set();vehicles=0;maxima={}
        canopies={}
        for obj in scene.objects:
            assert not obj.get('Existing access')
            assert not any(k in obj for k in ('Drive','Driving','Hub','Indicator'))
            tag=obj.get('pack','')
            if 'prototype' in obj:continue
            if 'linked' in obj or 'instancer' in obj:
                key=obj.get('linked',obj.get('instancer'))
                if key.startswith('canopy-') and tag.startswith('dc-site-'):
                    canopies[tag]=canopies.get(tag,0)+len(obj.data.vertices)
                if key.startswith(('Estate-','Hatch-','Saloon-')):
                    assert obj.animation_data is None
                    vehicles+=1 if 'linked' in obj else len(obj.data.vertices)
                if 'instancer' in obj:assert obj.modifiers[0].node_group
            elif not obj.get('Fountain'):
                assert tag not in meta['existingOnly'], (tag,obj.name)
                if tag in active:maxima[tag]=max(maxima.get(tag,-100),mesh_max(obj))
            if 'scheme' in obj:present.add(tag)
        assert active==present and vehicles==(131 if options[0]=='parameters' else 150), (present^active,vehicles)
        if 'dc-site-common' in active:
            variant=options[0]
            assert canopies=={'dc-site-common':193,'dc-site-'+variant:7 if variant=='kv33' else 3}
        caps=({'parameters':31} if options[0]=='parameters' else
              {'office':23,'halls':23,'cooling':27.23,'fuel':17,'vessels':10.5,'backup':31,
               'grid-'+options[0]:10.5,options[1]:31})
        for tag,z in caps.items():
            assert abs(maxima['dc-'+tag]-z)<.002,(tag,maxima['dc-'+tag],z)
        for cut in TOUR:
            for fraction in (0.,.5,.9):
                frame=1+round((cut[0]+(cut[1]-cut[0])*fraction)*FPS)
                scene.frame_set(frame)
                eye,aim,lens=shot(cut,fraction)
                camera=scene.camera
                assert camera.name.endswith(cut[2])
                assert (Vector(eye)-camera.location).length<.01 and abs(camera.data.lens-lens)<.002
                assert (camera.rotation_euler.to_matrix()@Vector((0,0,-1))).dot((Vector(aim)-Vector(eye)).normalized())>.99999
        scene.frame_set(1)
        print(name,'·',len(present),'layers ·',vehicles,'stationary cars · 6 verified camera passes',flush=True)
    print('Verified six scenes and all packed media',flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=FOLDER/'existing.blend')
    parser.add_argument('--out',type=Path,default=FOLDER/'TVPDC.blend')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out=args.out.resolve()
    if not args.check:build(args.source.resolve(),out)
    check(out)

if __name__=='__main__':main()
