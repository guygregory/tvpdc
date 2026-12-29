"""Amend the existing campus after the proposal has taken its own surface cut.

The approach centre lines come from the campus map. The rear photograph
establishes the relationship of the two links to the service courts. The
cross-sections, shutter dimensions and finishes are illustrative.
"""
import math
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

from access import Surface
from design import EXPORT
from kit import Frame, Pack, codes, triangulate
from sitegrid import buildings, way
from siteworks import compact
import terrain

# Building, approach way, outward distance from entrance centre to flank,
# station of the shutter, limits of the local ground repair.
ROADS = {1: (146466732,24.60,14.85,23.8,41.0),
         2: (146466769,28.35,14.15,26.0,32.0),
         4: (146466740,24.60,14.65,13.6,18.5)}
# Preserve the horizontal registration of the two original covered links.
LINKS = {1: ((-38.73,-74.884),(-15.528,-70.178)),
         2: ((33.533,-53.26),(55.06,-38.73))}
DEPTH = 3.45
HALF = 5.87/2
START = 8.


def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def cubic(a,b,c,d,steps):
    t=np.linspace(0.,1.,steps+1)[:,None]
    return a*(1-t)**3 + 3*b*(1-t)**2*t + 3*c*(1-t)*t**2 + d*t**3


def join_edges(pieces,paint,bounds):
    """Subdivide the original cut edges at new paving and kerb boundaries.

    Sharing the same points prevents cracks when the web exporter rounds
    both sides of a join to the nearest millimetre.
    """
    left,bottom,right,top=bounds
    tris=np.asarray(pieces)
    x,y=tris[:,:,0],tris[:,:,1]
    touch=np.minimum.reduce([abs(x-left),abs(x-right),abs(y-bottom),abs(y-top)])<1e-7
    rim=tris[touch]
    _,unique=np.unique(np.round(rim[:,:2],7),axis=0,return_index=True)
    rim=rim[unique]
    for i in np.flatnonzero(touch.sum(axis=1)>=2):
        for k in np.flatnonzero(touch[i] & np.roll(touch[i],-1)):
            a,b,c=np.roll(tris[i],-k,axis=0)
            d=b[:2]-a[:2]
            length=np.linalg.norm(d)
            if length<.0001:continue
            local=rim[:,:2]-a[:2]
            along=local@d/length
            across=local@np.array([-d[1],d[0]])/length
            inside=(along>1e-6)&(along<length-1e-6)&(abs(across)<1e-7)
            if not inside.any():continue
            points=rim[inside][np.argsort(along[inside])]
            pieces[i]=[a,points[0],c]
            for p,q in zip(points,[*points[1:],b]):
                pieces.append([p,q,c])
                paint.append(paint[i])
            break


def perimeter(tris):
    """Unpaired edges, including height, at the web mesh precision."""
    xyz=np.rint(tris.astype(float).reshape(-1,3)*1000).astype(np.int32)
    points,index=np.unique(xyz,axis=0,return_inverse=True)
    edges=index.reshape(-1,3)[:,[0,1,1,2,2,0]].reshape(-1,2)
    edges,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    return points[edges[(edges[:,0]!=edges[:,1])&(count%2==1)]]


class CourtSurface(Surface):
    def height(self,x,y):
        # Edges trimmed in the local frame can round just outside a face.
        # Continue the closest plane rather than sampling proposal grades.
        return self.plane(self.tree.nearest(sh.Point(x,y)))(x,y)


