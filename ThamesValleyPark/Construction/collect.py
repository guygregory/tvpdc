"""Recreate the geographic evidence layers, with no running Blender or API keys.
Usage: python collect.py /path/to/scratch
The checked-in Data folder captures a particular edition of these live datasets.
"""
import sys, os, gzip, re, json, time
from pathlib import Path
import numpy as np
import pyproj, rasterio, osmium, requests
from scipy.ndimage import maximum_filter, gaussian_filter, map_coordinates
from shapely import from_wkb
from shapely.geometry import box,Polygon,MultiPolygon
from collections import Counter

ROOT=Path(__file__).parent.resolve()
DST=ROOT/'Data'
CACHE=Path(sys.argv[1] if len(sys.argv)>1 else ROOT/'.work').resolve()
DST.mkdir(exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)
CRS=pyproj.Transformer.from_crs(4326,27700,always_xy=True)
E,N=474700.,174200.
WINDOW=box(-4700,-1300,1300,2700)
def download(file,url):
    f=CACHE/file
    if f.is_file() and f.stat().st_size: return f
    print('Requesting',file,flush=True)
    for attempt in range(4):
        try:
            r=requests.get(url,timeout=120,headers={'User-Agent':'TVP study / github.com/guygregory/tvp-astra'})
            r.raise_for_status()
            if file.endswith('.tif') and r.content[:2] not in (b'II',b'MM'):raise ValueError(r.content[:150])
            f.write_bytes(r.content)
            return f
        except Exception:
            if attempt==3: raise
            time.sleep(3*(attempt+1))
def layer(k):
    title={'first':'surface-model-first-return-dsm','dtm':'terrain-model-dtm','dsm':'surface-model-last-return-dsm'}[k]
    base='https://environment.data.gov.uk/spatialdata/lidar-composite-digital-'+title+'-1m/wcs?'
    caps=download(k+'.xml',base+'request=GetCapabilities&service=WCS&version=2.0.1')
    ident=re.findall(r'<(?:wcs:)?CoverageId>([^<>]+)',caps.read_text())[0]
    a=np.zeros((4000,6000),np.float32)
    for x in (470000,472000,474000):
        for y in (172900,174900):
            u=base+f'service=WCS&version=2.0.1&request=GetCoverage&coverageId={ident}&subset=E({x},{x+2000})&subset=N({y},{y+2000})&format=image/tiff'
            f=download(f'{k}-{x}_{y}.tif',u)
            with rasterio.open(f) as s:
                assert s.shape==(2000,2000) and abs(s.bounds.left-x)<.1 and abs(s.bounds.bottom-y)<.1
                a[y-172900:y-170900,x-470000:x-468000]=s.read(1)[::-1]
    assert np.all((a>10)&(a<300))
    return a
def coords(pts):
    p=np.asarray(pts)
    x,y=CRS.transform(p[:,0],p[:,1])
    return np.column_stack((x-E,y-N))
def level(a,pts):
    return map_coordinates(a,[pts[:,1]+1299.5,pts[:,0]+4699.5],order=1,mode='nearest')
def sampled(a,step,bounds=(-4700,-1300,1300,2700)):
    w,s,e,n=bounds
    y,x=np.mgrid[s:n+.01:step,w:e+.01:step]
    return np.rint(map_coordinates(a,[y+1299.5,x+4699.5],order=1,mode='nearest')*100).astype('<i2')
