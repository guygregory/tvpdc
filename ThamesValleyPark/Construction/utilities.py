"""Illustrative support buildings and the separate submitted volumes.

The architectural plans are the geometric control. The enclosures,
equipment, entrance architecture and materials are visual interpretations.
"""
import math

import numpy as np
import shapely as sh
from kit import segments, spread, polys
from design import AXES, BOOTH, PLAN, FLOOR, G, S, TOP, sides, part, grade

FLUES = FLOOR['PP-0103-flues']
LODGE = PLAN['parameters-lodge']
# PP-0001 gives no ground label for these. Use the interpolated centre
# of each footprint and provide a plinth down to the surrounding approach.
def slab(p):
    return round(grade(p.centroid.x,p.centroid.y),2)

def fuel_cells(pack):
    for i,p in enumerate(sorted(polys(PLAN['kv33-fuel']),key=lambda q:q.centroid.x)):
        roof=part(pack,('01 · West','02 · East')[i]+' fuel cell building')
        walls=part(pack,f'03 · Fuel enclosure {i+1} panels')
        fine=part(pack,f'04 · Fuel enclosure {i+1} joints and vents',1)
        # Keep the lining behind a continuous skin. Small panel joints
        # are separate close-up details, so the distant elevations have
        # neither a competing depth plane nor subpixel dark gaps.
        roof.polygon('DC grey metal',p.buffer(-.11,join_style=2),16.82,16.82-G+.06)
        roof.polygon('DC plinth',p,G+.36,.43)
        roof.polygon('DC porcelain',p,16.9,.1)
        roof.polygon('DC white metal',p.difference(p.buffer(-.21)),17.,.2)
        for f,w,a,b in sides(p.simplify(.095)):
            d=walls.on(f)
            t=fine.on(f)
            if w<.48:continue
            for j,(a0,a1) in enumerate(segments(-.018,w+.018,max(1,round(w/5.6)))):
                d.front('DC white metal' if j%4 else 'DC porcelain',a0,a1,G+.36,16.85,-.018)
                if j:
                    t.front('DC grey metal',a0-.025,a0+.025,G+.36,16.85,-.068)
                if w>40 and j%5==2:
                    t.panel('DC reveal',a0+.6,a1-.6,G+.08,G+3.99,-.058,.08)
                    for z in spread(G+.2,G+3.9,.24):
                        t.front('DC louvre',a0+.65,a1-.65,z,z+.11,-.081)
            for z in (G+.33,3.93,7.12,10.36,13.62):
                t.front('DC grey metal',0,w,z,z+.048,-.062)

def generators(pack):
    shell=part(pack,'01 · Three generator levels')
    front=part(pack,'02 · 36 generator enclosures')
    screen=part(pack,'03 · Ventilation grilles and doors',1)
    flue=part(pack,'04 · Four groups of flue housings')
    outlets=part(pack,'05 · Flue mouths and panel seams',1)
    p=PLAN['kv33-generators']
    shell.polygon('DC reveal',p,17.18,17.18-G+.08)
    shell.polygon('DC grey metal',p,17.27,.11)
    shell.polygon('DC pearl',p.difference(p.buffer(-.34)),17.50,.32)
    for f,w,a,b in sides(p.simplify(.12)):
        d=front.on(f)
        t=screen.on(f)
        long=w>100
        for u,v in segments(0,w,12 if long else 3,.18):
            for lo,hi in segments(G+.11,17.17,3,.14):
                d.panel('DC aluminium',u,v,lo,hi,-.13,.15)
                d.panel('DC grille',u+.34,v-2.36,lo+.46,hi-.43,-.18,.083)
                d.panel('DC louvre',v-2.,v-.37,lo+.13,lo+3.54,-.155,.07)
                for z in spread(lo+.58,hi-.59,.33):
                    t.front('DC blade',u+.36,v-2.39,z,z+.111,-.21)
                t.panel('DC cavity',v-1.22,v-1.16,lo+.18,lo+3.5,-.21,.07)
                t.panel('DC white metal',v-1.72,v-.67,lo+3.76,lo+3.94,-.27,.17)
        for z in (6.10,11.69,17.06):
            d.panel('DC white metal',-.08,w+.08,z,z+.21,-.24,.28)
    # Four banks of three shafts, each serving three generator positions.
    # A separate housing and round outlets keep the top of *all* geometry
    # inside the PP-0002 30.5 m envelope, unlike the lower dispersion model.
    x0,y0,x1,y1=FLUES.bounds
    for left,right in segments(x0+1.,x1-1.,4,11.4):
        for a,b in segments(left,right,3,1.37):
            y=(y0+y1)/2
            rect=sh.box(a,y-2.22,b,y+2.22)
            assert FLUES.covers(rect)
            flue.polygon('DC grey metal',rect.buffer(-.10,join_style=2),30.28,13.15)
            flue.polygon('DC fan well',rect.buffer(-.18),30.33,.08)
            flue.polygon('DC white metal',rect.difference(rect.buffer(-.21)),30.48,.28)
            for f,w,_,_ in sides(rect):
                r=flue.on(f)
                r.front('DC porcelain',-.04,w+.04,17.32,30.25,-.04)
                for u in (w*.25,w*.5,w*.75):
                    outlets.on(f).front('DC grey metal',u-.026,u+.026,17.32,30.25,-.091)
                for z in (18.4,21.2,24.,26.8,29.6):
                    outlets.on(f).front('DC blade',0,w,z,z+.056,-.084)
            for x in np.linspace(a+.94,b-.94,3):
                flue.cyl('DC aluminium',x,y,30.27,TOP['flues']-.022,.39,12)
                outlets.cyl('DC cavity',x,y,30.99,TOP['flues'],.35,12)

