"""Shared drawing conventions for the independent TVPDC model.

Use projected drawings in metres. A rotation into the illustrated floor plan
makes the lake frontage the +Y side. Restore true grid north on *every* mesh.
The established campus origin and ODN datum have no correction.
"""
from pathlib import Path
import hashlib
import json
import math

import shapely as sh
from shapely.affinity import rotate, translate
from shapely.geometry import shape
from shapely.ops import substring

from campus import roadwidth, smoothline, way
from kit import Frame, Pack, WORK, polys
from sitegrid import ground, index
from study_views import ANGLE

ROOT = Path(__file__).resolve().parents[2]
STUDY = WORK / "proposal"
EXPORT = WORK / "export"
SOURCES = ROOT / "proposal"
GRID = (474700, 174200, 42)
AXES = Frame(a=math.radians(ANGLE))
RAW = (SOURCES / "review/data/site.geojson").read_bytes()
INFO = json.loads(RAW)
assert INFO["metadata"]["origin"] == list(GRID)
CHECK = json.loads((SOURCES / "alignment/registration.json").read_bytes())
SHEETS = json.loads((SOURCES / "alignment/floors.json").read_bytes())
assert CHECK["overlaySha256"] == SHEETS["overlaySha256"] == hashlib.sha256(RAW).hexdigest()

def local(g):
    return rotate(g, -ANGLE, origin=(0, 0))

def projected(g):
    return rotate(g, ANGLE, origin=(0, 0))

PLAN = {f["id"]: local(translate(shape(f["geometry"]), -GRID[0], -GRID[1]))
        for f in INFO["features"]}
LEVELS = {f["id"]: f["properties"] for f in INFO["features"]}
FLOOR = {k: local(shape(v)) for k, v in SHEETS["layers"].items()}
MAIN = PLAN['grade-main']
SUB = PLAN['grade-sub']
SITE = PLAN['application-boundary']
G = .5
S = 3.
TOP = {"halls":31., "flues":31., "admin":23., "electrical":23., "fuel":17.,
       "generators":17.5, "tanks":10.5, "sub":10.5}
OPTIONS = ('kv33', 'kv132', 'parameters')
# Geometry shared between the illustrative cases is fixed to IP-0001. The
# repeated building fills on IP-0002 vary very slightly at CAD export.
SHARED = ('halls', 'admin', 'electrical', 'generators', 'fuel', 'tanks', 'pressure')
ORIGINAL = ('office1','office2','office3','gate','LED Arrival','LED Departure',
            'Arm Arrival','Arm Departure','court','terrain','trees','lake','gateway')
CARS = ('Hatch-', 'Saloon-', 'Estate-')
PRESERVE = ('far-', 'cluster-')
SCENES = {
    '33 kV · Vertical fins': ('kv33', 'fins'),
    '33 kV · Horizontal louvres': ('kv33', 'louvres'),
    '132 kV · Vertical fins': ('kv132', 'fins'),
    '132 kV · Horizontal louvres': ('kv132', 'louvres'),
    'Submitted parameters': ('parameters', ''),
}
# Use the existing survey's smoothed road and width. Rebuild the frontage
# far enough to close both redundant junctions and reinstate the south
# footway (transport response, 18 December, §§2.61–62). This mesh seam
# includes the tie-ins outside the application boundary. SITE is unchanged.
PARK_ROAD = local(smoothline(way(424202597),2))
HALF_ROAD = roadwidth(424202597,index()[424202597][1])/2
FRONTAGE = substring(PARK_ROAD,PARK_ROAD.project(sh.Point(-162.,42.)),
                     PARK_ROAD.project(sh.Point(67.,37.)))
VERGE = FRONTAGE.buffer(-13.,single_sided=True)
STREET = FRONTAGE.buffer(HALF_ROAD+.38,cap_style=2).union(VERGE)
BOOTH = Frame(*PLAN['parameters-lodge'].centroid.coords[0],a=math.radians(-36))
# Allow space for the kerb where the eastern turning head touches the
# application line. The road itself keeps the width shown on the drawing.
SHOULDER = PLAN['kv132-service'].union(PLAN['parameters-service']).buffer(.68,quad_segs=3)
CUT = sh.union_all([SITE, MAIN, SUB, STREET, SHOULDER, *(PLAN[f'{o}-{k}'] for o in OPTIONS
                       for k in ('drive', 'service'))]).buffer(.07,quad_segs=2).simplify(.015)
