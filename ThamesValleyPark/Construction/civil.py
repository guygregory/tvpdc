"""Surface details, lake, road furniture and the glazed links.
Heights in line marking batches are offsets from the triangulated paving.
"""
from campus import *
from facades import handrail,glasswall
from lettering import sign,label
from shapely import affinity
from shapely.ops import nearest_points
SITE=Pack('court','11 | Forecourts and park')
rng=random.Random(3751)
def part(s,frame=WORLD,detail=0,proto=None):return SITE.part(s,frame,detail,proto)
def ribbon(d,p,w,mat='Pale line',z=.026,step=1.65):
    if p.is_empty or p.length<.01:return
    for curve in lines(p):
        points=np.array(curve.segmentize(step).coords)
        a=np.diff(points,axis=0)
        b=np.column_stack([-a[:,1],a[:,0]])
        b/=np.maximum(1.e-6,np.linalg.norm(b,axis=1))[:,None]
        side=np.vstack([b[0],(b[1:]+b[:-1])*.5,b[-1]])*(w/2)
        stations=np.stack([points-side,points+side],axis=1).reshape(-1,2)
        d.mesh([(x,y,z) for x,y in stations],[(j,j+2,j+3,j+1) for j in range(0,len(stations)-2,2)],mat)
def stripe(d,x0,y0,x1,y1,w=.105,m='Pale line',z=.021):
    ribbon(d,LineString([(x0,y0),(x1,y1)]),w,m,z,1.12)
def dash(d,l,w=.11,on=1.,off=2.25,m='Pale line',z=.026,step=1.65):
    t=.08
    while t<l.length:
        b=min(l.length,t+on)
        if b-t>.063:ribbon(d,substring(l,t,b),w,m,z,step)
        t+=on+off
def arrow(d,mat='Pale line',s=1.):
    q=[(-.27,-1.44),(.27,-1.44),(.27,.39),(.84,.39),(0,1.52),(-.84,.39),(-.27,.39)]
    d.polygon(mat,[(x*s,y*s) for x,y in q],.025)
