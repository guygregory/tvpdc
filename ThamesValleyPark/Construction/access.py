"""Vehicle and pedestrian connections for the proposed layouts, in plan metres.

Drive, service and parking use the registered fills and bay rings. The DAS
access diagram sets out the walks, crossings and junction functions. Kerbs,
islands, paint, gates and street furniture are illustrative detailing.
"""
import math

import numpy as np
import shapely as sh
from shapely.ops import substring

from design import (AXES, BOOTH, CUT, EDGE, G, HALF_ROAD, MAIN, PARK_ROAD,
                    PLAN, S, SUB, grade, part, strips)
from kit import Frame, polys, spread


# IP-0002 also shifts repeated CAD linework by a few centimetres. Use
# IP-0001 for the common site and splice in just the eastern tie-in, where
# the emergency gate meets the longer 132 kV service road.
CROSSOVER=sh.box(57.7,-9.,70.,6.)
POWER_MARGIN=sh.union_all([SUB,PLAN['kv33-service'],PLAN['kv132-service']]).buffer(6.)


def eastern_change(key,area):
    return PLAN['kv33-'+key].difference(area).union(PLAN['kv132-'+key].intersection(area))


def mouth(fill):
    """Join the end of a plan fill to the exact, curved survey edge.

    The two independent sources differ by up to a metre at the road. Limit
    the tie-in to the outside lip and keep the swept throat of each junction.
    """
    outer=fill.intersection(PARK_ROAD.buffer(HALF_ROAD+1.18))
    lip=sh.points(sh.get_coordinates(outer))
    chain=sh.line_locate_point(PARK_ROAD,lip)
    road=substring(PARK_ROAD,chain.min(),chain.max())
    return fill.union(outer.union(road).convex_hull)


def stripe(a,b,w):
    return sh.LineString([a,b]).buffer(w/2,cap_style=2)


def bars(a,b):
    """Approximate position and orientation of the crossings in DAS 4.7."""
    path=sh.LineString([a,b])
    return sh.union_all([substring(path,t,t+.46).buffer(1.27,cap_style=2)
                         for t in np.arange(.18,path.length-.4,.92)])


