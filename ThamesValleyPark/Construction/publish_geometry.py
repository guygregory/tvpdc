"""Package Blender output for a static host. No web server extensions.

Data is gzip-compressed, little-endian. A small JSON directory identifies
aligned arrays, scales and triangle cutoffs for each draw. XYZ columns and
placements use integer differences. Positions stay in survey axes.
The loader and materials in docs/ are the other half of this format.
"""
import argparse,gzip,json,shutil,struct
from pathlib import Path
import numpy as np
from palette import finishes, put
from splitter import web_splitter
from insets import ribbon_windows, GLASS, WALL
from views import OVERVIEW
from sitegrid import APPROACH_LIGHTS,foot
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'.work'/'export'
OUT=HERE.parents[1]/'docs'/'assets'
# The entrance diffuser uses the same dusk switch as the street lights.
# Append web finishes so existing Blender material indices stay unchanged.
put('Bollard opal', 'f5f5f3', .49, surface='lamp')
put('Bollard yellow', 'ffc309', .42, surface='lamp')
put('Bollard blue', '132d76', .42, surface='lamp')
put('Bollard stud', '434341', .48, surface='sign')
put('Bollard green', '37732b', .48, surface='sign')
K=list(finishes)
catalogue=json.loads((SOURCE/'catalogue.json').read_text())
poses=np.load(SOURCE/'placements.npz')
def seamless_ao(p,m,values):
    # The two triangles in a milled sheet or single piece of glass must not
    # disagree about the light on their shared edge. Ray starts are inset
    # towards triangle centres and can otherwise land on opposite sides of
    # the same narrow mullion. Average per panel, not across a real joint.
    if values is None:return None
    v=values.copy()
    pairs=(m[:-1]==m[1:])&(p[:-1,0]==p[1:,0]).all(1)&(p[:-1,2]==p[1:,1]).all(1)
    # A triangle fan can share those indices too. Select parallelograms.
    same=pairs & np.all(np.abs((p[:-1,0]+p[:-1,2])-(p[:-1,1]+p[1:,2]))<.0003,axis=1)
    mask=np.flatnonzero(same)
    base=np.rint((v[mask].astype(float)+v[mask+1]).mean(axis=1)/2.)
    v[mask]=v[mask+1]=base[:,None]
    # A pane under a sloping roof consists of adjacent trapezoids. Use the
    # gaps in the bottom edge to separate panes, keeping one exposure per
    # sheet of glass without showing diagonal shadows at the triangle edges.
    tops=np.flatnonzero(pairs & ~same & (m[:-1]==K.index('Atrium')))
    tops=tops[p[tops,2,2]>p[tops,0,2]]
    joints=(np.diff(tops)!=2) | np.any(p[tops[:-1],1]!=p[tops[1:],0],axis=1)
    for pane in np.split(tops,np.flatnonzero(joints)+1):
        if len(pane)>1:
            faces=np.r_[pane,pane+1]
            v[faces]=np.rint(values[faces].mean())
    # Open up the reflection side of glass, particularly the shadowed
    # double-height atria. The angular streaks are drawn in the viewer.
    glazing=[i for i,k in enumerate(K) if finishes[k]['kind'] in ('glass','clear','spandrel')]
    glass=np.isin(m,glazing)
    v[glass]=np.uint8(106.+.585*v[glass])
    return v

def silhouette(key,p,m,tier):
    # Additional subset for software rendering and the distant skyline.
    key=key.removeprefix('dc-kept-')
    if not key.startswith(('office','Hatch','Estate','Saloon')) and key not in ('gate','gateway','neighbours','court','lake'):
        return tier==0
    area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)*.5
    name=np.asarray(K)[m]
    if key.startswith('office'):
        needed=(area>.21)|np.isin(name,['Atrium','Spandrel','Zinc','Matte silver'])
        needed|=np.isin(m,[i for i,k in enumerate(K) if finishes[k]['kind']=='sign'])
    elif key=='gateway':
        needed=(area>.043)|np.isin(name,['Monument panel','Satin plinth','Weathered oak'])
        needed|=np.isin(m,[i for i,k in enumerate(K) if finishes[k]['kind']=='sign' or k.startswith('Bollard ')])
    elif key=='gate':
        needed=(area>.014)|np.isin(name,['Hut grey','Hut glass'])
    elif key in ('lake','court'):needed=(area>.22)|np.isin(name,['Water','Lake','Accessible'])
    elif key=='neighbours':
        # The narrow wall returns around the inset windows close the
        # building. Keep them even on the coarsest software pass.
        needed=(area>.98)|np.isin(name,GLASS+WALL)
    else:needed=area>.081
    return needed&(tier==0)

