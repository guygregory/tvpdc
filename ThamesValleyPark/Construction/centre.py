"""Lake elevation and plant. Drawings determine plan and height.

All detailing below the level of the outlines is interpretation. See the
drawing register in proposal/alignment/model.md, including the roof overlap.
"""
import math
import random

import shapely as sh
from kit import segments, spread, polys
from design import AXES, PLAN, FLOOR, G, TOP, sides, part

OFFICE = PLAN['kv33-admin'].simplify(.025)
LOBBY = FLOOR['PP-0100-admin'].simplify(.04)
HALL = PLAN['kv33-halls']
ELECTRICAL = PLAN['kv33-electrical']
# Close the hairline seam between independently digitised adjacent fills.
BLOCK = sh.union_all([HALL,ELECTRICAL]).buffer(.2,join_style=2).buffer(-.2,join_style=2).simplify(.23)
PLANT = FLOOR['IP-0103-chiller'].intersection(FLOOR['PP-0103-chiller']).simplify(.12)
GLASS = ('DC office A','DC office B','DC office C','DC office A','DC office C')
SOFFIT = 6.05
DECK = 22.36
ROTOR = 'dc-fan-rotor'
RPM = 120

def bays(w,step=1.55):
    return segments(0,w,max(1,round(w/step)))

def reception(pack):
    # Set back under a cantilever on three sides. The upper silhouette tracks
    # IP-0001, including its rounded corner and the change of direction.
    floor=part(pack,'01 · Reception and sheltered drop-off')
    floor.polygon('DC basalt',LOBBY.buffer(-3.45,join_style=2),SOFFIT,SOFFIT-G+.08)
    floor.polygon('DC plinth',LOBBY.buffer(.22),G+.22,.27)
    floor.polygon('DC reveal',OFFICE,SOFFIT+.20,.24)
    glass=part(pack,'02 · Lobby glazing')
    jamb=part(pack,'03 · Reception doors and framing',1)
    for f,w,a,b in sides(LOBBY):
        if max(a[1],b[1])<-36:continue
        if min(a[1],b[1])<-35 or w<3:
            for x0,x1 in bays(w,.9):
                glass.on(f).front('DC screen',x0+.016,x1-.016,G+.20,SOFFIT-.14,-.036)
            continue
        for i,(x0,x1) in enumerate(bays(w,1.65)):
            x,y=AXES.inv(*f.xy((x0+x1)*.5,0))
            door=-52<x<-45
            d=glass.on(f)
            vision=-73<=x<=-14
            if not vision:
                d.front('DC screen',x0+.016,x1-.016,G+.2,SOFFIT-.1,-.045)
            else:
                d.front('DC lobby' if door or i%5 else 'DC office B',x0,x1,G+.06,SOFFIT-.12,-.045)
            d.block('DC aluminium' if door else 'DC reveal',x0,-.114,(SOFFIT+G)/2,.095,.155,SOFFIT-G)
            r=jamb.on(f)
            r.panel('DC basalt',x0,x1,G+3.22,G+3.32,-.156,.12)
            if door:
                r.panel('DC aluminium',x0+.06,x1-.06,G+2.67,G+2.89,-.25,.215)
                r.panel('DC aluminium',x0,x1,G+.03,G+.14,-.16,.1)
                r.panel('DC aluminium',x0,x1,G+2.54,G+2.65,-.16,.1)
                handle=x0+.22 if i%2==0 else x1-.22
                r.cyl('DC pearl',handle,-.256,G+.71,G+1.65,.029,8)
                for z in (G+.78,G+1.58):
                    r.block('DC aluminium',handle,-.163,z,.036,.19,.037)
                r.panel('DC pearl',x0+.12,x1-.12,G+1.34,G+1.43,-.17)
            elif vision:
                for u,_ in segments(x0+.13,x1+.04,7):
                    r.front('DC aluminium',u,u+.058,G+1.35,G+1.405,-.071)
    for x in (-75.4,-65.9,-56.3,-42.2,-30.2,-17.7,-5.2,7.5):
        y=max(-22.25,-11.4-(x+75.4)*.322)
        floor.cyl('DC aluminium',x,y,G,SOFFIT,.193,12)
        floor.cyl('DC plinth',x,y,G,G+.38,.245,12)
    # A pair of dark service doors in the plinth at the western end.
    for x in (-99.,-93.3):
        door=floor.at(x,-37.10,0,math.pi)
        door.box('DC cavity',-2.31,-.33,G,2.31,.09,G+4.78)
        door.panel('DC louvre',-1.95,1.95,G+.07,G+4.43,-.365)
        door.panel('DC aluminium',-2.42,2.42,G+4.79,G+5.01,-.52,.62)
        for u in (-2.14,2.14):
            door.block('DC graphite mesh',u,-.52,G+2.25,.26,.38,4.5)
            door.block('DC cavity',u,-.795,G+.62,.27,.21,1.05)
            door.cyl('DC guard rail',u,-1.26,G,G+.91,.092)
        for z in spread(G+.1,G+4.38,.38):
            jamb.on(door.f).front('DC reveal',-1.95,1.95,z,z+.037,-.372)