CUT = max(polys(CUT),key=lambda q:q.area)
CUT = sh.Polygon(CUT.exterior)
CUT_GRID = projected(CUT)
for g in (CUT, SITE, MAIN, SUB, CUT_GRID):
    sh.prepare(g)
EDGE = CUT.boundary
assert all(z == LEVELS['parameters-'+k]['topLocal'] for k,z in TOP.items())

def ramp(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)

def old(x,y):
    return ground(*AXES.xy(x,y))

def grade(x,y):
    """Continuous indicative tie-ins from the two platforms to the old DTM.

    PP-0001 fixes levels inside the platforms. Transition widths, levels
    beyond them and the local connections are visual judgements only.
    """
    p=sh.Point(x,y)
    m = MAIN.distance(p)
    if m < .025: return G
    s = SUB.distance(p)
    if s < .025: return S
    existing=old(x,y)
    edge=EDGE.distance(p)
    if edge<.025 or not CUT.covers(p):return existing
    # Join the lodge / service approaches gently. At the rear the banks
    # meet the platform at the retaining wall rather than a long slope.
    approach=max(ramp((-98-x)/16)*ramp((y+30)/32),
                 ramp((x-49)/21)*ramp((y+80)/37))
    span=min(m,s)
    width=2.+7.*ramp((y+58)/28)
    width+=(34.-width)*approach
    if span >= width:return existing
    a=min(edge/(span+edge),1.-span/width)
    target=G+(S-G)*(m*m)/(m*m+s*s)
    h=existing+(target-existing)*a
    if y>-18 and x< -102:
        # Even crossfall through the two gate lanes. Blend the ramp into
        # existing levels at the bellmouth and the submitted level at MAIN.
        along,across=BOOTH.inv(x,y)
        blend=ramp((along+23)/10)*(1-ramp((abs(across)-6)/5))
        h+=blend*(min(G,G+(along-13.22)*.099)-h)
    if y>4:
        # Keep the reinstated pavement on the street profile. Transition
        # through the verge beyond it, leaving driveways to Routes.
        h=existing+ramp((PARK_ROAD.distance(p)-HALF_ROAD-2.12)/6.)*(h-existing)
    return h

def surfaces(g):
    for p in polys(g):
        yield sh.orient_polygons(p)

def sides(g):
    """Edges counterclockwise with the outward face towards local -Y."""
    for poly in surfaces(g):
        for ring in [poly.exterior,*poly.interiors]:
            for a,b in zip(ring.coords, list(ring.coords)[1:]):
                w=math.dist(a,b)
                if w > .002:yield AXES.along(a,b), w, a,b

def strips(line):
    if line.is_empty:return
    if line.geom_type in ('LineString','LinearRing'):
        yield line
    elif hasattr(line,'geoms'):
        for item in line.geoms:yield from strips(item)

class Stage:
    """Named editable parts, with explicit visibility in the Blender scenes."""
    def __init__(self):
        self.layers={}
        self.packs={}
    def pack(self,key,mode,title,source):
        tag='dc-'+key
        assert tag not in self.layers
        self.layers[tag]={"mode":mode,"name":title,"source":source}
        self.packs[tag]=Pack('proposal/'+tag,title)
        return self.packs[tag]
    def save(self,meta):
        for p in self.packs.values():p.save()
        meta.update(layers=self.layers,scenes=SCENES,existingOnly=ORIGINAL,
                    existingInstancesShared=PRESERVE,grid=GRID,sourceHash=CHECK["overlaySha256"])
        (STUDY/'study.json').write_text(json.dumps(meta,indent=1,ensure_ascii=False))

def part(pack,name,detail=0,bevel=0):
    return pack.part(name, AXES, detail, bevel=bevel)