class Bundle:
    def __init__(self,name):
        self.name=name;self.data=bytearray();self.meta=[]
    def add(self,a,ty):
        self.data+=b'\0'*(-len(self.data)%4)
        pos=len(self.data)
        self.data+=np.ascontiguousarray(a,dtype='<'+ty).tobytes()
        return pos
    def write(self):
        directory=json.dumps(self.meta,ensure_ascii=False,separators=(',',':')).encode()
        directory+=b' '*(-len(directory)%4)
        blob=struct.pack('<I',len(directory))+directory+self.data
        raw=gzip.compress(blob,compresslevel=7,mtime=0)
        (OUT/(self.name+'.bin')).write_bytes(raw)
        print(self.name,len(self.meta),'draws','%.2f MB → %.2f MB'%(len(blob)/1e6,len(raw)/1e6),flush=True)
        return len(raw)
    def table(self,key,table,scale,**metadata):
        d=np.diff(np.round(table.T*scale).astype(np.int32),axis=1,prepend=np.int32(0))
        assert abs(d.astype(float)).max()<2**31
        self.meta.append(dict(name=key,rows=len(table),width=table.shape[1],unit=scale,data=self.add(d,'i4'),**metadata))
    def mesh(self,key,p,m,tier,ao=None,uv=None,tile='',patch=None):
        q=2000 if key.startswith('office') else 1000
        # Quantisation needs special care on distant roofs and the terrain.
        # All contiguous layers use matching rounding at tile boundaries.
        if key in ('valley','city'):q=1000
        n=len(m)
        if n==0:return
        if tier is None:tier=np.zeros(n,np.uint8)
        small=silhouette(key,p,m,tier)
        order=np.argsort(tier+np.uint8(~small),kind='stable')
        desc={'name':key,'faces':n,'unit':q,'coarse':int(small.sum()),
              'sizes':list(map(int,np.cumsum(np.bincount(tier,minlength=3))))}
        if tile:desc['tile']=tile
        if patch is not None:desc['zone']=patch
        xyz=np.ascontiguousarray(np.rint(p[order].reshape(-1,3)*q),dtype='<i4')
        _,first,back=np.unique(xyz.view('V12').ravel(),return_index=True,return_inverse=True)
        permutation=np.argsort(first)
        vertices=xyz[first[permutation]]
        remap=np.empty_like(permutation)
        remap[permutation]=np.arange(len(first))
        index=remap[back.ravel()].astype('<i4')
        assert np.array_equal(vertices[index],xyz)
        def shuffle(values):
            # Signed differences encoded as unsigned zig-zag. Byte planes
            # improve gzip on highly repetitive architectural sections.
            d=np.diff(values,axis=0,prepend=np.int32(0)).astype('<i4')
            return ((d<<1)^(d>>31)).view(np.uint8).reshape(len(values),-1).T
        desc['vertices']=len(vertices)
        desc['xyz']=self.add(shuffle(vertices),'u1')
        desc['index']=self.add(shuffle(index),'u1')
        desc['mat']=self.add(m[order],'u1')
        if ao is not None:desc['ao']=self.add(ao[order],'u1')
        if uv is not None:desc['uv']=self.add(np.rint(uv[order]*255),'u1')
        self.meta.append(desc)

def rank(key,p,m,detail):
    # Triangle budgets are cumulative. Sign faces and all glass remain intact
    # in reduced detail for continuity during travel.
    area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)*.5
    tier=np.zeros(len(p),np.uint8)
    name=np.asarray(K)[m]
    key=key.removeprefix('dc-kept-')
    if key.startswith('dc-'):
        tier[(detail==1)&(area<.32)]=1
        tier[(detail==1)&(area<.022)]=2
        tier[np.isin(name,['Accessible','Pale line'])]=0
        if key.startswith('dc-site-'):
            tier[(area<.125)&(name=='DC graphite mesh')]=1
        if key.startswith('dc-grid-') or key=='dc-cooling':
            tier[(area<.06)&(detail==0)]=1
        if key in ('dc-fuel','dc-backup'):
            # At lake distances a 50 mm panel joint is only a small
            # fraction of a pixel. Keep the continuous panel underneath.
            tier[(detail==1)&(name=='DC grey metal')]=2
            tier[(detail==1)&(name=='DC blade')&(p[:,:,2].min(1)>17.5)]=2
        return tier
    if key.startswith('office'):
        tier[area<.077]=1;tier[(detail==1)&(area<.014)]=2
        tier[(detail==0)&(area>.012)]=0
        vital=[i for i,k in enumerate(K) if finishes[k]['kind'] in ('sign','lamp','glass','clear','spandrel','solar')]
        tier[np.isin(m,vital)]=0
        tier[name=='Matte silver']=0
    if key=='court':
        tier[(area<.051)&(detail==1)]=1
        tier[(area<.009)&(detail==1)]=2
        tier[np.isin(name,['Pale line','Road yellow','Accessible'])]=0
    if key in ['trees','neighbours','lake','gateway']:
        tier[(area<.091)&(detail==1)]=1
        tier[(area<.011)&(detail==1)]=2
    if key.startswith(('Saloon','Estate','Hatch')):
        tier[area<.037]=1;tier[area<.008]=2
        tier[np.isin(name,['Headlight','Brake','Vehicle 0','Windscreen'])]=0
        tier[(name=='Rubber')&(area>.018)]=0
    if key.startswith(('street','reed','hedge')):
        tier[area<.004]=1
        tier[name=='Road light']=0
    if key.startswith('thicket'):
        tier[(area<.019)&(name=='Twig')]=1
    if key.startswith('canopy'):
        tier[np.isin(name,['Twig'])]=2
        tier[(name=='Tree bark')&(area<.044)]=1
    return tier

