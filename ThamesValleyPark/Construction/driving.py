"""Traffic on the short loop from Campus Drive into the rear car park.

Each gate is independent. Route timing includes deceleration, a stationary
wait for release, a clear windscreen sight line and tail clearance. The
opening profile below is illustrative and is not a real access control.
"""
from campus import *
from scipy.interpolate import CubicSpline,CubicHermiteSpline
from scipy.ndimage import gaussian_filter1d
from shapely.ops import substring
S=setting()
F=lodge_axes()
GATES=json.loads((WORK/'site'/'barriers.json').read_text())
SAMPLE=20
def branch(i,first=None,last=None,offset=0):
    path=LineString(way(i)[first:last])
    return list(path.offset_curve(offset,quad_segs=4).coords) if offset else list(path.coords)
def plan():
    def local(*a):return [F.xy(x,y) for x,y in a]
    # In the UK the driver sits on the right. Keep the hut to the right on
    # both passes. The short pair of parallel straights line up with the arms.
    incoming=local((-5.,2.87),(-3.92,3.131),(3.97,3.131),(6.2,2.61),(9.75,1.17))
    outgoing=local((9.81,-1.98),(5.77,-3.04),(3.74,-3.184),(-4.03,-3.184),(-6.64,-2.695),(-10.63,-1.5))
    rear=branch(146466766,0,9,1.34)[1:]
    link=[(-87.261,-123.82),(-87.661,-126.49),(-86.522,-128.79)]+branch(1245428321)[1:-1]
    turn=[(-25.89,-147.827),(-25.69,-144.75),(-24.90,-133.66),(-23.85,-128.71)]
    back=branch(146466766,0,14,-1.43)[::-1][1:-1]
    west=branch(1504095452,None,None,-1.448)[::-1][1:4]
    # Go round the outside of the visitor court and turn into Campus Parade.
    north=branch(424202597,3,None,1.53)
    north=north[:next(i+1 for i,(x,y) in enumerate(north) if x>-38.)]
    east=branch(146466732,0,5,1.31)
    front=branch(1504095447,0,None,-1.27)[::-1]
    front+=local(*[(-7.49+5.59*cos(a),8.037+5.59*sin(a)) for a in np.linspace(radians(156),radians(273),15)])
    coords=incoming+rear+link+turn+back+outgoing+west+north+east+front
    g=LineString(coords+[coords[0]])
    def equidistant(l,step):
        return shapely.get_coordinates(shapely.line_interpolate_point(l,np.arange(0,l.length,step)))
    grid=equidistant(g,.118)
    def smooth(u):return gaussian_filter1d(grid,u/.118,mode='wrap',axis=0)
    # Longer easing distance at the two major road intersections.
    radius=np.hypot(grid[:,0]-F.x,grid[:,1]-F.y)
    weight=np.clip((radius-11.)/10.,0.,1.)
    weight=weight*weight*(3.-2.*weight)
    weight*=1.-.956*np.exp(-((grid[:,0]+120.)/11.)**4-((grid[:,1]+51.)/8.)**4)
    co=smooth(1.64)*(1.-weight[:,None])+smooth(4.72)*weight[:,None]
    wide=np.exp(-((grid[:,0]+26.)/14.)**4-((grid[:,1]+138.)/18.4)**6)[:,None]
    co+=(smooth(5.94)-co)*wide
    line=LineString(np.vstack([co,co[0]]))
    p=gaussian_filter1d(equidistant(line,.122),9.9,axis=0,mode='wrap')
    return equidistant(LineString(np.vstack([p,p[0]])),.122)

