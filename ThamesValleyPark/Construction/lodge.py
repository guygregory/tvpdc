"""The west car park entrance by Building 1.

The two directions follow the divided ways (1504095453 and 1504095454).
The lodge uses the measured footprint and the supplied exterior photograph.
Local +X points into the site. Inbound traffic keeps to the left (+Y).
"""
from campus import *
from railings import knee_rail
from civil import ribbon,stripe,arrow
from lettering import label
P=Pack('gate','16 | Campus Park Drive')
F=lodge_axes()
GRADE=surface(F.x,F.y)
BASE=GRADE+.172
def deck(x,y):return surface(*F.xy(x,y))
def frame(x=0,y=0,z=0,a=0):
    return F.child(x,y,z+BASE,a)
def island():
    d=P.part('Island / Kerb and flags',frame())
    # Dropped corners expose the kerbs and drain channels.
    top=[(-3.144,-1.345),(-2.956,-1.502),(2.989,-1.502),(3.164,-1.318),
         (3.164,1.331),(2.979,1.502),(-2.95,1.502),(-3.144,1.341)]
    d.polygon('Kerb',top,-.008,.456)
    d.polygon('Flag',Polygon(top).buffer(-.165),.014,.03)
    for x in spread(-2.958,2.958,.633):
        for y in (-1.456,1.456):d.block('Stone',x,y,-.006,.012,.154,.012)
    for x in (-2.35,-1.755,1.77,2.38):
        d.block('Granite',x,0,.014,.012,2.63,.007)
    for x in (-2.942,2.956):
        for y in (-.723,.723):
            d.block('Granite',x,y,.018,.182,.182,.016)
            d.cyl('Zinc',x,y,.019,.836,.084,14)
            d.cyl('Mullion',x,y,.835,.868,.084,14,.068)
            d.cyl('Fascia',x,y,.868,.881,.068,14,.012)
    d.cyl('Steel',-2.82,-.09,-.028,1.29,.081)
    d.cyl('Slate',-2.82,-.09,1.268,6.63,.051,12,.03)
    d.block('Graphite',-2.836,.019,6.648,.18,.334,.093)
    d.block('Road light',-2.88,.04,6.591,.109,.264,.024)
    d.cyl('Slate',2.81,.09,-.028,5.49,.041,10,.034)
    d.block('Graphite',2.815,.09,5.52,.164,.088,.117)
    d.block('Steel',2.78,.076,5.56,.246,.133,.048)
def cabin():
    d=P.part('Hut / Insulated panels',frame())
    d.box('Graphite',-1.228,-.948,.016,1.226,.948,.164)
    d.box('Joint',-1.23,-.95,.137,1.23,.95,2.532)
    d.box('Graphite',-1.35,-1.069,2.48,1.35,1.069,2.627)
    d.box('Slate',-1.354,-1.074,2.611,1.354,1.074,2.664)
    d.box('Roof',-1.271,-.978,2.662,1.271,.978,2.68)
    for side in (-1,1):
        t=d.on(frame(side*1.228,0,0,side*pi/2))
        for l,r in [(-.97,-.626),(-.623,.58),(.584,.97)]:
            for a,b in [(.163,.741),(.748,1.365),(1.373,1.972),(1.98,2.481)]:
                t.box('Hut aluminium' if a<1 else 'Hut grey',l,-.023,a,r,.008,b)
        t=d.on(frame(0,side*.951,0,pi if side>0 else 0))
        for l,r in segments(-1.237,1.237,4,.007):
            t.box('Hut grey',l,-.021,.166,r,.028,2.51)
        t.box('Graphite',-1.156,-.044,.95,1.17,.06,2.218)
        for l,r in segments(-1.101,1.124,2,.052):
            t.front('Hut glass',l,r,1.017,2.158,-.071)
        t.box('Steel',-1.176,-.108,.919,1.191,.011,.971)
        t.box('Slate',-.731,-.094,.327,-.258,-.054,.756)
        for k in range(10):
            t.box('Joint',-.686,-.102,.349+k*.038,-.302,-.088,.371+k*.038)
    t=P.part('Hut / Front door and frame',frame(-1.236,0,0,-pi/2))
    t.box('Graphite',-.461,-.06,.148,.388,.027,2.327)
    t.box('Matte black',-.354,-.082,.191,.308,-.041,2.236)
    t.front('Hut glass',-.311,.263,.251,2.184,-.085)
    t.block('Slate',-.026,-.089,1.941,.553,.017,.117)
    t.block('Mullion',-.015,-.092,.223,.613,.018,.058)
    t.block('Steel',-.294,-.111,1.147,.048,.064,.244)
    t.block('Steel',-.21,-.161,1.201,.201,.045,.039)
    for z in (.424,1.341,2.05):
        t.cyl('Mullion',.331,-.084,z,z+.095,.012,8)
    t.box('Slate',-.102,-.091,2.395,.094,-.035,2.479)
    t.box('Downlight',-.077,-.106,2.402,.069,-.053,2.44)
    t.cyl('Graphite',-.729,-.092,.018,2.495,.057,10)
    t.block('Mullion',-.729,-.133,.427,.117,.063,.443)
    t.block('Linen',-.616,-.096,2.356,.101,.089,.095)
    t.block('Rubber',-.645,-.115,1.029,.124,.083,.209)
    for x in (-.861,.81):
        t.cyl('Fascia',x,-.151,.006,.775,.023,10)