def landscape_tables(land,mode=None):
    """Recover camera floors and light origins from the existing meshes.

    The Blender file contains the surfaces and linked light positions.
    Reading those lets a fresh checkout export without any of the former
    procedural construction caches or traffic simulation.
    """
    from embreex.rtcore_scene import EmbreeScene
    from embreex.mesh_construction import TriangleMesh
    scene=EmbreeScene()
    keys=('dc-kept-terrain','dc-ground-'+mode) if mode else ('terrain','valley')
    surfaces=[TriangleMesh(scene,np.load(SOURCE/(key+'.npz'))['p']) for key in keys]
    if not mode and 'horizon' in catalogue['geometry']:
        rim=np.load(SOURCE/'horizon.npz')
        surfaces.append(TriangleMesh(scene,rim['p'][rim['detail']==0]))
    def height(x,y):
        rays=np.column_stack((x.ravel(),y.ravel(),np.full(x.size,100.))).astype('f')
        direction=np.zeros_like(rays)
        direction[:,2]=-1
        result=100-scene.run(rays,direction,query='DISTANCE')
        # At coincident XY vertices on the campus/valley seam a vertical
        # ray can miss both triangle edges. Require a hit on both sides
        # within 1 mm and take the higher surface for camera clearance.
        missing=result<=-40
        if missing.any():
            delta=np.array([.0007,.0007,0],dtype='f')
            adjacent=[100-scene.run(rays[missing]+sign*delta,direction[missing],query='DISTANCE')
                      for sign in (-1,1)]
            if np.all(np.array(adjacent)>-40):result[missing]=np.max(adjacent,axis=0)
        if not np.all((result>-40)&(result<100)):
            raise ValueError('Missing terrain under camera clearance grid')
        return result.reshape(x.shape)
    lights=[]
    for name,high in [('street · curved column',1),('street · lantern',0)]:
        names=['dc:proposed:'+name,'dc:'+mode+':'+name] if mode else [name]
        for group in names:
            if group not in poses:continue
            for x,y,z,_,_,angle,*_ in poses[group]:
                lights.append((x,y,z,angle,high))
    x,y,angles=np.array(APPROACH_LIGHTS).T
    lights.extend(zip(x,y,height(x,y),angles,[1]*len(x)))
    if mode:
        from proposal_maps import luminaires
        lights.extend(luminaires(SOURCE,mode))
    elif catalogue.get('study'):
        # Use the cleaned planting list for Before as well. Otherwise
        # removed roadside trees would leave baked shadows on the road.
        from maps import ground_maps
        ground_maps(lights,OUT)
    land.table('lamps'+('/'+mode if mode else ''),np.array(lights),1000)
    if mode:
        # Include the retained B4 approach. Beyond this field the camera
        # uses the Before grid, which now has a deeper ramp at that corner.
        x,y=np.meshgrid(np.arange(-180,181),np.arange(-245,108))
        land.table('ground/'+mode,height(x,y),100,origin=[-180,-245],step=1)
        return
    # The detailed campus field gives centimetre clearance in close views.
    # The 10 m grid covers the valley and the photo stations outside campus.
    for name,west,south,east,north,step,unit in [
        ('ground',-305,-260,280,305,1,100),
        ('valley-ground',-4700,-1300,1300,2700,10,10)
    ]:
        x,y=np.meshgrid(np.arange(west,east+1,step),np.arange(south,north+1,step))
        land.table(name,height(x,y),unit,origin=[west,south],step=step)

