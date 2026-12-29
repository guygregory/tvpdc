"""Read the packed Blender master into triangle soup and linked placements.

Call using Blender's Python. The exported meshes are the editable data before
non-destructive bevel modifiers. The model remains Z up until display.
"""
import json,sys
from collections import defaultdict
from pathlib import Path
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from palette import finishes
from visit import BOOKMARKS, TOUR
OUT=ROOT/'.work'/'export'
OUT.mkdir(parents=True,exist_ok=True)
codes={n:i for i,n in enumerate(finishes)}

def array(src,key,shape,t=np.float32):
    a=np.empty(shape,t)
    src.foreach_get(key,a.reshape(-1))
    return a

def mesh_data(ob,block):
    m=ob.data
    m.calc_loop_triangles()
    v=array(m.vertices,'co',(len(m.vertices),3))
    ix=array(m.loop_triangles,'vertices',(len(m.loop_triangles),3),np.int32)
    poly=array(m.loop_triangles,'polygon_index',len(m.loop_triangles),np.int32)
    mat=array(m.polygons,'material_index',len(m.polygons),np.int32)
    pal=np.array([codes['Signal red' if ma.name.startswith('Gate LED') else ma.get('web_finish',ma.name)] for ma in m.materials],np.uint8)
    material=pal[mat[poly]]
    uv=None
    if m.uv_layers:
        data=m.uv_layers[0].uv
        vector=array(data,'vector',(len(data),2))
        loop=array(m.loop_triangles,'loops',(len(m.loop_triangles),3),np.int32)
        uv=vector[loop]
    if not ob.get('prototype') and not ob.get('Fountain') and 'Drive' not in ob:
        # Blender skips the world transform of objects hidden on frame 1.
        # The aerial tree cover is an unparented mesh in site coordinates.
        # Shared layers can belong exclusively to another scene. A root's
        # basis is valid even without that scene's evaluated dependency graph.
        root=not ob.parent and not ob.constraints
        frame=np.asarray(ob.matrix_basis if root else ob.matrix_world,dtype=np.float32)
        v=np.dot(v,frame[:3,:3].T)+frame[:3,3]
    face_data=(v[ix],material,uv,np.full(len(ix),ob.get('detail',0),np.uint8))
    if ob['pack']=='gateway':
        # Preserve the Blender grouping through the triangle cut. SG-1 also
        # contains the backing, pebbles and pad. The neighbouring entrance,
        # road furniture and trees are separate sections of the same mesh.
        face_data+=(np.full(len(ix),ob['section'].startswith('SG-1 /'),bool),)
    block.append(face_data)

def combine(key,group):
    table=zip(*group)
    data={k:np.concatenate(arr,axis=0) for k,arr in zip(('p','m','uv','detail','monument'),table) if arr[0] is not None}
    assert data['p'].shape[0]==len(data['m'])
    np.savez(OUT/(key+'.npz'),**data)
    return len(data['m'])

def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    s=bpy.data.scenes['TVPDC · Existing campus']
    bpy.context.window.scene=s
    bpy.context.view_layer.update()
    s.frame_set(1)
    parts=defaultdict(list)
    instances=defaultdict(list)
    arms=[]
    study=bpy.data.texts.get('TVPDC · Model index.json')
    study=json.loads(study.as_string()) if study else None
    objects=list(s.objects)
    if study:
        objects.extend(o for o in bpy.data.objects if 'scheme' in o and o.get('detail',0)<2)
    for ob in objects:
        if 'pack' not in ob:continue
        prefix='dc:'+ob['scheme']+':' if 'scheme' in ob else ''
        if 'instancer' in ob:
            m=ob.data;n=len(m.vertices)
            poses=np.column_stack((array(m.vertices,'co',(n,3)),
                       *(array(m.attributes[a].data,'vector',(n,3)) for a in ('angles','scale'))))
            instances[prefix+ob['instancer']].append(poses)
        elif 'linked' in ob:
            poses=np.array([list(ob.location)+list(ob.rotation_euler)+list(ob.scale)],np.float32)
            instances[prefix+ob['linked']].append(poses)
        else:
            k=ob.get('prototype',ob['pack'])
            if ob.get('Fountain'):
                # Keep local-space vertices at each moving pivot.
                k=ob['section'].split(' / ')[-1]
            if 'Drive' in ob:
                # The two arms are fixed parts of the existing entrance.
                # Store their actual transforms, with no motion tracks.
                assert ob.animation_data is None and abs(ob.rotation_euler.x)<1e-6
                k='Arm '+ob['Drive']
                arms.append(dict(name=ob['Drive'],pivot=list(ob.location),heading=ob.rotation_euler.z))
            if 'Indicator' in ob:k='LED '+ob['Indicator']
            mesh_data(ob,parts[k])
    summary={key:combine(key,v) for key,v in parts.items()}
    poses={k:np.concatenate(v) for k,v in instances.items()}
    assert all(k.split(':')[-1] in summary for k in poses)
    np.savez(OUT/'placements.npz',**poses)
    bookmarks=[]
    for ob in sorted((o for o in s.objects if 'Bookmark' in o),key=lambda o:o['Bookmark']):
        k=ob['Bookmark']
        bookmarks.append((BOOKMARKS[k][0],ob['Caption'],
            [list(ob.location),list(ob['Target']),ob.data.lens]))
    assert len(bookmarks)==len(BOOKMARKS)
    assert len(arms)==2 and not {'Road body','Road wheel'}.intersection(summary)
    info=dict(geometry=summary,views=bookmarks,film=TOUR,booms=arms)
    if study:
        assert all(tag in summary for tag in study['layers'])
        camera_scene=bpy.data.scenes['TVPDC · 33 kV · Vertical fins']
        for ob in camera_scene.objects:
            if 'Bookmark' not in ob:continue
            record=study['views'][ob['Bookmark']]
            record[1:]=[ob['Caption'],[list(ob.location),list(ob['Target']),ob.data.lens]]
        info['study']=study
    (OUT/'catalogue.json').write_text(json.dumps(info,ensure_ascii=False,indent=1))
    print('Triangles',sum(summary.values()),'placements',sum(len(v) for v in poses.values()))
    print('Materials',len(set(ob.name for ob in bpy.data.materials)))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file',type=Path,default=ROOT.parent/'TVPDC.blend')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    read(args.file.resolve())