def arms():
    description=[]
    for wayname,sgn in [('Arrival',1),('Departure',-1)]:
        x=sgn*1.966;y=sgn*1.181
        z=1.023
        f=frame(x,y,0,0 if sgn>0 else pi)
        station=P.part(wayname+' / Stainless pedestal',f)
        station.box('Graphite',-.24,-.173,.012,.237,.165,.062)
        station.box('Barrier trim',-.239,-.172,.059,.234,.169,1.093)
        station.box('Matte black',-.233,-.173,1.093,.233,.169,1.115)
        station.box('Slate',-.245,-.176,1.158,.245,.174,1.186)
        lamp=P.part(wayname+' / Indicator',f)
        lamp.box('Signal red',-.242,-.173,1.114,.242,.172,1.159)
        station.box('Hut grey',-.229,-.127,.089,-.221,.122,.726)
        station.box('Matte black',-.239,-.084,.741,-.201,.083,.831)
        station.beam('Graphite',(-.273,0,z),(.257,0,z),.108,16)
        station.beam('Zinc',(-.286,0,z),(-.25,0,z),.086,16)
        station.block('Graphite',0,.152,.654,.233,.097,.195)
        station.block('Slate',0,.209,.678,.161,.041,.094)
        # The two boom objects have their origins at the actual spindles.
        hinge=f.child(-.317,0,z)
        boom=P.part(wayname+' / Lifting arm',hinge)
        boom.block('Barrier ivory',0,.066,0,.13,.564,.155)
        boom.beam('Barrier trim',(-.08,0,0),(.059,0,0),.061,16)
        boom.block('Steel',0,.294,0,.083,.169,.125)
        for j in range(16):
            a=.362+j*.2091
            boom.box('Barrier red' if j%4 in (0,1) else 'Barrier ivory',-.038,a,-.049,.039,a+.2091,.053)
        boom.box('Barrier red',-.044,3.692,-.058,.046,3.73,.064)
        # White reflective upper strip, silver channel on the underside.
        boom.box('Barrier ivory',-.039,.341,.052,.041,3.703,.062)
        boom.box('Graphite',-.037,.363,-.061,.038,3.695,-.049)
        description.append(dict(name=wayname,pivot=[hinge.x,hinge.y,hinge.z],heading=hinge.a,
                                 local=[(x-sgn*.317),y],angle=radians(85.6),length=3.73))
    (WORK/'site'/'barriers.json').write_text(json.dumps(description,indent=1))
def traffic_island():
    d=P.part('Road / In and out',F)
    for signum in (-1,1):
        # Arrows point in opposite directions, with the incoming arrow on
        # the left when viewed from Campus Parade.
        t=d.at(0,0,0,0 if signum==1 else pi)
        arrow(t.at(-4.41,2.832,0,-pi/2),s=.69)
        stripe(t,-1.885,1.512,-1.885,4.71,.156)
        stripe(t,-4.217,4.84,.044,4.84,.09)
        stripe(t,.044,4.84,3.393,4.81,.09)
        stripe(t,3.393,4.81,7.9,3.62,.09)
        for j in range(7):
            stripe(t,3.861+j*.509,4.49-j*.121,4.13+j*.509,4.755-j*.125,.104)
        for y in [1.88,3.919]:
            t.block('Slate',-3.178,y,.018,.188,.291,.017)
            for j in range(6):t.block('Joint',-3.178,y-.115+j*.046,.029,.137,.023,.005)
    for x0,x1 in ((-13.,-5.4),(5.49,13.2)):
        for x in np.arange(x0,x1,1.846):stripe(d,x,0,x+.696,0,.138)
    project(d.b)
    pts=[(-6.28,12.83),(-6.914,11.131),(-7.589,9.379),(-8.24,7.687),
         (-8.948,5.835),(-7.472,5.571),(-5.798,5.527),(-4.066,5.505),
         (-2.379,5.483),(-.647,5.462)]
    knee_rail(P,F,pts)
    rail=P.part('Road / Reflector posts',F)
    for x,y in [(-.7,-5.256),(4.62,-5.18),(2.,5.218)]:
        z=deck(x,y)
        rail.cyl('Fascia',x,y,z-.043,z+.756,.051,8)
        rail.cyl('Joint',x,y,z+.603,z+.745,.053,8)
    # Low rails on the lawn along the return of Building 1.
    f=buildings[1]
    for a,b in [(2.21,11.424),(14.694,25.691)]:
        p=[f.xy(30.14,x) for x in spread(a,b,1.985)]
        h=[surface(x,y) for x,y in p]
        d=P.part('Road / Lawn rail')
        for pt,z in zip(p,h):
            d.block('Fascia',*pt,z+.338,.119,.118,.784)
        for u,v,y,z in zip(p,p[1:],h,h[1:]):d.bar('Fascia',(*u,y+.594),(*v,z+.594),.124,.129)
if __name__=='__main__':
    island();cabin();arms();traffic_island();P.save()
