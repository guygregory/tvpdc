"""Constrained triangulation of the measured terrain.
Paving, soil and road surfaces meet edge-to-edge. The buildings and landscape
share a project datum with the city mesh, with no arbitrary vertical exaggeration.
"""
from campus import *
from scipy.ndimage import map_coordinates
import triangle

def levels(x,y):
    g=grids()
    def interp(grid):return map_coordinates(g[grid[0]],[(y+grid[2])/grid[3],(x+grid[1])/grid[3]],order=1,mode='nearest')
    z=interp(('region',4700,1300,10))
    def smooth(a,b,c,d,e):return np.clip(np.minimum(np.minimum(x-a,b-x),np.minimum(y-c,d-y))/e,0,1)
    t=smooth(-1280,1040,-800,1310,50)
    z+=t*(interp(('district',1290,810,3))-z)
    t=smooth(-400,340,-355,385,25)
    z+=t*(interp(('site',405,360,1))-z)
    return z

def contour_segments(paths,precision=.01):
    a=shapely.union_all(paths,grid_size=precision)
    geoms=list(lines(a))
    pts,groups=shapely.get_coordinates(geoms,return_index=True)
    v,idx=np.unique(np.round(pts,4),axis=0,return_inverse=True)
    idx=idx.ravel()
    edge=np.stack([idx[:-1],idx[1:]],axis=1)
    edge=edge[(groups[1:]==groups[:-1])&(edge[:,0]!=edge[:,1])]
    return v,np.unique(np.sort(edge,axis=1),axis=0)

def triangulation(domain,material,step,spacing,join=None):
    borders=[join if join is not None else domain.boundary.segmentize(2. if step<5 else 32.)]
    if step>5:borders.append(NEAR.boundary.segmentize(2.))
    for i,(k,p) in enumerate(material.items()):
        if p.is_empty or p.area<.01:continue
        # The borders of distant town blocks can span a few hundred metres.
        borders.append(p.boundary.segmentize(step))
    v,edges=contour_segments(borders,.0001 if join is not None else .01)
    grid=[]
    for bounds,s in spacing:
        l,b,r,t=bounds.bounds
        y,x=np.mgrid[b+s*.5:t:s,l+s*.5:r:s]
        mask=shapely.contains_xy(bounds,x,y)
        grid.append(np.stack([x[mask],y[mask]],axis=1))
    q=np.vstack([v]+grid)
    # Sub-centimetre jitter prevents coincident nodes with exact road chainages.
    q[len(v):]+=np.random.default_rng(631).uniform(-.003,.003,(len(q)-len(v),2))
    print('Constrained network',len(v),'interior',len(q)-len(v),'edges',len(edges),flush=True)
    raw=triangle.triangulate(dict(vertices=q,segments=edges),'pQc')
    v=raw['vertices'];t=raw['triangles']
    X,Y=np.mean(v[t],axis=1).T
    if step>5:
        take=~shapely.contains_xy(NEAR,X,Y)
        t=t[take];X=X[take];Y=Y[take]
    idx=np.full(len(t),codes['Grass' if step<5 else 'Distant green'],np.uint16)
    for k,g in reversed(list(material.items())):
        if g.is_empty:continue
        if k=='Entrance verge':
            # Extend the lakeside lawn to the kerb. Across the road the verge
            # and island use the same grass as the rest of the roadside.
            for part in polys(g):
                turf='Lawn' if part.intersects(material['Lawn']) else 'Grass'
                idx[shapely.contains_xy(part,X,Y)]=codes[turf]
            continue
        shapely.prepare(g)
        idx[shapely.contains_xy(g,X,Y)]=codes[k]
    x,y=v.T
    z=levels(x,y)
    return v,x,y,z,t,idx
def portion(mesh,v,t,idx,mask):
    if not np.any(mask):return
    vs,fs=np.unique(t[mask],return_inverse=True)
    indexed(mesh,v[vs],fs.reshape(-1,3),idx[mask])

def close():
    s=setting()
    g=s['materials'].copy()
    for i in [40444652,390575784]:
        g['Thames']=g.get('Thames',Polygon()).union(water(i).intersection(NEAR))
    inner=box(-185,-212,205,215)
    v,x,y,z,t,idx=triangulation(NEAR,g,2.26,[(inner,2.83),(NEAR.difference(inner),5.12)])
    # Local levels. The pond is flat, with measured banks feathered into it.
    z+=.012
    contact=np.unique(t[idx==codes['Pond']])
    z[contact]=LAKE
    for i in [40444652,390575784]:
        p=water(i)
        low=shapely.intersects_xy(p.buffer(.08),x,y)
        z[low]=-6.645 if i==40444652 else float(np.median(z[low]))+.011
    v=np.column_stack([v,z])
    np.savez(WORK/'site'/'ground.npz',v=v,t=t,m=idx)
    p=Pack('terrain','10 | Campus ground')
    waterflag=np.isin(idx,[codes['Pond'],codes['Thames']])
    green=np.isin(idx,[codes[k] for k in ['Grass','Lawn','Greensward','Orchard','Planting bed']])
    near=(np.abs(np.mean(v[t,0],axis=1))<210)&(np.abs(np.mean(v[t,1],axis=1))<215)
    for group,test in [('Verge and slopes',green),('Paving and roads',~green&~waterflag)]:
        portion(p.part('Campus / '+group),v,t,idx,test&near)
        portion(p.part('Outer approaches / '+group),v,t,idx,test&~near)
    portion(p.part('Lake and pools / Water'),v,t,idx,waterflag)
    p.save()