def swept(road):
    delta=np.roll(road,-1,axis=0)-np.roll(road,1,axis=0)
    forward=delta/np.linalg.norm(delta,axis=1,keepdims=True)
    side=np.column_stack((-forward[:,1],forward[:,0]))
    wheel=road+forward*1.28
    angle=np.arctan2(forward[:,1],forward[:,0])
    L=np.linalg.norm(np.roll(road,-1,axis=0)-road,axis=1)
    kappa=np.angle(np.exp(1j*(np.roll(angle,-1)-np.roll(angle,1))))/np.maximum(2.*L,.09)
    print('Arc %.1f m, tightest turn %.2f m at'%(L.sum(),1./np.abs(kappa).max()),road[np.argmax(abs(kappa))].round(1))
    width=1.023
    def line(x):return LineString(np.vstack([x,x[0]]))
    corners=[line(road+forward*a+side*b) for a in (-2.32,2.32) for b in (-width,width)]
    envelope=merge([line(road).buffer(width),*[l.buffer(.018,quad_segs=2) for l in corners]])
    roadbed=merge([g.buffer(w/2,quad_segs=6) for g,w in S['drives'].values()]+[lodge_apron()])
    misses=envelope.difference(roadbed)
    trouble=[(round(q.area,3),np.round(q.bounds,1).tolist()) for q in polys(misses) if q.area>.015]
    print('Corners off tarmac',trouble[:10])
    island=rect(F,-3.164,-1.51,3.164,1.51)
    print('Island clearance %.3f m'%envelope.distance(island))
    for name,xy in [('trees',np.load(WORK/'site'/'forest.npy')[:,:2]),('posts',np.array(json.loads((WORK/'site'/'lights.json').read_text()))[:,:2])]:
        xy=xy[(xy[:,0]>-165)&(xy[:,0]<0)&(xy[:,1]<15)&(xy[:,1]>-166)]
        dist=shapely.distance(shapely.points(xy),line(road))
        print(name,'trunk to centre line',round(dist.min(),3),'at',xy[dist.argmin()])
    vehicles=json.loads((WORK/'vehicles'/'index.json').read_text())
    cars=[rect(Frame(x,y,z,a),-2.345,-1.032,2.345,1.032) for v in vehicles['instances'] for x,y,z,_,_,a,*_ in v['poses'] if -154<x<0 and -176<y<12]
    hits=[(np.round(g.centroid.coords[0],2).tolist(),round(envelope.intersection(g).area,2)) for g in cars if g.intersects(envelope)]
    rail=LineString([F.xy(-9.744,5.945),F.xy(-8.12,5.56),F.xy(-.597,5.448)])
    print('Rail clearance %.3f m'%envelope.distance(rail))
    print('Overlaps with parked vehicles',hits)
    assert min(envelope.distance(rail),envelope.distance(island))>.16
    assert not hits and not trouble
    assert np.max(np.abs(kappa))<1./4.19
    return kappa,L
def ease(u):
    v=np.clip(u,0.,1.)
    return v*v*(3.-2.*v)
