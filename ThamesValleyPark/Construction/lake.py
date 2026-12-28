"""A shallow ornamental lake, timber crossing and landscape furniture."""
from campus import *
from facades import handrail
from lettering import label
P=Pack('lake','12 | Campus Lake')
R=random.Random(108)
def bridge():
    p,q=way(146466750)
    bearing=atan2(q[1]-p[1],q[0]-p[0]);L=hypot(q[0]-p[0],q[1]-p[1])
    f=Frame(*p,0,bearing)
    d=P.part('Azure Bridge / Arched deck',f)
    t=P.part('Azure Bridge / Rails and steelwork',f,1)
    A=surface(*p)+.051;B=surface(*q)+.051
    def height(x):
        u=x/L
        return lerp(A,B,u)+.218*(4*u*(1-u))
    for a,b in segments(-.251,L+.251,68,.007):
        h0,h1=height(a),height(b)
        d.loft(R.choice(['Dark timber','Western cedar','Western cedar']),[[(x,-1.43,h-.087),(x,1.43,h-.087),(x,1.43,h),(x,-1.43,h)] for x,h in [(a,h0),(b,h1)]])
    for y in (-1.314,1.314):
        for a,b in segments(-.18,L+.18,8):
            h0=height(a);h1=height(b)
            d.bar('Graphite',(a,y,h0-.21),(b,y,h1-.21),.173,.28)
            d.bar('Dark timber',(a,y,h0+1.119),(b,y,h1+1.119),.142,.092)
            for h in (.176,.922):d.bar('Slate',(a,y,h0+h),(b,y,h1+h),.069,.063)
            for x in spread(a,b,.129,False):t.cyl('Steel',x,y,height(x)+.18,height(x)+.94,.014,6)
        for x in spread(-.18,L+.18,L/8):
            h=height(x)
            d.block('Graphite',x,y,h+.46,.09,.088,1.251)
            t.block('Zinc',x,y,h+.017,.17,.137,.052)
        for x in (.26,L-.26):
            d.cyl('Stone',x,y,height(x)-1.34,height(x)-.137,.153)
    # Short pier on the path towards the spray.
    a,b=way(146466759)[:2]
    angle=atan2(a[1]-b[1],a[0]-b[0])
    f=Frame(*a,LAKE+.265,angle);d=P.part('Lake Path / Landing',f)
    for x in np.linspace(-2.57,1.52,30):
        d.box('Western cedar',x-.064,-1.952,-.091,x+.064,1.952,.022)
    for y in (-1.81,1.81):
        handrail(d,(-2.43,y,.015),(1.47,y,.015),1.042,1.37,3,'Steel')
        d.box('Dark timber',-2.67,y-.11,-.214,1.59,y+.11,-.065)
        for x in (-2.3,-.2,1.34):d.cyl('Dark timber',x,y,-1.17,.039,.117,8)
    handrail(d,(1.47,-1.81,.02),(1.47,1.81,.02),1.042,1.37,3,'Steel')
def fountain():
    f=Frame(-38.,81.,LAKE)
    base=P.part('Fountain / Aerator',f)
    base.cyl('Graphite',0,0,-.28,.14,.742,24,.571)
    base.cyl('Steel',0,0,.123,.187,.446,24)
    d=P.part('Fountain / Crown',f)
    for k in range(42):
        t=tau*k/42
        a=(.14*cos(t),.14*sin(t),.111)
        apex=R.uniform(2.93,4.18) if k%3==0 else R.uniform(1.348,2.42)
        extent=R.uniform(.715,1.115) if k%3==0 else R.uniform(2.42,3.84)
        def at(u):
            r=.16+extent*u
            return r*cos(t),r*sin(t),.124*(1-u)+4.*u*(1.-u)*apex
        for j in range(9):
            if j>=5 and R.random()<.47:continue
            A=j*.095;B=A+.099
            rad=.043-.032*B
            d.beam('Jet',at(A),at(B),rad,4,rad*.66,False)
    for group in range(3):
        spray=P.part('Fountain / Falling spray '+str(group+1),f)
        for j in range(1270):
            a=R.random()*tau;r=R.uniform(.34,3.579)
            high=R.uniform(2.73,4.26) if r<1.41 else R.uniform(.56,2.45)
            u=R.uniform(.12,1.0)
            x=r*u*cos(a)+R.uniform(-.12,.12)
            y=r*u*sin(a)+R.uniform(-.12,.12)
            z=4*u*(1-u)*high+.057
            wide=R.uniform(.009,.046)
            w=wide*R.uniform(.77,2.82)
            spray.face('Jet',(x-wide,y-wide,z-w),(x+wide,y,z-w),(x,y+wide,z+w))
    d=P.part('Fountain / Ripples',f,1)
    for j in range(101):
        t=R.random()*tau;radius=R.uniform(.85,4.87)
        span=R.uniform(.095,.5)
        thick=R.uniform(.008,.038)
        for a,b in segments(t,t+span,7):
            d.face('Jet',*((r*cos(v),r*sin(v),.018) for r,v in ((radius,a),(radius+thick,a),(radius+thick,b),(radius,b))))
