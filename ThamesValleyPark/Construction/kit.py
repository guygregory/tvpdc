"""Lightweight construction primitives in local metres, with named sections.
Every section becomes an editable mesh. Instances are linked Blender objects.
Coordinates are right handed, Z up. A façade runs left to right along X, looking
into the building along Y. A positive depth puts detail behind the front plane.
"""
from pathlib import Path
from math import sin,cos,pi,hypot,sqrt,radians,atan2,ceil,floor,tau
from array import array
import json, random, itertools, shutil
import numpy as np
from shapely.geometry import Polygon, MultiPolygon
import shapely
import mapbox_earcut as ear
from palette import finishes
BASE=Path(__file__).resolve().parent
WORK=BASE/'.work'
DATA=BASE/'Data'
codes={name:n for n,name in enumerate(finishes)}
def clamp(a,lo=0.,hi=1.):return min(hi,max(lo,a))
def lerp(a,b,u):return a+(b-a)*u
def unit(a):
    x,y,z=a;s=sqrt(x*x+y*y+z*z)
    return (x/s,y/s,z/s) if s>1e-8 else (0,0,1)
def cross(a,b):return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
def add(a,b):return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def scaled(a,s):return (a[0]*s,a[1]*s,a[2]*s)
def pathmean(a,b,t=.5):return tuple(lerp(i,j,t) for i,j in zip(a,b))
def spread(a,b,step,edges=True):
    n=max(1,round(abs(b-a)/step))
    return [lerp(a,b,i/n) for i in range(0 if edges else 1,n+1 if edges else n)]
def segments(a,b,n,j=0):
    d=(b-a)/n
    for k in range(n):yield a+k*d+j*.5,a+(k+1)*d-j*.5
def polys(p):
    if p is None or p.is_empty:return
    if p.geom_type=='Polygon':
        if p.area>1e-7:yield p
    elif hasattr(p,'geoms'):
        for g in p.geoms:yield from polys(g)
def triangulate(p):
    for poly in polys(p):
        loops=[np.asarray(r.coords)[:-1,:2] for r in (poly.exterior,*poly.interiors)]
        v=np.concatenate(loops)
        t=ear.triangulate_float64(v,np.cumsum([len(j) for j in loops],dtype=np.uint32))
        yield v,t.reshape(-1,3)

class Frame:
    __slots__=('x','y','z','a','c','s')
    def __init__(self,x=0.,y=0.,z=0.,a=0.):
        self.x=x;self.y=y;self.z=z;self.a=a
        self.c=cos(a);self.s=sin(a)
    def xy(self,x,y):return self.x+self.c*x-self.s*y,self.y+self.s*x+self.c*y
    def __call__(self,x,y,z=0.):
        return self.x+self.c*x-self.s*y,self.y+self.s*x+self.c*y,self.z+z
    def inv(self,x,y):
        # Coordinates may be column views of a mesh shared by several
        # grading operations. Keep the source in the survey frame.
        x,y=x-self.x,y-self.y
        return self.c*x+self.s*y,-self.s*x+self.c*y
    def child(self,x=0,y=0,z=0,a=0):return Frame(*self(x,y,z),self.a+a)
    def planar(self,p):return Polygon([self.xy(*q) for q in p])
    def along(self,a,b):
        return self.child(*a,0,atan2(b[1]-a[1],b[0]-a[0]))
WORLD=Frame()
class Batch:
    def __init__(self,name):
        self.name=name
        self.vert=array('f');self.loop=array('i');self.size=array('i');self.mat=array('H')
        self.tex=None
    def geo(self,pts,polys,m,uv=None):
        l=len(self.vert)//3
        for p in pts:self.vert.extend(p)
        idx=codes[m] if isinstance(m,str) else None
        for k,f in enumerate(polys):
            n=len(f)
            if n<3:continue
            if uv is not None and self.tex is None:self.tex=array('f',[0.])*2*len(self.loop)
            self.size.append(n)
            self.mat.append(idx if idx is not None else codes[m[k]])
            for i in f:
                self.loop.append(l+i)
                if self.tex is not None:self.tex.extend(uv[i] if uv is not None else (0.,0.))
    def save(self,path):
        if not self.mat:return False
        obj=dict(vert=np.frombuffer(self.vert,np.float32),loop=np.frombuffer(self.loop,np.int32),
                 size=np.frombuffer(self.size,np.int32),mat=np.frombuffer(self.mat,np.uint16))
        if self.tex:obj['uv']=np.frombuffer(self.tex,np.float32)
        np.savez(path,**obj)
        return True

