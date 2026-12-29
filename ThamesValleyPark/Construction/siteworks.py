"""Fit the two pads into the existing campus and landscape, in metres.

Keep the original Blender meshes intact. Clip their evaluated survey triangles
at the work boundary once for all proposal scenes. Connect the replacement
surface to the actual triangulated edges, including on sloping approach roads.
"""
import math

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

from kit import indexed, codes, triangulate, spread
from design import (AXES, PLAN, MAIN, SUB, CUT, CUT_GRID, EDGE, G, EXPORT,
                    OPTIONS, CARS, PRESERVE, grade, old, part, projected, strips)
from access import Routes, Surface, gates, kerbs, lighting, paint_roads
import terrain

CACHED = np.load(EXPORT/'placements.npz')
PARKED = tuple(k for k in CACHED.files if k.startswith(CARS))

def surface_cut(tris,mats):
    """Cut at the exact line. Lift new edge nodes back onto the source face."""
    inside=sh.contains_xy(CUT_GRID,tris[:,:,0],tris[:,:,1])
    faces=sh.polygons(tris[:,:,:2])
    crossing=sh.intersects(CUT_GRID,faces) & ~sh.covers(CUT_GRID,faces)
    keep=~inside.any(axis=1)&~crossing
    fragments=[tris[keep]]
    finishes=[mats[keep]]
    seam=[]
    for face,m in zip(tris[crossing].astype(float),mats[crossing]):
        a,b,c=face
        normal=np.cross(b-a,c-a)
        if abs(normal[2])<1e-11:continue
        outside=sh.Polygon(face[:,:2]).difference(CUT_GRID)
        for v,t in triangulate(outside):
            if not len(t):continue
            z=a[2]-(v-a[:2])@normal[:2]/normal[2]
            xyz=np.column_stack((v,z))
            fragments.append(xyz[t])
            finishes.append(np.full(len(t),m))
            for x,y,h in xyz:
                u,w=AXES.inv(x,y)
                if EDGE.distance(sh.Point(u,w)) < .00002:
                    seam.append((u,w,h))
    return np.concatenate(fragments),np.concatenate(finishes),Join(seam)

class Join:
    def __init__(self,nodes):
        pts=np.unique(np.round(nodes,6),axis=0)
        self.s=sh.line_locate_point(EDGE,sh.points(pts[:,:2]))
        order=np.argsort(self.s)
        self.s=self.s[order]
        self.nodes=pts[order]
        self.outline=sh.LineString(np.vstack([self.nodes[:,:2],self.nodes[:1,:2]]))
        # Every change in direction is also a cut vertex.
        assert len(self.s)>50 and EDGE.hausdorff_distance(self.outline)<.001
    def ground(self,x,y):
        xy=sh.Point(x,y)
        distance=EDGE.distance(xy)
        if distance>.4:return grade(x,y)
        along=EDGE.project(xy)
        h=np.interp(along,self.s,self.nodes[:,2],period=EDGE.length)
        return h+(grade(x,y)-h)*min(1.,max(0.,(distance-.001)/.399))

def compact(draw,p,m):
    if not len(m):return
    v,t=np.unique(p.reshape(-1,3).astype(np.float32),axis=0,return_inverse=True)
    t=t.reshape(-1,3)
    # Welding coincident vertices exposes duplicated court markings and
    # touching end caps. Keep the first face in source order. Blender's mesh
    # validator can otherwise choose different copies on separate rebuilds.
    _,first=np.unique(np.sort(t,axis=1),axis=0,return_index=True)
    keep=np.sort(first)
    indexed(draw,v,t[keep],m[keep])

def retained(stage):
    source='Existing campus master and application perimeter'
    results={}
    for key in ('terrain','court','trees','lake','gateway'):
        pack=stage.pack('kept-'+key,'proposed','20 · Retained '+key,source)
        data=np.load(EXPORT/(key+'.npz'))
        p,m,detail=data['p'],data['m'],data['detail']
        if key=='terrain':
            p,m,seam=surface_cut(p,m)
            water=np.isin(m,[codes['Pond'],codes['Thames']])
            for label,test in (('Dry land',~water),('Water',water)):
                compact(pack.part('Beyond site · '+label),p[test],m[test])
        else:
            # Small street furnishings and painted lines are not a ground
            # skin. Remove faces touching the work area, including uprights.
            take=~sh.intersects_xy(CUT_GRID,p[:,:,0],p[:,:,1]).any(axis=1)
            if key=='gateway':
                take &= ~data['monument']
                panels=m==codes['Monument panel']
                assert panels.any() and not np.any(take&panels)
            for level in (0,1):
                use=take&(detail==level)
                compact(pack.part('Retained '+key+' · '+('detail' if level else 'form'),detail=level),
                        p[use],m[use])
        results[key]=len(m) if key=='terrain' else int(take.sum())
    for key,poses in CACHED.items():
        if key.startswith(PRESERVE+('dc:',)):continue
        away=~sh.intersects_xy(CUT_GRID,*poses[:,:2].T)
        for x,y,z,rx,ry,rz,sx,sy,sz in poses[away]:
            group=('Stationary cars' if key.startswith(CARS) else
                   'Lighting' if key.startswith('street') else
                   'Furniture' if key=='Park bench' else 'Planting')
            pack=stage.packs['dc-kept-'+('trees' if group=='Planting' else 'court')]
            pack.instance(key,(x,y,z),rz,(sx,sy,sz),group,ry,rx)
    print('Existing triangles outside work area',results,flush=True)
    return seam