class Approach:
    """Local +X runs out from the side wall, +Y towards the forecourt."""
    def __init__(self,i):
        road,width,station,end,back=ROADS[i]
        self.id=i
        self.frame=f=buildings[i].child(-width,0,0,math.pi)
        # The basement plane is recessed 490 mm from the office above.
        # Keep the blend back to the archived surface under the building.
        self.patch=sh.box(-2.4,-back,end,START)
        self.kerbs=sh.box(-1.1,-(25 if i==1 else back),18 if i!=4 else 12,START)
        self.station=station
        self.axis=None
        self.beds=[]
        if i in LINKS:
            a,b=LINKS[i]
            self.axis=Frame().along(f.inv(*a),f.inv(*b))
            self.length=math.dist(a,b)
            self.rise=(buildings[i+1].z-f.z)/self.length

        # Follow the mapped straight approach, then turn clockwise onto a
        # short level apron square to the wall. The mapped B1 and B2 ways
        # end in the turn, several metres short of the basement wall.
        line=np.array([f.inv(x,y) for x,y in way(road)])
        k=np.flatnonzero(line[:,1]<START)[0]
        a,b=line[k-1:k+1]
        down=(b-a)/np.linalg.norm(b-a)
        start=a+down*((START-a[1])/down[1])
        bend=line[np.argmin(abs(line[:,1]+6.4))]
        tangent=np.array([0.,-1.])
        exit=np.array([1.,-station])
        lead=cubic(start,start+down*5.,bend-tangent*4.5,bend,18)
        corner=cubic(bend,bend+tangent*.55*(station+bend[1]),
                     exit+np.array([.55*(bend[0]-exit[0]),0]),exit,20)
        self.line=sh.LineString(np.vstack([lead[:-1],corner,[-.55,-station]]))
        self.drape=sh.LineString([start-down*5.,*self.line.coords])
        self.road=self.drape.buffer(HALF,cap_style='flat')
        self.edge=self.drape.buffer(HALF+.16,cap_style='flat')
        self.bank=self.drape.buffer(HALF+.42,cap_style='flat')

    def levels(self,xy):
        """Ground from the old triangles, with a level sill and eased slopes."""
        x,y=xy.T
        z=np.array([self.soil.height(a,b) for a,b in xy])
        original=z.copy()
        p=sh.points(xy)
        dist=sh.distance(self.line,p)
        run=sh.line_locate_point(self.line,p)
        # Constant gradient through the straight, with vertical curves at
        # the street and before the shutter. Keep the last 3.5 m level.
        length=self.line.length-3.5
        ease=3.
        s=np.minimum(run,length)
        travel=(s-np.minimum(s,ease)+np.minimum(s,ease)**2/(2*ease)
                -np.maximum(0.,s-length+ease)**2/(2*ease))/(length-ease)
        road=self.head-(self.head+DEPTH)*travel
        if self.axis:
            u,v=self.axis.inv(x,y)
            # The abrupt grade change lies entirely inside the solid
            # retaining face. The rear footway meets the floor directly.
            grade=self.rise*u-.025
            slope=smooth((v+8)/4)
            if self.id==1:slope=np.maximum(slope,smooth((v+19)/7)*smooth((7-x)/4))
            upper=slope*smooth((1.82-v)/.34)
            z+=upper*(grade-z)
            toe=smooth((v-1.48)/.34)*smooth((6.2-v)/2.)*smooth((17.-x)/7.)
            z+=toe*(-DEPTH+.09-z)
        # Retaining cheeks at B4 allow the new approach to descend without
        # lowering the neighbouring footway or the B4–B5 pavilion.
        width=.22 if self.id==4 else .92
        blend=smooth((HALF+.18+width-dist)/width)
        z+=blend*(road-z)
        left,bottom,right,top=self.patch.bounds
        fade=smooth(np.minimum.reduce([(x-left)/.52,(right-x)/1.5,(top-y)/3,(y-bottom)/.54]))
        return original+(z-original)*fade

    def cut(self,pack,tris,materials):
        """Replace only triangles touching this repair, keeping the outside edges."""
        f=self.frame
        x,y=f.inv(tris[:,:,0].astype(float),tris[:,:,1].astype(float))
        local=np.stack([x,y,tris[:,:,2]-f.z],axis=2)
        shapes=sh.polygons(local[:,:,:2])
        take=sh.intersects(self.patch,shapes)
        selected=local[take]
        self.soil=CourtSurface(selected[:,:,:2].reshape(-1,2),selected[:,:,2].ravel(),
                               np.arange(3*len(selected)).reshape(-1,3))
        self.head=self.soil.height(*self.line.coords[0])
        # Clip in the original triangle planes. Keep the split points along
        # all four edges for the replacement constrained triangulation.
        pieces=[];paint=[];seam=[]
        for face,m in zip(selected,materials[take]):
            a,b,c=face
            n=np.cross(b-a,c-a)
            if abs(n[2])<1e-10:continue
            for xy,t in triangulate(sh.Polygon(face[:,:2]).difference(self.patch)):
                if not len(t):continue
                z=a[2]-(xy-a[:2])@n[:2]/n[2]
                pieces.extend(np.column_stack([xy,z])[t])
                paint.extend([m]*len(t))
                seam.extend(pt for pt in xy if self.patch.boundary.distance(sh.Point(pt))<.000001)
        rim=np.unique(np.round(seam,8),axis=0)
        rim=rim[np.argsort(sh.line_locate_point(self.patch.exterior,sh.points(rim)))]
        join=sh.LinearRing(rim)
        assert join.hausdorff_distance(self.patch.boundary)<.0001
        # Preserve the mapped paths and service yards behind the buildings.
        cover={}
        for m in np.unique(materials[take]):
            mask=materials[take]==m
            g=sh.union_all(shapes[take][mask],grid_size=.0001).intersection(self.patch)
            cover[m]=g
        self.redraw(cover)
        names=list(codes)
        tiles={names[m]:g for m,g in cover.items() if not g.is_empty}
        v,_,_,_,faces,idx=terrain.triangulation(self.patch,tiles,1.1,[(self.patch,1.15)],join=join)
        # Restore exact survey edge crossings after the contour snap.
        gap,nearest=cKDTree(rim).query(v)
        v[gap<.00008]=rim[nearest[gap<.00008]]
        keep=sh.contains_xy(self.patch,*v[faces].mean(axis=1).T)
        faces=faces[keep];idx=idx[keep]
        z=self.levels(v)
        assert abs(sh.area(sh.polygons(v[faces])).sum()-self.patch.area)<.005
        self.paving=CourtSurface(v,z,faces)
        vertices=np.column_stack([v,z])
        pieces.extend(vertices[faces])
        paint.extend(idx)
        join_edges(pieces,paint,self.patch.bounds)
        q=np.asarray(pieces)
        q[:,:,0],q[:,:,1]=f.xy(q[:,:,0],q[:,:,1])
        q[:,:,2]+=f.z
        # Points closer than a float32 unit can coincide after restoring
        # site coordinates. Drop collapsed triangles before Blender import.
        q=q.astype(np.float32)
        keep=np.any(q!=np.roll(q,1,axis=1),axis=2).all(axis=1)
        assert np.array_equal(perimeter(q[keep]),perimeter(tris[take]))
        compact(pack.part(f'Ground / B{self.id} approach and court'),q[keep],np.array(paint)[keep])
        return take

    def redraw(self,cover):
        # Re-use the original materials, replacing the rounded dead end of
        # the old road with a continuous carriageway through to the shutter.
        remove=sh.box(-1.1,-18.6,self.kerbs.bounds[2],START)
        for code in ('Tarmac','Kerb'):
            k=codes[code]
            cover[k]=cover[k].difference(remove)
        def add(code,shape):
            k=codes[code]
            area=shape.intersection(self.patch)
            for other in cover:cover[other]=cover[other].difference(area)
            cover[k]=area.union(cover.get(k,sh.Polygon()))
        if self.axis:
            def strip(y,Y):
                return self.axis.planar([(-1.,y),(self.length+1,y),(self.length+1,Y),(-1.,Y)])
            # A paved landing on the high side, connected to the existing
            # rear service approach. The B2 yard bends out towards B3.
            pad=strip(-4.6,1.45)
            if self.id==2:
                # The light paving flares at the doors before turning
                # towards the mapped service road behind the building.
                add('Block',sh.Polygon([(1.1,-21),(12,-20.5),(16.9,-24.9),
                    (17.1,-27.3),(16.7,-32),(10.45,-32),(9.6,-29.2),
                    (6.8,-26.6),(2.3,-24.7)]))
                # Low planting on either side of the rear path in the
                # photograph. Leave both the door apron and road clear.
                self.beds=[sh.LineString([(3.5,-26.6),(5.9,-27.8),(8.1,-30.6)]),
                           sh.LineString([(16.45,-22.45),(18.5,-24.9),(18.7,-29.7)]),
                           sh.LineString([(22.3,-21.9),(24.4,-26.3)])]
                add('Planting bed',sh.union_all([line.buffer(.82) for line in self.beds]))
            # Continue the footway into the corner between the retaining
            # face and the shutter, including the return against the wall.
            apron=strip(1.85,5.2).intersection(sh.box(-1.35,-22,4.3,-13))
            add('Flag',apron)
            add('Flag',pad)
            add('Concrete',strip(1.45,1.85))
        add('Kerb',self.bank)
        add('Block',self.edge)
        add('Tarmac',self.road)

    def borders(self,pack):
        # Reuse the campus shrubs, including their lower-detail meshes.
        rng=np.random.default_rng(146466769)
        for line in self.beds:
            for t in np.arange(.1,line.length,.50):
                p=line.interpolate(t)
                x,y=np.array([p.x,p.y])+rng.uniform(-.14,.14,2)
                z=self.paving.height(x,y)
                key='hedge-%d'%rng.integers(4)
                pack.instance(key,self.frame(x,y,z+.02),rng.uniform(0,math.tau),
                              (1.12,1.08,rng.uniform(.86,1.26)),'Rear court')

    def portal(self,pack):
        # A closed, two-car shutter in a shallow concrete reveal. No cut
        # into the interiors of the archived office models is necessary.
        jamb=self.frame.child(.10,-self.station,-DEPTH,math.pi/2)
        wall=pack.part(f'Undercrofts / B{self.id} shutter',jamb)
        detail=pack.part(f'Undercrofts / B{self.id} shutter rails',jamb,1)
        wall.box('Granite',-3.61,.12,-.22,3.61,.85,DEPTH-.12)
        wall.box('Matte black',-3.,.02,-.07,3.,.14,2.58)
        for side in (-1,1):
            wall.box('Concrete',side*3.,-.175,-.15,side*3.45,.23,DEPTH-.14)
            detail.block('Graphite',side*2.99,-.03,1.30,.094,.118,2.66)
        wall.box('Granite',-3.,-.17,2.58,3.,.21,DEPTH-.14)
        wall.box('Zinc',-3.49,-.21,DEPTH-.14,3.49,.53,DEPTH-.08)
        for h in np.arange(.15,2.56,.15):
            detail.box('Graphite',-2.95,.002,h,2.95,.028,h+.018)
        detail.box('Joint',-2.91,-.57,.009,2.91,-.39,.028)

    def cheeks(self,pack):
        # Follow both edges of the bend. At B4 the surrounding soil rises
        # as the road falls, leaving a deeper cut than at the other offices.
        face=pack.part(f'Undercrofts / B{self.id} retaining walls',self.frame)
        trim=pack.part(f'Undercrofts / B{self.id} kerbs and coping',self.frame,1)
        for side in (-1,1):
            edge=self.drape.offset_curve(side*(HALF+.27),join_style='mitre')
            edge=edge.intersection(sh.box(.2,-18.4,14.,START-.2))
            points=np.array(edge.segmentize(1.25).coords)
            centres=sh.get_coordinates(sh.line_interpolate_point(
                self.drape,sh.line_locate_point(self.drape,sh.points(points))))
            normal=(points-centres)/np.linalg.norm(points-centres,axis=1)[:,None]
            foot=np.array([self.paving.height(*p) for p in centres+normal*(HALF-.02)])
            outside=np.array([self.paving.height(*p) for p in centres+normal*(HALF+.48)])
            crest=np.maximum(foot+.10,outside+.075)
            def band(d,mat,start,end,low,high):
                a=centres+normal*start
                b=centres+normal*end
                rings=[[(x,y,z),(X,Y,z),(X,Y,w),(x,y,w)] for
                       (x,y),(X,Y),z,w in zip(a,b,low,high)]
                if side<0:rings=[r[::-1] for r in rings]
                d.loft(mat,rings)
            band(face,'Granite',HALF+.105,HALF+.465,foot-.18,crest)
            band(trim,'Kerb',HALF+.072,HALF+.49,crest,crest+.062)
            if self.id==4:
                rail=np.column_stack([points,crest+.91])
                for a,b in zip(rail,rail[1:]):trim.bar('Steel',a,b,.055)
                for x,y,h in rail[::2]:trim.cyl('Slate',x,y,h-.90,h,.035,6)

    def walkway(self,pack):
        f=self.frame.child(self.axis.x,self.axis.y,0,self.axis.a)
        name=f'Linkways / B{self.id}–B{self.id+1}'
        wall=pack.part(name+' retaining face',f)
        shell=pack.part(name+' ground floor link',f)
        detail=pack.part(name+' frames and doors',f,1)
        length=self.length
        # The front face is vertical down to the lower service court.
        # On the other side the paving meets the sloping link at its sill.
        wall.box('Granite',0,.92,-4.25,length,1.92,.06)
        wall.box('Stone',0,1.9,-.25,length,1.956,.09)
        shell.box('Slate',0,-1.93,-.17,length,1.93,.10)
        shell.box('Pearl 3',0,-1.94,.10,length,1.94,.51)
        shell.box('Roof',0,-1.96,3.15,length,1.96,3.38)
        for side in (-1,1):
            shell.box('Fascia',0,side*1.86,3.08,length,side*2.01,3.54)
            detail.box('Pearl 3',0,side*1.84,3.54,length,side*2.025,3.59)
            shell.box('Atrium',0,side*1.78,.51,length,side*1.825,3.15)
            for x in np.linspace(.28,length-.28,round(length/1.36)+1):
                detail.block('Mullion',x,side*1.85,1.835,.08,.14,2.69)
            detail.block('Zinc',length*.5,side*1.84,2.60,length,.11,.054)
        # Pair of doors and low panels facing the upper yard.
        mid=length*.5
        shell.box('Slate',mid-1.36,-1.98,-.06,mid+1.36,-1.78,3.08)
        for s in (-1,1):
            detail.block('Joint',mid+s*.555,-2.03,1.17,1.05,.08,2.34)
            detail.block('Vision 1',mid+s*.555,-2.087,1.54,.76,.036,1.13)
            detail.block('Steel',mid+s*.111,-2.13,1.09,.037,.066,.34)
        if self.id==2:
            # Darker service-side panels and two shallow silver hoods
            # flanking the doors, interpreted from the rear photograph.
            for x in (length*.265,length*.742):
                shell.block('Slate',x,-1.965,1.55,5.4,.105,3.06)
                shell.block('Zinc',x,-2.55,2.45,5.02,1.22,.12)
                detail.block('Fascia',x,-3.15,2.45,5.08,.067,.17)
                detail.block('Graphite',x,-2.268,.48,4.64,.55,.92)
                for k in (-1,0,1):
                    detail.block('Soffit',x+1.51*k,-2.561,.54,1.47,.06,.76)
                for offset in (-2.15,2.15):
                    detail.bar('Steel',(x+offset,-2.05,2.03),(x+offset,-2.96,2.42),.045)
        # Both floor levels and the roof line run continuously between
        # the adjoining offices, which differ by about half a metre.
        for d in (wall,shell,detail):
            p=np.frombuffer(d.b.vert,'f4').reshape(-1,3)
            p[:,2]+=self.rise*f.inv(p[:,0],p[:,1])[0]

    def anchors(self,placements):
        # Re-seat affected tree trunks and lamp posts on the new verge.
        for key in placements.files:
            if not key.startswith(('canopy-','street')):continue
            for x,y,z in placements[key][:,:3]:
                a,b=self.frame.inv(float(x),float(y))
                if not self.patch.contains(sh.Point(a,b)):continue
                assert self.road.distance(sh.Point(a,b))>.23,(key,a,b)
                old=self.soil.height(a,b)
                h=self.paving.height(a,b)
                if abs(h-old)>.002:yield (x,y,h-old)