class Routes:
    def __init__(self,mode):
        self.mode=mode
        self.drawn=mode!='parameters'
        prefix='kv33' if self.drawn else 'constraints'
        self.fence=PLAN[prefix+'-fence']
        self.walls=PLAN[prefix+'-walls']
        self.green=eastern_change('green',POWER_MARGIN) if mode=='kv132' else PLAN[mode+'-green']
        parking='kv33' if self.drawn else mode
        self.bays=[sh.Polygon(g) for g in PLAN[parking+'-parking'].geoms]
        assert len(self.bays)==72 and min(g.area for g in self.bays)>11.4
        self.slots=sh.union_all(self.bays)
        self.through=PARK_ROAD.buffer(HALF_ROAD)
        self.service=mouth(PLAN[mode+'-service'])
        self.drive=mouth(eastern_change('drive',CROSSOVER) if mode=='kv132' else PLAN[mode+'-drive'])
        # A hairline gap between independent CAD fills would otherwise
        # generate two continuous kerbs across the emergency turn-in.
        seam=self.drive.buffer(.31).intersection(self.service.buffer(.18))
        self.drive=self.drive.union(seam)
        # The illustrated entrance fill includes the island under the
        # security lodge. PP-0002 explicitly reserves this middle strip.
        island=BOOTH.planar([(-9.1,-1.6),(11.5,-1.6),(11.5,1.19),(-9.1,1.19)]).buffer(.38)
        refuge=next(sh.Polygon(h) for g in polys(self.drive) for h in g.interiors
                    if sh.Polygon(h).area<150)
        if self.drawn:
            self.island=island.union(refuge)
            self.drive=self.drive.difference(self.island)
        else:
            self.island=refuge
        # Where the turning head abuts an existing slope, keep the level
        # change on a narrow, faced bank beyond the outside kerb.
        self.batter=self.service.buffer(.57).difference(self.service.buffer(.22))
        self.batter=self.batter.intersection(EDGE.buffer(1.78)).intersection(sh.box(74.,-86.,115.,-16.))
        # The PDF's tree-symbol knockouts within the eastern parking
        # island are planting soil too.
        self.garden=MAIN.intersection(sh.box(34.,-40.68,63.87,-27.2))
        self.garden=self.garden.difference(self.slots.buffer(.21)).difference(self.drive)
        self.roads=sh.union_all([self.drive,self.service,self.through])
        self.vehicles=self.roads.union(self.slots)
        # Access for pedestrians from the reinstated lakeside footway
        # continues beside the staffed lodge to the office-side pavement.
        south=PARK_ROAD.buffer(-HALF_ROAD-2.12,single_sided=True)
        north=PARK_ROAD.buffer(HALF_ROAD+2.04,single_sided=True)
        self.public_walk=south.union(north).difference(self.through)
        west=self.drive.buffer(2.04,quad_segs=4).intersection(
            sh.Polygon([(-148,33),(-137,21),(-113,3.2),(-97,2),(-95,24),(-117,38),(-148,38)]))
        self.entry_walk=west.difference(self.drive).difference(self.through)
        self.apron=MAIN.difference(self.vehicles).intersection(sh.box(-126.,-34.61,34.,11.85))
        self.walk=sh.union_all([self.public_walk,self.entry_walk,self.apron]).difference(self.vehicles)
        self.keep_clear=sh.union_all([self.vehicles,self.walk,self.island])
        # Indicative grassed swales along the soft southern and eastern
        # margins (drainage strategy fig. 9). Keep both fixed pads intact.
        self.swale=sh.LineString([(-134.,-171.),(-100.,-180.),(-61.,-190.),
                                  (-27.,-197.),(6.,-194.),(32.,-181.),
                                  (63.,-154.),(93.,-125.)])
        self.channel=self.swale.buffer(2.6,quad_segs=4) if self.drawn else sh.Polygon()
        assert CUT.contains(self.channel) or self.channel.is_empty
        assert not self.channel.intersects(self.keep_clear.union(MAIN).union(SUB))
        # Outer gate, two parallel lanes at the lodge, and the separate
        # emergency crossover off the substation approach.
        self.openings=list(strips(self.fence.intersection(self.roads)))
        passage=BOOTH.planar([(-13.,5.),(12.,5.),(12.,7.3),(-13.,7.3)])
        self.gaps=self.roads.buffer(.21).union(passage).union(self.island.buffer(.36))
        for g in (self.roads,self.keep_clear,self.vehicles):sh.prepare(g)
        self.verify()

    def verify(self):
        # The entire ring, both public-road connections and both lanes past
        # the island must belong to the same connected piece of paving.
        assert len(list(polys(self.roads)))==1
        centre=62.5 if self.mode=='kv33' else 66.6
        crossing=sh.LineString([(47.,-4.94),(55.,-3.25),(centre,-2.3)])
        assert self.roads.covers(crossing.buffer(1.84)),self.mode
        assert crossing.intersects(self.service)
        for x,y in [(-121.,-66.),(-56.,-124.),(28.,-90.),(49.,-5.),(-66.,.6),
                    BOOTH.xy(0.,-3.92),BOOTH.xy(0.,3.81)]:
            assert self.roads.contains(sh.Point(x,y)),(self.mode,x,y)
        for x in (-31.,13.):
            # Across each former spur the footway must be uninterrupted.
            on_road=PARK_ROAD.project(sh.Point(x,20.))
            a=PARK_ROAD.interpolate(on_road-1.)
            b=PARK_ROAD.interpolate(on_road+1.)
            normal=Frame(*a.coords[0],a=math.atan2(b.y-a.y,b.x-a.x))
            assert self.walk.covers(normal.planar([(-2.,-5.2),(4.,-5.2),(4.,-3.6),(-2.,-3.6)]))
        assert len(self.openings)==4,[(p.length,p.bounds) for p in self.openings]
        assert min(p.length for p in self.openings)>3.

    def layout(self):
        # First material wins. Parking lines enclose full bays rather than
        # just hatching, so resolve overlaps with the drive in their favour.
        materials={
            'Asphalt':self.through,
            'DC setts':self.slots.buffer(.12,join_style=2),
            'Tarmac':self.service,
            'DC yard':self.drive,
            'Concrete':self.public_walk,
            'Flag':self.entry_walk.union(self.apron).union(self.island),
            'DC swale':self.channel,
            'DC plinth':self.batter,
            'Planting bed':self.green.intersection(MAIN).union(self.garden),
            'Gravel':SUB,
            'DC apron':MAIN,
            'Lawn':self.green,
        }
        return {m:p.intersection(CUT).buffer(0) for m,p in materials.items()}

    def grade_approaches(self,xy,z):
        """Blend the staffed entrance and the service ramp into their verges.

        The crossover stays level with MAIN. From there the service road
        climbs to SUB before turning. Never stretch a carriageway down
        the outer bank to meet the digital terrain at the seam.
        """
        def smooth(t):
            v=np.clip(t,0.,1.)
            return v*v*(3.-2.*v)
        # Follow the bend from the public road into the two parallel
        # lanes. The interpolation is common to both sides of the lodge.
        west=(xy[:,0]<-107.)&(xy[:,1]>-15.)
        p=sh.points(xy[west])
        x,y=xy[west].T
        along,_=BOOTH.inv(x,y)
        straight=G+.099*np.minimum(0.,along-13.22)
        north=-3.73+.099*np.maximum(0.,35.2-y)
        target=straight+smooth((y-12.)/14.)*(north-straight)
        blend=1.-smooth((sh.distance(p,self.drive.union(self.island))-.53)/4.2)
        blend*=smooth(sh.distance(p,self.through)/2.)*smooth(sh.distance(p,EDGE)/2.)
        blend[sh.covers(MAIN,p)]=0.
        z[west]+=blend*(target-z[west])
        select=(xy[:,0]>43.)&(xy[:,1]<16.)
        p=sh.points(xy[select])
        y=xy[select,1]
        d=sh.distance(p,self.service)
        width=np.clip(d+sh.distance(p,EDGE)-.14,.57,6.3)
        blend=(1.-smooth((d-.22)/(width-.22)))*smooth((16.-y)/11.)
        blend*=smooth(sh.distance(MAIN,p)/1.48)
        target=G+(S-G)*smooth((-y-6.3)/36.8)-.066*np.maximum(0.,y)
        z[select]+=blend*(target-z[select])

    def crossings(self):
        segments=[
            ((-82.,.72),(-82.,9.26)),((19.68,-13.65),(19.68,-5.32)),
            ((24.,-18.22),(32.7,-18.22)),
            ((-125.,-38.4),(-116.73,-38.4)),((24.,-38.4),(32.1,-38.4)),
            *(( (x,-128.38),(x,-118.37) ) for x in (-113.,-46.,20.)),
            (BOOTH.xy(15.6,-6.03),BOOTH.xy(15.6,5.62)),
        ]
        for a,b in segments:
            yield a,b,stripe(a,b,3.25).buffer(.69,cap_style=3)