def circuit(road,kappa,L,seconds=90):
    onfilm=seconds==90
    n=seconds*SAMPLE
    t=np.arange(n)/SAMPLE
    xy=(road-[F.x,F.y])@np.array([[F.c,-F.s],[F.s,F.c]])
    stations=np.r_[0,np.cumsum(L)]
    stops=[np.argmin(np.linalg.norm(xy-[-1.91,3.11],axis=1)),np.argmin(np.linalg.norm(xy-[1.87,-3.12],axis=1))]
    # Target speed, lateral acceleration, traction and braking bounds.
    cap=np.full(len(L),9.01 if onfilm else 7.16)
    if not onfilm:
        cap[road[:,1]<-113.]=4.61
        cap[(road[:,1]>-50.)&(road[:,1]<-21.)]=5.06
    speed=np.minimum(cap**2,(2.49 if onfilm else 1.92)/(np.abs(kappa)+.0001))
    speed[stops]=0.
    for j in range(254):
        speed=np.minimum(speed,np.minimum(np.roll(speed,1)+2*2.051*np.roll(L,1),np.roll(speed,-1)+2*2.216*L))
    speed=np.sqrt(speed)
    dt=2*L/(speed+np.roll(speed,-1))
    wait=.81
    lift=1.71
    hold=wait+lift+.22
    # Time parameterised cubic interpolation preserves zero speed at each
    # stop. Use distance as an independent variable to preserve heading.
    factor=(seconds-2*hold)/dt.sum()
    dt*=factor
    interp=np.r_[0,np.cumsum(dt)]
    arrivals=interp[stops]+np.arange(2)*hold
    time=np.insert(interp,stops,interp[stops])
    x=np.insert(stations,stops,stations[stops])
    for i,j in enumerate(stops):time[j+i+1:]+=hold
    assert abs(time[-1]-seconds)<1.e-6
    offset=4.18-arrivals[0]
    clock=(t-offset)%seconds
    track=CubicHermiteSpline(time,x,np.insert(np.r_[speed,speed[0]],stops,[0.,0.])/factor)
    s=track(clock)
    advance=CubicSpline(stations,np.vstack([road,road[0]]),axis=0,bc_type='periodic')
    position=advance(s)
    direction=advance(s,1)
    yaw=np.unwrap(np.arctan2(direction[:,1],direction[:,0]))
    forward=np.column_stack((np.cos(yaw),np.sin(yaw)))
    left=np.column_stack((-forward[:,1],forward[:,0]))
    def ride(points):
        finder,planes=drape();xx,yy=points.T
        face=finder(xx,yy)
        assert face.min()>=0
        a,b,c=planes[face].T
        return a*xx+b*yy+c
    front=ride(position+1.364*forward)
    rear=ride(position-1.364*forward)
    a=ride(position+.82*left)
    b=ride(position-.82*left)
    def smooth(y,sigma):return gaussian_filter1d(y,sigma,mode='wrap')
    z=smooth(.5*(front+rear),.655)+.005
    pitch=smooth(np.arctan2(rear-front,2.728),1.38)
    roll=smooth(np.arctan2(a-b,1.64),1.38)
    v=track.derivative()(clock)
    brake=np.clip((v-np.roll(v,-7))/.676,0.,1.)
    brake[v<.43]=1.
    actuators=[]
    events=[]
    for i,at in enumerate(arrivals):
        # Hold the arm at full travel until the entire rear bumper is clear.
        gate=GATES[i]
        sign=1 if i==0 else -1
        local=(position-[F.x,F.y])@np.array([[F.c,-F.s],[F.s,F.c]])
        local*=sign
        phase=(clock-at)%seconds
        touched=local[:,0]-2.32-abs(gate['local'][0])
        clear=phase[(touched>1.06)&(phase>hold)&(phase<hold+9.2)].min()
        lower=clear+.51
        arm=ease((phase-wait)/lift)*(1.-ease((phase-lower)/2.05))
        actuators.append(arm)
        events.append([round(float(q),3) for q in [at+offset,wait,lift,hold,clear,lower,lower+2.05]])
        assert np.max(np.abs(v[phase<hold-.03]))<.04
        assert np.min(arm[(phase>hold)&(phase<clear)])>.999
        crossing=(np.abs(local[:,0]-abs(gate['local'][0]))<2.37)&(local[:,1]>1.56)&(local[:,1]<5.11)
        assert crossing.any() and arm[crossing].min()>.999
        print(gate['name'],'stop, wait, lift, release, clear, lower, closed',events[-1])
    print('%d s | peak %.2f mph | maximum acceleration %.2f | max lateral %.2f'%(seconds,v.max()*2.237,max(abs(np.diff(v)))*SAMPLE,(np.abs(np.diff(yaw))*v[:-1]*SAMPLE).max()))
    assert v.min()>-.001 and max(abs(np.diff(v)))*SAMPLE<2.55
    trace=np.column_stack([position,z,roll,pitch,yaw,v,brake,*actuators])
    return trace,events

if __name__=='__main__':
    road=plan()
    kappa,L=swept(road)
    film,fe=circuit(road,kappa,L,90)
    live,le=circuit(road,kappa,L,126)
    np.save(WORK/'site'/'gate-film.npy',film)
    np.save(WORK/'site'/'gate-live.npy',live)
    (WORK/'site'/'events.json').write_text(json.dumps(dict(film=fe,live=le)))