def build_access(source=EXPORT):
    pack=Pack('proposal/campus-access','Existing campus')
    data=np.load(source/'terrain.npz')
    poses=np.load(source/'placements.npz')
    tris,materials=data['p'],data['m']
    removed=np.zeros(len(tris),bool)
    anchors=[];kerbs=[];links=[]
    for i in ROADS:
        approach=Approach(i)
        take=approach.cut(pack,tris,materials)
        assert not np.any(removed&take)
        removed|=take
        f=approach.frame
        anchors.extend(approach.anchors(poses))
        kerbs.append([f.x,f.y,f.c,f.s,*approach.kerbs.bounds])
        approach.portal(pack)
        approach.cheeks(pack)
        approach.borders(pack)
        if approach.axis:
            approach.walkway(pack)
            a=approach.axis
            polygon=a.planar([(0,-2),(approach.length,-2),(approach.length,2),(0,2)])
            xy=[f.xy(x,y) for x,y in list(polygon.exterior.coords)[:-1]]
            links.append(dict(xy=np.round(xy,3).tolist(),top=round(buildings[i+1].z+3.59,3)))
        print(f'B{i} · {approach.line.length:.1f} m approach · {f.z-DEPTH:+.2f} m shutter sill')
    pack.save()
    np.savez(pack.path/'cut.npz',remove=removed,centres=tris[removed].mean(axis=1),
             kerbs=kerbs,anchors=np.array(anchors).reshape(-1,3))
    return links


if __name__=='__main__':build_access()