def ground_mesh(pack,r,seam):
    mat=r.layout()
    # Surface vertices on the outline coincide with those of the cropped DTM.
    # Constrain every change of material, both pads and their toe lines.
    margin=MAIN.union(SUB)
    bank=margin.buffer(2.06,quad_segs=3).difference(margin).intersection(CUT)
    mat.update({'Grass':bank.difference(sh.union_all(list(mat.values()))).buffer(0)})
    spacing=[(CUT,2.71),(bank,1.3)]
    if r.drawn:spacing.append((r.channel,1.05))
    v,x,y,_,t,m=terrain.triangulation(CUT,mat,2.,spacing,
                                     join=seam.outline)
    use=sh.contains_xy(CUT,*np.mean(v[t],axis=1).T)
    t=t[use];m=m[use]
    z=np.fromiter((seam.ground(*p) for p in v),float)
    r.grade_approaches(v,z)
    if r.drawn:
        dist=sh.distance(r.swale,sh.points(v))
        z-=.24*np.maximum(0.,1.-(dist/2.6)**2)**2
    pts=np.column_stack((x*AXES.c-y*AXES.s,y*AXES.c+x*AXES.s,z))
    for label,test in [('Yard, bays and footways',np.isin(m,[codes[k] for k in
                         ('DC apron','DC setts','DC yard','Tarmac','Gravel','Flag','Concrete','Asphalt')]))]:
        terrain.portion(pack.part('01 · '+label),pts,t,m,test)
        terrain.portion(pack.part('02 · Slopes and planting beds'),pts,t,m,~test)
    d=cKDTree(pts)
    ux,uy,uz=seam.nodes.T
    gap=d.query(np.column_stack((ux*AXES.c-uy*AXES.s,uy*AXES.c+ux*AXES.s,uz)))[0]
    assert max(gap)<.003, max(gap)
    projected_area=sh.area(sh.polygons(v[t])).sum()
    assert abs(projected_area-CUT.area)<.1
    return Surface(v,z,t),int(len(t)),round(float(max(gap)),6)


