"""Road vehicles, parking occupancy and two samples of a closed UK lane.
The complete loop takes 90 s in the film, with two identical cars 45 s apart.
The renderer advances at a lower speed in live mode. Each pose has a full
orientation so the body and beam tilt with local camber and grade.
"""
from campus import *
from scipy.ndimage import gaussian_filter1d,minimum_filter1d
from scipy.interpolate import CubicSpline
from collections import Counter
from pathlib import Path
from wheels import FRONT,REAR,BODY,WHEEL,RADIUS
P=Pack('vehicles','14 | Cars')
R=random.Random(825)

def wheel_wells(d,body,paint):
    # Recess the sill and inner arch lining far enough to clear a tyre at
    # full steering lock. Preserve the original bonnet and shoulder sections.
    source=np.array(body)
    xs=source[:,0,0]
    arches=[REAR,FRONT]
    radius=.37
    cuts=set(xs)
    for x in arches:
        cuts.update(x+radius*np.cos(np.linspace(0,pi,21)))
        cuts.update([x-radius-.007,x+radius+.007])
    rings=[]
    for x in sorted(cuts):
        j=np.clip(np.searchsorted(xs,x),1,len(xs)-1)
        ring=source[j-1]+(source[j]-source[j-1])*((x-xs[j-1])/(xs[j]-xs[j-1]))
        dx=min(abs(x-a) for a in arches)
        if dx<=radius+1.e-7:
            z=RADIUS+sqrt(max(0,radius**2-dx**2))
            for sign,(a,b,c,e,f) in [(1,(1,2,3,4,5)),(-1,(0,13,12,11,10))]:
                w=abs(ring[e,1])
                ring[a,1]=sign*.461
                ring[b,1:]=[sign*.461,z-.012]
                ring[c,1:]=[sign*(w-.009),z]
                ring[e,2]=max(z+.025,ring[e,2])
                ring[f,2]=max(ring[e,2]+.02,ring[f,2])
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        for i in range(14):
            j=(i+1)%14
            inside=abs(a[1,1])<.47 and abs(b[1,1])<.47 and i in (1,2,12,13)
            d.face('Rubber' if inside else paint,a[i],a[j],b[j],b[i])
    d.face(paint,*rings[0],flip=True)
    d.face(paint,*rings[-1])

def running_gear():
    pack=Pack('rolling','14 | Cars')
    car(0,0,pack)
    # A shared wheel with its hub at the origin and the alloy facing +Y.
    # Curved shoulders and the recess behind the spokes rotate with the rim.
    d=pack.part('On the road / Wheel',prototype=WHEEL)
    def revolve(mat,profile):
        d.loft(mat,[[(r*cos(tau*i/40),y,-r*sin(tau*i/40)) for i in range(40)]
                    for y,r in profile],cap=False)
    revolve('Rubber',[(-.113,.219),(-.114,.296),(-.096,.319),(-.077,RADIUS),
                      (.077,RADIUS),(.096,.319),(.114,.296),(.115,.232)])
    revolve('Matte black',[(.115,.232),(.112,.219),(-.113,.219)])
    revolve('Steel',[(.112,.221),(.121,.225),(.122,.209),(.112,.203),(.048,.203)])
    d.beam('Matte black',(0,-.113,0),(0,.050,0),.22,40)
    d.beam('Slate',(0,.049,0),(0,.062,0),.168,32)
    d.beam('Mullion',(0,.064,0),(0,.119,0),.064,20)
    d.beam('Graphite',(0,.118,0),(0,.123,0),.032,20)
    for i in range(5):
        a=tau*i/5+.181
        def point(r,y,offset=0):return (r*cos(a+offset),y,r*sin(a+offset))
        d.bar('Zinc',point(.036,.104),point(.117,.114),.027,.043)
        for side in (-1,1):
            d.bar('Zinc',point(.104,.114,side*.05),point(.214,.11,side*.163),.019,.023)
        d.beam('Joint',point(.045,.12,.56),point(.045,.126,.56),.009,6)
    d.beam('Matte black',(.196,.098,0),(.196,.128,0),.009,8)
    pack.save()

