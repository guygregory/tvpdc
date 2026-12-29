"""Bake soft occlusion on the editable façade detail for live lighting.

Occlusion has no time of day or sun angle. Ray lengths are capped at 2.5 m
to preserve the changing atmosphere in shaded areas. There is no dependence
on the Blender renderer, GPU or internet once meshes are exported.
"""
from pathlib import Path
import sys,hashlib,json
import numpy as np
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
from palette import finishes
FOLDER=Path(__file__).resolve().parent/'.work'/'export'
HERO=['office'+str(k) for k in (1,2,3,4,5)]
KEYS=HERO+['lake','court','neighbours','gate','gateway']
def make_ao(names,geometry=None):
    ref=hashlib.sha256()
    scene=EmbreeScene()
    objects={}
    boxes=[]
    for key in geometry or KEYS+['terrain']:
        q=np.load(FOLDER/(key+'.npz'))
        xyz=q['p']
        objects[key]=(xyz,q['m'])
        ref.update(xyz.tobytes())
        boxes.append(TriangleMesh(scene,xyz))
    tag=ref.hexdigest()
    # Repeat a cosine-weighted spiral, rotated to each triangle normal.
    for key in names:
        p,m=objects[key]
        path=FOLDER/('ao-'+key+'.npz')
        if path.is_file() and str(np.load(path)['hash'])==tag:continue
        count=40 if key in HERO or key in ('dc-office','dc-fins','dc-louvres') else 16
        cases=np.zeros(len(p)*3,np.float32)
        for start in range(0,len(p),4096):
            end=min(start+4096,len(p))
            pts=p[start:end]
            normal=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
            normal/=np.maximum(1.e-10,np.linalg.norm(normal,axis=1,keepdims=True))
            axis=np.where(np.abs(normal[:,2:])>.97,[1,0,0],[0,0,1]).astype('f')
            u=np.cross(normal,axis)
            u/=np.maximum(1.e-10,np.linalg.norm(u,axis=1,keepdims=True))
            v=np.cross(normal,u)
            k=np.arange(count,dtype=np.float32);radius=np.sqrt((k+.5)/count)
            d=(np.sqrt(1.-radius**2)[None,:,None]*normal[:,None,:]+
               (radius*np.cos(k*2.39996))[None,:,None]*u[:,None,:]+
               (radius*np.sin(k*2.39996))[None,:,None]*v[:,None,:])
            # Move just inside each facet so one physical edge isn't mistaken
            # for a solid wall touching that facet.
            origin=.946*pts+.054*np.mean(pts,axis=1,keepdims=True)+normal[:,None,:]*.009
            x=origin.reshape(-1,3).repeat(count,axis=0).copy(order='C')
            dirs=d.repeat(3,axis=0).reshape(-1,3).copy(order='C')
            result=scene.run(x,dirs,dists=np.full(len(x),2.5,np.float32),query='DISTANCE')
            vote=np.maximum(0.,1.-np.sqrt(np.maximum(0.,result)/2.5))
            cases[3*start:3*end]=np.mean(vote.reshape(-1,count),axis=1)
        lut=np.rint(255.*np.clip(1.-.887*cases,.28,1.)).astype(np.uint8)
        # Quantise the very fine gradients to improve transfer size.
        lut=((lut.reshape(-1,3)//8)*8+7).astype(np.uint8)
        print(key,len(lut),'triangles, mean AO',round(lut.mean()/255.,3),flush=True)
        np.savez(path,ao=lut,hash=tag)
def bake(names):
    # Keep alternative envelopes, buildings and facades from casting baked
    # shadows onto each other. Sun shadows are computed live in the viewer.
    meta=json.loads((FOLDER/'catalogue.json').read_text()).get('study')
    def wanted(keys):return [k for k in keys if not names or k in names]
    if wanted(KEYS):make_ao(wanted(KEYS))
    if not meta:return
    layers=meta['layers']
    def mode(label):return [k for k,v in layers.items() if v['mode']==label]
    retained=mode('proposed')
    # The shared parking pack uses the same ground contact fields as the
    # rest of the site works. Keep it out of the architectural AO pass.
    common=[k for k in mode('illustration') if not k.startswith('dc-site-')]
    groups=[(retained[1:],retained+['office4','office5','neighbours']),
            (common,common+['dc-ground-kv33'])]
    for facade in ('fins','louvres'):
        groups.append((mode(facade),common+mode(facade)))
    for voltage in ('kv33','kv132'):
        groups.append((['dc-grid-'+voltage],common+mode(voltage)))
    for batch,geometry in groups:
        if wanted(batch):make_ao(wanted(batch),geometry)

if __name__=='__main__':bake(sys.argv[1:])