def fascia(width):
    # Form a single mitred strip around the change of direction and curved
    # corner. Individual panel boxes would open up gaps at the outer edge.
    inner=OFFICE.buffer(-.02,join_style=2)
    outer=OFFICE.buffer(width,join_style=2)
    return outer.difference(inner).intersection(sh.box(-90,-37.31,17,-6))

def curtain(pack,fins,louvres):
    wall=part(pack,'04 · Office floors and fascia')
    wall.polygon('DC shadowbox',OFFICE.buffer(-3.45,join_style=2),DECK,DECK-SOFFIT-.15)
    wall.polygon('DC roof',OFFICE,DECK+.16,.18)
    wall.polygon('DC white metal',OFFICE.difference(OFFICE.buffer(-.20)),TOP['admin'],.66)
    wall.polygon('DC aluminium',fascia(.72),23.,.38)
    wall.polygon('DC shadowbox',OFFICE,SOFFIT+.52,.43)
    wall.polygon('DC reveal',OFFICE,14.91,1.46)
    # Native glass has a transparent component. Give it depth with a
    # recessed lining, perimeter columns and soffits. The browser uses
    # a view-dependent approximation instead of transmitting through glass.
    lining=part(pack,'07 · Recessed lining and soffits',2)
    for level in (6.05,13.45,22.28):
        lining.polygon('DC grey metal',LOBBY if level==6.05 else OFFICE,level,.15)
    for x in (-72.,-64.,-56.,-48.,-40.,-32.,-24.,-16.,-8.,0.,8.):
        y=max(-21.16,-9.93-(x+75.75)*.322)
        lining.cyl('DC aluminium',x,y-2.3,SOFFIT+.16,22.28,.22,10)
        lining.cyl('DC aluminium',x,y-4.6,G+.16,SOFFIT,.22,10)
    glass=part(pack,'05 · Reflective office curtain wall')
    frame=part(pack,'06 · Pressure plates and transoms',1)
    blades=part(fins,'01 · Office blades',bevel=.022)
    ends=part(fins,'02 · Blade return edges',1)
    ribbons=part(louvres,'01 · Continuous office ribbons',bevel=.025)
    joints=part(louvres,'02 · Ribbon joints',1)
    bands=((6.08,7.36),(12.97,15.25),(20.22,22.92))
    for z0,z1 in bands:
        ribbons.polygon('DC porcelain',fascia(.82),z1-.09,z1-z0-.09)
        ribbons.polygon('DC pearl',fascia(.87),z1,.10)
        ribbons.polygon('DC blade',fascia(.84),z0+.055,.065)
    for f,w,a,b in sides(OFFICE):
        if max(a[1],b[1])<-37:continue
        pane=glass.on(f)
        t=frame.on(f)
        pane.panel('DC shadowbox',-.021,w+.021,SOFFIT,SOFFIT+.52,-.22,.16)
        pane.panel('DC reveal',-.021,w+.021,13.47,14.92,-.20,.14)
        for i,(x0,x1) in enumerate(bays(w,1.59)):
            # Differ the pane finish in broad runs. Transoms and mullions
            # stay visible from ground level in both elevation variants.
            for j,(low,high) in enumerate(((6.56,13.48),(14.9,22.6))):
                pane.front(GLASS[(i//2+j*2)%5],x0-.008,x1+.008,low,high,-.046)
                for z in (low+.94,high-1.55):
                    t.block('DC aluminium',.5*(x0+x1),-.106,z,x1-x0,.12,.073)
                t.front('DC shadowbox',x0,x1,high-1.52,high-.7,-.069)
                t.front('DC shadowbox',x0,x1,low,low+.47,-.069)
            pane.block('DC louvre',x0,-.11,14.46,.089,.21,16.28)
            blade=blades.on(f)
            blade.box('DC blade',x0-.063,-.94,6.26,x0+.063,-.18,22.69)
            blade.box('DC pearl',x0-.075,-.985,6.26,x0+.075,-.919,22.69)
            for z in (7.05,14.34,22.32):
                ends.on(f).block('DC reveal',x0,-.28,z,.18,.48,.12)
        for z0,z1 in bands:
            for u in spread(0,w,2.96,False):
                joints.on(f).front('DC louvre',u-.011,u+.011,z0+.06,z1-.12,-.834)

def hall_shell(pack,fins,louvres):
    hall=part(pack,'01 · Hall and electrical enclosure')
    hall.polygon('DC basalt',BLOCK,SOFFIT,SOFFIT-G+.12)
    hall.polygon('DC grille',BLOCK,DECK,DECK-SOFFIT+.03)
    hall.polygon('DC roof',BLOCK,DECK+.06,.08)
    hall.polygon('DC aluminium',BLOCK.difference(BLOCK.buffer(-.28)),23.,.6)
    service=part(pack,'02 · Service access and vents',1)
    stripe=part(fins,'03 · Banded cladding')
    blades=part(fins,'04 · Hall blades')
    ribbon=part(louvres,'03 · Plant and hall banding')
    slats=part(louvres,'04 · Louver blades',1)
    for f,w,a,b in sides(BLOCK):
        if w<.3:continue
        for x0,x1 in bays(w,8.1):
            u=(x0+x1)/2
            x,y=AXES.inv(*f.xy(u,0))
            if y>-38 and -79<x<10:continue
            d=service.on(f)
            d.panel('DC reveal',x0+.14,x1-.14,G+.18,SOFFIT-.25,-.048,.06)
            if int(u//8)%3==0:
                d.panel('DC cavity',u-1.05,u+1.05,G+.015,G+2.98,-.124,.09)
                d.panel('DC louvre',u-.92,u+.92,G+.025,G+2.86,-.157,.045)
                d.panel('DC cavity',u-.03,u+.03,G+.025,G+2.86,-.164)
                d.panel('DC pearl',u-.51,u+.51,G+3.24,G+3.37,-.26,.24)
            else:
                d.front('DC grille',u-1.75,u+1.75,G+1.,G+4.25,-.081)
                for z in spread(G+1.1,G+4.13,.26):
                    d.front('DC louvre',u-1.73,u+1.73,z,z+.091,-.094)
        for low,high in ((6.09,11.91),(15.55,22.65)):
            stripe.on(f).panel('DC porcelain',0,w,low,high,-.105,.118)
            ribbon.on(f).panel('DC aluminium',0,w,low,high,-.43,.45)
            for z in spread(low+.06,high-.09,.29):
                slats.on(f).panel('DC pearl',0,w,z,z+.105,-.59,.19)
        ribbon.on(f).panel('DC louvre',0,w,11.91,15.55,-.11,.12)
        for z in (6.1,11.84,15.59,22.9):
            ribbon.on(f).panel('DC pearl',-.12,w+.12,z-.09,z+.08,-.62,.65)
        for u,_ in bays(w,1.24):
            blades.on(f).panel('DC blade',u-.066,u+.066,6.07,22.96,-.49,.52)
        for u in spread(0,w,6.4,False):
            slats.on(f).panel('DC blade',u-.06,u+.06,6.07,22.92,-.64,.24)
    # Real floor outlines as separate editable solids, kept out of the web
    # export by detail=2. They are enclosed by the external cladding.
    for n in range(3):
        rooms=sorted(polys(FLOOR[f'IP-010{n}-rooms']),key=lambda g:-g.centroid.x)
        for i,p in enumerate(rooms):
            d=part(pack,f'IP-010{n} · Data hall {i*3+1+n:02}',2)
            d.polygon('DC grey metal',p,G+7.5*(n+1)-.21,7.1)


def impeller(pack):
    # One shared axial impeller. Four pitched, swept blades fit inside the
    # 2.52 m well. The tip velocity at 120 rpm is about 15 m/s.
    rotor=pack.part('04 · Axial impeller',prototype=ROTOR)
    for j in range(4):
        blade=rotor.at(0.,0.,0.,j*math.pi/2)
        stations=[(.18,-.12,.087,.015),(.66,-.184,.21,.023),
                  (1.09,-.067,.41,.013),(1.16,.066,.375,.007)]
        for (u,a,b,h),(v,c,d,k) in zip(stations,stations[1:]):
            blade.face('DC fan',(u,a,-h),(v,c,-k),(v,d,k),(u,b,h))


def roof(pack,fins,louvres):
    impeller(pack)
    phases=random.Random(292712)
    deck=part(pack,'01 · Plant platform')
    deck.polygon('DC plant deck',PLANT,22.75,.37)
    # IP-0103 extends beyond the PP-0103 limit. Show the disputed strip
    # as a lower roof surface. No extra eight metres above the 30.5 m cap.
    deck.polygon('DC plinth',FLOOR['illustrative-over-electrical'],22.51,.07)
    grid=part(pack,'02 · Walkways and pipework',1)
    for y in (-86.7,-63.1,-39.7):
        deck.box('DC cable tray',-112.6,y-.54,22.75,20.17,y+.54,23.11)
        for off in (-.26,.26):
            grid.beam('DC aluminium',(-112.,y+off,23.45),(20.,y+off,23.45),.184)
    for x in (-112.2,-79.72,-46.15,-12.76,19.8):
        deck.box('DC cable tray',x-.42,-86.9,22.75,x+.42,-39.,23.03)
        for y in spread(-86.,-40.,3.2):
            grid.block('DC guard rail',x,y,23.08,.98,.072,.09)
    # Four broad banks align with the room groups. The illustrative roof
    # drawing gives a plant zone, not the number or make of chillers.
    for bank,(x0,x1) in enumerate(segments(-111.65,19.38,4,2.35)):
        core=part(pack,f'03 · Cooling bank {bank+1}')
        fans=part(pack,f'04 · Fan cowls {bank+1}')
        fine=part(pack,f'05 · Grilles and supports {bank+1}',1)
        for y0,y1 in segments(-85.82,-40.15,2,2.5):
            for a,b in segments(x0,x1,6,1.28):
                u=(a+b)*.5
                core.box('DC grille',a+.38,y0,23.04,b-.38,y1,23.94)
                core.box('DC chiller',a,y0,26.18,b,y1,26.74)
                for side in (-1,1):
                    # Inclined coil housings, formed in section.
                    out=u+side*(b-a)*.48
                    core.bar('DC louvre',(u+.75*side,(y0+y1)/2,23.91),
                             (out,(y0+y1)/2,26.29),y1-y0,.18)
                    for y in spread(y0+.12,y1-.12,3.45):
                        fine.block('DC aluminium',u,y,23.02,b-a,.22,.47)
                        fine.bar('DC grey metal',(u+.75*side,y,23.86),(out,y,26.27),.14,.11)
                for lo,hi in segments(y0+.2,y1-.2,6):
                    v=(lo+hi)*.5
                    fans.cyl('DC aluminium',u,v,26.73,27.13,1.48,12,1.41)
                    fans.cyl('DC fan well',u,v,27.115,27.148,1.26,16)
                    fans.cyl('DC fan',u,v,27.14,27.23,.266,10,.211)
                    # Different starting phases keep the banks from flashing
                    # in unison. Both engines use the same absolute clock.
                    phase=phases.uniform(0.,math.tau)
                    pack.instance(ROTOR,AXES(u,v,27.192),phase,1.,'04 · Fan impellers')
                for y in (y0+.18,y1-.18):
                    core.block('DC blade',u,y,25.13,b-a,.42,2.29)
    dark=part(fins,'05 · Open rooftop screen')
    light=part(louvres,'05 · Silver rooftop louvres')
    detail=part(louvres,'06 · Screen blade edges',1)
    for f,w,a,b in sides(PLANT):
        if w<.2:continue
        s=dark.on(f)
        t=light.on(f)
        for x0,x1 in bays(w,4.25):
            s.block('DC graphite mesh',x0,.29,26.85,.19,.36,8.30)
            t.block('DC blade',x0,.3,26.85,.15,.34,8.30)
        for z in (23.,26.45,30.85):
            s.block('DC screen',w/2,.22,z,w,.24,.26)
            t.block('DC pearl',w/2,.22,z,w,.42,.26)
        for x0,x1 in bays(w,.67):
            # Porous blades in front of the plant, no opaque lid.
            s.at((x0+x1)/2,.25,0,.36).block('DC screen',0.,0.,26.86,.255,.65,8.28)
        for z0,z1 in segments(22.79,30.99,16,.115):
            t.panel('DC aluminium',0,w,z0,z1,.04,.26)
            detail.on(f).panel('DC pearl',0,w,z1-.105,z1,-.05,.32)

def build_centre(stage):
    office=stage.pack('office','illustration','01 · Lake frontage','IP-0001, PP-0100, IP-0100–0102')
    block=stage.pack('halls','illustration','02 · Data halls and electrical','IP-0001, IP-0100–0102, PP-0002')
    plant=stage.pack('cooling','illustration','03 · Rooftop cooling','IP-0103, PP-0103, PP-0002')
    fins=stage.pack('fins','fins','04a · Vertical fins','Design and Access Statement 3.6, vertical option')
    louvres=stage.pack('louvres','louvres','04b · Horizontal louvres','Design and Access Statement 3.6, horizontal option')
    reception(office)
    curtain(office,fins,louvres)
    hall_shell(block,fins,louvres)
    roof(plant,fins,louvres)