def parking(pack,bays,mode):
    paint=part(pack,'03 · 72 marked parking bays')
    detail=part(pack,'04 · Eight accessible bays',1)
    # DAS 4.8 diagram shows ten symbols at the east and two near reception.
    # Other documents give different totals. These posts are illustrative.
    charging=part(pack,'04 · Charging posts · DAS diagram',1) if mode!='parameters' else None
    rng=np.random.default_rng(24101)
    occupied=(0,6,8,9,12,15,18,21,24,27,28,32,34,38,44,51,57,66,68)
    for i,g in enumerate(bays):
        x,y=g.centroid.coords[0]
        coords=list(g.exterior.coords)
        a,b=max(zip(coords,coords[1:]),key=lambda t:math.dist(*t))
        angle=math.atan2(b[1]-a[1],b[0]-a[0])%math.pi
        assert MAIN.covers(g.centroid)
        for a,b in zip(coords,coords[1:]):
            q=paint.on(AXES.along(a,b))
            q.top('Pale line',0.,-.047,math.dist(a,b),.047,G+.021)
        if 42<=i<=49:
            # Spacing of the bays nearest reception includes access strips.
            d=detail.at(x,y,G,angle-math.pi/2)
            d.top('Accessible',-.93,-.93,.93,.93,.027)
            d.polygon('Pale line',sh.Point(-.175,.636).buffer(.16,quad_segs=5),.035)
            seat=sh.LineString([(-.16,.47),(-.08,.014),(.32,.014),(.51,-.46),(.709,-.37)])
            d.polygon('Pale line',seat.buffer(.072,quad_segs=2),.036)
            d.top('Pale line',-.13,.192,.34,.278,.037)
            arc=sh.LineString([(-.19+.49*math.cos(u),-.26+.51*math.sin(u))
                               for u in np.linspace(1.9,5.86,14)])
            d.polygon('Pale line',arc.buffer(.063,quad_segs=2),.038)
            for v in spread(-2.3,1.51,.54):
                d.polygon('Pale line',[(1.32,v),(2.31,v+.71),(2.31,v+.82),(1.32,v+.11)],.023)
        if mode=='parameters':continue
        if i in occupied:
            key=PARKED[rng.integers(len(PARKED))]
            a=angle+AXES.a+(math.pi if i%3 else 0.)+rng.uniform(-.018,.018)
            pack.instance(key,(*AXES.xy(x,y),G+.025),a,1.,'Parked vehicles')
        if 6<=i<=15 or i in (48,49):
            d=charging.at(x,y,G,angle)
            u=2.91 if i<16 and i%2 else -2.91
            post=sh.Point(x+u*math.cos(angle),y+u*math.sin(angle))
            assert MAIN.contains(post) and PLAN[mode+'-drive'].distance(post)>.22
            assert PLAN[mode+'-parking'].distance(post)>.27
            d.block('DC screen',u,0,.65,.21,.281,1.3)
            d.block('DC pearl',u,0,1.11,.29,.39,.64)
            d.block('DC cavity',u,0,1.22,.301,.263,.17)
    # Cycle provision from DAS 4.8. Eight stands under the cantilever,
    # ten double-sided stands in a covered store beside the east wall.
    if mode=='parameters':return
    racks=part(pack,'05 · Cycle stands and shelter',1)
    for x,y,rot,n in ((-74.8,-11.89,-.312,8),(15.98,-34.37,math.pi/2,10)):
        d=racks.at(x,y,G+.03,rot)
        for j in range(n):
            for a in (-.416,.416):
                d.cyl('DC guard rail',j*1.24,a,0.,.84,.042,6)
            d.beam('DC guard rail',(j*1.24,-.416,.84),(j*1.24,.416,.84),.042,6)
        if n==10:
            d.box('DC aluminium',-.64,-1.39,2.47,11.82,1.39,2.62)
            for u in (-.46,3.5,7.5,11.68):
                for a in (-1.26,1.26):
                    d.block('DC grille',u,a,1.26,.096,.096,2.52)

def landscape(pack,r,surface,lights):
    from shapely.ops import nearest_points
    mode=r.mode
    g=PLAN[mode+('-green' if not r.drawn else '-crowns')]
    # Preserve compatible old trees, including trees on the strip of verge
    # re-meshed for the new footway. Always test the stem, not the canopy.
    from design import VERGE
    hazards=sh.union_all([r.keep_clear.buffer(1.65),MAIN.buffer(1.43),SUB.buffer(1.43),
                          r.channel,PLAN['parameters-pressure'].buffer(1.8),
                          sh.MultiPoint(lights).buffer(1.6)])
    cover=g.buffer(.9).union(VERGE).intersection(CUT)
    keep=projected(cover.difference(hazards))
    kept=0
    for key in CACHED.files:
        if not key.startswith('canopy-'):continue
        poses=CACHED[key]
        for x,y,z,rx,ry,rz,sx,sy,sz in poses[sh.contains_xy(keep,*poses[:,:2].T)]:
            u,v=AXES.inv(x,y)
            assert not r.keep_clear.contains(sh.Point(u,v))
            h=surface.height(u,v)
            pack.instance(key,(x,y,h),rz,(sx,sy,sz),'Retained tree cover',ry,rx)
            kept+=1
    if not r.drawn:return kept,0,0
    rng=np.random.default_rng(3301)
    trees=PLAN[mode+'-trees'].geoms
    # DAS 4.1 calls for new trees to stand off the fence. Move only the
    # few diagram symbols which fall in a clearance, to its closest edge.
    blocked=sh.union_all([r.roads.buffer(1.9),r.slots.buffer(1.45),r.walk.buffer(1.3),
                          r.fence.buffer(3.03),r.channel,sh.MultiPoint(lights).buffer(1.42)])
    available=CUT.difference(blocked)
    shifted=0
    for i,p in enumerate(trees):
        if not available.covers(p):
            q=nearest_points(p,available)[1]
            assert q.distance(p)<3.,(i,q.distance(p))
            p=q
            shifted+=1
        assert r.vehicles.distance(p)>1.4 and r.fence.distance(p)>2.99
        x,y=p.coords[0]
        w=rng.uniform(.42,.63)
        pack.instance(f'canopy-{i%8:02}',AXES(x,y,surface.height(x,y)),rng.uniform(0.,math.tau),
                      (w,w*rng.uniform(.9,1.13),w*rng.uniform(.86,1.18)),'Illustrative trees')
    beds=r.green.intersection(CUT).difference(MAIN.union(SUB))
    beds=beds.difference(r.keep_clear.buffer(.96)).difference(r.channel)
    beds=beds.difference(PLAN[mode+'-pressure'].buffer(1.11))
    beds=beds.difference(r.fence.buffer(.8))
    sh.prepare(beds)
    island=r.garden.buffer(-.83).difference(r.keep_clear.buffer(.79))
    for i,(x,y) in enumerate(rng.uniform(island.bounds[:2],island.bounds[2:],(152,2))):
        if not island.contains(sh.Point(x,y)):continue
        t=rng.uniform(.22,.43)
        pack.instance(f'thicket-{i%5:02}',AXES(x,y,G),rng.uniform(0.,math.tau),
                      (t,t,t*.81),'Eastern parking garden')
    for i,(x,y) in enumerate(rng.uniform(beds.bounds[:2],beds.bounds[2:],(2470,2))):
        if not sh.contains_xy(beds,x,y):continue
        key=f'thicket-{i%5:02}'
        t=rng.uniform(.31,.61)
        pack.instance(key,AXES(x,y,surface.height(x,y)),rng.uniform(0.,math.tau),
                      (t,t,t*.86),'Indicative shrubs')
    for i,distance in enumerate(np.arange(.3,r.swale.length,1.74)):
        x,y=r.swale.interpolate(distance).coords[0]
        x,y=np.array((x,y))+rng.uniform(-1.4,1.4,2)
        t=rng.uniform(.28,.66)
        pack.instance(f'reed-{i%3}',AXES(x,y,surface.height(x,y)),rng.uniform(0.,math.tau),
                      (t,t,t*.89),'Swale grasses')
    return kept,len(trees),shifted