def car(style,paint,rolling=None):
    # The three silhouettes share wheels and a common +X forward convention.
    name=['Saloon','Estate','Hatch'][style]+'-%02d'%paint
    d=(rolling.part('On the road / Body',prototype=BODY) if rolling else
       P.part('Fleet / '+name,prototype=name))
    m='Vehicle %d'%paint
    W=[.884,.919,.853][style]
    L=[2.228,2.296,2.025][style]
    r=[.327,.349,.313][style]
    waist=[.887,.944,.86][style]
    roof=[1.45,1.61,1.454][style]
    def section(x,w,h,l):
        return [(x,y,z) for y,z in [(-w*.67,l),(w*.67,l),(w*.92,l+.055),(w,l+.228),(w,h-.128),
                (w*.955,h-.049),(w*.814,h-.005),(w*.52,h+.026),(-w*.52,h+.026),(-w*.814,h-.005),
                (-w*.955,h-.049),(-w,h-.128),(-w,l+.228),(-w*.92,l+.055)]]
    body=[]
    for x,w,h in [(-1,.769,-.084),(-.948,.953,.017),(-.782,1.,.031),(-.428,.993,.028),
                  (.052,.981,.016),(.452,.998,-.021),(.718,1.,-.073),(.92,.938,-.187),(.994,.811,-.282)]:
        body.append(section(x*L,w*W,waist+h,.168+(.032 if abs(x)>.75 else 0)))
    if rolling:wheel_wells(d,body,m)
    else:d.loft(m,body)
    d.block('Matte black',0,0,.203,L*1.87,.934 if rolling else W*1.766,.117)
    def glass_section(x,width,z):
        h=z-waist
        q=width*W
        return [(x*L,y,u) for y,u in [(-q,waist-.052),(q,waist-.052),(q,z-h*.814),(q-.056,z-h*.41),
                        (q-.154,z-.043),(q-.302,z-.01),(0,z+.028),(-q+.302,z-.01),(-q+.154,z-.043),
                        (-q+.056,z-h*.41),(-q,z-h*.814)]]
    rear=[-.753,-.949,-.933][style]
    crest=[-.436,-.717,-.691][style]
    upright=crest+.14
    cabin=[(rear,.889,waist+.12),(crest,.934,roof-.045),(upright,.945,roof-.01),(-.129,.94,roof),(.154,.919,roof-.04),(.536,.912,waist+.045)]
    d.loft('Windscreen',[glass_section(*q) for q in cabin])
    for i in range(1,4):
        a,b=cabin[i:i+2]
        def rib(p):
            x,w,z=p
            return [(x*L,y,z+k) for y,k in [(-W*w+.123,-.045),(-.506,.015),(0,.045),(.506,.015),(W*w-.123,-.045)]]
        a0=rib(a);b0=rib(b)
        d.mesh(a0+b0,[(k,k+5,k+6,k+1) for k in range(4)],m)
    for k in [-1,1]:
        w=W*k
        ends=(REAR+.384,FRONT-.384) if rolling else (-L*.785,L*.76)
        d.bar('Rubber',(ends[0],w*.992,.256),(ends[1],w*.992,.256),.066,.071)
        d.bar('Zinc',(rear*L,w*.944,waist+.019),(.506*L,w*.944,waist+.019),.023)
        for x,b,q,z,mat,size in [(rear,crest,.802,roof-.062,m,.151),(crest,upright,.807,roof-.02,m,.093),
                               (-.099,-.11,.824,roof-.029,'Rubber',.091),(.551,.146,.805,roof-.083,m,.073)]:
            d.bar(mat,(x*L,w*.936,waist-.016),(b*L,w*q,z),size,.083)
        for x in (-.405,.023):
            X=x*L
            d.block('Steel',X,w*.998,waist-.122,.156,.033,.036)
            d.bar('Joint',(X-.146,w*.999,.386),(X-.14,w*.993,waist-.098),.011)
        d.bar(m,(.873,w*.896,waist+.037),(.844,w*1.112,waist+.086),.062,.054)
        d.ellip(m,.83,w*1.104,waist+.094,.119,.154,.071,7,4)
        d.block('Windscreen',.763,w*1.112,waist+.085,.038,.209,.081)
        # Segmented headlamp and wraparound taillight.
        d.bar('Headlight',(L-.009,w*.489,.613),(L-.183,w*.902,.716),.083,.108)
        d.bar('Indicator',(L-.18,w*.891,.696),(L-.257,w*.928,.719),.045,.065)
        d.bar('Brake',(-L-.017,w*.438,waist-.217),(-L+.178,w*.923,waist-.151),.082,.158)
        d.bar('Brake',(-L+.181,w*.925,waist-.145),(-L+.28,w*.968,waist-.152),.061,.118)
        if style==1:
            d.bar('Slate',(crest*L,w*.641,roof+.018),(.081*L,w*.641,roof+.086),.056,.044)
    for s in [-1,1]:
        x=s*L
        d.block('Rubber',x-s*.033,0,.293,.086,1.361,.113)
        d.block('Matte black',x,0,.46,.059,.758,.151)
        d.block('White paint' if s==1 else 'Licence plate',x+s*.044,0,.448,.041,.522,.117)
        for j in range(7):
            d.block('Graphite',x+s*.067,-.197+j*.065+(.022 if j>3 else 0),.45,.014,.032,.063)
    for z in [.553,.596,.639]:
        d.block('Graphite',L+.008,0,z,.043,.688,.027)
    d.block('Steel',L+.024,0,.626,.031,.115,.068)
    if rolling:return BODY
    for X in (-L*.637,L*.616):
        for side in (-1,1):
            y0=side*(W-.09);y1=y0+.167*side
            def tire(material,ra,a,b,n):
                d.beam(material,(X,y0+side*a,r),(X,y0+side*b,r),ra,n)
            tire('Rubber',r*1.038,-.119,.119,14)
            tire('Matte black',r*.966,.109,.145,14)
            tire('Mullion',r*.762,.144,.151,14)
            tire('Joint',r*.652,.148,.154,14)
            tire('Steel',r*.246,.152,.166,9)
            for i in range(5):
                a=tau*i/5+.181
                d.bar('Zinc',(X,y1,r),(X+r*.681*cos(a),y1,r+r*.681*sin(a)),.026,.058)
            # Wheel arch lip and dark opening.
            for j in range(8):
                a=pi*j/8;b=pi*(j+1)/8
                h=r*1.108
                d.bar('Rubber',(X+h*cos(a),W*side,r+h*sin(a)),(X+h*cos(b),W*side,r+h*sin(b)),.042,.054)
    return name