def vessels(pack):
    for i,p in enumerate(polys(PLAN['kv33-tanks'])):
        d=part(pack,f'01 · Ancillary plant {i+1}')
        x,y=p.centroid.coords[0]
        d.polygon('DC plinth',p.buffer(.13),G+.31,.37)
        if p.area/p.envelope.area>.91:
            d.polygon('DC grey metal',p,9.91,9.3)
            d.polygon('DC aluminium',p,10.5,.64)
            for f,w,_,_ in sides(p.simplify(.1)):
                r=d.on(f)
                for a,b in segments(0,w,3,.08):
                    r.front('DC louvre',a,b,G+.54,9.78,-.05)
        else:
            r=math.sqrt(p.area/math.pi)
            d.cyl('DC porcelain',x,y,G+.26,9.73,r,24)
            d.cyl('DC grey metal',x,y,9.73,10.34,r,24,.73)
            d.cyl('DC white metal',x,y,10.32,10.5,.65,12)
            for z in spread(G+.57,9.71,2.2):
                d.cyl('DC aluminium',x,y,z-.055,z+.055,r+.058,24)
            d.cyl('DC aluminium',x+r+.14,y,G+.35,9.7,.131)
            d.beam('DC aluminium',(x+r+.14,y,9.7),(x+r-.32,y,9.7),.151)

def gatehouse(pack):
    # Fit a glazed cabin between the two lanes on the sloping island.
    # The lodge symbol denotes an area, not a survey.
    d=part(pack,'01 · Indicative security lodge')
    x,y=BOOTH.xy(0.,-.205)
    z=slab(LODGE)
    house=d.at(x,y,z,BOOTH.a)
    house.box('DC plinth',-3.75,-1.48,-.78,3.75,1.48,.49)
    house.box('DC graphite mesh',-3.42,-1.19,.49,3.42,1.19,1.23)
    house.box('DC lobby',-3.42,-1.19,1.23,3.42,1.19,2.79)
    house.box('DC grey metal',-3.93,-1.59,2.69,3.93,1.59,2.78)
    house.box('DC porcelain',-3.94,-1.61,2.78,3.94,1.61,2.97)
    house.box('DC roof',-3.75,-1.42,2.91,3.75,1.42,3.)
    for a in spread(-3.38,3.38,1.35):
        for b in (-1.19,1.19):
            house.block('DC aluminium',a,b,1.98,.09,.1,1.56)
    house.box('DC lobby',3.41,-.57,.49,3.49,.57,2.62)
    house.block('DC aluminium',3.5,.41,1.55,.071,.041,.86)
    for b in (-.62,.62):
        house.block('DC pearl',3.47,b,1.59,.1,.1,2.22)
        house.block('DC aluminium',-3.42,b,1.97,.09,.1,1.54)
    d=part(pack,'02 · Pressure reducing station')
    p=PLAN['kv33-pressure']
    z=slab(p)
    d.polygon('DC plinth',p.buffer(.17),z+.18,.76)
    d.polygon('DC grey metal',p,z+2.79,2.68)
    d.polygon('DC white metal',p.buffer(.095),z+3.,.24)
    for f,w,_,_ in sides(p.simplify(.14)):
        r=d.on(f)
        for x0,x1 in segments(.31,w-.31,2,.07):
            r.panel('DC louvre',x0,x1,z+.21,z+2.59,-.061,.067)
            for h in spread(z+.64,z+2.35,.18):
                r.front('DC reveal',x0+.11,x1-.11,h,h+.052,-.07)


def switchroom(draw,x,y,w,l,top):
    d=draw.at(x,y)
    d.box('DC grey metal',0,0,S+.12,w,l,top-.24)
    d.box('DC white metal',-.16,-.14,top-.24,w+.16,l+.14,top)
    for a in (0,l):
        r=d.at(w if a else 0,a,0,math.pi if a else 0)
        for left,right in segments(.26,w-.26,max(1,round(w/3.6)),.24):
            r.panel('DC louvre',left,right,S+.37,top-1.14,-.082,.11)
            for h in spread(S+.48,top-1.32,.27):
                r.front('DC reveal',left+.11,right-.11,h,h+.075,-.097)
    for a in (0,w):
        for v in spread(0,l,2.88):
            d.block('DC aluminium',a,v,(S+top)/2,.18,.12,top-S-.17)

