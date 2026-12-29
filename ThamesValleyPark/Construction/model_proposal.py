"""Construct the proposal packs from the registered site and floor drawings.

Run with the construction environment after read_blend.py. No source
assets, PDFs or model files are changed. See README.md for the two stages.
"""
import json
from shapely import Point

from design import (G, S, PLAN, TOP, SHARED, OPTIONS, FLOOR, SHEETS, Stage, STUDY, EXPORT,
                    polys, projected)
from centre import build_centre, PLANT, OFFICE, ROTOR, RPM
from utilities import build_utilities, slab, FLUES
from siteworks import build_site
from undercrofts import build_access
from study_views import BOOKMARKS, TOUR

def shells(option):
    """Grid-space camera clearances for the visible layers of each scenario."""
    shapes=[]
    def record(key,g,high):
        for p in polys(projected(g)):
            ring=p.simplify(.11).exterior.coords
            shapes.append(dict(id=key,top=high,xy=[[round(x,3),round(y,3)] for x,y in list(ring)[:-1]]))
    if option=='parameters':
        for name in (*TOP,'lodge','pressure'):
            g=PLAN[option+'-'+name]
            record(name,g,TOP[name] if name in TOP else slab(g)+3.)
    else:
        for name in (*SHARED,'lodge','sub'):
            source=option if name=='sub' else ('parameters' if name=='lodge' else 'kv33')
            g=PLAN[source+'-'+name]
            if name=='lodge':g=g.buffer(-.72).intersection(g.centroid.buffer(4.21))
            record(name,g,TOP[name] if name in TOP else slab(g)+3.)
        record('flues',FLUES,TOP['flues'])
    return shapes

def main():
    STUDY.mkdir(parents=True,exist_ok=True)
    if 'study' in json.loads((EXPORT/'catalogue.json').read_text()):
        raise ValueError('Read .work/proposal/existing.blend first. The current export already includes the study.')
    # Independent site and floor sheets have slightly different outlines.
    # The following tolerances check this particular registered drawing set.
    # They do not imply that the underlying survey is accurate to that scale.
    assert PLAN['parameters-halls'].buffer(.01).covers(PLANT)
    assert PLAN['parameters-flues'].buffer(.01).covers(FLUES)
    assert OFFICE.boundary.buffer(.25).covers(PLAN['zones-front'])
    assert len(list(polys(PLAN['kv33-tanks'])))==5
    for n in range(3):
        sheet=f'IP-010{n}'
        rooms=sorted(polys(FLOOR[sheet+'-rooms']),key=lambda g:-g.centroid.x)
        assert len(rooms)==4 and all(PLAN['kv33-halls'].covers(p) for p in rooms)
        for i,room in enumerate(rooms):
            label=SHEETS['hallLabels'][sheet][str(i*3+1+n)]
            assert projected(room).covers(Point(label))
    stage=Stage()
    build_centre(stage)
    build_utilities(stage)
    counts=build_site(stage)
    links=build_access()
    stage.save(dict(views=BOOKMARKS,film=TOUR,obstacles={o:shells(o) for o in OPTIONS},
                    existingLinks=links,
                    rotor=dict(prototype=ROTOR,rpm=RPM),
                    levels=dict(main=G,sub=S,tops=TOP),counts=counts,
                    roofArea=round(PLANT.area,2),
                    lowerStrip=round(FLOOR['illustrative-over-electrical'].area,2)))
    print('Proposal construction packs written to',STUDY,flush=True)

if __name__=='__main__':main()
