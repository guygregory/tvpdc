"""Raised site lettering, expressed in metres like the surrounding cladding."""
from kit import *
from shapely.affinity import translate,scale
from functools import lru_cache
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

@lru_cache(None)
def _outlines(label,style):
    fonts={'low':'Noto Sans Display','regular':'Noto Sans','bold':'Noto Sans'}
    path=TextPath((0,0),label,size=1000,prop=FontProperties(family=fonts[style],weight='bold' if style=='bold' else 'normal'))
    poly=Polygon()
    for line in path.to_polygons():
        if len(line)>2:poly=poly.symmetric_difference(Polygon(line).buffer(0))
    x,y,a,b=poly.bounds
    return scale(translate(poly,-(x+a)/2,-(y+b)/2),1/(a-x),1/(b-y),origin=(0,0)).simplify(.001)
def label(d,m,string,x,y,z,w,h,th=.015,style='regular',flat=False):
    p=translate(scale(_outlines(string,style),w,h,origin=(0,0)),x,y if flat else z)
    if flat:d.polygon(m,p,z,th)
    else:d.extruded(m,p,y,th)
def sign(d,x,y,z,h,depth=.125):
    # Supplied vector artwork. The four squares measure one unit together.
    w=4.6898*h
    xo=x-w/2
    for i,m in enumerate(('Sign inlay blue','Sign inlay yellow','Sign inlay red','Sign inlay green')):
        a=xo+(i%2)*.5247*h; b=z+(i//2)*.5247*h
        d.box(m,a,y,b,a+.4753*h,y+depth,b+.4753*h)
    for loops in json.loads((DATA/'raceway.json').read_text()):
        letter=Polygon(loops[0],loops[1:])
        d.extruded('Sign inlay white',translate(scale(letter,h,h,origin=(0,0)),xo,z),y,depth)