class Surface:
    """Drape markings over the actual triangle planes, including junction slopes."""
    def __init__(self,xy,z,faces):
        self.tris=sh.polygons(xy[faces])
        self.tree=sh.STRtree(self.tris)
        self.xy=xy[faces]
        self.z=z[faces]

    def plane(self,i):
        a,b,c=self.xy[i]
        p,q,r=self.z[i]
        u,v=b-a
        w,t=c-a
        det=u*t-v*w
        if abs(det)<1.e-10:return lambda x,y:p
        dx=((q-p)*t-(r-p)*v)/det
        dy=((r-p)*u-(q-p)*w)/det
        return lambda x,y:p+(x-a[0])*dx+(y-a[1])*dy

    def height(self,x,y):
        ids=self.tree.query(sh.Point(x,y),predicate='intersects')
        return self.plane(ids[0])(x,y) if len(ids) else grade(x,y)

    def paint(self,draw,shape,material='Pale line',offset=.028):
        for patch in polys(shape):
            if MAIN.covers(patch):
                draw.polygon(material,patch,G+offset)
                continue
            ids=self.tree.query(patch,predicate='intersects')
            for i,p in zip(ids,sh.intersection(self.tris[ids],patch)):
                if p.area<.00002:continue
                z=self.plane(i)
                draw.polygon(material,p,lambda x,y:z(x,y)+offset)


def arrow(frame,x,y,sign):
    q=frame.child(x,y,a=0 if sign>0 else math.pi)
    return q.planar([(-1.38,-.12),(.29,-.12),(.15,-.54),(1.36,0.),
                     (.15,.54),(.29,.12),(-1.38,.12)])