def region_layers():
    cover=REGION.difference(NEAR)
    areas=defaultdict(list)
    for c,i,tag,pts,h in features():
        if c in ('row','house','deck'):continue
        if c=='road' or c=='rail':
            if tag.get('tunnel')=='yes' or tag.get('bridge')=='yes':continue
            l=LineString(pts)
            if not l.intersects(cover):continue
            if c=='rail':
                if tag.get('railway') not in ('rail','light_rail','tram'):continue
                mat='Chippings';w=2.
            else:
                hw=tag.get('highway')
                if not hw:continue
                if hw in PEDS:
                    if not l.intersects(box(-1560,-760,1060,1270)):continue
                    if l.length<15:continue
                    mat='Towpath'
                else:
                    if hw=='service' and (l.length<10 or tag.get('service')=='driveway'):continue
                    mat='City street'
                w=roadwidth(i,tag)*.5
            a=l.simplify(.85).buffer(w,quad_segs=1,join_style=2)
        elif c=='waterway':
            if tag.get('waterway') not in ('stream','canal','drain'):continue
            a=LineString(pts).simplify(.95).buffer(1.69 if tag.get('waterway')!='canal' else 3.67,quad_segs=1)
            mat='Thames'
        elif c in ('water','land'):
            a=Polygon(pts,h)
            if a.area<64:continue
            if not a.is_valid:a=a.buffer(0)
            val=tag.get('landuse') or tag.get('natural') or tag.get('leisure') or tag.get('amenity')
            mat='Thames' if c=='water' else ('Warehouse quarter' if val in ('commercial','retail','parking','industrial','brownfield','school','railway') else
                'Village' if val in ('residential','construction') else
                'Copse floor' if val in ('wood','forest','scrub') else
                'Fairway' if val in ('pitch','park','recreation_ground','garden','golf_course','grass') else
                'Meadow '+str(abs(i)%8) if val in ('meadow','farmland','farmyard','plant_nursery','allotments') else None)
            if not mat:continue
        else:continue
        if a.intersects(cover):areas[mat].append(a.simplify(.43))
    priority=['Thames','Chippings','City street','Towpath','Copse floor','Fairway','Village','Warehouse quarter']+['Meadow '+str(i) for i in range(9)]
    parts={}
    for k in priority:
        if k not in areas:continue
        p=shapely.union_all(areas[k],grid_size=.13).buffer(0)
        p=p.intersection(cover).simplify(.54 if k!='Thames' else .44)
        if not p.is_empty:parts[k]=p
    return parts
def district():
    cover=REGION.difference(NEAR)
    inner=box(-1180,-760,935,1080)
    parts=region_layers()
    print('Reading features',[(k,round(g.area)) for k,g in parts.items()],flush=True)
    v,x,y,z,t,idx=triangulation(cover,parts,26.,[(inner.difference(NEAR),13.67),(cover.difference(inner),32.7)])
    # Avoid rendering bridges in the terrain. They are separate meshes in city.py.
    iswater=idx==codes['Thames']
    wet=np.unique(t[iswater])
    # Most of this area is a floodplain. Median-filter over each broad reach.
    for i,p in enumerate(polys(parts['Thames'])):
        x0,y0,x1,y1=p.bounds
        if p.area<180.:continue
        hit=(x[wet]>=x0-.24)&(x[wet]<=x1+.24)&(y[wet]>=y0-.24)&(y[wet]<=y1+.24)
        candidates=wet[hit]
        select=candidates[shapely.intersects_xy(p.buffer(.176),x[candidates],y[candidates])]
        if len(select)<3:continue
        if p.area>100000. and x0<-3000:
            z[select]=np.interp(x[select],[-4700,-2330,-1960,-1100,-790,0,450],[-5.54,-5.67,-6.12,-6.21,-6.5,-6.69,-6.74])
        elif p.area>200000 and y1>1500:z[select]=-7.425
        else:
            m=np.quantile(z[select],.345)
            z[select]=np.clip(z[select],m-.04,m+.04)
    v=np.column_stack((v,z))
    p=Pack('valley','20 | Thames floodplain')
    distance=np.linalg.norm(np.mean(v[t,:2],axis=1),axis=1)
    for n,mask in enumerate((distance<855,distance>=855)):
        title=('Thames Valley Park' if n==0 else 'Reading and Caversham')
        portion(p.part(title+' / River, lakes and streams'),v,t,idx,mask&iswater)
        portion(p.part(title+' / Roads, fields and terrain'),v,t,idx,mask&~iswater)
    # Distant low-relief belts hide the ends of the measured area at eye level.
    d=p.part('Horizon / Folds of the valley')
    rng=random.Random(420)
    for a,b in zip(REGION.exterior.coords,list(REGION.exterior.coords)[1:]):
        n=round(hypot(b[0]-a[0],b[1]-a[1])/65)
        prev=None
        for i in range(n+1):
            x,y=pathmean(a,b,i/n)
            z=ground(x,y)
            row=[(x,y,z-5)]
            for j in (1,2,3,4,7):
                k=j*.389+1
                xx=(x+1700)*k-1700;yy=(y-700)*k+700
                row.append((xx,yy,lerp(z,63.,min(1,j*.36))+32*sin(xx/1541+yy/2183)+rng.uniform(-10,10)))
            if prev:
                for j in range(len(row)-1):
                    d.face('Distant green',prev[j],prev[j+1],row[j+1],row[j])
            prev=row
    p.save()
if __name__=='__main__':
    import sys
    if 'valley' not in sys.argv:close()
    if 'terrain' not in sys.argv:district()
