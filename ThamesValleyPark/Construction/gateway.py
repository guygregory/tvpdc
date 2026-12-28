"""Western approach to Microsoft Campus Drive.

Wokingham 240340, LOM drawing 2139-A-P002 B gives the dimensions of SG-1.
This model shows its photographed position opposite Park Kitchen, not the
proposed relocation drawn in red on that plan. The origin, road furniture and
planting are estimates from the reference photos and road centre lines.
"""
from campus import *
from civil import ribbon,dash
from lettering import label,sign
from railings import knee_rail
P=Pack('gateway','17 | Roundabout and entrance')
S=setting()
R=random.Random(966)
X,Y=-189.62,-37.449
def anchor(x,y,a=0):return Frame(x,y,surface(x,y),a)
def monument():
    a=.258-pi/2
    f=anchor(X,Y,a)
    z=max(surface(*f.xy(i,0)) for i in (-3.,-1.,1.,3.))
    f.z=z+.011
    d=P.part('SG-1 / Black casing',f,bevel=.002)
    d.box('Satin plinth',-3.011,-.103,-.179,3.011,.103,.244)
    # A single sheet from end to end. One uninterrupted front quad
    # keeps the finish and its shading continuous across the lettering.
    d.box('Monument panel',-3.015,-.1075,.242,3.015,.1075,1.9)
    # Off-centre placement is deliberate. The left margin in the face-on
    # photograph is 7% of the width and there is more air to the right.
    d=P.part('SG-1 / Four colours and white letters',f)
    sign(d,-.538,-.124,.626,.878,.0175)
    d=P.part('SG-1 / Gravel apron',f)
    d.polygon('Path gravel',[(-3.59,-.621),(3.58,-.621),(3.58,.638),(-3.59,.638)],.022,.21)
    # Independent small stones are concentrated near the edges of the pad.
    pebbles=P.part('SG-1 / River stones',f,detail=1)
    for j in range(1376):
        x=R.uniform(-3.63,3.639);y=R.uniform(-.66,.679)
        if abs(x)<3.05 and abs(y)<.102:continue
        z=.019+R.uniform(-.004,.003)
        r=R.uniform(.012,.046)
        d=pebbles.at(x,y,z,R.random()*tau)
        pts=[(r,0.,0.),(-r,0.,0.),(0.,r*.711,0.),(0.,-.795*r,0.),(.14*r,.189*r,.622*r)]
        d.mesh(pts,[(0,2,4),(2,1,4),(1,3,4),(3,0,4)],R.choice(('Shingle','Shingle','Pale shingle','Brown shingle')))
    m=P.part('SG-1 / Access cover',f)
    m.block('Zinc',-3.401,.069,.041,.266,.515,.026)
    for i in range(9):m.block('Slate',-3.4,.069+(i-4)*.048,.055,.212,.014,.003)

def lamp(x,y,a):
    d=P.part('Approach / Black LED column',anchor(x,y,a))
    d.cyl('Graphite',0,0,-.21,.149,.138,16)
    d.cyl('Matte black',0,0,.042,1.98,.118,14,.105)
    d.cyl('Matte black',0,0,1.96,8.856,.094,14,.053)
    head=d.at(z=.866)

    head.cyl('Graphite',0,0,7.84,7.96,.063,12)
    head.box('Matte black',-.064,-.132,7.942,.454,.132,8.017)
    head.box('Slate',.19,-.118,7.922,.485,.118,7.981)
    head.block('Road light',.339,0,7.917,.261,.213,.017)
    d.block('Matte black',0,-.114,.89,.098,.024,.528)
    d.block('Linen',-.11,0,.677,.023,.051,.073)