def markings():
    s=setting()
    d=part('Roads / Bay lines',detail=1)
    fine=part('Roads / Pedestrian and accessible markings',detail=1)
    for j,b in enumerate(s['bays']):
        L=b.width/2
        a=d.on(b.frame())
        for side in (-L,L):
            stripe(a,-2.31,side,2.36,side,.082 if b.zone else .095)
        if not b.zone:
            stripe(a,-2.31,-L,-2.31,L,.088)
            for u in (-1,1):stripe(a,2.35,u*L,2.35,u*(L-.31),.088)
        if b.access:
            # Blue wheelchair symbol with a hatched margin.
            k=fine.on(b.frame()).at(-.395,0,0,-pi/2)
            k.top('Accessible',-1.045,-1.042,1.045,1.05,.026)
            k.polygon('Pale line',Point(-.17,.68).buffer(.168,quad_segs=5),.037)
            ribbon(k,LineString([(-.18,.507),(-.121,.04),(.312,.04),(.49,-.452),(.718,-.38)]),.142,z=.042)
            stripe(k,-.17,.286,.297,.286,.097,z=.039)
            ribbon(k,LineString([(-.19+.506*cos(x),-.284+.53*sin(x)) for x in np.linspace(1.89,6.02,15)]),.132,z=.039)
            for x in np.arange(-2.23,1.93,.53):stripe(a,x,L-.49,x+.47,L,.082,'Pale line',.021)
    for i,f in buildings.items():
        a,b,c=gate(i)
        z=fine.on(f)
        for x in (-1.877,1.877):
            for y,Y in [(-c,-b-3),(-b+3,-a-3),(-a+3,-6.34)]:
                stripe(z,x,y,x,Y,.088,'Granite',.03)
            for D in [-a,-b]:
                for y in np.arange(D-2.88,D+2.99,.72):
                    stripe(z,x-.228,y,x+.228,y,.145,'Pale line',.03)
        if i>=4:
            for side in (-1,1):
                for u in np.arange(2.42,17.82,1.23):
                    stripe(z,u*side,-a+3.02,(u+1.74)*side,-a+5.61,.097)
                stripe(z,2.2*side,-a+2.96,19.8*side,-a+2.96,.117)
                stripe(z,2.2*side,-a+5.65,19.8*side,-a+5.65,.117)
                for y in np.arange(-a-1.8,-a+5.,1.42):
                    stripe(z,-1.74*side,y,1.74*side,y+2.041,.08,'Road yellow',.034)
            for x in (-1.76,1.76):stripe(z,x,-a-2.,x,-a+6.36,.094,'Road yellow',.034)
    center=part('Roads / Lane markings')
    for i in (424202597,134914357,378438807):
        line,width=s['drives'][i]
        dash(center,line,.103,1.92,4.44)
        for side in (-1,1):
            a=line.offset_curve(side*(width*.5-.203))
            # Break the edge line at the turns.
            cutter=merge([q.buffer(w*.5+.33,quad_segs=2) for k,(q,w) in s['drives'].items() if k!=i and q.distance(line)<9.5])
            ribbon(center,a.difference(cutter),.073,'Pale line',.023)
    for i in [146466732,146466769,146466760,146466740,429609464,1504095452]:
        p,w=s['drives'][i]
        for station in (4.11,4.56):
            f=follow(p,station)
            dash(center.on(f),LineString([(0,-w*.44),(0,.02)]),.167,.543,.326)
        f=follow(p,7.78)
        d0=center.on(f)
        ribbon(d0,LineString([(-.96,-w*.39),(-.96,-.42),(1.18,-w*.255),(-.96,-w*.39)]),.131)
        stripe(d0,-3.5,0,3.22,0,.13)
    for i in (134914357,424202597):
        line,w=s['drives'][i]
        for t in ([72,198,304] if i==424202597 else [78,204]):
            if t>line.length-14:continue
            f=follow(line,t,1.46).child(a=-pi/2)
            z=fine.on(f)
            ribbon(z,LineString([(1.18*cos(a),1.947*sin(a)) for a in np.linspace(0,tau,39)]),.114)
            label(z,'Pale line','20',0,0,.035,1.65,2.,.003,'bold',True)
    for b in (d,center,fine):project(b.b)
    # Individual precast units with narrow joints form the kerb.
    d=part('Roads / Precast kerbs',detail=1)
    # The bend by the entrance sign has a continuous profile in gateway.py.
    for ln in lines(s['kerbs'].difference(SIGN_BEND)):
        ln=ln.simplify(.082)
        p=list(ln.segmentize(1.79).coords)
        for (x,y),(X,Y) in zip(p,p[1:]):
            if hypot(x-X,y-Y)<.089:continue
            a=d.at(x,y,0,atan2(Y-y,X-x))
            L=hypot(x-X,y-Y)
            a.box('Kerb',.003,-.086,-.055,L-.003,.086,.097,faces=BOX[1:5]+BOX[5:])
    project(d.b)
