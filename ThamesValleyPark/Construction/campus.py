"""Construction set-out for paths, carriageways, courts and planting.
The same geometry is used to constrain the terrain and to exclude trees and cars.
"""
from sitegrid import *
from shapely.geometry import box,LineString,MultiLineString,Point
from shapely.ops import substring
from scipy.ndimage import gaussian_filter
from scipy.interpolate import CubicSpline
from dataclasses import dataclass
from collections import defaultdict

NEAR=box(-290,-270,290,290)
REGION=box(-4700,-1300,1300,2700)
SIGN_BEND=box(-205.,-43.6,-168.,-35.)
LAKE=-5.02
FRONT=[146466756,146466741,146466738,146466753,256100003]
REAR=[146466755,146466757,146466734,146466743,256100405,905915231,146466761]
LINKS=[97939360,97939353,1504691934,949040257]
HQ_IDS=[65410185,97939355,97939354,97939352,97939357]
BLOCK_IDS=HQ_IDS+LINKS
# The campus and its minor structures have their own meshes. Keep them
# out of both the town geometry and the new layouts' ground contact maps.
CONTEXT_EXCLUSIONS=frozenset(BLOCK_IDS+[146466748,1504095465,1504095451])
BACK_AISLES=[667883744,667883745,1245428321,667883747,667883748,667883749,848247668,667883754,667883752,
             672956794,672956795,672956796,848247665,1359296039,1359296040,1199232723,1199232724,1199232725,
             667883743,667883746,848247667,667883750,848247662,848247664,848247666,1359296041]
PEDS={'steps','bridleway','path','footway','pedestrian','cycleway','track'}
WIDTH={'motorway':9,'trunk':7.5,'primary':7.4,'secondary':7.3,'tertiary':6.8,'service':5.7,'unclassified':6.5,
       'residential':5.96,'cycleway':2.64,'pedestrian':3.2,'footway':1.8,'track':2.7,'path':1.45,'steps':1.62,'bridleway':2.2}
def roadwidth(i,t):
    hw=t['highway']
    if i in (1504095453,1504095454):return 3.94
    if i==424202597:return 6.6
    if i==134914357:return 6.72
    if i==146466744:return 2.26
    if t.get('service')=='parking_aisle':return 5.76
    if hw=='service' and t.get('name'):return 5.87
    w=WIDTH.get(hw.replace('_link',''),5.48)
    if t.get('oneway')=='yes' and w>4 and not t.get('lanes'):w*=.78
    if t.get('lanes','').isdigit() and int(t['lanes'])>2:w=int(t['lanes'])*3.24+.35
    return w
def merge(a):
    g=shapely.union_all(list(a),grid_size=.005)
    return g if g.is_valid else g.buffer(0)
def lines(g):
    if g.is_empty:return
    if g.geom_type in ('LineString','LinearRing'):
        if g.length>.01:yield g
    elif g.geom_type=='Polygon':
        yield from lines(g.exterior)
        for j in g.interiors:yield from lines(j)
    elif hasattr(g,'geoms'):
        for q in g.geoms:yield from lines(q)