def parking():
    s=setting()
    # Building 5's rear car park and the neighbouring lot are usually empty.
    # Rear bays use the one-based position of the mapped car park in REAR.
    empty_rear={REAR.index(i)+1 for i in (256100405,905915231)}
    palette=[(0,i) for i in (0,3,4,5,6,7)]+[(1,i) for i in (7,1,8,10,3)]+[(2,i) for i in (3,4,7,9,6,11)]
    keys=[car(*args) for args in palette]
    c=Counter();taken=[]
    for b in s['bays']:
        # Occupancy is illustrative. No real registrations are reproduced.
        chance={1:.395,2:.174,3:.094,4:.29,5:.38}.get(b.office,.313)
        if b.zone:chance*=.77
        if b.access:chance=.08
        if R.random()>chance:continue
        x,y,angle=b.x,b.y,b.angle
        angle+=R.uniform(-.032,.032)+R.choice((0,0,0,pi))
        if any(hypot(x-X,y-Y)<2.303 for X,Y in taken):continue
        if any(lang.distance(Point(x,y))<1.017+w*.5 for lang,w,h in s['hedges']):continue
        key=R.choice(keys+[keys[0],keys[4],keys[9],keys[2]])
        z=surface(x,y)
        pitch,roll=grade(x,y,angle,1.19)
        if abs(pitch)>.129 or abs(roll)>.129:continue
        # Wheels rest on local grade, including crossfall towards the drain.
        ht=[surface(*Frame(x,y,0,angle).xy(dx,dy)) for dx in (-1.351,1.351) for dy in (-.793,.793)]
        if np.ptp(ht)>.42:continue
        z=np.mean(ht)
        # Finish the seeded draws before filtering so other cars stay put.
        scale=R.uniform(.953,1.014)
        if b.zone and b.office in empty_rear:continue
        group='Rear parking' if b.zone else 'Front courts'
        P.instance(key,(x,y,z+.004),angle,scale,group,pitch,roll)
        taken.append((x,y));c[b.office]+=1
    print('Parking',sum(c.values()),c,flush=True)
    P.save()