def transformer(draw,detail,x,y):
    d=draw.at(x,y,S); t=detail.at(x,y,S)
    d.box('DC plinth',-3.8,-3.7,.17,3.8,3.7,.47)
    d.box('DC graphite mesh',-2.3,-1.87,.43,2.3,1.87,4.36)
    d.box('DC louvre',-2.45,-2.04,4.33,2.45,2.04,4.6)
    for s in (-1,1):
        for u in spread(-2.21,2.21,.31):
            d.block('DC louvre',u,2.23*s,2.42,.128,.89,3.22)
        for x in (-1.51,0.,1.51):
            d.cyl('DC cavity',x,s*.96,4.57,6.33,.137)
            d.cyl('Copper',x,s*.96,6.26,6.51,.088)
            for h in spread(4.78,6.18,.26):
                t.cyl('DC grey metal',x,s*.96,h,h+.09,.253,8,.164)
    d.beam('DC blade',(-2.35,2.63,4.98),(2.35,2.63,4.98),.5,12)
    for a in (-1.89,1.89):
        d.cyl('DC aluminium',a,2.63,3.59,4.78,.14)

def substation(pack,option):
    area=PLAN[option+'-sub']
    base=part(pack,'01 · Compound')
    service=part(pack,'02 · Switchgear and transformers')
    fine=part(pack,'03 · Electrical fittings',1)
    base.polygon('DC plinth',area,S+.15,.49)
    base.polygon('Gravel',area.buffer(-.32),S+.19,.042)
    for f,w,a,b in sides(area.simplify(.14)):
        if w<1:continue
        d=base.on(f)
        # Gate opening on the connection to the correct access road.
        entry=PLAN[option+'-service']
        for u,v in segments(0,w,math.ceil(w/2.48)):
            mid=sh.Point(*AXES.inv(*f.xy(.5*(u+v),0)))
            if entry.distance(mid)<1.45:continue
            d.block('DC graphite mesh',u,.06,S+1.52,.106,.14,3.04)
            for h in (.29,1.58,2.96):
                d.block('DC graphite mesh',(u+v)/2,.08,S+h,v-u,.086,.084)
            for k in spread(u,v,.24,False):
                fine.on(f).block('DC graphite mesh',k,.08,S+1.59,.041,.052,2.83)
    if option=='kv132':
        # DAS 4.6 describes a larger GIS (gas insulated switchgear)
        # installation. Its internal disposition and the facade are unknown.
        switchroom(service,59.,-74.,22.8,26.5,TOP['sub'])
        switchroom(service,59.,-107.6,9.1,26.5,9.6)
        positions=[(75.8,-88.),(87.6,-88.),(75.8,-101.),(87.6,-101.)]
    else:
        switchroom(service,60.,-102.7,27.7,7.6,8.22)
        positions=[(65.34,-84.38),(82.43,-84.38)]
    for x,y in positions:
        transformer(service,fine,x,y)
        for sign in (-1,1):
            service.block('DC blade',x+sign*3.86,y-3.19,S+3.82,.24,.28,7.36)
        service.block('DC aluminium',x,y-3.19,10.34,8.01,.28,.32)
        for u in (-1.51,0.,1.51):
            fine.beam('Copper',(x+u,y-.96,9.41),(x+u,y-3.19,10.24),.061)

def parameters(stage):
    pack=stage.pack('parameters','parameters','01 · Submitted height envelopes','PP-0001, PP-0002')
    occupied=sh.Polygon()
    for name in (*TOP,'lodge','pressure'):
        g=PLAN['parameters-'+name]
        base=S if name=='sub' else G
        if name in ('lodge','pressure'):base=slab(g)
        top=TOP.get(name,base+3.)
        m=('DC tall volume' if name in ('halls','flues') else
           'DC neutral volume' if name in ('admin','electrical') else
           'DC compound' if name in ('sub','pressure','lodge') else 'DC support volume')
        # Independent linework at the zone boundaries overlaps by mm/cm.
        # Prioritise the tall parts and keep only the visible surface.
        env=g.difference(occupied)
        occupied=occupied.union(g)
        d=part(pack,f'{name.title()} · {top-base:g} m')
        d.polygon(m,env,top,top-base+(.04 if name in TOP else 1.65))
        # One continuous top avoids flicker along the shared zone edges.

def build_utilities(stage):
    generators(stage.pack('backup','illustration','05 · Generators and flues','IP-0001, PP-0002, PP-0103, ES vol. 2'))
    fuel_cells(stage.pack('fuel','illustration','06 · Fuel cells','IP-0001, IP-0002, PP-0002'))
    vessels(stage.pack('vessels','illustration','07 · Tanks and support plant','IP-0001, PP-0002'))
    gatehouse(stage.pack('reception','illustration','08 · Lodge and pressure station','PP-0002, IP-0001, local grade estimated'))
    for mode in ('kv33','kv132'):
        source='IP-0001' if mode=='kv33' else 'IP-0002'
        substation(stage.pack('grid-'+mode,mode,'09 · '+mode[2:]+' kV substation',
                              source+', PP-0001, PP-0002, DAS 4.6'),mode)
    parameters(stage)
