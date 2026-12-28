"""Package Blender output for a static host. No web server extensions.

Data is gzip-compressed, little-endian. A small JSON directory identifies
aligned arrays, scales and triangle cutoffs for each draw. XYZ columns and
traffic trajectory use integer differences. Positions stay in survey axes.
The loader and materials in docs/ are the other half of this format.
"""
import gzip,sys,json,struct
from pathlib import Path
import numpy as np
from palette import finishes, put
from splitter import web_splitter
from views import OVERVIEW,TEST
from sitegrid import buildings,foot
from wheels import BODY,WHEEL,HUBS,rolling_path
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'.work'/'export'
SITE=HERE/'.work'/'site'
OUT=HERE.parents[1]/'docs'/'assets'
OUT.mkdir(parents=True,exist_ok=True)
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
    elif key=='neighbours':needed=area>.98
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
    def motion(self,key,table,scale):
        d=np.diff(np.round(table.T*scale).astype(np.int32),axis=1,prepend=np.int32(0))
        assert abs(d.astype(float)).max()<2**31
        self.meta.append(dict(name=key,rows=len(table),width=table.shape[1],unit=scale,data=self.add(d,'i4')))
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

def groups():
    core=Bundle('campus')
    land=Bundle('landscape')
    far=Bundle('reading')
    geo=catalogue['geometry']
    for key in geo:
        a=np.load(SOURCE/(key+'.npz'))
        p,m,d=a['p'],a['m'],a['detail']
        ao_path=SOURCE/('ao-'+key+'.npz')
        ao=seamless_ao(p,m,np.load(ao_path)['ao']) if ao_path.exists() else None
        uv=a['uv'] if 'uv' in a else None
        if key=='gateway':
            p,m,d,ao=web_splitter(p,m,d,ao,K)
        if key in ['city','valley','terrain','court','neighbours','trees']:
            # Divide the context for frustum, distance and shadow culling.
            size={'city':512,'valley':512,'terrain':146,'court':135,'neighbours':262,'trees':165}[key]
            centre=p.mean(axis=1)
            ix,iy=np.floor(centre[:,:2].T/size).astype(np.int32)
            if key=='valley':
                # Combine the lowest-detail horizon ribbons in one call.
                edge=(ix < -10)|(ix > 2)|(iy < -3)|(iy > 5)
                ix[edge]=-12;iy[edge]=-4
            indices=1000*ix+iy
            target=core if key in ['terrain','trees','court'] else land if key=='neighbours' else far
            for pair in np.unique(indices):
                ids=indices==pair
                i=ix[ids][0];j=iy[ids][0]
                t=rank(key,p[ids],m[ids],d[ids]) if key in ('court','neighbours','trees') else None
                dst=land if key=='valley' and -2<=i<2 and -2<=j<2 else target
                dst.mesh(key,p[ids],m[ids],t,ao[ids] if ao is not None else None,tile=f'{i},{j}')
        else:
            part=land if key in poses.files else core
            t=rank(key,p,m,d)
            part.mesh(key,p,m,t,ao,uv)
    for key in poses.files:
        # Five centimetres or better on the distant vegetation.
        target=far if key.startswith('far-') else land
        target.motion('place/'+key,poses[key],1000 if target!=far else 100)
    for name,file in [('route','lane'),('gateFilm','gate-film'),('gateLive','gate-live')]:
        path=rolling_path(np.load(SITE/(file+'.npy')))[:-1]
        # Bounded phases avoid loss of precision in 32-bit browser tables.
        path[:,10:14]%=2*np.pi
        land.motion(name,path,10000)
    land.motion('lamps',np.array(json.loads((SITE/'lights.json').read_text())),1000)
    # Camera collision height lookup over surveyed campus terrain.
    from campus import drape
    finder,planes=drape()
    x,y=np.meshgrid(np.arange(-305,281),np.arange(-260,306))
    ix=finder(x,y)
    a,b,c=planes[ix].transpose(2,0,1)
    land.motion('ground',np.where(ix>=0,a*x+b*y+c,0.),100)
    manifest={
        'version':2,'views':catalogue['views'],'film':catalogue['film'],
        'overview':OVERVIEW,'gate':[TEST[i] for i in (132,131,134)],
        'booms':json.loads((SITE/'barriers.json').read_text()),
        'car':dict(body=BODY,wheel=WHEEL,hubs=HUBS),
        'buildings':[[[round(x,3),round(y,3)] for x,y in p.exterior.coords[:-1]] for p in foot.values()],
        'materials':[[name,*[f[k] for k in ('color','kind','rough','metal','texture','scale','emission')]] for name,f in finishes.items()],
        'bundles':{part.name:part.write() for part in (core,land,far)}
    }
    (OUT/'campus.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':'))+'\n')
    for frame in [core,land,far]:
        sizes=[d['sizes'] for d in frame.meta if 'sizes' in d]
        print(frame.name,np.sum(sizes,axis=0),flush=True)
if __name__=='__main__':groups()