def route():
    drives=setting()['drives']
    # Order follows the signed one-way approaches to the western roundabout.
    west=drives[134914354][0]
    def track(i,dir=1):
        l=drives[i][0]
        if dir<0:l=l.reverse()
        return list(l.offset_curve(1.548,quad_segs=4).coords)
    # Offset the complete bend, trimming the intersection of the two inside
    # tangents before easing the corner. Joining two separately offset roads
    # here would put a cusp into the steering path.
    joined=LineString(list(drives[424202597][0].coords)+list(drives[134914357][0].reverse().coords)[1:]).offset_curve(1.546)
    points=list(joined.coords)+list(west.coords)+list(drives[22817688][0].coords)+track(134914358)
    g=LineString(points+[points[0]])
    station=np.arange(0,g.length,.21)
    a=shapely.get_coordinates(shapely.line_interpolate_point(g,station))
    b=gaussian_filter1d(a,13.44,mode='wrap',axis=0)
    bend=np.linalg.norm(a-np.array([-10.12,202.]),axis=1)
    soft=np.clip((24.-bend)/8.,0.,1.)
    b+=soft[:,None]*(gaussian_filter1d(a,24.71,mode='wrap',axis=0)-b)
    b[:,1]+=2.26*np.exp(-((station-station[bend.argmin()])/19.4)**4)
    # Uniform distances keep the curvature estimate accurate at corners.
    arc=LineString(np.vstack((b,b[0])))
    b=shapely.get_coordinates(shapely.line_interpolate_point(arc,np.arange(len(b))*arc.length/len(b)))
    l=np.linalg.norm(np.roll(b,-1,axis=0)-b,axis=1)
    delta=np.roll(b,-1,axis=0)-np.roll(b,1,axis=0)
    theta=np.arctan2(delta[:,1],delta[:,0])
    e=np.exp(1j*theta)
    kappa=np.angle(np.roll(e,-1)/np.roll(e,1))/np.maximum(2*l,.042)
    limit=np.clip(np.sqrt(2.02/(abs(kappa)+.0005)),2.72,9.123)
    # Propagate the braking and acceleration limits along the closed path.
    speed=limit**2
    for _ in range(166):
        speed=np.minimum(speed,np.minimum(np.roll(speed,1)+2*1.88*l,np.roll(speed,-1)+2*2.09*l))
    speed=gaussian_filter1d(np.sqrt(speed),6.1,mode='wrap')
    times=np.concatenate(([0],np.cumsum(l/speed)))
    print('Road circuit %.2f m | preferred %.2f s | speeds %.1f to %.1f mph'%(l.sum(),times[-1],min(speed)*2.237,max(speed)*2.237),flush=True)
    # Poses at a regular 20 Hz. Reconstruct local pitch from axle positions.
    count=1800
    t=np.arange(count)*times[-1]/count
    xy=CubicSpline(times,np.vstack([b,b[0]]),axis=0,bc_type='periodic')(t)
    delta=np.roll(xy,-1,axis=0)-np.roll(xy,1,axis=0)
    angle=np.arctan2(delta[:,1],delta[:,0])
    forward=np.stack([np.cos(angle),np.sin(angle)],axis=-1)
    left=np.stack([-forward[:,1],forward[:,0]],axis=1)
    finder,planes=drape()
    def ride(xy):
        x,y=xy.T
        a,b,c=planes[finder(x,y)].T
        return a*x+b*y+c
    front=ride(xy+1.362*forward);rear=ride(xy-1.362*forward)
    near=ride(xy+.815*left);off=ride(xy-.815*left)
    pitch=gaussian_filter1d(np.arctan2(rear-front,2.724),1.93,mode='wrap')
    roll=gaussian_filter1d(np.arctan2(near-off,1.63),1.93,mode='wrap')
    z=gaussian_filter1d(.5*(front+rear),.564,mode='wrap')+.004
    yaw=np.unwrap(angle)
    speed=np.linalg.norm(delta,axis=1)*count/180.
    brake=np.clip((speed-np.roll(speed,-7))/.64,0,1)
    path=np.column_stack((xy,z,roll,pitch,yaw,speed,brake))
    accel=np.abs(np.diff(speed))*20
    turn=np.abs(np.diff(yaw))*20
    lateral=turn*speed[:-1]
    print('Motion check | acceleration %.3f m/s² | lateral %.3f m/s² | steering %.3f rad/s'%(max(accel),max(lateral),max(turn)),flush=True)
    np.save(WORK/'site'/'lane.npy',path)
    # Measure the full swept envelope rather than testing only centre points.
    roads=merge([g.buffer(w/2,quad_segs=6) for g,w in drives.values()])
    full=LineString(np.vstack((xy,xy[0]))).buffer(1.095,quad_segs=3)
    corners=np.array([xy+forward*dx+left*dy for dx in (-2.31,2.31) for dy in (-1.,1.)])
    full=merge([full,*[LineString(np.vstack((corner,corner[0]))).buffer(.011) for corner in corners]])
    misses=full.difference(roads)
    critical=[(round(q.area,2),np.round(q.bounds,1).tolist()) for q in polys(misses) if q.area>.04]
    print('Outside mapped tarmac',critical[:12],flush=True)
    entries=json.loads((WORK/'site'/'lights.json').read_text())
    print('Closest lamp %.2f m | closest tree %.2f m | peak roll %.1f°'%(min(LineString(xy).distance(Point(x,y)) for x,y,*_ in entries),
          min(LineString(xy).distance(Point(x,y)) for x,y,*_ in np.load(WORK/'site'/'forest.npy') if abs(x)<251 and abs(y)<280),np.degrees(np.max(abs(roll)))))
if __name__=='__main__':
    route()
    parking()
    running_gear()