def rect(f,x0,y0,x1,y1):return f.planar([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
def segment(f,x0,y0,x1,y1):return LineString([f.xy(x0,y0),f.xy(x1,y1)])
def smoothline(p,n=1):
    # Corner cutting only at bends. Preserve the ends at shared junctions.
    g=np.array(p,dtype=float)
    for _ in range(n):
        if len(g)<3:break
        a=g[1:-1];prev=g[:-2];nxt=g[2:]
        r=np.minimum(.206,3.75/np.maximum(1.,np.linalg.norm(a-prev,axis=1)))[:,None]
        t=np.minimum(.206,3.75/np.maximum(1.,np.linalg.norm(a-nxt,axis=1)))[:,None]
        g=np.vstack([g[0],np.stack([a+(prev-a)*r,a+(nxt-a)*t],axis=1).reshape(-1,2),g[-1]])
    return LineString(g)
def dir_at(line,d,delta=.48):
    a=line.interpolate(max(0,d-delta));b=line.interpolate(min(line.length,d+delta))
    return atan2(b.y-a.y,b.x-a.x)
def follow(line,station,side=0.):
    a=dir_at(line,station)
    p=line.interpolate(station)
    return Frame(p.x-side*sin(a),p.y+side*cos(a),0,a)
def sign_bend(streets):
    # The two road buffers meet in a tight dogleg below the roadside sign.
    # Round out that shoulder, matching the tangent at both ends. Keep one
    # edge for the asphalt, raised kerb, yellow lines and timber rail.
    section=streets.boundary.intersection(SIGN_BEND)
    if section.coords[0][0]>section.coords[-1][0]:section=section.reverse()
    x,y=np.asarray(section.coords).T
    slope=np.diff(y)/np.diff(x)
    curve=CubicSpline([x[0],-198.,-190.,-184.,-177.,x[-1]],
                      [y[0],-40.45,-42.27,-42.33,-41.34,y[-1]],
                      bc_type=((1,slope[0]),(1,slope[-1])))
    u=np.linspace(x[0],x[-1],1+ceil((x[-1]-x[0])/.25))
    bottom=SIGN_BEND.bounds[1]
    return Polygon([*zip(u,curve(u)),(x[-1],bottom),(x[0],bottom)])
def lodge_apron():
    # Flared corners and a continuous surface beneath the raised island.
    f=lodge_axes()
    return f.planar([(-15.5,-3.01),(-10.,-4.11),(-4.2,-5.17),(4.2,-5.18),(9.7,-4.42),
                     (15.2,-3.),(15.2,3.33),(8.44,4.65),(3.98,5.12),(-7.77,5.12),
                     (-9.86,5.51),(-11.328,7.911),(-12.,11.),(-15.5,7.42)])
def height(x,y):return ground(x,y)+.012
def zbed(x,y):return height(x,y)+.067
def on_ground(f,x,y,offset=0.):
    X,Y=f.xy(x,y)
    return X,Y,ground(X,Y)+offset
def grade(x,y,a,r=.96):
    cx=cos(a)*r;sy=sin(a)*r
    pitch=atan2(height(x-cx,y-sy)-height(x+cx,y+sy),2*r)
    roll=atan2(height(x-sy,y+cx)-height(x+sy,y-cx),2*r)
    return pitch,roll
def gate(i):
    # Depths of the two mapped aisles and length of the front court.
    return [(14.,31.51,39.23),(14.,31.4,39.5),(12.25,29.7,37.44),
            (11.37,29.16,37.21),(11.32,29.03,37.9)][i-1]
@dataclass
class Bay:
    x:float;y:float;angle:float;width:float;office:int
    zone:int=0;access:bool=False
    def frame(self):return Frame(self.x,self.y,0,self.angle)
    def polygon(self,pad=0.):
        return rect(self.frame(),-2.37-pad,-self.width/2-pad,2.37+pad,self.width/2+pad)
    def save(self):return [self.x,self.y,self.angle,self.width,self.office,self.zone,int(self.access)]
class Grounds:
    def __init__(self):
        self.pond=water(146466751)
        self.built=merge(list(foot.values())+[water(i) for i in LINKS])
        self.drives={};self.paths={};self.parks={}
        self.hedges=[];self.trees=[];self.bays=[]
        self.layer=defaultdict(list)
        self.domain=NEAR.buffer(8,join_style=2)
        self.byid={}
        self.collect()
        lanes=merge([line.buffer(w*.5,quad_segs=3) for line,w in self.drives.values()])
        self.lanes=lanes.union(lodge_apron())
        self.parking=merge(self.parks.values())
        self.court()
        self.rear()
        self.paths_kerb()
        self.trim()
    def collect(self):
        for c,i,t,p,h in features():
            if c not in ('road','land','row'):continue
            if not any(-505<x<506 and -500<y<500 for x,y in p):continue
            if c=='road':
                if not t.get('highway') or 'tunnel' in t:continue
                if i==146466750:continue
                isfoot=t['highway'] in PEDS
                line=LineString(p).simplify(.035)
                if i in (1504095453,1504095454):
                    # One-way access either side of the central lodge.
                    f=lodge_axes()
                    q=[f.inv(*a) for a in p]
                    y=3.036 if i==1504095453 else -3.088
                    q[1]=(-3.514 if i==1504095453 else 3.61,y)
                    q[-2]=(3.546 if i==1504095453 else -3.548,y)
                    line=smoothline([f.xy(*a) for a in q],2)
                if not line.intersects(self.domain):continue
                if i in [424202597,134914357,146466766]:line=smoothline(p,2)
                if i in [22817688,134914353,134914358]:line=smoothline(p,4)
                width=roadwidth(i,t)
                self.byid[i]=t
                if isfoot:
                    self.paths[i]=(line,width)
                    mat='Gravel' if t.get('surface') in ('compacted','unpaved','fine_gravel','gravel') else 'Concrete'
                    self.layer[mat].append(line.buffer(width*.5,quad_segs=3))
                else:
                    self.drives[i]=(line,width)
                    mat='Asphalt' if t['highway']!='service' else 'Tarmac'
                    self.layer[mat].append(line.buffer(width*.5,quad_segs=3))
            if c=='land' and t.get('amenity')=='parking' and t.get('parking') not in ('multi-storey','underground'):
                poly=Polygon(p,h).buffer(0)
                if not poly.intersects(self.domain):continue
                self.parks[i]=poly
                self.layer['Bay pavers' if i in FRONT else 'Tarmac'].append(poly)
            if c=='row' and t.get('barrier')=='hedge':
                g=LineString(p).intersection(self.domain)
                for j in lines(g):
                    self.hedges.append((j,.94,1.13 if j.centroid.y>-80 else .69))
        f=lodge_axes()
        self.layer['Tarmac'].append(lodge_apron())
        self.layer['Road blocks'].append(lodge_apron().intersection(rect(f,-11.13,.066,5.46,5.32)))
        # The loop road has a concrete footway behind the planted verge.
        for i,sign in [(424202597,1),(134914357,-1)]:
            l,w=self.drives[i]
            q=l.offset_curve(sign*(w/2+1.98),quad_segs=4)
            self.layer['Flag'].append(q.buffer(.925,quad_segs=2))
        # Add short stretches of paving around service courts and between offices.
        for i,poly in foot.items():
            plinth=poly.buffer(1.93,join_style=2).difference(poly.buffer(-.23,join_style=2))
            self.layer['Block'].append(plinth)
        for i in [97939360,97939353,1504691934,949040257]:
            self.layer['Flag'].append(water(i).buffer(1.345,join_style=2))
    def court(self):
        # Two side-by-side pairs of bays in each front court. Their chainage
        # follows the local building axis, trimming to the mapped boundary.
        for i,f in buildings.items():
            park=self.parks[FRONT[i-1]]
            da,db,depth=gate(i)
            link=rect(f,-1.84,-depth+.02,1.84,.21)
            self.layer['Flag'].append(link)
            self.layer['Flag'].append(rect(f,-6.22,-7.36,6.22,.45))
            # Tall beech at B1, lower clipped shrubs at the refurbished offices.
            for side in (-1,1):
                if i<=3:
                    l=segment(f,side*(4.09 if i<=2 else 5.51),-5.76,side*23.2,-5.76)
                    self.hedges.append((l,1.39,2.21 if i==1 and side<0 else 1.48))
                    self.layer['Planting bed'].append(l.buffer(1.21,quad_segs=3))
                elif i==5:
                    if side==-1:
                        for x in (-9.5,-13.8,-18.1,-22.4):
                            self.trees.append((*f.xy(x,-4.11),7.26,.72))
                            self.layer['Planting bed'].append(rect(f,x-1.83,-5.36,x+1.84,-2.74))
                    l=segment(f,side*6.71,-4.,side*(22.12 if side<0 else 15.38),-4.)
                    self.hedges.append((l,1.09,.726))
                else:
                    for x in [9.8,15.,20.8]:
                        self.trees.append((*f.xy(x*side,-4.85),5.22,.7))
                    self.hedges.append((segment(f,6.42*side,-4.73,22.78*side,-4.73),1.243,.822))
            # Bay centres offset outwards from each access aisle.
            for row,(y,direction) in enumerate([(-da+5.38,-1),(-da-5.46,1),(-db+5.46,-1),(-db-5.46,1)]):
                if i>=4 and row==0:
                    # Accessible cross hatching and a clear approach at HERE / NOW.
                    self.layer['Road blocks'].append(rect(f,-21,-da+1.8,21,-da+5.38).intersection(park))
                    continue
                for side in (-1,1):
                    x=2.7 if row==0 else 2.13
                    for j in range(17):
                        ada=(row==0 and j==0 and i<4) or (row==1 and j==0 and i>=4)
                        width=3.57 if ada else 2.49
                        center=(x+width/2)*side;x+=width
                        bay=Bay(*f.xy(center,y),f.a+direction*pi/2,width,i,0,ada)
                        g=bay.polygon(-.22)
                        if not park.buffer(.28).covers(g):continue
                        if self.lanes.intersection(g).area>.61 or link.intersects(g):continue
                        if row==0 and abs(center)<5.64:continue
                        self.bays.append(bay)
            # Narrow green island between the cars.
            for side in (-1,1):
                median=segment(f,2.15*side,-(da+db)/2,42*side,-(da+db)/2)
                for line in lines(median.intersection(park.buffer(-1.3)).difference(self.lanes.buffer(1.43))):
                    if line.length>1.33:self.layer['Planting bed'].append(line.buffer(.67,quad_segs=3))
    def rear(self):
        # Lay out the rear courts along the arc of the actual aisles.
        occupied=set();lane=merge([l.buffer(w*.5-.2,quad_segs=2) for l,w in self.drives.values()])
        shapes=[self.parks[i].buffer(.54) for i in REAR]
        legal=merge(shapes).difference(lane).difference(self.built.buffer(.35))
        shapely.prepare(legal)
        for i in BACK_AISLES:
            if i not in self.drives:continue
            line,w=self.drives[i]
            for side in (1,-1):
                for l in lines(line.offset_curve(side*(w*.5+2.545),quad_segs=3,join_style=2)):
                    if l.length<2.46:continue
                    N=floor(l.length/2.5);step=l.length/N
                    for j in range(N):
                        a=follow(l,(j+.5)*step)
                        bay=Bay(a.x,a.y,a.a-side*pi/2,2.44,0,1)
                        g=bay.polygon(-.115)
                        if not legal.covers(g):continue
                        ghost=bay.polygon(-.13)
                        cells={(round(x*1.55),round(y*1.55)) for x,y in (a.xy(s,t) for s in [-.956,0,.956] for t in [-2.06,-1.,0,1.,2.06])}
                        if cells&occupied:continue
                        bay.office=next((k+1 for k,q in enumerate(shapes) if q.covers(g)),0)
                        self.bays.append(bay);occupied|=cells
    def paths_kerb(self):
        # Form a single watertight edge around all the drivable surfaces.
        streets=merge([self.lanes,self.parking])
        streets=streets.buffer(.67,quad_segs=3).buffer(-.67,quad_segs=3).simplify(.035)
        shoulder=sign_bend(streets)
        streets=streets.union(shoulder)
        self.lanes=self.lanes.union(shoulder)
        self.layer['Asphalt'].append(shoulder)
        coast=NEAR.buffer(-.2)
        walk=merge(self.layer['Flag']+self.layer['Concrete']+self.layer['Gravel']+self.layer['Block'])
        self.footpaths=walk
        self.kernel=streets
        self.kerbs=streets.boundary.intersection(coast).difference(walk.buffer(.24))
        self.layer['Kerb'].append(self.kerbs.buffer(.091,quad_segs=2))
        self.layer['Tarmac'].append(streets)
        for l,w,h in self.hedges:self.layer['Planting bed'].append(l.buffer(w*.56,quad_segs=3))
        self.layer['Orchard'].append(water(146466737))
        self.layer['Lawn'].append(water(146466735))
        self.layer['Planting bed'].append(self.pond.buffer(.631,quad_segs=2).difference(self.pond))
        self.layer['Pond'].append(self.pond)
        # Keep the entrance outline as a terrain constraint. Removing it changes
        # the levels under the timber rail and the paint draped over the bend.
        self.layer['Entrance verge'].append(Polygon([
            (-225.,-52.),(-223.,-19.),(-214.,-2.),(-182.,-2.),(-160.,-17.),(-159.,-50.)]))
        self.layer['Shell red'].append(self.lanes.intersection(Polygon([
            (-199.1,-45.52),(-199.99,-39.9),(-214.72,-37.36),(-214.19,-48.02),(-199.1,-49.31)])))
    def trim(self):
        # Low to high priority. Partition at shared edges before triangulation.
        self.parts={}
        order=['Orchard','Lawn','Entrance verge','Block','Bay pavers','Tarmac','Asphalt','Shell red','Road blocks','Kerb','Gravel','Concrete','Flag','Planting bed','Pond']
        used=Polygon()
        for mat in reversed(order):
            shape=merge(self.layer[mat]).intersection(NEAR).buffer(0).simplify(.052)
            if mat=='Tarmac':
                shape=merge([q for q in self.layer[mat][:-1]]).intersection(NEAR).simplify(.05)
            if mat in ('Gravel','Concrete'):
                shape=shape.difference(self.lanes)
            g=shapely.difference(shape,used,grid_size=.01).buffer(0)
            if not g.is_empty:self.parts[mat]=g
            used=shapely.union(used,g,grid_size=.01)
        self.parts['Grass']=shapely.difference(NEAR,used,grid_size=.01).buffer(0)
    def cache(self):
        folder=WORK/'site'
        folder.mkdir(exist_ok=True,parents=True)
        d={'bays':[b.save() for b in self.bays],'trees':self.trees,
          'hedges':[[list(l.coords),w,h] for l,w,h in self.hedges],
          'kerbs':self.kerbs.wkb_hex,'drives':{k:[list(l.coords),w] for k,(l,w) in self.drives.items()},
          'paving':self.kernel.union(self.footpaths).wkb_hex,'built':self.built.wkb_hex,
          'materials':{k:g.wkb_hex for k,g in self.parts.items()}}
        (folder/'setting.json').write_text(json.dumps(d))
        print('Campus layout:',len(self.bays),'bays,',len(self.hedges),'hedges,',len(self.drives),'carriageways',flush=True)
@lru_cache(None)
def setting():
    src=WORK/'site'/'setting.json'
    if not src.exists():Grounds().cache()
    d=json.loads(src.read_text())
    for k in ['kerbs','paving','built']:d[k]=shapely.from_wkb(d[k])
    d['bays']=[Bay(*q) for q in d['bays']]
    d['drives']={int(k):(LineString(l),w) for k,(l,w) in d['drives'].items()}
    d['hedges']=[(LineString(l),w,h) for l,w,h in d['hedges']]
    d['materials']={k:shapely.from_wkb(v) for k,v in d['materials'].items()}
    return d
if __name__=='__main__':
    Grounds().cache()

@lru_cache(None)
def drape():
    from matplotlib.tri import Triangulation
    source=np.load(WORK/'site'/'ground.npz')
    v=source['v'];t=source['t'].astype(np.int32)
    tr=Triangulation(v[:,0],v[:,1],triangles=t)
    return tr.get_trifinder(),tr.calculate_plane_coefficients(v[:,2])

def surface(x,y):
    finder,p=drape()
    face=finder(x,y)
    a,b,c=p[face]
    return float(a*x+b*y+c) if face>=0 else ground(x,y)
def project(batch):
    # Vertices supplied with a relative Z are laid onto the final TIN.
    v=np.frombuffer(batch.vert,dtype=np.float32).reshape(-1,3)
    if not len(v):return
    x,y,z=v.T
    finder,p=drape()
    face=finder(x,y)
    a,b,c=p[face].T
    z+=np.where(face<0,0.,a*x+b*y+c)
    if np.any(face<0):
        q=np.where(face<0)[0]
        z[q]+=np.array([ground(x[i],y[i]) for i in q])
