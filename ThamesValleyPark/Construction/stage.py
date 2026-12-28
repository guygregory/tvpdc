"""Build the editable, native Blender scene from named construction packs.
Run from this folder with
  blender -b -t 4 --factory-startup -P stage.py -- --out ../Thames_Valley_Park.blend
"""
import sys,json,argparse,os,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Euler
ROOT=Path(__file__).resolve().parent
WORK=ROOT/'.work'
sys.path.insert(0,str(ROOT))
from finishes_blender import generate,rig,air
from palette import finishes
from parking import vary_parking

def args():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path)
    p.add_argument('--packs',nargs='*')
    p.add_argument('--check',nargs='*',type=int)
    p.add_argument('--samples',type=int,default=6)
    p.add_argument('--width',type=int,default=960)
    p.add_argument('--winter',action='store_true')
    p.add_argument('--validate',action='store_true')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

bpy.ops.wm.read_factory_settings(use_empty=True)
opts=args()
scene=bpy.context.scene
scene.name='Thames Valley Park'
scene.unit_settings.system='METRIC'
scene.unit_settings.length_unit='METERS'
scene['Datum']='OSGB36 / British National Grid. Origin E 474700, N 174200, elevation 42 m ODN'
scene['Summer foliage']=0.0 if opts.winter else 1.0
scene.id_properties_ui('Summer foliage').update(min=0.,max=1.,description='Set to zero to see the branching of the deciduous trees')
scene['Site']='Thames Valley Park, Reading'
scene['Credit']='Map data © OpenStreetMap contributors. LiDAR © Environment Agency. See References.'
scene.render.engine='CYCLES'
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.fps=24
scene.render.fps_base=1
scene.frame_start=1;scene.frame_end=1080
scene.render.use_file_extension=True
scene.render.use_persistent_data=True
scene.render.threads_mode='FIXED';scene.render.threads=4
scene.cycles.samples=48
scene.cycles.use_denoising=bpy.app.build_options.cycles and not bpy.app.binary_path.startswith("/usr/bin")
scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.029
scene.cycles.max_bounces=5
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=3
scene.cycles.transmission_bounces=4
# Preserve visibility through layered, bare twigs along the western boundary.
scene.cycles.transparent_max_bounces=88
scene.cycles.sample_clamp_indirect=4
scene.cycles.blur_glossy=.38
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.14
scene.render.filepath='//Renders/Thames-'
collections={'':scene.collection}
def collection(path):
    if path not in collections:
        parent,_,tail=path.rpartition(' / ')
        p=collection(parent)
        col=bpy.data.collections.new(tail)
        p.children.link(col)
        collections[path]=col
        if not parent:col.color_tag='COLOR_%02d'%((len(p.children)-1)%8+1)
    return collections[path]
def attach(ob,path):
    collection(path).objects.link(ob)
    return ob
def add(name,data,path):
    return attach(bpy.data.objects.new(name,data),path)
def cam(name,at,aim,lens=38,col='00 | Views and light / Still cameras'):
    camera=bpy.data.cameras.new(name)
    camera.lens=lens
    camera.clip_start=.12;camera.clip_end=12000
    camera.passepartout_alpha=1.
    ob=add(name,camera,col)
    pose(ob,at,aim,lens)
    return ob
