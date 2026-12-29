"""Optional refresh of the Reading landscape shared by all six scenes.

Run after read_blend.py, with a scratch directory for the survey downloads.
Keep Data/horizon.* for offline builds. See Data/README.md for sources.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

import cv2
import numpy as np
import osmium
from PIL import Image
import pyproj
import rasterio
from rasterio.features import rasterize
import requests
from scipy import ndimage as nd
import shapely as sh
import triangle

HERE = Path(__file__).resolve().parent
EAST, NORTH, DATUM = 474700, 174200, 42
RADIUS = 8000
WEST, SOUTH, EAST_EDGE, NORTH_EDGE = -4700, -1300, 1300, 2700
SOURCES = {}
AGENT = 'Thames Valley Park / independent 3D study / github.com/guygregory/tvpdc'


def fetch(path, url):
    if not path.exists():
        response = requests.get(url, timeout=180, headers={'User-Agent': AGENT})
        response.raise_for_status()
        path.write_bytes(response.content)
    SOURCES[path.name] = dict(source=url, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    return path


def survey(cache, key, product, step):
    """4 km WCS tiles. Both rasters start at the north-west pixel centre."""
    base = 'https://environment.data.gov.uk/spatialdata/lidar-composite-digital-' + product + '-1m/wcs?'
    info = fetch(cache / (key+'.xml'), base+'request=GetCapabilities&service=WCS&version=2.0.1')
    coverage = re.search(r'<(?:wcs:)?CoverageId>([^<>]+)', info.read_text())[1]
    size = 4000//step
    a = np.empty((4*size, 4*size), 'f4')
    for i in range(4):
        x = EAST-RADIUS+i*4000
        for j in range(4):
            y = NORTH+RADIUS-(j+1)*4000
            url = (base+f'service=WCS&version=2.0.1&request=GetCoverage&coverageId={coverage}'
                   f'&subset=E({x},{x+4000})&subset=N({y},{y+4000})&format=image/tiff&scalefactor={1/step}')
            path = fetch(cache / f'{key}-{x}-{y}-{step}.tif', url)
            with rasterio.open(path) as src:
                assert src.shape == (size, size) and src.crs.to_epsg() == 27700
                assert src.bounds == (x,y,x+4000,y+4000)
                a[j*size:(j+1)*size, i*size:(i+1)*size] = src.read(1)
    assert a.min() > 10 and a.max() < 300
    return a-DATUM


# Colours follow the campus town/roof, field and woodland palettes.
OPEN, PARK, FARM, ESTATE, YARD, WOOD, WATER, ROAD, RAIL, SHED, HOUSE = range(11)
PALETTE = np.array([
    [129,147,98], [118,156,80], [156,160,101], [135,143,99], [155,151,140],
    [77,100,58], [68,91,99], [116,116,118], [99,90,78], [173,174,174],
    [144,102,84], [113,107,103], [139,90,74], [126,121,118], [133,106,93],
], 'f4')


def landcover(cache):
    """Rasterise mapped areas with their holes, then transport and individual roofs."""
    paths = [fetch(cache / (county+'.osm.pbf'),
                   f'https://download.geofabrik.de/europe/united-kingdom/england/{county}-latest.osm.pbf')
             for county in ('berkshire', 'oxfordshire')]
    bounds = sh.box(EAST-RADIUS, NORTH-RADIUS, EAST+RADIUS, NORTH+RADIUS)
    grid = pyproj.Transformer.from_crs(4326, 27700, always_xy=True)
    factory = osmium.geom.WKBFactory()
    layers = {}
    widths = {'motorway':12, 'trunk':10, 'primary':9, 'secondary':8, 'tertiary':7,
              'residential':6, 'unclassified':5, 'service':4}

    class Map(osmium.SimpleHandler):
        def way(self, way):
            tags = way.tags
            width = widths.get(tags.get('highway'))
            if tags.get('tunnel') == 'yes' or len(way.nodes)<2:
                return
            if width:
                kind = ROAD
            elif tags.get('railway')=='rail':
                kind, width = RAIL, 5
            elif tags.get('natural')=='tree_row' or tags.get('barrier')=='hedge':
                kind, width = WOOD, 4
            else:
                return
            if any(n.location.valid() and -1.07<n.lon<-.78 and 51.37<n.lat<51.56 for n in way.nodes):
                layers[('line', way.id)] = (kind, width, factory.create_linestring(way))

        def area(self, area):
            tags = area.tags
            base = tags.get('landuse') or tags.get('natural') or tags.get('leisure')
            building = tags.get('building')
            if building and building!='no':
                kind = HOUSE+area.id%5
                if building in ('industrial','warehouse','retail','commercial','office','school'):
                    kind = SHED
            elif base in ('water','reservoir','basin') or 'water' in tags or tags.get('waterway')=='riverbank':
                kind = WATER
            elif base in ('wood','forest','scrub','orchard'):
                kind = WOOD
            elif base in ('farmland','farmyard','plant_nursery'):
                kind = FARM
            elif base in ('meadow','park','grass','greenfield','pitch','recreation_ground','heath',
                          'allotments','village_green','cemetery','golf_course'):
                kind = PARK
            elif base in ('industrial','commercial','retail','railway','quarry') or tags.get('amenity')=='parking':
                kind = YARD
            elif base in ('residential','education','construction') or tags.get('amenity') in ('school','university'):
                kind = ESTATE
            else:
                return
            if any(-1.07<n.lon<-.78 and 51.37<n.lat<51.56 for ring in area.outer_rings() for n in ring):
                layers[('area', area.id)] = (kind, 0, factory.create_multipolygon(area))

    for path in paths:
        Map().apply_file(str(path), locations=True)
        print(path.name, len(layers), 'mapped features in window')
    kind, width, wkb = zip(*layers.values())
    kind, width = np.asarray(kind), np.asarray(width)
    polys = sh.from_wkb(np.asarray(wkb, dtype=object))
    polys = sh.transform(polys, grid.transform, interleaved=False)
    valid = sh.intersects(polys, bounds)
    polys, kind, width = polys[valid], kind[valid], width[valid]
    line = width>0
    polys[line] = sh.buffer(polys[line], width[line]/2, quad_segs=2)
    area = sh.area(polys)
    kind[(kind>=HOUSE) & (area>580)] = SHED
    order = np.lexsort((-area, np.where(kind>=SHED, 2, line.astype(int))))
    transform = rasterio.transform.from_origin(EAST-RADIUS, NORTH+RADIUS, 2, 2)
    return rasterize(zip(polys[order], kind[order]), (RADIUS,RADIUS), transform=transform, dtype='uint8')


def margin(x, y):
    return np.maximum(np.maximum(WEST-x, x-EAST_EDGE), np.maximum(SOUTH-y, y-NORTH_EDGE))


def terrain(dtm, valley):
    """Meet the *actual* outer edges in Blender, including banks and road cuts."""
    import matplotlib.tri as tri
    p = np.load(valley)['p']
    p = p[margin(*p.mean(1).T[:2]) <= 0].reshape(-1,3)
    rim = p[margin(*p.T[:2]) == 0]
    # Some bridges and water sections share plan coordinates at different levels.
    edge, start = np.unique(np.round(rim[:,:2], 3), axis=0, return_index=True)
    rim = rim[start]
    x,y = edge.T
    rim = rim[np.argsort(np.arctan2(y-700, x+1700))]
    z = nd.gaussian_filter(dtm, 3)
    def sample(xy):
        east, north = xy.T
        h = nd.map_coordinates(z, [(RADIUS-north)/4-.5, (RADIUS+east)/4-.5], order=1, mode='nearest')
        return np.column_stack((xy,h))
    u,v = np.mgrid[-RADIUS:RADIUS+1:400, -RADIUS:RADIUS+1:400]
    points = np.vstack((rim,sample(np.column_stack((u.ravel(),v.ravel()))[margin(u,v).ravel()>0])))
    ring = np.arange(len(rim))
    fence = np.column_stack((ring,np.roll(ring,1)))
    # Refine hills and valleys before flat fields. A fixed budget keeps the
    # outskirts to a small fraction of a single frame on portable hardware.
    u,v = np.mgrid[-RADIUS+20:RADIUS:40,-RADIUS+20:RADIUS:40]
    check = sample(np.column_stack((u.ravel(),v.ravel())))
    for n in (720,520,360,0):
        result = triangle.triangulate(dict(vertices=points[:,:2], segments=fence, holes=[[0,0]]),'pcQ')
        assert len(result['vertices']) == len(points)
        faces = result['triangles']
        model = tri.LinearTriInterpolator(tri.Triangulation(*points.T[:2],faces),points[:,2])
        residual = np.abs(model(u,v).filled(np.nan)-check[:,2].reshape(u.shape))
        if not n:
            print(len(faces),'ground triangles, height residual (metres, median and p95)',
                  np.round(np.nanpercentile(residual,[50,95]),2))
            return points, faces, model
        score = np.nan_to_num(residual)/(1+np.hypot(u,v)/2700)
        score[score < nd.maximum_filter(score,3)] = 0
        points = np.vstack((points, check[np.argsort(-score.ravel(), kind='stable')[:n]]))


def classified(dtm, first, kind):
    """Separate crowns and roofs with the first-return surface and mapped outlines."""
    height = np.clip(first-cv2.resize(dtm, first.shape),0,55)
    # A metre or two of horizontal survey misalignment can otherwise leave
    # false tree lines along adjoining terraces and office blocks.
    buffer = cv2.dilate(np.where(kind>=SHED,kind,0).astype('uint8'), np.ones((3,3),'uint8'))
    near = (height>3) & (buffer>0) & (kind<SHED) & (height<12)
    kind[near] = buffer[near]
    tall = (height>3) & (kind<SHED) & (kind!=WATER) & (kind!=ROAD) & (kind!=RAIL)
    kind[tall] = WOOD
    # Suppress isolated returns, vehicles and small terrain discrepancies.
    height[(kind<SHED) & (kind!=WOOD)] = 0
    return height


# One atlas. Upper left is a continuous plan. The remaining L-shaped area
# contains short oblique sections on an 8-pixel lattice for byte UVs.
SIZE, GROUND = 2040, 1536
W,H = 120,16


def surface(atlas, land, height):
    shade = np.clip(.99 + .045*(height-cv2.GaussianBlur(height,(15,15),2.4)), .62, 1.28)
    for i in range(3):
        channel = cv2.resize(PALETTE[land,i]*shade, (GROUND, GROUND), interpolation=cv2.INTER_AREA)
        atlas[:GROUND,:GROUND,i] = np.clip(channel,0,255).astype('uint8')
    atlas[:GROUND,:GROUND,3] = 255
    # No duplicate picture of the detailed centre under the inner terrain.
    x,y = np.mgrid[:GROUND,:GROUND].astype('f4')
    cut = margin((y+.5)*16000/GROUND-RADIUS, RADIUS-(x+.5)*16000/GROUND)<-32
    atlas[:GROUND,:GROUND,:3][cut] = PALETTE[OPEN]


def sections(atlas, height, land, model):
    """Project first returns onto short vertical sections at successive distances.

    Each column looks down a different radial line from the campus. Keep the
    nearest surveyed surface at every height. Depth between sections gives
    parallax on the tour without adding one mesh per roof or per tree.
    """
    slots = ((u,v) for v in range(0,SIZE-H+1,H)
             for u in range(GROUND if v<GROUND else 0,SIZE-W+1,W))
    arcs = 64
    angles = np.arange(arcs+1)*2*np.pi/arcs
    circle = np.column_stack((np.cos(angles),np.sin(angles)))
    radii = [1300,1390,1490,1600,1720,1860,2020,2210,2420,2660,2920,3220,
             3560,3930,4340,4820,5380,6040,6810,7700]
    t = (np.arange(W)+.5)/W
    cols = np.arange(W)
    for near, far in zip(radii,radii[1:]):
        distance = (near+far)/2
        ring = circle*distance
        base = model(*ring.T).filled(np.nan)
        for i in range(arcs):
            ends = ring[i:i+2]
            rays = (1-t[:,None])*circle[i]+t[:,None]*circle[i+1]
            if not (margin(*(rays*distance).T)>0).any():
                continue
            x,y = rays.T
            steps = np.arange(near+1,far,2)[:,None]
            east = (x*steps+RADIUS)//2
            north = (RADIUS-y*steps)//2
            indices = (north.astype(int),east.astype(int))
            top = height[indices]
            # Do not put a silhouette inside the detailed district or sample
            # a building already modelled there.
            top[(margin(x*steps,y*steps)<1) | (margin(x*distance,y*distance)<1)] = 0
            if top.max()<4:
                continue
            ends_z = base[i:i+2].copy()
            floor = model(x*distance,y*distance).filled(np.nan)
            if np.isnan(ends_z).any():
                ends_z = np.interp([0,1], t[np.isfinite(floor)], floor[np.isfinite(floor)])
            rise = np.nan_to_num(floor-np.interp(t,[0,1],ends_z))
            bottom = min(-2, rise.min()-1)
            scale = max(21, (rise+top.max(axis=0)).max()-bottom+1)/(H-1)
            levels = bottom+(H-.5-np.arange(H)[:,None])*scale-rise
            hit = top[None,:,:] >= np.maximum(3.5,levels[:,None,:])
            front = hit.argmax(axis=1)
            kinds = land[indices][front,cols]
            h = top[front,cols]
            colour = PALETTE[kinds]
            wall = (kinds>=SHED) & (levels<h-2)
            colour[wall] = .54*colour[wall]+[105,98,86]
            trees = (kinds==WOOD) & (h>0)
            colour[trees] *= (.64+.47*np.clip(levels[trees]/h[trees],0,1)
                              +.15*np.sin(h[trees]*.31))[:,None]
            u,v = next(slots)
            block = atlas[v:v+H,u:u+W]
            block[:,:,:3] = np.clip(colour,0,255).astype('uint8')
            block[:,:,3] = hit.any(axis=1)*255
            low = np.column_stack((ends,ends_z+bottom))
            points = np.vstack((low,low[::-1]+[0,0,H*scale]))
            uv = np.array([[u,v+H],[u+W,v+H],[u+W,v],[u,v]]) / SIZE
            yield points,uv


def bake(cache, out, land):
    cv2.setNumThreads(2)
    dtm = survey(cache,'dtm','terrain-model-dtm',4)
    first = survey(cache,'first','surface-model-first-return-dsm',2)
    verts, faces, model = terrain(dtm, HERE/'.work/export/valley.npz')
    height = classified(dtm,first,land)
    atlas = np.zeros((SIZE,SIZE,4),'uint8')
    surface(atlas,land,height)
    # Blender uses the lower left as its texture origin.
    coords = (verts[:,:2]*[1,-1]+RADIUS)*(GROUND/SIZE/(2*RADIUS))
    walls, tiles = map(np.array, zip(*sections(atlas,height,land,model)))
    print(len(walls),'skyline sections')
    ground = len(faces)
    index = np.arange(walls.size//3).reshape(-1,4)+len(verts)
    faces = np.vstack((faces,index[:,[0,1,2]],index[:,[0,2,3]]))
    verts = np.vstack((verts,walls.reshape(-1,3)))
    coords = np.vstack((coords,tiles.reshape(-1,2)))
    coords[:,1] = 1-coords[:,1]
    out.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(out/'horizon.npz',vertices=verts.astype('<f4'),faces=faces.astype('<i4'),
                        uv=coords.astype('<f4'),ground=ground)
    Image.fromarray(atlas).save(out/'horizon.webp',quality=74,method=6)
    (out/'horizon.json').write_text(json.dumps(SOURCES,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--out',type=Path,default=HERE/'Data')
    args = parser.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    bake(args.cache,args.out,landcover(args.cache))