def streetlight():
    key='street · curved column'
    d=part('Lighting / Campus lantern',proto=key)
    d.cyl('Steel',0,0,-.21,.143,.162)
    d.cyl('Slate',0,0,.075,1.9,.094,12,.086)
    d.cyl('Mullion',0,0,1.9,6.16,.086,12,.054)
    d.cyl('Graphite',0,0,1.869,1.918,.099)
    d.cyl('Joint',0,0,.794,1.364,.097)
    for j in range(5):
        a=j*pi/10;b=a+pi/10
        d.beam('Mullion',(.52*(1-cos(a)),0,6.16+.52*sin(a)),(.52*(1-cos(b)),0,6.16+.52*sin(b)),.054)
    d.box('Slate',.428,-.077,6.62,1.013,.077,6.743)
    d.ellip('Graphite',1.02,0,6.679,.52,.243,.115,12,4)
    d.box('Road light',.776,-.155,6.56,1.415,.155,6.611)
    key2='street · lantern'
    d=part('Lighting / Footway post',proto=key2)
    d.cyl('Graphite',0,0,-.24,.12,.15,10)
    d.cyl('Slate',0,0,.064,3.52,.08,10,.045)
    d.cyl('Graphite',0,0,3.46,3.61,.149,10,.214)
    d.cyl('Road light',0,0,3.6,3.74,.198,10,.253)
    d.cyl('Mullion',0,0,3.73,3.82,.323,10,.176)
    d.cyl('Slate',0,0,3.817,3.859,.177,10,.05)
    s=setting()
    lights=[]
    def place(x,y,a,high=True):
        if any(hypot(x-l[0],y-l[1])<10.2 for l in lights):return
        z=surface(x,y)
        SITE.instance(key if high else key2,(x,y,z),a,1.,'Lighting / Street columns' if high else 'Lighting / Walk lights')
        lights.append([x,y,z,a,int(high)])
    for i in [424202597,134914357,146466766,134914358,429609464,146466732,146466740]:
        l,w=s['drives'][i]
        if i==134914358:
            # These two straight columns are modelled at the sign.
            for x,y,angle in ((-187.37,-41.935,-1.32),(-195.71,-50.24,1.45)):
                lights.append([x,y,surface(x,y),angle,1])
            continue
        for j,t in enumerate(np.arange(11,l.length-4,27.7)):
            signum=1 if i==424202597 else -1 if i==134914357 else (-1)**j
            for k in [0,3,-3,5,-5]:
                f=follow(l,t+k,signum*(w*.5+.746))
                if any(g.distance(Point(f.x,f.y))<v*.5+.115 for other,(g,v) in s['drives'].items() if other!=i):continue
                place(f.x,f.y,f.a-pi/2*signum)
                break
    for i,f in buildings.items():
        a,b,c=gate(i)
        for x in ([-16.,8.54,19.8,30.] if i==1 else [-9.31,9.32]):
            place(*f.xy(x,-(a+b)/2),f.a+pi*.5,False)
        for x in [-18,18]:
            if i==5 and x<0:continue
            place(*f.xy(x,-5.618),f.a-pi*.5,False)
    l=LineString(way(146466744))
    for t in np.arange(34,l.length-5,39.2):
        f=follow(l,t,1.53)
        if not water(146466751).buffer(.4).contains(Point(f.x,f.y)):place(f.x,f.y,f.a,False)
    for j in [667883747,667883749,667883743,667883750,848247668,848247667]:
        line,w=s['drives'][j]
        for t in np.arange(15,line.length,32):
            f=follow(line,t,w*.5+5.61)
            place(f.x,f.y,f.a-pi/2)
    (WORK/'site'/'lights.json').write_text(json.dumps(np.round(lights,4).tolist()))
def signs():
    s=setting()
    dirs=part('Wayfinding / Directional panels',detail=1)
    for n,i in enumerate([146466732,146466769,146466760,146466740,429609464]):
        g,w=s['drives'][i]
        f=follow(g,5.77,w*.5+1.08)
        at=Frame(f.x,f.y,surface(f.x,f.y),f.a+pi/2)
        d=dirs.on(at)
        d.box('Steel',-.426,-.088,-.18,.43,.088,.295)
        d.box('Wayfinding',-.45,-.108,.243,.45,.108,1.98)
        names=['Building 1','Building 2','Building 3','NOW','HERE']
        for j,text in enumerate([names[n],'Parking']):
            label(d,'White paint',text,.08,-.114,1.717-j*.67,.542 if len(text)>5 else .419,.084,.011)
            for x,y in [(-.294,1.741-j*.67)]:
                d.box('White paint',x-.006,-.118,y-.105,x+.007,-.108,y+.049)
                for dx in [-.051,.051]:d.bar('White paint',(x,-.118,y+.049),(x+dx,-.118,y-.004),.012)
        d.block('Mullion',0,-.11,1.322,.806,.013,.012)
        label(d,'White paint','Exit',.032,-.115,.694,.23,.101,.01)
    # Building markers at the head of the pedestrian approaches.
    for i,f in buildings.items():
        a,b,dist=gate(i)
        x=-2.57;y=-dist-1.31
        X,Y=f.xy(x,y)
        z=surface(X,Y)
        d=dirs.on(Frame(X,Y,z,f.a))
        d.block('Steel',0,0,.166,.806,.174,.525)
        d.block('Wayfinding',0,0,1.14,.817,.187,1.66)
        label(d,'White paint',str(i),0,-.111,1.521,.238 if i==1 else .387,.533,.022)
        label(d,'White paint','Building',0,-.108,.801,.577,.129,.016)
        if i==1:sign(d,0,-.121,1.015,.124,.032)
    # Slim signs at the HERE and NOW entrances.
    for j in (4,5):
        f=buildings[j]
        t=f.xy(-24,-11.2);X,Y=t
        d=dirs.on(Frame(X,Y,surface(*t),f.a))
        d.box('Dark timber',-.89,-.12,-.25,.896,.122,1.08)
        d.box('Lovage',-.902,-.146,1.043,.902,.141,1.34)
        label(d,'Graphite','HERE + NOW',0,-.166,1.185,1.63,.176,.029)