def road_parts(pack,shared,r,shape):
    """Keep identical kerbs and road paint in a single Blender collection.

    Only the eastern approach needs a different surface to drape them on.
    Splitting at the same margin also keeps the rest of the road at the
    same level of detail when either compound comes into view.
    """
    if r.drawn:
        if r.mode=='kv33':yield shared,shape.difference(POWER_MARGIN)
        yield pack,shape.intersection(POWER_MARGIN)
    else:
        yield pack,shape


def paint_roads(pack,shared,r,surface):
    # Continue the original centre line with the same dash rhythm. Close
    # the edge lines at the redundant junctions, leaving two actual mouths.
    dashes=[substring(PARK_ROAD,t,t+1.92).buffer(.0515,cap_style=2)
            for t in np.arange(0.,PARK_ROAD.length-2.,6.36)]
    for sign in (-1,1):
        edge=PARK_ROAD.offset_curve(sign*(HALF_ROAD-.203))
        dashes.append(edge.difference(r.drive.union(r.service).buffer(.54)).buffer(.04,cap_style=2))
    for owner,shape in road_parts(pack,shared,r,sh.union_all(dashes).intersection(CUT)):
        surface.paint(part(owner,'10 · Park road and junction markings'),shape)
    if not r.drawn:return
    # The service ring's direction differs between transport material and
    # DAS 4.7. Use arrows only on the separated lanes next to the lodge.
    lines=[arrow(BOOTH,-5.4,3.49,1),arrow(BOOTH,-5.4,-3.93,-1)]
    for x,a,b in ((6.8,1.64,5.09),(12.6,-5.61,-2.12)):
        lines.append(stripe(BOOTH.xy(x,a),BOOTH.xy(x,b),.29))
    # The outward lanes join the public carriageway on the left.
    for x,y,angle,width,length in ((-138.62,33.3,-91.,3.76,8.6),
                                  (52.2,19.25,-59.,2.55,6.1)):
        f=Frame(x,y,a=math.radians(angle))
        lines.append(stripe(f.xy(-.22,0),f.xy(length,0),.13))
        for d in (-.21,.23):
            for t in np.arange(.14,width-.16,.85):
                lines.append(stripe(f.xy(d,-t),f.xy(d,-min(t+.51,width)),.17))
        u=-width*.5
        lines.append(sh.LineString([f.xy(*p) for p in ((2.,u-.75),(2.,u+.75),
                     (4.4,u),(2.,u-.75))]).buffer(.074,join_style=2))
    markings=sh.union_all(lines).intersection(r.drive.union(r.service)).difference(r.through)
    for owner,shape in road_parts(pack,shared,r,markings):
        surface.paint(part(owner,'12 · Lodge lanes and give way'),shape)
    if r.mode!='kv33':return
    hatches=part(shared,'11 · Walks and crossings · DAS 4.7')
    for a,b,_ in r.crossings():
        surface.paint(hatches,bars(a,b).intersection(r.drive).difference(r.slots.buffer(.09)))
        # Buff tactile paving at the dropped kerbs.
        for u,v in ((a,b),(b,a)):
            f=Frame(*u,a=math.atan2(v[1]-u[1],v[0]-u[0]))
            pad=f.planar([(-.72,-1.21),(.24,-1.21),(.24,1.21),(-.72,1.21)])
            surface.paint(hatches,pad.difference(r.vehicles),'DC tactile')
    # West turning and loading apron. The circle in the drawing denotes
    # vehicle swept space. Keep it free of bollards, posts and road paint.
    loading=part(shared,'13 · Loading bays · DAS 4.11')
    for x in (-95.9,-91.35,-86.8):
        loading.top('Pale line',x-.067,-36.1,x+.067,-19.8,G+.023)
        loading.top('Pale line',x-.07,-19.9,x+1.,-19.77,G+.025)
    for x in np.arange(-96.25,-85.4,1.32):
        loading.polygon('Road yellow',stripe((x,-17.36),(x+.93,-18.68),.135),G+.023)
    for y in (-17.33,-18.72):
        loading.top('Road yellow',-96.4,y-.064,-85.36,y+.064,G+.024)
    for x in (-95.55,-91.32,-86.99):
        loading.cyl('Barrier ivory',x,-35.8,G-.06,G+1.13,.105,8)
        for z in (.61,.89):
            loading.cyl('Barrier red',x,-35.8,G+z,G+z+.135,.113,8)
    # Small kerbside traffic bollards protect the pedestrian threshold.
    for x in (-55.1,-53.2,-51.3,-49.4,-47.5,-45.6,-43.7):
        y=-17.91-(x+51.)*.192
        if r.vehicles.distance(sh.Point(x,y))<.51:continue
        loading.cyl('DC grille',x,y,G-.05,G+.88,.091,7)
        loading.cyl('DC aluminium',x,y,G+.73,G+.801,.1,7)


