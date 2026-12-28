"""Context beyond the campus. A few identifiable landmarks and business-park
elevations sit within a lighter layer of massing derived from OSM and LiDAR.
"""
from campus import *
from shapely.ops import substring
from scipy.ndimage import gaussian_filter1d
from collections import Counter
import sys
R=random.Random(12)
NEIGHBOURS=Pack('neighbours','15 | Beyond Campus Drive')
CITY=Pack('city','21 | Reading')
def mass(d,g,b,z,wall,roof,hip=0):
    """An open-bottom extrusion, optionally folded onto a hipped ridge."""
    for poly in polys(g):
        if poly.area<2.:continue
        if len(poly.interiors):
            d.polygon(roof,poly,z)
            for ring in (poly.exterior,*poly.interiors):
                q=ring.coords[:]
                if not poly.exterior.is_ccw:q=q[::-1]
                for p,y in zip(q,q[1:]):d.face(wall,(*p,b),(*y,b),(*y,z),(*p,z))
            continue
        a=poly.exterior.coords[:-1]
        if not poly.exterior.is_ccw:a=a[::-1]
        n=len(a)
        if n<3:continue
        E=z-hip
        points=[(*p,h) for h in (b,E) for p in a]
        faces=[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
        mats=[wall]*n
        if hip and n==4:
            if hypot(a[0][0]-a[1][0],a[0][1]-a[1][1])>hypot(a[1][0]-a[2][0],a[1][1]-a[2][1]):
                q=[1,2,3,0]
            else:q=[0,1,2,3]
            pts=[pathmean(a[q[i]],a[q[i+1]]) for i in [0,2]]
            p=pathmean(pts[0],pts[1],.112);r=pathmean(*pts,.888)
            points.extend([(*p,z),(*r,z)])
            i,j,k,l=[4+m for m in q]
            faces.extend([(i,j,8),(j,k,9,8),(k,l,9),(l,i,8,9)]);mats.extend([roof]*4)
        elif hip and n<=8 and poly.area>poly.convex_hull.area*.87:
            x,y=poly.centroid.coords[0]
            points.append((x,y,z))
            for i in range(n):
                faces.append((i+n,(i+1)%n+n,2*n))
                mats.append(roof)
        else:
            # Earcut triangulation avoids bridges over courtyards.
            tri=ear.triangulate_float64(np.array(a,dtype=float),np.asarray([n],np.uint32))
            faces.extend((tri.reshape(-1,3)+n).tolist());mats.extend([roof]*(len(tri)//3))
        d.mesh(points,faces,mats)
def office(d,floor,clad,roof,g,b,z,i,close=False):
    levels=max(2,min(18,round((z-b)/3.86)))
    if i==77499534:levels=14
    if i==65505346:levels=14
    if i==65410168:levels=3
    step=(z-b)/levels
    green=i in (65410168,65410151)
    m='Terracotta' if i==77499534 else ('Town 7' if green else 'Pearl '+str(abs(i)%8))
    glass='Town glass' if z<19 else 'Office strip'
    title='Station roof' if i in (65410168,65410151,65505346) else R.choice(['Membrane','Roofing 2','Roofing 7'])
    for p in polys(g):
        mass(d,p,b-4.5,z,m,title)
        for edge in (p.exterior,*p.interiors):
            points=list(edge.coords)
            if not p.exterior.is_ccw:points=points[::-1]
            for a,q in zip(points,points[1:]):
                L=hypot(a[0]-q[0],a[1]-q[1])
                if L<1.2:continue
                F=Frame(*a,b,atan2(q[1]-a[1],q[0]-a[0]))
                h=floor.on(F);bars=clad.on(F)
                if close:
                    h.box('Graphite',0,-.106,-.27,L,.25,.257)
                for j in range(levels):
                    zl=j*step
                    h.front(glass,.104,L-.104,zl+step*(.08 if j==0 else .16),zl+step*.795,-.039)
                    if close and L>3.54:
                        bars.box('Zinc',-.029,-.27,zl+step*.8,L+.029,.057,zl+step*.862)
                        bars.front('Steel',0,L,zl+step*.391,zl+step*.411,-.061)
                if close or i in (77499534,65505346):
                    stepw=4.36 if green else (2.43 if i==77499534 else 3.84)
                    for x in spread(.1,L-.1,stepw):
                        w=.192 if green else .136
                        mat=m if green or i==77499534 else 'Mullion'
                        bars.box(mat,x-w,-.216,.006,x+w,.19,z-b+.08)
                        if close and x+stepw/2<L:bars.front('Joint',x+stepw/2-.044,x+stepw/2+.044,.09,z-b-.04,-.061)
                    bars.box('Fascia',0,-.36,z-b-.23,L,.037,z-b+.104)
        if p.area>200 and close:
            roof.polygon('Fascia',p.buffer(.153,join_style=2),z+.091,.159)
            roof.polygon('Membrane',p.buffer(-.278),z+.153)
            roof.polygon('Slate',p.buffer(-6.22,join_style=2),z+1.69,1.61)
            roof.polygon('Zinc',p.buffer(-6.116,join_style=2),z+1.79,.114)
            for c in polys(p.buffer(-8.252)):
                x,y=c.representative_point().coords[0]
                for dx in (-3.2,0,3.2):
                    if c.contains(Point(x+dx,y)):
                        roof.box('Linen',x+dx-1.286,y-1.117,z+1.79,x+dx+1.286,y+1.104,z+2.638)
                        for v in (-.632,.632):
                            roof.cyl('Slate',x+dx+v,y,z+2.634,z+2.722,.471,12)
        elif p.area>530:
            roof.polygon('Slate',p.buffer(-4.914,join_style=2),z+1.74,1.78)
        if i==65505346:
            # The Blade. Offset fin and tapered leading edge at the eastern tip.
            a=(-2769.,-724.);b0=(-2820.4,-740.0)
            t=b+86
            roof.face('Station roof',(*b0,z-.5),(*a,z-.5),(*a,t-3.52),(-2781.,-728.,z+12.))
            roof.beam('Fascia',(*a,z-26),(*a,t),.797,10,.048)
            for k in range(3):
                start=pathmean(a,b0,.176+.15*k)
                roof.bar('Zinc',(*start,z+.06),(*a,t-7.1-2*k),.51,.329)
        if i==77499534:
            roof.polygon('Terracotta',p.buffer(-1.21),z+1.51,1.67)
            roof.polygon('Membrane',p.buffer(-1.38),z+1.57)
            roof.polygon('Slate',p.buffer(-9.46,join_style=2),z+4.44,3.1)

def parking_deck(g,b,z,ident):
    # These four mapped L-shaped car parks are low decks, with two rows
    # along the outside edges of a central aisle.
    d=NEIGHBOURS.part('Campus neighbours / Decks')
    s=NEIGHBOURS.part('Campus neighbours / Deck bays',detail=1)
    mass(d,g,z-.376,z,'Concrete','Tarmac')
    r=random.Random(ident)
    marked=[]
    for poly in polys(g.simplify(.26)):
        loop=poly.exterior.coords[:]
        if not poly.exterior.is_ccw:loop=loop[::-1]
        for p,q in zip(loop,loop[1:]):
            length=hypot(p[0]-q[0],p[1]-q[1])
            if length<.42:continue
            a=atan2(q[1]-p[1],q[0]-p[0])
            f=Frame(*p,z,a)
            t=s.on(f)
            d.on(f).box('Concrete',0.,-.09,-.18,length,.223,.233)
            for x in spread(.056,length-.061,2.78):
                t.cyl('Steel',x,.067,.174,1.064,.053,6)
            for h in (.57,1.013):t.box('Steel',0.,.01,h,length,.143,h+.069)
            for x in spread(.279,length-.26,7.47):
                t.box('Concrete',x-.169,.02,b-z-2.64,x+.169,.56,0)
            if length<18:continue
            for j in range(int((length-1.1)/2.47)):
                x0=.55+j*2.47
                x=x0+1.235
                u,v=f.xy(x,2.91)
                if any(hypot(u-h,v-k)<2.41 for h,k in marked):continue
                if not poly.covers(rect(f,x0+.11,.293,x0+2.35,5.38)):continue
                marked.append((u,v))
                t.box('Pale line',x0-.04,.24,.003,x0+.04,5.24,.019)
                t.box('Pale line',x0-.06,5.19,.003,x0+.383,5.295,.019)
                if r.random()<.35:
                    key=r.choice(['Estate-07','Saloon-03','Hatch-06','Hatch-07','Saloon-05'])
                    NEIGHBOURS.instance(key,(u,v,z+.018),a+r.choice([-1,1])*pi/2.,1.,'Neighbouring car parks')

def town():
    count=Counter()
    for c,i,t,xy,h in features():
        if c!='house' or i in BLOCK_IDS:continue
        if i in (146466748,1504095465,1504095451):continue
        g=Polygon(xy,h)
        if g.area<8.05:continue
        x,y=g.centroid.coords[0]
        if x<-4700 or x>1300 or y<-1300 or y>2700:continue
        if not g.is_valid:g=g.buffer(0)
        dist=hypot(x,y);near=dist<665
        g=g.simplify(.196 if near else .59)
        b=t['base']-42;z=t['top']-42
        use=t['building']
        if z-b<1.53:
            if use=='roof' or i in (65465521,65465533,65465597,65465652):z=b+2.61
            else:z=b+2.435 if g.area<120 else b+4.17
        if (z-b>13.68 and g.area<196) and not t.get('building:levels') and use not in ('church','tower'):z=b+R.uniform(7.4,10.7)
        if (g.area<63 and z-b>12):z=b+R.uniform(3.7,7.12)
        close=near or (dist<1090 and use in ('office','commercial'))
        pack=NEIGHBOURS if close else CITY
        focus=close and g.area>343 and z-b>5.44
        station=-3390<x<-2950 and -443<y<-253 and use in ('train_station','roof')
        if i in (65465521,65465533,65465597,65465652):
            parking_deck(g,b,z,i);count['Car parks']+=1
        elif station:
            canopies(g,z,b,i);count['Station']+=1
        elif (focus or ((z-b>19.41 or g.area>1390) and g.area>172 and use not in ('industrial','house','residential','parking'))):
            group=('Campus neighbours' if close else 'Skyline')
            title=t.get('name','Other offices') if close or i in (65505346,77499534,96173966,41417462,41711268) else 'Commercial'
            d=pack.part(group+' / '+title)
            panes=pack.part(group+' / Window bands')
            fin=pack.part(group+' / Framing',detail=1)
            top=pack.part(group+' / Roof and plant',detail=1)
            office(d,panes,fin,top,g,b,z,i,close)
            count[group]+=1
        else:
            roofed=use in ('roof','carport') or i in (65465521,65465533,65465597,65465652)
            mat='Town '+str(R.randrange(11))
            rf='Roofing '+str(R.choices(range(8),weights=[2,3,1,2,1,2,3,1])[0])
            high=z-b
            fold=(g.area<310. and not roofed and use not in ('office','industrial','commercial','retail') and t.get('roof:shape')!='flat' and high>3.57)
            name=('Thames Valley Park' if near else 'East Reading' if x>-2000 and y<0 else 'Reading centre' if y<0 else 'Caversham and Sonning')
            d=pack.part(name+' / '+('Ancillary roofs' if roofed else 'Houses' if fold else 'Other buildings'))
            if roofed:
                mass(d,g,z-.24,z,'Slate','Station roof')
                if near:
                    for p in polys(g):
                        for a in list(p.exterior.coords)[::max(1,len(p.exterior.coords)//10)]:
                            d.cyl('Slate',*a,b-3,z,.16,6)
            else:
                mass(d,g,b-4.25,z,mat,rf,min(2.477,high*.285) if fold else 0.)
            count[name]+=1
    print('Town buildings',count,flush=True)
def canopies(g,z,b,i):
    d=CITY.part('Reading Station / Canopies')
    s=CITY.part('Reading Station / Frames',detail=1)
    if i in (1317469523,1317686801,1317686802):
        mass(d,g,b-2.45,z-.39,'Town glass','Station roof')
        for k in polys(g):
            s.polygon('Station roof',k.buffer(.683),z+.32,.728)
            for p in list(k.exterior.coords)[::2]:
                s.cyl('Zinc',*p,b-.73,z,.267,6)
        return
    for p in polys(g):
        # Barrel section follows the axis of each mapped platform shelter.
        r=p.minimum_rotated_rectangle
        pts=list(r.exterior.coords)
        a,q=max(zip(pts,pts[1:]),key=lambda p:hypot(p[0][0]-p[1][0],p[0][1]-p[1][1]))
        L=hypot(q[0]-a[0],q[1]-a[1]);W=r.area/L
        f=Frame(*r.centroid.coords[0],z,atan2(q[1]-a[1],q[0]-a[0]))
        G=d.on(f);T=s.on(f)
        w=W*.457
        for x in spread(-L*.44,L*.44,15.7):
            T.cyl('Slate',x,0,-(z-b)-.493,.84,.185,6)
            for sign in (-1,1):T.bar('Mullion',(x,0,-2.39),(x,w*.86*sign,.134),.283)
        for low,high in segments(-w,w,8):
            def height(y):return .91*(1-(y/w)**2)
            G.face('Station roof' if abs(low)>.8 else 'Town glass',(-L/2,low,height(low)),(L/2,low,height(low)),
                   (L/2,high,height(high)),(-L/2,high,height(high)))
    # Main elevated concourse is set out separately from the shelters.
def bridges():
    for c,i,t,pts,h in features():
        if c!='deck' or i==1504691944:continue
        g=Polygon(pts,h).buffer(0)
        if g.is_empty:continue
        a,b=g.centroid.coords[0]
        if not REGION.contains(Point(a,b)):continue
        d=CITY.part('Bridges / '+t.get('name','Other decks'))
        k=CITY.part('Bridges / Rails and abutments',detail=1)
        z=max(np.quantile([ground(*q) for q in pts],.84)+.483,-1.489)
        if i==581446171:z=.41
        d.polygon('Towpath' if i==581446171 else 'City street',g,z,.793)
        for p in polys(g):
            for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):
                k.bar('River steel',(*a,z+.986),(*b,z+.986),.18,.148)
                k.bar('Stone',(*a,z-.28),(*b,z-.28),.366,.819)
                if i in (581445537,581446171,581447050):
                    for q in np.linspace(a,b,max(1,round(hypot(a[0]-b[0],a[1]-b[1])/2.64)),endpoint=False):
                        k.cyl('Slate',*q,z,z+1.,.057,5)
        if i==581446171:
            # Christchurch Bridge has a splayed mast and sloping fan of stays.
            s,e=(-3096.88,-7.847),(-3014.4,81.72)
            tip=(-3111.48,-21.48,z+38.49)
            for side in (-1,1):
                p=(s[0]+side*1.75,s[1]-side*1.57)
                d.beam('Station roof',(*p,z-.59),tip,.881,8,.358)
                for at in np.linspace(.097,.79,13):k.beam('Fascia',tip,(*pathmean(p,e,at),z),.048,4)
            for u in [.41,.69,.91]:d.cyl('Concrete',*pathmean(s,e,u),-8.03,z-.641,.984)
        elif i in (581445537,581447050):
            a,b=(((-3560.1,355.64),(-3538.5,441.2)) if i==581445537 else ((-2906.9,-166.7),(-2889.2,-115.7)))
            n=3 if i==581445537 else 2
            normal=atan2(b[1]-a[1],b[0]-a[0])+pi/2
            for j in range(n+1):
                x,y=pathmean(a,b,j/n)
                d.on(Frame(x,y,z,normal)).box('Stone',-7.36,-1.51,-9.67,7.36,1.51,-.58)
            for side in (-1,1):
                def curve(at):
                    x,y=pathmean(a,b,at)
                    return x+side*6.78*cos(normal),y+side*6.78*sin(normal),z-.78-3.58*(1-abs(sin(pi*at*n)))
                for u,v in segments(0,1,n*15):
                    d.bar('River steel',curve(u),curve(v),.377,.446)
def rail():
    d=CITY.part('Great Western / Lines')
    fine=CITY.part('Great Western / Overhead line equipment',detail=1)
    for c,i,t,pts,h in features():
        if c!='rail' or t.get('railway')!='rail' or t.get('tunnel')=='yes':continue
        l=LineString(pts).simplify(.44).intersection(REGION)
        for line in lines(l):
            p=list(line.segmentize(21.).coords)
            def point(q):return (*q,ground(*q)+.236)
            for s,e in zip(p,p[1:]):
                a=point(s);b=point(e)
                d.bar('Track',a,b,1.829,.18)
                if hypot(*a[:2])<1110:
                    angle=atan2(e[1]-s[1],e[0]-s[0])+pi/2
                    for k in [-.714,.714]:
                        delta=(k*cos(angle),k*sin(angle),.131)
                        d.bar('Mullion',add(a,delta),add(b,delta),.085,.133)
            if line.length>110 and i%2:
                for t0 in np.arange(18,line.length,54):
                    f=follow(line,t0,2.69);f.z=ground(f.x,f.y)
                    k=fine.on(f)
                    k.box('Slate',-.112,-.102,-.71,.112,.102,6.9)
                    k.box('Mullion',-.117,-4.386,6.382,.117,.004,6.522)
def outlook():
    # Retaining wall backing the last parking aisle behind NOW.
    d=NEIGHBOURS.part('Campus neighbours / Retaining walls')
    p=way(146466748)
    for start,end in [(p[0],p[-2])]:
        l=LineString([start,end])
        for a,b in segments(0,l.length,32,.032):
            f=follow(l,a);f.z=ground(f.x,f.y)
            k=d.on(f);k.box('Concrete',0,-.45,-1.442,b-a,-.115,2.366)
            k.box('Fascia',-.009,-.49,2.32,b-a+.009,-.071,2.445)
    # Carry the platform access concourse over the tracks.
    d=CITY.part('Reading Station / Footbridge',Frame(-3231.87,-344.33,0,.204))
    d.box('Town glass',-14,-52,8.62,14,57,15.2)
    d.box('Station roof',-15.3,-53.5,15.09,15.3,58.52,16.12)
    for y in np.arange(-51,58,6):
        for x in (-13.85,13.85):
            d.block('Station roof',x,y,11.67,.66,.51,7.5)
if __name__=='__main__':
    town();bridges();rail();outlook()
    NEIGHBOURS.save();CITY.save()