def perimeter(pack,r,surface):
    posts=part(pack,'06 · Perimeter posts and rails')
    pales=part(pack,'07 · Perimeter bars',1)
    runs=r.fence.difference(r.gaps)
    assert r.roads.distance(runs)>.15
    for line in strips(runs):
        coords=list(line.simplify(.12).segmentize(2.58).coords)
        for a,b in zip(coords,coords[1:]):
            w=math.dist(a,b)
            if w<.06:continue
            lo,hi=surface.height(*a),surface.height(*b)
            frame=AXES.along(a,b)
            d=posts.on(frame)
            d.block('DC graphite mesh',0,0,lo+1.19,.095,.11,2.58)
            for z in (.28,2.36):
                d.bar('DC graphite mesh',(0.,0.,lo+z),(w,0.,hi+z),.075,.096)
            t=pales.on(frame)
            for x in spread(0,w,.209,False):
                h=lo+(hi-lo)*x/w
                t.block('DC graphite mesh',x,0.,h+1.31,.043,.055,2.44)
    wall=part(pack,'08 · Retaining wall interpretation')
    # Walls are dashed linework on the source. Trace their indicated runs
    # along the closest pad edges rather than leaving artificial gaps.
    runs=MAIN.boundary.intersection(r.walls.buffer(2.06)).difference(r.roads.buffer(.26))
    for line in strips(runs):
        pts=list(line.segmentize(1.88).coords)
        for a,b in zip(pts,pts[1:]):
            length=math.dist(a,b)
            if length<.028:continue
            d=wall.on(AXES.along(a,b))
            z=[old(*p) for p in (a,b)]
            bottom=min(G-.32,min(z)-.21)
            top=max(G+.23,np.mean(z)+.18)
            d.box('DC plinth',0.,-.18,bottom,length,.18,top)
            d.box('DC grey metal',0.,-.22,top,length,.22,top+.084)

def build_site(stage):
    seam=retained(stage)
    stats={}
    for o in OPTIONS:
        source={'parameters':'PP-0002','kv33':'IP-0001','kv132':'IP-0002'}[o]
        desc={'parameters':'Envelope','kv33':'33 kV','kv132':'132 kV'}[o]
        ground=stage.pack('ground-'+o,o,'10 · Platforms and approaches · '+desc,source+', PP-0001')
        details=stage.pack('site-'+o,o,'11 · Site works · '+desc,
                           source+', PP-0003, DAS 4.1–4.11, drainage fig. 9, lighting App. B')
        r=Routes(o)
        surface,triangles,margin=ground_mesh(ground,r,seam)
        parking(details,r.bays,o)
        perimeter(details,r,surface)
        kerbs(details,r,surface)
        gates(details,r,surface)
        paint_roads(details,r,surface)
        lights=lighting(details,r,surface)
        kept,added,shifted=landscape(details,r,surface,lights)
        stats[o]=dict(gradedTriangles=triangles,joinError=margin,retainedCanopies=kept,
                      treeSymbols=added,adjustedTrees=shifted,parking=len(r.bays),
                      openings=len(r.openings),crossings=len(list(r.crossings())) if r.drawn else 0)
        print(o,stats[o],flush=True)
    return stats
