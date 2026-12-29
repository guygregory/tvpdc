"""Build the browser's material atlas, sky strip and campus light masks."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from campus import foot,buildings,features,setting,WORK,DATA,way
import json
from math import pi,sin,cos
from shapely.geometry import Polygon,LineString
from kit import polys
from sitegrid import water
from palette import ROAD_SURFACE
ASSET=Path(__file__).resolve().parent.parent/'Assets'
OUT=ASSET.parents[1]/'docs'/'assets'
LIB=WORK/'export'
cv2.setNumThreads(2)
def write(file,rgb,quality=89,lossless=False,out=OUT):
    im=Image.fromarray(np.uint8(np.clip(rgb,0,255)))
    im.save(out/file,quality=quality,lossless=lossless,method=5)
    print(file,(out/file).stat().st_size,flush=True)
def sky():
    # North in the centre. All panoramas have the same relative sun bearing.
    arr=[]
    for name,az in [('kloofendal',2437),('kloppenheim',2506),('qwantani',2473)]:
        file=next((ASSET/'Environment').glob(name+'*.hdr'))
        src=cv2.imread(str(file),cv2.IMREAD_UNCHANGED)[:1024,:,::-1]
        src=np.roll(src,2048-az,axis=1)
        # Compress high luminances in this sky-only layer. A moving solar disc
        # is added after sampling, since its position is a function of time.
        q=np.minimum(src,3.68)
        if name=='kloofendal':
            mask=np.clip((src.mean(2)-1.61)*2.1,0,1)
            q=q*(1.-mask[:,:,None])+np.array([1.84,2.205,2.445],np.float32)*mask[:,:,None]
            q*=np.array([.895,.956,1.077],np.float32)
        elif name=='kloppenheim':
            q=np.mean(q,axis=2)[:,:,None]*np.array([.911,.964,1.02],np.float32)*.806
        else:
            q*=np.array([.86,.675,.56],np.float32)
        v=q/(q+.635)
        # 64 pixels of blend at the seam avoids any vertical edge.
        v=cv2.resize(v,(3072,768),interpolation=cv2.INTER_AREA)
        arr.append(np.clip(v,0.,1.)**.455*255.)
    write('sky.webp',np.vstack(arr),92)
def surfaces():
    textures=['leafy_grass','grass_ground',ROAD_SURFACE,
              'concrete_pavers_02','granite_tile_04','brushed_concrete_03',
              'gravel_floor_02','pavement_03','tree_bark_03']
    out=np.zeros((1536,1536,3),np.uint8)
    for i,tex in enumerate(textures):
        def layer(f):
            src=cv2.imread(str(ASSET/'Surfaces'/(tex+f+'.jpg')))
            return cv2.resize(src,(496,496),interpolation=cv2.INTER_AREA)
        albedo=layer('_diff_2k')
        height=layer('_nor_gl_1k')[:,:,1:]
        shade=cv2.cvtColor(albedo,cv2.COLOR_BGR2GRAY).astype(np.float32)
        shade=np.clip((shade/shade.mean()-1.)*189.+128.,0.,255.)
        r,c=divmod(i,3)
        pixel=np.dstack((shade,height[:,:,1],height[:,:,0]))
        out[r*512:(r+1)*512,c*512:(c+1)*512]=np.pad(pixel,((8,8),(8,8),(0,0)),mode='wrap')
    write('surfaces.webp',out,89)
    im=Image.open(ASSET/'Surfaces'/'canopy.png').convert('RGBA').resize((1024,1024),Image.Resampling.LANCZOS)
    # Reduce washed-out mips at high viewing angles.
    raw=np.array(im)
    raw[:,:,3]=np.minimum(255,raw[:,:,3]*1.52)
    branches=np.array(Image.open(ASSET/'Surfaces'/'twigs.png').resize((1024,1024),Image.Resampling.LANCZOS))
    # Mipmapped dormant wood mask packed in the green channel.
    raw[:,:,1]=np.minimum(branches*1.63,255)
    write('leaf.webp',raw,93,lossless=True)
def ground_maps(lights=None,out=OUT):
    s=setting()
    n=2048
    width=600.;res=n/width
    def pt(x,y):
        return round((x+300.)*res),round((300.-y)*res)
    def paint(layer,g,v):
        for feature in polys(g):
            pts=[np.int32([pt(*q) for q in l.coords]) for l in [feature.exterior,*feature.interiors]]
            cv2.fillPoly(layer,pts,v)
    def blur(a,m):return cv2.GaussianBlur(a,(0,0),m*res)
    q=np.zeros((n,n),np.float32)
    for i,f in foot.items():paint(q,f,.96)
    for c,i,t,xy,h in features():
        if c=='house' and xy and abs(xy[0][0])<395 and abs(xy[0][1])<395:
            paint(q,Polygon(xy,h),.85)
    # Contact under the monolith and the booth.
    from sitegrid import lodge_axes
    from kit import Frame
    paint(q,lodge_axes().planar([(-1.27,-.96),(1.27,-.96),(1.27,.96),(-1.27,.96)]),.89)
    paint(q,Frame(-189.62,-37.449,0,.258-pi/2).planar([(-3.1,-.31),(3.1,-.31),(3.1,.31),(-3.1,.31)]),.93)
    shade=.44*blur(q,4.19)+.36*blur(q,1.02)+.2*blur(q,.325)
    q.fill(0)
    for ll,w,h in s['hedges']:paint(q,ll.buffer(w*.5),min(1.,.78*h))
    paint(q,s['materials']['Planting bed'],.46)
    shade+=.45*blur(q,.42)+.21*blur(q,1.27)
    q.fill(0)
    # Include the small group set out from the owner's sign photograph.
    # The native instance table includes both groups.
    placements=np.load(LIB/'placements.npz')
    forest=[(x,y,z,sz*10.24,sx*3.91) for k in placements.files if k.startswith('canopy-')
            for x,y,z,rx,ry,rz,sx,sy,sz in placements[k]]
    for x,y,z,h,r in forest:
        if max(abs(x),abs(y))>306:continue
        # Contact and canopy shade independent of the sun map.
        cv2.circle(q,pt(x,y),max(2,round(r*res*.894)),.262,-1)
    shade+=blur(q,1.35)
    for x,y,z,h,r in forest:
        if max(abs(x),abs(y))>306:continue
        cv2.circle(q,pt(x,y),max(1,round(r*res*.139)),.69,-1)
    shade+=.66*blur(q,.40)
    occ=np.clip(1.-shade,.08,1.)
    # The second channel stores illumination at ground level for the campus
    # lamp network. Curved columns are aimed towards the carriageway.
    light=np.zeros_like(q)
    def glow(x,y,angle,radius,gain):
        cx,cy=pt(x,y)
        r=int(1.41*radius*res)
        lx=max(0,cx-r);hx=min(n,cx+r+1);ly=max(0,cy-r);hy=min(n,cy+r+1)
        if lx>=hx or ly>=hy:return
        j,i=np.mgrid[ly:hy,lx:hx]
        u=((i-cx)*cos(angle)-(j-cy)*sin(angle))/(res*radius)
        v=((i-cx)*sin(angle)+(j-cy)*cos(angle))/(res*radius)
        rs=u*u*(1.38 if radius>6 else 1.)+v*v
        lit=np.maximum(0,1.-rs*.61)**2/(1.+rs*5.72)
        light[ly:hy,lx:hx]+=lit*gain
    if lights is None:
        lights=json.loads((WORK/'site'/'lights.json').read_text())
    for x,y,z,a,high in lights:
        tilt=2.7*high
        glow(x+cos(a)*tilt,y+sin(a)*tilt,a,11.53 if high else 5.74,.97 if high else .71)
    for i,f in buildings.items():
        for u,v in [(-2.42,-1.89),(2.42,-1.89),(0,-3.42)]:
            glow(*f.xy(u,v),f.a,5.,.64)
        for u in (-16.,-9.1,9.1,16.):glow(*f.xy(u,-1.13),f.a,4.34,.26)
    q.fill(0)
    for key in placements.files:
        if not key.startswith(('Saloon','Hatch','Estate')):continue
        for x,y,z,rx,ry,a,sx,sy,sz in placements[key]:
            pts=[pt(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)) for u,v in [(-2.,-.92),(2.,-.92),(2.,.92),(-2.,.92)]]
            cv2.fillConvexPoly(q,np.int32(pts),.773)
    park=1.-.783*blur(q,.18)-.217*blur(q,1.24)
    write('grounds.webp',np.dstack((occ,light,park))*255.,lossless=True,out=out)

def lake_ice():
    """Static frost density across the surveyed lake, at 16 samples per metre."""
    # Rotate along the lake's long axis to fit a 192 x 48 metre strip. The
    # same transform in both renderers keeps the ice attached to the banks.
    scale=16
    w,h=192*scale,48*scale
    def pixel(e,n):
        return np.rint([(.8*e+.6*n+128)*scale,(112+.6*e-.8*n)*scale]).astype(np.int32)
    shore=np.zeros((h,w),np.uint8)
    cv2.fillPoly(shore,[np.array([pixel(*p) for p in water(146466751).exterior.coords])],1)
    cv2.circle(shore,pixel(-38,81),round(.55*scale),0,-1)
    distance=cv2.distanceTransform(shore,cv2.DIST_L2,5)/scale
    rng=np.random.default_rng(1267)

    def noise(length,width):
        grid=rng.standard_normal((round(48/width),round(192/length)),dtype=np.float32)
        return cv2.resize(grid,(w,h),interpolation=cv2.INTER_CUBIC)

    # Fine windblown powder follows broader, uneven bands of frost.
    y,x=np.indices(shore.shape,dtype=np.float32)
    grain=noise(3,.46)*.053+noise(1.2,.19)*.041+noise(.38,.08)*.028
    grain=cv2.remap(grain,x,y+scale*(noise(10,7)*.9+noise(2,2)*.09),
                    cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    frost=.43+.089*noise(11,6)+.065*noise(4,2)+.053*noise(1,1)+grain
    frost+=.37*np.exp(-distance/1.48)

    # Sparse stress fractures in the sheet, with short tapered branches.
    lines=np.zeros_like(shore)
    def fissure(start,angle,length,branch=True):
        p=start
        for i in range(length):
            angle+=rng.normal(0,.105)
            q=p+rng.uniform(.23,.72)*scale*np.array([cos(angle),sin(angle)])
            value=(116 if branch else 68)*(1-i/length)**.5
            cv2.line(lines,tuple(p.astype(int)),tuple(q.astype(int)),int(value),1,cv2.LINE_AA)
            if branch and rng.random()<.095:
                fissure(q,angle+rng.choice([-1,1])*rng.uniform(.61,1.33),int(rng.integers(4,14)),False)
            p=q
    locations=np.argwhere(distance>2)
    for i in rng.choice(len(locations),46,replace=False):
        fissure(locations[i,::-1],rng.uniform(0,2*pi),int(rng.integers(12,43)))
    frost+=lines/255.
    frost[distance==0]=.84
    write('ice.webp',255*frost,87)

if __name__=='__main__':sky();surfaces();ground_maps();lake_ice()
