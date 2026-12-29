"""Project datum and fitted front planes, corrected using the composite DSM.
frame origin is on the entrance axis at the principal cladding plane."""
from kit import *
from functools import lru_cache
import gzip
# The two straight approach columns are part of the entrance mesh.
# The other lights have individual placements in the Blender model.
APPROACH_LIGHTS=((-187.37,-41.935,-1.32),(-195.71,-50.24,1.45))
buildings={
 1: Frame(-64.1,-56.85,-.03,radians(186.36)),
 2: Frame(.67,-41.90,.50,radians(199.68)),
 3: Frame(56.9,-5.05,1.,radians(224.84)),
 4: Frame(95.15,66.25,1.15,radians(257.64)),
 5: Frame(95.6,128.15,.28,radians(280.83))}
# Outline at cladding line. Outriggers and hoods project beyond these polygons.
outline={
 1:[(-24.6,0),(-5.4,0),(-5.4,4.05),(5.4,4.05),(5.4,0),(24.6,0),(24.6,5.2),(27.9,5.2),(27.9,14.8),(24.6,14.8),(24.6,41.65),(-5.4,41.65),(-5.4,56.8),(-10.25,56.8),(-10.25,60.1),(-19.8,60.1),(-19.8,56.8),(-24.6,56.8)],
 2:[(-28.35,0),(28.35,0),(28.35,56.7),(23.55,56.7),(23.55,60.1),(13.95,60.1),(13.95,56.7),(-13.95,56.7),(-13.95,60.1),(-23.55,60.1),(-23.55,56.7),(-28.35,56.7)],
 3:[(-24.6,0),(24.6,0),(24.6,49.8),(19.8,49.8),(19.8,53.2),(10.2,53.2),(10.2,49.8),(5.4,49.8),(5.4,31.15),(-6,31.15),(-6,19.2),(-24.6,19.2),(-24.6,14.35),(-28,14.35),(-28,4.85),(-24.6,4.85)],
 4:[(-24.6,0),(-5.4,0),(-5.4,1.4),(5.4,1.4),(5.4,0),(24.6,0),(24.6,18.6),(27.65,18.6),(27.65,27.8),(24.6,27.8),(24.6,40.2),(-24.6,40.2),(-24.6,27.8),(-27.65,27.8),(-27.65,18.6),(-24.6,18.6)],
 5:[(-24.25,0),(-5.65,0),(-5.65,5.9),(5.65,5.9),(5.65,0),(24.25,0),(24.25,24),(29.45,24),(29.45,33.15),(24.25,33.15),(24.25,48.5),(-24.25,48.5),(-24.25,33.15),(-29.45,33.15),(-29.45,24),(-24.25,24)]
}
foot={i:buildings[i].planar(p) for i,p in outline.items()}
@lru_cache(None)
def features():return json.loads(gzip.open(DATA/'reading.json.gz','rt').read())
@lru_cache(None)
def index():return {i:(c,t,p,h) for c,i,t,p,h in features()}
def way(i):return index()[i][2]
def water(i):return Polygon(*index()[i][2:]).buffer(0)
LIFT=.047
@lru_cache(None)
def grids():
    a=np.load(DATA/'relief.npz')
    from scipy.ndimage import gaussian_filter
    d={k:a[k].astype(np.float32)*.01-42 for k in a.files}
    # Suppress isolated kerb and vegetation samples within the original DTM.
    d['site']=gaussian_filter(d['site'],1.25)
    return d
def interp(a,x,y):
    iy=int(y);ix=int(x);u=x-ix;v=y-iy
    if min(iy,ix)<0 or ix+1>=a.shape[1] or iy+1>=a.shape[0]:
        return float(a[min(max(iy,0),a.shape[0]-1),min(max(ix,0),a.shape[1]-1)])
    k=a[iy];l=a[iy+1]
    return (1-v)*((1-u)*float(k[ix])+u*float(k[ix+1]))+v*((1-u)*float(l[ix])+u*float(l[ix+1]))
def ground(x,y):
    g=grids()
    if -400<x<340 and -355<y<385:
        z=interp(g['site'],x+405,y+360)
        d=min(x+400,340-x,y+355,385-y)
        if d>=25:return z
        return lerp(interp(g['district'],(x+1290)/3,(y+810)/3),z,d/25)
    if -1280<x<1040 and -800<y<1310:
        z=interp(g['district'],(x+1290)/3,(y+810)/3)
        d=min(x+1280,1040-x,y+800,1310-y)
        if d>=50:return z
        return lerp(interp(g['region'],(x+4700)/10,(y+1300)/10),z,d/50)
    return interp(g['region'],(x+4700)/10,(y+1300)/10)

@lru_cache(None)
def lodge_axes():
    """Long axis points from the forecourt towards the rear parking."""
    p=way(1504095451)
    centre=Polygon(p).centroid
    a,b=p[:2]
    return Frame(centre.x,centre.y,0,atan2(b[1]-a[1],b[0]-a[0]))