class Pack:
    def __init__(self,tag,root):
        self.tag=tag;self.root=root
        self.batches={};self.instances={};self.groups=[]
        self.path=WORK/tag
        self.path.mkdir(exist_ok=True,parents=True)
    def part(self,name,frame=WORLD,detail=0,prototype=None,bevel=0):
        key=(name,detail,prototype,bevel)
        if key not in self.batches:
            self.batches[key]=Batch(name)
        return Draw(self.batches[key],frame)
    def instance(self,key,where,angle=0,scale=1.,group='Linked',pitch=0,roll=0):
        s=(scale,scale,scale) if isinstance(scale,(float,int,np.number)) else scale
        self.instances.setdefault((key,group),[]).append([*where,roll,pitch,angle,*s])
    def save(self):
        nvert=ntri=0
        names=[]
        for i,((name,detail,prototype,bevel),batch) in enumerate(self.batches.items()):
            f='%04d.npz'%i
            if batch.save(self.path/f):
                nvert+=len(batch.vert)//3
                ntri+=len(batch.loop)-len(batch.size)*2
                names.append(dict(file=f,name=name,detail=detail,prototype=prototype,bevel=bevel))
        inst=[dict(key=key,group=group,poses=np.round(v,6).tolist()) for (key,group),v in self.instances.items()]
        (self.path/'index.json').write_text(json.dumps(dict(tag=self.tag,root=self.root,meshes=names,instances=inst,materials=list(finishes)),ensure_ascii=False))
        print(f'{self.root} / {len(names)} meshes, {nvert:,} vertices, {ntri:,} faces as triangles, {sum(len(a) for a in self.instances.values()):,} placements',flush=True)
        self.batches.clear()
        self.instances.clear()

