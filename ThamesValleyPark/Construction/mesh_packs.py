"""Load named construction batches and reusable mesh instances into Blender."""
import bpy
import numpy as np

def typelabel(tag):
    return 'B'+tag[-1]+' · ' if tag.startswith('office') else ''

class Assembler:
    def __init__(self,root,add,material,validate=False):
        self.root=root
        self.add=add
        self.material=material
        self.validate=validate
        self.prototypes={}
        self.groups={}

    def geometry(self,pack,entry):
        add,material,prototypes=self.add,self.material,self.prototypes
        q=np.load(self.root/pack['tag']/entry['file'])
        tag=pack['tag'];path=entry['name'];key=entry['prototype']
        name=typelabel(tag)+path.replace(' / ',' · ')
        mesh=bpy.data.meshes.new(name)
        pos=q['vert'].reshape(-1,3)
        org=np.zeros(3,dtype='f') if key else np.round((pos.max(axis=0)+pos.min(axis=0))*.5,3)
        pos-=org
        size=q['size'];n=len(size);loop=q['loop'];idx=q['mat']
        if self.validate:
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
        if self.validate and mesh.validate(verbose=False):print('  Cleaned',name,flush=True)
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

    def instancer(self,key):
        prototypes,groups=self.prototypes,self.groups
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
    def placements(self,pack,entry):
        add,prototypes=self.add,self.prototypes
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
            mod=ob.modifiers.new('Linked geometry','NODES');mod.node_group=self.instancer(key)
        else:
            for pose in poses:
                ob=add(key,proto.data,path)
                ob.location=pose[:3];ob.rotation_euler=pose[3:6];ob.scale=pose[6:9]
                ob['pack']=tag;ob['linked']=key;ob['section']=entry['group']