def entry_sign():
    d=P.part('Earley East / Marker',anchor(-160.34,-50.19,-1.24))
    d.box('Earley navy',-.654,-.127,-.147,.654,.128,2.173)
    label(d,'White paint','Earley East',-.044,-.143,1.938,1.075,.148,.017,'bold')
    label(d,'White paint','Reception',-.299,-.143,1.635,.519,.094,.017)
    d.extruded('Earley teal',Polygon([(-.222,1.267),(-.061,1.427),(.353,1.032),(-.05,.622),(-.219,.775),(.044,1.023)]),-.144,.025)
    d=P.part('Earley East / Access arm',anchor(-159.62,-52.587,-1.263))
    for side in (-1,1):d.box('Barrier red',side*.17-.048,-.112,-.062,side*.17+.048,.114,1.098)
    d.block('Barrier red',0,0,.73,.36,.215,.568)
    d.beam('Graphite',(0,-.18,1.016),(0,.15,1.016),.113,12)
    for j in range(20):
        d.block('Barrier red' if j in (0,1,4,6,9,12,13,16) else 'Barrier ivory',0,-.166,1.23+j*.394,.086,.066,.394)
    d=P.part('Approach / Keep left',anchor(-158.56,-40.318,-1.291))
    d.polygon('Kerb',LineString([(0.,-1.8),(0.,1.8)]).buffer(.407,quad_segs=6),.109,.214)
    for sgn in (1,-1):
        t=d.at(0,sgn*1.65,.105,0 if sgn<0 else pi)
        t.block('Matte black',0,0,.055,.53,.44,.16)
        t.block('Linen',0,0,.38,.293,.223,.578)
        t.beam('White paint',(0,-.13,.855),(0,.13,.855),.234,20)
        t.beam('Accessible',(0,-.14,.855),(0,-.135,.855),.19,20)
        t.bar('White paint',(-.091,-.146,.772),(.106,-.146,.951),.044)
        for u,v in ((-.097,.897),(.03,.768)):
            t.bar('White paint',(-.091,-.146,.772),(u,-.146,v),.044)

INNER_LINE=.381
STRIP_GROUPS=[(-193.997,-45.024,-.076),(-181.83,-45.24,.14),(-205.72,-43.498,-.1)]

def rumble_strips(d,island):
    # The two lengths of each bar differ on a bend. Cut the complete strip
    # against the inner yellow lines, including the flare by the roundabout.
    approach=box(-218.,-54.,-172.,-30.)
    lane=S['paving'].intersection(approach).buffer(-INNER_LINE).difference(island)
    paint=[]
    for x,y,a in STRIP_GROUPS:
        f=Frame(x,y,0,a)
        for j in range(9):
            u=(j-4)*.38
            bar=f.planar([(u-.084,-10),(u+.084,-10),(u+.084,10),(u-.084,10)])
            paint.append(bar.intersection(lane))
    # Follow every change of camber in the triangulated road. A single long
    # quad can sink through the tarmac when seen from the low opening camera.
    bands=shapely.union_all(paint)
    with np.load(WORK/'site'/'ground.npz') as ground:
        triangles=ground['v'][ground['t'],:2]
    x0,y0,x1,y1=bands.bounds
    mask=((triangles.max(1)>=[x0,y0])&(triangles.min(1)<=[x1,y1])).all(1)
    for tri in triangles[mask]:
        covered=Polygon(tri).intersection(bands)
        if covered.area>1e-7:
            d.polygon('Ochre stripes',covered,.005)