def groups():
    OUT.mkdir(parents=True,exist_ok=True)
    core=Bundle('campus')
    land=Bundle('landscape')
    far=Bundle('reading')
    study=catalogue.get('study')
    proposal=Bundle('proposal') if study else None
    geo=catalogue['geometry']
    for key in geo:
        # The archived master includes two animated vehicles. Export parked instances only.
        if key in ('Road body','Road wheel'):continue
        a=np.load(SOURCE/(key+'.npz'))
        p,m,d=a['p'],a['m'],a['detail']
        ao_path=SOURCE/('ao-'+key+'.npz')
        ao=seamless_ao(p,m,np.load(ao_path)['ao']) if ao_path.exists() else None
        uv=a['uv'] if 'uv' in a else None
        context=key.removeprefix('dc-kept-')
        added=key.startswith('dc-')
        if key=='horizon':
            # Preserve byte-aligned UVs on the upright sections. The continuous
            # ground needs metre precision, so both renderers project it from XYZ.
            uv[d==0]=0
            assert np.all(np.any(uv[d==1]>0,axis=2))
            # Sort by grid bearing. Both tours look away from the seam at
            # north, so off-screen spans can be skipped within one draw.
            x,y=p.mean(axis=1).T[:2]
            order=np.argsort(np.arctan2(x,y)%(2*np.pi),kind='stable')
            far.mesh(key,p[order],m[order],None,uv=uv[order])
            shutil.copyfile(HERE/'Data/horizon.webp',OUT/'horizon.webp')
            continue
        if context=='gateway':
            p,m,d,ao=web_splitter(p,m,d,ao,K)
        if context in ('neighbours','city'):
            assert uv is None
            p,m,d,ao=ribbon_windows(context,p,m,d,ao)
        if context in ['city','valley','terrain','court','neighbours','trees'] or key.startswith(('dc-ground-','dc-site-')):
            # Divide the context for frustum, distance and shadow culling.
            size={'city':512,'valley':512,'terrain':146,'court':135,'neighbours':262,'trees':165}.get(context,102)
            centre=p.mean(axis=1)
            ix,iy=np.floor(centre[:,:2].T/size).astype(np.int32)
            if key=='valley':
                # Combine the lowest-detail horizon ribbons in one call.
                edge=(ix < -10)|(ix > 2)|(iy < -3)|(iy > 5)
                ix[edge]=-12;iy[edge]=-4
            indices=1000*ix+iy
            target=core if key in ['terrain','trees','court'] else land if key=='neighbours' else far
            if added:target=proposal
            for pair in np.unique(indices):
                ids=indices==pair
                i=ix[ids][0];j=iy[ids][0]
                t=rank(key,p[ids],m[ids],d[ids]) if context in ('court','neighbours','trees') or key.startswith('dc-site-') else None
                dst=land if key=='valley' and -2<=i<2 and -2<=j<2 else target
                dst.mesh(key,p[ids],m[ids],t,ao[ids] if ao is not None else None,tile=f'{i},{j}')
        else:
            part=proposal if added else land if key in poses.files else core
            t=rank(key,p,m,d)
            part.mesh(key,p,m,t,ao,uv)
    for key in poses.files:
        if key.startswith('dc:'):
            _,mode,name=key.split(':')
            proposal.table('add/'+mode+'/'+name,poses[key],1000)
            continue
        # Five centimetres or better on the distant vegetation.
        target=far if key.startswith('far-') else land
        target.table('place/'+key,poses[key],1000 if target!=far else 100)
    landscape_tables(land)
    bundles=[core,land,far]
    if study:
        bundles.append(proposal)
        for mode in study['obstacles']:landscape_tables(proposal,mode)
        from proposal_maps import build_contacts
        build_contacts(OUT,SOURCE,study,poses)
    assert len(finishes)<=256
    manifest={
        'version':4 if study else 3,'views':catalogue['views'],'film':catalogue['film'],
        'overview':OVERVIEW,
        'booms':catalogue['booms'],
        'buildings':[[[round(x,3),round(y,3)] for x,y in p.exterior.coords[:-1]] for p in foot.values()],
        'materials':[[name,*[f[k] for k in ('color','kind','rough','metal','texture','scale','emission')]] for name,f in finishes.items()],
        'bundles':{part.name:part.write() for part in bundles}
    }
    if study:manifest['study']=study
    (OUT/'campus.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':'))+'\n')
    for frame in bundles:
        sizes=[d['sizes'] for d in frame.meta if 'sizes' in d]
        print(frame.name,np.sum(sizes,axis=0),flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT,help='Write the scene files to this directory')
    OUT=parser.parse_args().out
    groups()
