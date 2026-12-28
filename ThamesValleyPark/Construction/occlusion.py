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
def make_ao(names):
    ref=hashlib.sha256()
    scene=EmbreeScene()
    objects={}
    boxes=[]
    for key in KEYS+['terrain']:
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
        count=40 if key in HERO else 16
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
if __name__=='__main__':make_ao(sys.argv[1:] or KEYS)