def pose(ob,at,aim,lens=38):
    ob.location=at
    ob.rotation_euler=(Vector(aim)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    ob.data.lens=lens
    ob['Target']=list(map(float,aim))
    return ob

materials={}
def material(name):
    if name not in materials:materials[name]=generate(name)
    return materials[name]
prototypes={};groups={}
def typelabel(tag):
    return 'B'+tag[-1]+' · ' if tag.startswith('office') else ''
def geometry(pack,entry):
    q=np.load(WORK/pack['tag']/entry['file'])
    tag=pack['tag'];path=entry['name'];key=entry['prototype']
    name=typelabel(tag)+path.replace(' / ',' · ')
    mesh=bpy.data.meshes.new(name)
    pos=q['vert'].reshape(-1,3)
    org=np.zeros(3,dtype='f') if key else np.round((pos.max(axis=0)+pos.min(axis=0))*.5,3)
    pos-=org
    size=q['size'];n=len(size);loop=q['loop'];idx=q['mat']
    if opts.validate:
        assert np.isfinite(pos).all() and size.min()>=3 and size.sum()==len(loop)
        assert loop.max()<len(pos) and loop.min()>=0 and len(idx)==n
    mesh.vertices.add(len(pos));mesh.vertices.foreach_set('co',pos.ravel())
    mesh.loops.add(len(loop));mesh.loops.foreach_set('vertex_index',loop)
    mesh.polygons.add(n)
    start=np.zeros(n,dtype=np.int32)
    np.cumsum(size[:-1],out=start[1:])
    mesh.polygons.foreach_set('loop_start',start)
    used,ix=np.unique(idx,return_inverse=True)
    for i in used:mesh.materials.append(material(pack['materials'][int(i)]))
    mesh.polygons.foreach_set('material_index',ix.astype(np.int32))
    if 'uv' in q:
        layer=mesh.uv_layers.new(name='Canopy')
        layer.uv.foreach_set('vector',q['uv'])
    mesh.update(calc_edges=True)
    mesh.shade_flat()
    if opts.validate and mesh.validate(verbose=False):print('  Cleaned',name,flush=True)
    folder=pack['root']+' / '+path.rpartition(' / ')[0] if ' / ' in path else pack['root']
    ob=add(name,mesh,'99 | Mesh library / '+pack['root'] if key else folder)
    ob.location=org.tolist()
    ob['pack']=tag;ob['detail']=entry['detail'];ob['section']=path
    if key:
        ob['prototype']=key
        prototypes[key]=ob
    if entry['bevel']:
        bevel=ob.modifiers.new('Edge glints','BEVEL')
        bevel.width=entry['bevel'];bevel.segments=2;bevel.limit_method='ANGLE'
        bevel.harden_normals=True
    return ob

def instancer(key):
    if key not in groups:
        tree=bpy.data.node_groups.new('Planting · '+key,'GeometryNodeTree')
        tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
        tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        nodes=tree.nodes
        def node(kind,x,y):
            n=nodes.new(kind);n.location=(x,y);return n
        src=node('NodeGroupInput',-450,220)
        out=node('NodeGroupOutput',277,220)
        inst=node('GeometryNodeInstanceOnPoints',0,220)
        ref=node('GeometryNodeObjectInfo',-453,109)
        ref.inputs['Object'].default_value=prototypes[key]
        ref.inputs['As Instance'].default_value=True
        tree.links.new(src.outputs['Geometry'],inst.inputs['Points'])
        tree.links.new(ref.outputs['Geometry'],inst.inputs['Instance'])
        tree.links.new(inst.outputs['Instances'],out.inputs['Geometry'])
        for i,(label,to) in enumerate([('angles','Rotation'),('scale','Scale')]):
            att=node('GeometryNodeInputNamedAttribute',-455+i*225,-159)
            att.data_type='FLOAT_VECTOR';att.inputs['Name'].default_value=label
            tree.links.new(att.outputs[0],inst.inputs[to])
        groups[key]=tree
    return groups[key]
def placements(pack,entry):
    tag=pack['tag'];key=entry['key'];path=pack['root']+' / '+entry['group']
    proto=prototypes[key]
    poses=np.asarray(entry['poses'],dtype=np.float32)
    if len(poses)>32 or key.startswith(('canopy','grass','far-','hedge','reed','street','cluster')):
        mesh=bpy.data.meshes.new(key+' · placements')
        mesh.vertices.add(len(poses));mesh.vertices.foreach_set('co',poses[:,:3].copy().ravel())
        for a,label in [(3,'angles'),(6,'scale')]:
            layer=mesh.attributes.new(label,'FLOAT_VECTOR','POINT')
            layer.data.foreach_set('vector',poses[:,a:a+3].copy().ravel())
        mesh.update()
        ob=add('%s × %d'%(key,len(poses)),mesh,path)
        ob['pack']=tag;ob['instancer']=key;ob['section']=entry['group']
        mod=ob.modifiers.new('Linked geometry','NODES');mod.node_group=instancer(key)
    else:
        for pose in poses:
            ob=add(key,proto.data,path)
            ob.location=pose[:3];ob.rotation_euler=pose[3:6];ob.scale=pose[6:9]
            ob['pack']=tag;ob['linked']=key;ob['section']=entry['group']

def load():
    packs=opts.packs if opts.packs else sorted(m.parent.name for m in WORK.glob('*/index.json'))
    data=[json.loads((WORK/t/'index.json').read_text()) for t in packs]
    for pk in data:
        print('Building',pk['root'],flush=True)
        for ent in pk['meshes']:geometry(pk,ent)
    if prototypes:
        lib=collection('99 | Mesh library')
        lib.hide_render=True;lib.hide_viewport=True
    vary_parking(data,prototypes)
    for pk in data:
        for ent in pk['instances']:placements(pk,ent)
    return set(packs)

def diagnostics():
    frames={1:(-64.1,-56.85,-.03,186.36),2:(.67,-41.9,.50,199.68),3:(56.9,-5.05,1.,224.84),
            4:(95.15,66.25,1.15,257.64),5:(95.6,128.15,.28,280.83)}
    if 'terrain' not in available:
        bpy.ops.mesh.primitive_plane_add(size=920,location=(0,0,-1.02))
        bpy.context.object.data.materials.append(material('Lawn'))
    scene.render.resolution_x=opts.width;scene.render.resolution_y=round(opts.width*9/16)
    scene.cycles.samples=opts.samples
    scene.cycles.adaptive_threshold=.075
    scene.cycles.max_bounces=3
    scene.cycles.diffuse_bounces=1
    from views import TEST
    for k in opts.check:
        if k in TEST:
            scene.camera=cam('Study %d'%k,*TEST[k])
            scene.render.filepath=str(WORK/f'proof{k}.png')
            bpy.ops.render.render(write_still=True)
            continue
        i=k%10;view=k//10;x,y,z,angle=frames[i]
        a=math.radians(angle);u=math.cos(a);v=math.sin(a)
        def point(p):return x+u*p[0]-v*p[1],y+v*p[0]+u*p[1],z+p[2]
        at,aim,lens=[
          ((8,-38,3),(0,.6,6.8),24),
          ((-5,-16,1.5),(0,1.8,7.4),25),
          ((37,-48,32),(0,13,8.4),33),
          ((-57,79,36),(0,21,9),30),
          ((-3,-10,2.2),(0,2,3.4),24),
          ((0,-62,6.5),(0,0,7.2),39),
          ((-15.3,-14.7,1.66),(-14.7,-3.34,3.1),25),
          ((-9.7,-14.5,2.71),(-12.7,-4.5,1.31),53)][view]
        scene.camera=cam('Check %d'%k,point(at),point(aim),lens)
        scene.render.filepath=str(WORK/f'proof{k}.png')
        bpy.ops.render.render(write_still=True)

rig(scene,collection('00 | Views and light'))
air(scene)
available=load()
print('Blender scene:',len(bpy.data.objects),'objects,',len(bpy.data.materials),'materials',flush=True)
if opts.check:diagnostics()
if opts.out:
    path=opts.out.resolve();path.parent.mkdir(exist_ok=True,parents=True)
    from animate import make_film, motion, presentation
    make_film(scene,cam)
    motion(scene,add,prototypes)
    presentation(scene)
    scene.render.use_persistent_data=False
    scene.render.threads_mode='AUTO'
    bpy.ops.file.pack_all()
    for so in bpy.data.sounds:
        if so.filepath:
            so.filepath='//'+os.path.relpath(bpy.path.abspath(so.filepath),path.parent)
    bpy.context.preferences.filepaths.save_version=0
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath:
            im.filepath='//'+os.path.relpath(bpy.path.abspath(im.filepath),path.parent)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