BOX=((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
class Draw:
    __slots__=('b','f')
    def __init__(self,b,f):self.b=b;self.f=f
    def at(self,x=0,y=0,z=0,a=0):return Draw(self.b,self.f.child(x,y,z,a))
    def on(self,f):return Draw(self.b,f)
    def mesh(self,points,faces,m,uv=None):
        self.b.geo(points if self.f is WORLD else [self.f(*q) for q in points],faces,m,uv)
    def face(self,m,*pts,uv=None,flip=False):
        self.mesh(pts,[range(len(pts)-1,-1,-1) if flip else range(len(pts))],m,uv)
    def box(self,m,x0,y0,z0,x1,y1,z1,faces=BOX):
        if x0>x1:x0,x1=x1,x0
        if y0>y1:y0,y1=y1,y0
        if z0>z1:z0,z1=z1,z0
        if min(x1-x0,y1-y0,z1-z0)<.00001:return
        a,b,c,d=(x0,y0),(x1,y0),(x1,y1),(x0,y1)
        self.mesh([(*p,z) for z in (z0,z1) for p in (a,b,c,d)],faces,m)
    def block(self,m,x,y,z,w,d,h):
        self.box(m,x-w/2,y-d/2,z-h/2,x+w/2,y+d/2,z+h/2)
    def panel(self,m,x0,x1,z0,z1,y=0.,th=.05):
        self.box(m,x0,y,z0,x1,y+th,z1)
    def front(self,m,x0,x1,z0,z1,y=0.):
        self.face(m,(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1))
    def top(self,m,x0,y0,x1,y1,z):
        self.face(m,(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z))
    def cyl(self,m,x,y,z0,z1,r,n=10,r1=None,cap=True):
        if z1<z0:z0,z1=z1,z0
        if z1-z0<1.e-5:return
        if r1==None:r1=r
        self.loft(m,[[(x+cos(k*tau/n)*rad,y+sin(k*tau/n)*rad,z) for k in range(n)] for rad,z in ((r,z0),(r1,z1))],cap)
    def beam(self,m,a,b,r,n=8,r1=None,cap=True):
        if sum((x-y)**2 for x,y in zip(a,b))<1.e-10:return
        z=unit(sub(b,a))
        x=unit(cross((0,0,1) if abs(z[2])<.94 else (0,1,0),z));y=cross(z,x)
        shape=[add(scaled(x,cos(k*tau/n)),scaled(y,sin(k*tau/n))) for k in range(n)]
        self.loft(m,[[add(o,scaled(p,s)) for p in shape] for o,s in ((a,r),(b,r if r1 is None else r1))],cap)
    def bar(self,m,a,b,w,h=None):
        if sum((x-y)**2 for x,y in zip(a,b))<1.e-10:return
        z=unit(sub(b,a));x=unit(cross((0,0,1) if abs(z[2])<.999 else (0,1,0),z));y=cross(z,x)
        x=scaled(x,w/2);y=scaled(y,(w if h is None else h)/2)
        self.loft(m,[[add(o,p) for p in (sub(scaled(x,-1),y),sub(x,y),add(x,y),sub(y,x))] for o in (a,b)])
    def loft(self,m,rings,cap=True):
        n=len(rings[0]);l=len(rings)
        pts=list(itertools.chain.from_iterable(rings))
        faces=[]
        for j in range(l-1):
            for i in range(n):
                a=n*j+i;b=n*j+(i+1)%n
                faces.append((a,b,b+n,a+n))
        if cap:faces.extend([tuple(range(n-1,-1,-1)),tuple(range(n*l-n,n*l))])
        self.mesh(pts,faces,m)
    def ellip(self,m,x,y,z,rx,ry,rz,n=10,lat=6):
        self.loft(m,[[(x+rx*cos(t)*cos(i*tau/n),y+ry*cos(t)*sin(i*tau/n),z+rz*sin(t)) for i in range(n)] for t in np.linspace(-1.49,1.49,lat)])
    def polygon(self,m,p,z,thick=0,vertical=False):
        if not hasattr(p,'geom_type'):p=Polygon(p)
        for v,t in triangulate(p):
            # Earcut returns counterclockwise triangles in the X,Y or X,Z plane.
            if vertical:pts=[(x,z,y) for x,y in v]
            elif callable(z):pts=[(x,y,z(x,y)) for x,y in v]
            else:pts=[(x,y,z) for x,y in v]
            self.mesh(pts,t,m)
            if thick:
                q=[(x,y+thick,h) if vertical else (x,y,h-thick) for x,y,h in pts]
                self.mesh(q,t[:,::-1],m)
                for j,k in zip(*shp_boundary(t)):
                    self.face(m,q[j],q[k],pts[k],pts[j])
    def extruded(self,m,p,y,thick=.1):self.polygon(m,p,y,thick,True)
def shp_boundary(t):
    edges={}
    for a,b,c in t:
        for i,j in ((a,b),(b,c),(c,a)):
            if (j,i) in edges:del edges[(j,i)]
            else:edges[(i,j)]=1
    return zip(*edges.keys()) if edges else ((),())

def indexed(d,vertices,triangles,material):
    """Fast path for the triangulated ground and survey meshes."""
    b=d.b
    assert d.f is WORLD and b.tex is None
    n=len(b.vert)//3
    b.vert.frombytes(np.asarray(vertices,dtype=np.float32).tobytes())
    T=np.asarray(triangles,dtype=np.int32)
    b.loop.frombytes((T+n).tobytes())
    b.size.frombytes(np.full(len(T),3,dtype=np.int32).tobytes())
    m=(np.full(len(T),codes[material],np.uint16) if isinstance(material,str) else np.asarray(material,dtype=np.uint16))
    assert len(m)==len(T)
    b.mat.frombytes(m.tobytes())