def kerbs(pack,shared,r,surface):
    flush=sh.union_all([g for _,_,g in r.crossings()]+[r.slots.buffer(.51),SUB.buffer(.22)])
    # Open the kerbs through service turn-ins and every parking aisle.
    edges=r.roads.boundary.intersection(CUT.buffer(-.10)).difference(flush)
    for owner,shape in road_parts(pack,shared,r,edges):
        d=part(owner,'09 · Dropped kerbs and footways',1)
        for line in strips(shape):
            if line.length<.63:continue
            points=list(line.simplify(.055).segmentize(1.92).coords)
            for a,b in zip(points,points[1:]):
                if math.dist(a,b)<.07:continue
                z=surface.height(*a)
                h=surface.height(*b)
                d.bar('Kerb',(*a,z+.013),(*b,h+.013),.175,.198)
    if r.batter.is_empty or not r.drawn:return
    guard=part(pack,'09 · Service road edge protection')
    for line in strips(r.service.buffer(.16).boundary.intersection(r.batter.buffer(.12))):
        if line.length<1.5:continue
        points=list(line.simplify(.08).segmentize(2.5).coords)
        heights=[surface.height(*p) for p in points]
        for q,h in zip(points,heights):
            guard.block('DC grey metal',*q,h+.34,.12,.12,.81)
        for a,b,lo,hi in zip(points,points[1:],heights,heights[1:]):
            guard.bar('DC guard rail',(*a,lo+.62),(*b,hi+.62),.092,.24)


def gates(pack,r,surface):
    """The staffed entrance has two clear lanes. The east gate slides
    alongside the fence so its open leaf never obstructs the service road.
    """
    if not r.drawn:return
    d=part(pack,'14 · Staffed entrance · raised barriers')
    for side,v in ((1,1.14),(-1,-1.53)):
        # UK left-hand traffic. Both drives remain clear in the model.
        x=8.63 if side>0 else 9.33
        point=BOOTH.xy(x,v)
        assert r.drive.distance(sh.Point(point))>.29
        post=d.at(*point,surface.height(*point),BOOTH.a)
        post.block('DC grille',0,0,.55,.45,.44,1.21)
        post.block('Barrier ivory',0,0,1.08,.48,.46,.32)
        post.beam('DC aluminium',(-.32,0,1.08),(.32,0,1.08),.098,10)
        post.block('Signal green',-.249*side,0,1.08,.037,.23,.094)
        for j in range(10):
            z=float(j)*.387
            post.bar('Barrier red' if j%2==0 else 'Barrier ivory',
                     (.30,side*.084*z,1.08+z),(.30,side*.084*(z+.387),1.08+z+.387),.114,.085)
        px,py=BOOTH.xy(x-1.84*side,v)
        h=surface.height(px,py)
        pad=d.at(px,py,h,BOOTH.a)
        pad.block('DC graphite mesh',0,0,.54,.184,.184,1.17)
        pad.block('Barrier ivory',0,0,1.12,.28,.28,.46)
        pad.block('DC cavity',0,side*.145,1.16,.204,.03,.26)
    for line in r.openings:
        if line.centroid.x<0 and line.length<8:continue
        a,b=sorted((line.coords[0],line.coords[-1]),key=lambda p:-p[1])
        length=math.dist(a,b)
        frame=Frame(*a,a=math.atan2(b[1]-a[1],b[0]-a[0]))
        east=a[0]>0
        work=part(pack,'15 · Emergency crossover · retracted gate') if east else d
        for u in (-.38,length+.38):
            x,y=frame.xy(u,0.)
            assert r.roads.distance(sh.Point(x,y))>.15
            h=surface.height(x,y)
            p=work.at(x,y,h,frame.a)
            p.block('DC grille',0,0,1.32,.265,.27,2.8)
            p.block('DC aluminium',0,0,2.74,.281,.291,.078)
            p.block('Barrier ivory',0,0,.93,.276,.277,.25)
            p.block('Barrier red',0,0,.93,.286,.286,.125)
        if not east:continue
        gate=work.at(*a,0.,frame.a)
        start=length+.26
        end=start+length+1.22
        z=max(surface.height(*frame.xy(t,.29)) for t in (start,end))
        stowed=stripe(frame.xy(start,.29),frame.xy(end,.29),.14)
        assert not r.roads.intersects(stowed)
        for h in (.28,1.28,2.49):
            gate.box('DC grille',start,.242,z+h-.055,end,.344,z+h+.056)
        for u in spread(start,end,.196):
            gate.block('DC graphite mesh',u,.29,z+1.38,.046,.063,2.21)
        for u in (start,end):
            gate.block('DC grille',u,.295,z+1.37,.103,.123,2.39)
        gate.bar('DC grille',(start,.35,z+.29),(end,.35,z+2.42),.07)
        gate.block('DC grey metal',end-.28,.42,z+.27,.74,.45,.67)