def roadside():
    lamp(-187.37,-41.935,-1.32)
    lamp(-195.71,-50.24,1.45)
    g=S['drives']
    def road(i):return g[i][0]
    edge=S['kerbs'].intersection(box(-219.,-44.1,-141.,-21.25))
    guide=max(lines(edge),key=lambda p:p.length)
    if guide.coords[0][0]>guide.coords[-1][0]:guide=guide.reverse()
    print('Kerb',guide.length,guide.coords[0],guide.coords[-1])
    # Share cross-sections along the bend so the road-facing edge stays
    # continuous even at the low camera height of the opening shot.
    bend=guide.intersection(SIGN_BEND)
    kerb=P.part('Approach / Curved kerb')
    profile=[(-.086,-.055),(.086,-.055),(.086,.097),(-.074,.097),(-.086,.085)]
    rings=[]
    for station in np.linspace(0,bend.length,1+ceil(bend.length/.25)):
        f=follow(bend,station)
        rings.append([f(0,y,z) for y,z in profile])
    kerb.loft('Kerb',rings)
    project(kerb.b)
    rail=guide.offset_curve(.719,quad_segs=6)
    if rail.geom_type!='LineString':rail=max(lines(rail),key=lambda p:p.length)
    pts=[rail.interpolate(j).coords[0] for j in np.linspace(0,rail.length,1+round(rail.length/1.91))]
    knee_rail(P,WORLD,pts)
    d=P.part('Approach / Yellow restrictions')
    for off in (-.205,-INNER_LINE):
        ribbon(d,guide.offset_curve(off),.087,'Ochre stripes',.008,.32)
    south=S['kerbs'].intersection(box(-216.,-50.14,-172.5,-44.62))
    for ln in lines(south):
        if ln.length<7.:continue
        if ln.coords[0][0]>ln.coords[-1][0]:ln=ln.reverse()
        for off in (.205,INNER_LINE):ribbon(d,ln.offset_curve(off),.087,'Ochre stripes',.008,.32)
    project(d.b)
    d=P.part('Approach / Rumble strips and lane paint')
    l=road(134914358)
    dash(d,l,.093,2.051,4.27,z=.003,step=.25)
    for i in (22817688,134914353):
        u=substring(road(i),2.,road(i).length-2.)
        if i==134914353:dash(d,u,.107,1.416,3.25,z=.003,step=.25)
    splitter=anchor(-208.595,-41.51,-.143)
    island=LineString([(-2.4,0),(4.,0)]).buffer(.376,quad_segs=6)
    rumble_strips(d,splitter.planar(island.exterior.coords))
    project(d.b)
    d=P.part('Approach / Splitter island',splitter)
    d.polygon('Kerb',island,.112,.21)
    d.block('Linen',3.92,0,.481,.227,.285,.71)
    for y in (-.149,.149):d.block('Road yellow',3.92,y,.418,.176,.013,.479)
    d.block('Road yellow',4.036,0,.418,.013,.244,.49)

def planting():
    # Two mature canopies frame the left of the photograph. Young trees on
    # the inside of the bend and the belt by the turn to Earley East give the
    # foreground and background their separate seasonal silhouettes.
    def tree(i,x,y,h,w):
        P.instance('canopy-%02d'%i,(x,y,surface(x,y)-.033),R.random()*tau,(w,w*R.uniform(.949,1.095),h/10.24),'Approach / Mature trees')
    for q in [(1,-186.32,-35.74,10.36,1.019),(7,-190.52,-30.56,10.129,.97),
              (6,-191.63,-26.67,9.71,.996),(2,-196.91,-22.08,9.33,1.09),
              (2,-180.07,-37.912,7.71,.739),(6,-174.86,-34.948,5.81,.615),
              (1,-153.65,-46.071,10.249,1.137),(6,-159.31,-43.49,9.08,1.148),
              (3,-152.18,-50.204,10.766,1.092),(7,-163.13,-59.738,10.285,.948),
              (3,-170.79,-56.71,8.711,.93)]:
        tree(*q)
    for j in range(69):
        x=R.uniform(-162.6,-150.5);y=R.uniform(-53.358,-43.447)
        if x<-157.46 and y< -47.1:continue
        if S['paving'].contains(Point(x,y)):continue
        q=R.uniform(.86,1.59)
        P.instance('thicket-%02d'%(j%5),(x,y,surface(x,y)-.054),R.random()*tau,(q,q,q*R.uniform(.854,1.213)),'Earley East / Green buffer')
if __name__=='__main__':
    monument()
    roadside()
    entry_sign()
    planting()
    P.save()