def linkways():
    # The two suspended links extend to meet the fitted flank planes.
    for i,(a,b) in enumerate([((-38.73,-74.884),(-15.528,-70.178)),((33.533,-53.26),(55.06,-38.73))]):
        z=4.07 if i==0 else 4.57
        f=Frame(*a,z,atan2(b[1]-a[1],b[0]-a[0]));L=hypot(*sub((*b,0),(*a,0))[:2])
        d=part('Linkways / Bridge '+str(i+1),f)
        t=part('Linkways / Bridge frames',f,1)
        d.box('Fascia',0,-2.,-.416,L,2.,.21)
        d.box('Graphite',0,-1.812,.11,L,1.812,.36)
        d.box('Roof',0,-2.007,3.41,L,2.007,3.774)
        for l in [-1,1]:
            h=f.child(0,-1.824) if l<0 else f.child(L,1.824,0,pi)
            w=d.on(h);bar=t.on(h)
            glasswall(w,bar,rng,0,L,0,.264,3.46,round(L/1.35),2,'Atrium',.077)
            w.box('Pearl 3',0,-.142,.1,L,.18,.611)
            for u in np.arange(.12,L,1.42):bar.box('Joint',u,-.144,.112,u+.014,.18,.587)
            for x in (L*.12,L*.85):
                t.cyl('Concrete',x,l*1.16,-8.016,-.269,.297,12)
                t.cyl('Steel',x,l*1.16,-.653,-.415,.331,12)
    for i in (1504691934,949040257):
        g=water(i)
        z=1.18;title='Garden pavilion' if i==1504691934 else 'HERE + NOW'
        d=part('Linkways / '+title)
        t=part('Linkways / Timber fins',detail=1)
        d.polygon('Graphite',g,z+.22,2.281)
        d.polygon('Stone',g.buffer(-.31),z+3.02,2.81)
        d.polygon('Canopy',g.buffer(.147,join_style=2),z+3.311,.33)
        d.polygon('Roof',g.buffer(-.17),z+3.371,.135)
        for a,b in zip(g.exterior.coords,list(g.exterior.coords)[1:]):
            L=hypot(a[0]-b[0],a[1]-b[1])
            if not g.exterior.is_ccw:a,b=b,a
            f=Frame(*a,z,atan2(b[1]-a[1],b[0]-a[0]));w=d.on(f)
            if L>5.2:
                glasswall(w,t.on(f),rng,0,L,.05,.21,3.03,round(L/1.288),1,'Atrium')
            else:
                w.box('Canopy',0,-.02,.16,L,.143,3.04)
                for x in spread(0,L,.231):
                    t.on(f).box('Dark timber',x-.034,-.109,.166,x+.035,.024,3.022)
if __name__=='__main__':
    markings()
    streetlight()
    signs()
    linkways()
    SITE.save()