def bench():
    name='Park bench'
    d=P.part('Library / Park bench',prototype=name)
    for x in [-.73,.73]:
        for y in (-.185,.185):d.block('Graphite',x,y,.172,.068,.077,.561)
        d.block('Slate',x,0,.392,.077,.556,.054)
        d.bar('Slate',(x,.19,.395),(x,.281,.92),.068,.05)
        d.bar('Slate',(x,-.18,.421),(x,-.16,.64),.051,.049)
        d.bar('Slate',(x,-.16,.64),(x,.226,.64),.053,.049)
    for k in range(5):
        d.block('Western cedar',0,-.205+k*.099,.451,1.98,.086,.055)
    for k in range(4):
        d.block('Dark timber' if k==3 else 'Western cedar',0,.174+k*.019,.566+.093*k,1.947,.052,.081)
    for u,v in [(-93,45),(-125,30),(-151,18),(-122,-10),(-63,64),(-48,64),(-10,76),(-11,112),(15,104),(-39,97),(-20,118)]:
        line=LineString(way(146466744))
        point=Point(u,v)
        p=line.interpolate(line.project(point))
        lake=water(146466751)
        x,y=lake.exterior.interpolate(lake.exterior.project(p)).coords[0]
        angle=atan2(y-p.y,x-p.x)
        F=Frame(p.x-1.717*cos(angle),p.y-1.717*sin(angle),0,angle+pi/2)
        z=surface(F.x,F.y)
        P.instance(name,(F.x,F.y,z),F.a,1.,'Walks / Benches')
        pad=P.part('Walks / Bench pads',F)
        pad.box('Block',-1.206,-.604,z-.22,1.206,.598,z+.012)
    # Low circular area in the memorial garden.
    x,y=-137.1,38.94
    z=surface(x,y)
    d=P.part('Memorial garden / Stone and planting',Frame(x,y,z))
    d.cyl('Gravel',0,0,-.84,.011,4.14,44)
    d.cyl('Granite',0,0,.016,.252,.97,32,.945)
    d.cyl('Steel',0,0,.251,.302,.733,32)
    d.cyl('Planting bed',0,0,.303,.308,.675,32)
    for j in range(45):
        a=j*2.44141;w=R.uniform(.18,.644)
        d.ellip('Hedge %d'%R.randrange(6),w*cos(a),w*sin(a),.388,.194,.211,R.uniform(.127,.412),6,3)
    for a in (1.2,2.7,4.4,5.85):
        P.instance(name,(x+3.2*cos(a),y+3.2*sin(a),z+.01),a-pi/2,1.,'Memorial garden / Benches')
def cycles():
    # Covered cycle stand at the end of the third forecourt.
    f=Frame(67.55,14.396,.42,radians(44.9))
    d=P.part('Bicycle shelter / Frame',f,1)
    for x in np.linspace(-2.34,2.34,5):
        for y in [-1.12,1.12]:
            d.cyl('Steel',x,y,-.86,1.96,.039)
        for a,b in segments(-1.41,1.41,10):
            d.beam('Slate',(x,a,2.591-.30*a*a),(x,b,2.591-.30*b*b),.047)
    for a,b in segments(-1.41,1.41,10):
        d.face('Balustrade',(-2.45,a,2.63-.30*a*a),(2.45,a,2.63-.30*a*a),(2.45,b,2.63-.30*b*b),(-2.45,b,2.63-.30*b*b))
    for x in np.linspace(-2.1,2.1,7):
        for y in [-.393,.393]:d.cyl('Steel',x,y,-.4,.77,.033,8)
        d.beam('Steel',(x,-.398,.769),(x,.398,.769),.034,8)
    for i in (1,4,5):
        f=buildings[i]
        x=20 if i==1 else 16
        for k in range(4):
            X,Y=f.xy(x+k*.84,-4.148);Z=surface(X,Y)
            g=d.on(Frame(X,Y,Z,f.a))
            for y in (-.4,.4):g.cyl('Graphite',0,y,-.054,.776,.034,8)
            g.beam('Graphite',(0,-.403,.77),(0,.403,.77),.034,8)
if __name__=='__main__':
    bridge();fountain();bench();cycles()
    P.save()
