"""Posts and diamond-section knee rails from the approach photographs."""
from campus import *

def knee_rail(P,F,pts):
    """120 mm square softwood set on edge. Folded steel saddles close
    over the ridge. Cut in the bisector plane for a clean mitred return.
    """
    xyz=[(*p,surface(*F.xy(*p))+.628) for p in pts]
    rail=P.part('Road / Diamond knee rail',F)
    posts=P.part('Road / Notched wooden posts',F,bevel=.0025)
    straps=P.part('Road / Galvanised saddles',F)
    cap=P.part('Road / Coach screws',F,detail=1)
    directions=[unit((b[0]-a[0],b[1]-a[1],0.)) for a,b in zip(xyz,xyz[1:])]
    radius=.120/sqrt(2)  # 120 mm square stock turned through 45 degrees
    e=.003     # ease all four exposed arrises
    profile=[(radius-e,e),(e,radius-e),(-e,radius-e),(-radius+e,e),
             (-radius+e,-e),(-e,-radius+e),(e,-radius+e),(radius-e,-e)]
    rings=[]
    for i,o in enumerate(xyz):
        u=directions[max(0,i-1)];v=directions[min(i,len(directions)-1)]
        axis=unit(add(u,v))
        span=axis[0]*v[0]+axis[1]*v[1]
        left=(-axis[1]/span,axis[0]/span,0.)
        rings.append([add(add(o,scaled(left,q)),(0.,0.,h)) for q,h in profile])
        a=atan2(axis[1],axis[0])
        # A shallow V cut keeps the horizontal beam down in the upright.
        t=posts.at(*o,a)
        r=.083
        for side in (1,-1):
            section=[(0.,-.715),(r,-.715),(r,-.003),(0.,-radius+.002)]
            if side<0:section=[(-y,z) for y,z in section][::-1]
            t.loft('Weathered oak',[[(x,y,z) for y,z in section] for x in (-r,r)])
        # Fold the strap over the two sloping faces and fasten both ends.
        # At the change in direction each side of the joint has its own strap.
        axes=[(a,0.)]
        if span<.88:axes=[(atan2(u[1],u[0]),-.128),(atan2(v[1],v[0]),.128)]
        for angle,off in axes:
            d=straps.at(*o,angle)
            hardware=cap.at(*o,angle)
            if off:
                d0=posts.at(*o,angle)
                d0.block('Weathered oak',off,0,-.395,.147,.164,.638)
            for side in (-1,1):
                # A 5 mm folded band, continuous across the peak.
                crossbar=[(-.002,.086),(.085,.000),(.090,.003),(-.002,.094)]
                if side<0:crossbar=[(-y,z) for y,z in crossbar][::-1]
                d.loft('Zinc',[[(x,y,z) for y,z in crossbar] for x in (off-.042,off+.042)])
                d.block('Zinc',off,side*.087,-.089,.084,.006,.184)
                for z in (-.052,-.14):
                    for m,p,q,r,n in [('Steel',.090,.093,.017,12),('Slate',.093,.10,.011,6)]:
                        hardware.beam(m,(off,side*p,z),(off,side*q,z),r,n)
    rail.loft('Weathered oak',rings)