def shape_info():
    dtm=layer('dtm')
    dsm=layer('dsm')
    first=layer('first')
    np.savez_compressed(DST/'relief.npz',region=sampled(gaussian_filter(dtm,4),10),
        district=sampled(gaussian_filter(dtm,1.6),3,(-1290,-810,1050,1320)),
        site=sampled(dtm,1,(-405,-360,345,390)))
    # First-return crowns are evidence, not an inventory of individual trees.
    above=np.clip(first-dtm,0,40)
    high=gaussian_filter(above,1.1)
    rough=gaussian_filter(above**2,2.0)-gaussian_filter(above,2.0)**2
    peaks=(maximum_filter(high,7)==high)&(high>3.6)&(rough>1.25)
    y,x=np.nonzero(peaks)
    crowns=np.stack([x-4700,y-1300,np.rint(high[y,x]*10),np.rint((first-dsm)[y,x]*10)],1).astype('<i2')
    np.savez_compressed(DST/'crowns.npz',peaks=crowns)
    print('Canopy maxima:',len(crowns))
    return dtm,dsm
def extract(dtm,dsm):
    pbf=download('berkshire.osm.pbf','https://download.geofabrik.de/europe/united-kingdom/england/berkshire-latest.osm.pbf')
    out=[]
    def store(cat,ident,t,p,holes=None):
        if p.shape[0]<2:return
        x0,y0=p.min(axis=0)
        x1,y1=p.max(axis=0)
        if x1<-4700 or y1<-1300 or x0>1300 or y0>2700:return
        if cat in ('house','land','water','deck') and len(p)<4:return
        data={f:t[f] for f in ('name','ref','highway','railway','aeroway','waterway','water','natural','landuse','landcover','leisure','amenity','parking','service','surface','building','building:levels','roof:shape','height','min_height','bridge','tunnel','layer','lanes','cycleway','width','junction','oneway','barrier','man_made') if f in t}
        if cat=='house':
            # 80th-percentile roof sample over the footprint's centre and inner ring.
            pts=p[:-1]+(p[:-1].mean(axis=0)-p[:-1])*.36
            pts=np.vstack([pts,pts.mean(axis=0)])
            data['top']=round(float(np.percentile(level(dsm,pts),80)),1)
            data['base']=round(float(np.median(level(dtm,p))),1)
        out.append([cat,ident,data,np.round(p,2).tolist(),holes or []])
    # A generous coarse geographic filter avoids projecting all of Berkshire.
    def close(x,y):
        return -1.001<x<-.902 and 51.446<y<51.49
    class Map(osmium.SimpleHandler):
        def way(self,w):
            t=w.tags
            k=('road' if 'highway' in t else 'rail' if 'railway' in t else 'waterway' if 'waterway' in t else
               'row' if t.get('natural')=='tree_row' or t.get('barrier') in ('hedge','wall','fence') else None)
            if not k or len(w.nodes)<2 or not any(n.location.valid() and close(n.lon,n.lat) for n in w.nodes):return
            pt=[(n.lon,n.lat) for n in w.nodes if n.location.valid()]
            if len(pt)>1:store(k,int(w.id),dict(t),coords(pt))
        def area(self,w):
            t=w.tags
            k=('house' if 'building' in t else 'water' if t.get('natural')=='water' or 'water' in t or t.get('waterway')=='riverbank'
                else 'deck' if t.get('man_made')=='bridge' else 'land' if 'landuse' in t or 'leisure' in t or 'natural' in t or 'landcover' in t or t.get('amenity')=='parking' else None)
            if not k:return
            for ring in w.outer_rings():
                if len(ring)<4 or not any(close(n.lon,n.lat) for n in ring):continue
                p=coords([(n.lon,n.lat) for n in ring])
                holes=[np.round(coords([(n.lon,n.lat) for n in r]),2).tolist() for r in w.inner_rings(ring) if len(r)>3]
                store(k,int(w.orig_id())*(1 if w.from_way() else -1),dict(t),p,holes)
    Map().apply_file(str(pbf),locations=True)
    # ODbL extract uses local British National Grid metres.
    with gzip.GzipFile(filename=str(DST/'reading.json.gz'),mode='wb',mtime=0) as f:f.write(json.dumps(out,ensure_ascii=False,separators=(',',':')).encode())
    print(Counter(e[0] for e in out))
if __name__=='__main__':
    extract(*shape_info())