def lighting(pack,r,surface):
    """Lumenata Appendix B is a 132 kV plan. Re-space only its eastern
    service-road lamps when the shorter 33 kV access replaces that road.
    """
    import json
    from shapely.ops import nearest_points
    from design import SOURCES, CHECK

    if not r.drawn:return []
    design=json.loads((SOURCES/'alignment/lighting.json').read_text())
    assert design['overlaySha256']==CHECK['overlaySha256']
    assert design['height']==4 and design['kelvin']==2700
    mounts=[]
    for i,(x,y,theta) in enumerate(design['lanterns']):
        if r.mode=='kv33' and (1<=i<=4 or i>=52):continue
        mounts.append((*AXES.inv(x,y),theta-AXES.a))
    if r.mode=='kv33':
        for y in (18.,3.,-12.,-27.,-43.,-60.):
            cut=r.service.intersection(sh.LineString([(45.,y),(100.,y)]))
            mounts.append((cut.bounds[2]+.49,y,math.radians(-158 if y>-28 else -180)))
    shell=sh.union_all([PLAN['kv33-'+k] for k in ('halls','admin','electrical')])
    exclude=sh.union_all([r.vehicles.buffer(.39),r.fence.buffer(.26),
                          *(mask for _,_,mask in r.crossings())])
    poles=part(pack,'16 · Warm white lanterns · 4 m')
    fixtures=part(pack,'17 · Wall luminaires · 4 m')
    bases=[]
    for x,y,theta in mounts:
        p=sh.Point(x,y)
        mounted=shell.distance(p)<.68
        if not mounted and exclude.contains(p):
            q=nearest_points(p,exclude.boundary)[1]
            assert p.distance(q)<3.3,(x,y,p.distance(q))
            x,y=q.coords[0]
        z=G if mounted else surface.height(x,y)
        lamp=(fixtures if mounted else poles).at(x,y,z,theta)
        if mounted:
            lamp.box('DC grille',-.28,-.07,4.07,.68,.07,4.17)
        elif all(math.dist((x,y),pt)>.08 for pt in bases):
            # One bracket on each side of the same pole between bay rows.
            assert r.vehicles.distance(sh.Point(x,y))>.25
            lamp.cyl('DC grey metal',0,0,-.19,.32,.119,8)
            lamp.cyl('DC grille',0,0,.29,4.15,.079,7,.058)
            lamp.box('DC grille',0,-.044,4.08,.59,.044,4.165)
            bases.append((x,y))
        lamp.box('DC grille',.405,-.174,4.026,1.033,.174,4.177)
        # The emitter's downward-facing quad is also the reference for the
        # web halo and the baked pool of light. No extra point-light draws.
        lamp.face('DC warm lamp',(.498,-.139,4.),(.498,.139,4.),(.989,.139,4.),(.989,-.139,4.))
    return bases
