"""Bake numerical AO, lamp and vehicle contact fields for each layout.

These are data textures (linear RGB). Rebuild them from the packed meshes,
clearance polygons and placements without old building or parked-car shadows.
"""
from math import sin,cos
import cv2
import numpy as np
from sitegrid import APPROACH_LIGHTS,foot,features
from campus import CONTEXT_EXCLUSIONS
from kit import codes

N=1024
RES=N/600.

def pixel(x,y):
    return round((x+300.)*RES),round((300.-y)*RES)

def fill(field,ring,strength):
    p=np.int32([pixel(*q) for q in ring])
    cv2.fillPoly(field,[p],strength)

def blur(field,m):
    return cv2.GaussianBlur(field,(0,0),RES*m)

def glow(field,x,y,angle,high):
    radius=11.53 if high else 5.74
    x+=2.7*high*cos(angle);y+=2.7*high*sin(angle)
    cx,cy=pixel(x,y)
    r=int(1.41*radius*RES)
    x0,y0=max(0,cx-r),max(0,cy-r)
    x1,y1=min(N,cx+r+1),min(N,cy+r+1)
    if x0>=x1 or y0>=y1:return
    j,i=np.mgrid[y0:y1,x0:x1]
    u=((i-cx)*cos(angle)-(j-cy)*sin(angle))/(RES*radius)
    v=((i-cx)*sin(angle)+(j-cy)*cos(angle))/(RES*radius)
    d=u*u*(1.38 if high else 1.)+v*v
    field[y0:y1,x0:x1]+=np.maximum(0,1.-d*.61)**2/(1.+d*5.72)*(.97 if high else .71)

def luminaires(source,mode):
    """Recover the centre of each downward lamp face from the saved scene.

    Type 2 stores the emitter directly. The retained street furniture
    types (0 and 1) store the base of the existing column.
    """
    data=np.load(source/('dc-site-'+mode+'.npz'))
    faces=data['p'][data['m']==codes['DC warm lamp']]
    heads=faces.reshape(-1,6,3)
    assert len(heads)=={'kv33':54,'kv132':59,'parameters':0}[mode]
    assert np.all(np.ptp(heads,axis=1)[:,:2]<.63)
    return [(x,y,z,0.,2) for x,y,z in heads.mean(axis=1)]

def fields(mode,study,poses,source):
    solid,green,cars,lights=np.zeros((4,N,N),np.float32)
    for i in (4,5):fill(solid,foot[i].exterior.coords,.96)
    for c,i,_,xy,_ in features():
        if c=='house' and i not in CONTEXT_EXCLUSIONS and xy and max(map(abs,xy[0]))<395:
            fill(solid,xy,.85)
    for zone in study['obstacles'][mode]:
        fill(solid,zone['xy'],.51 if zone['id']=='sub' and mode!='parameters' else .96)
    for x,y,a in APPROACH_LIGHTS:glow(lights,x,y,a,1)
    for x,y,_,a,_ in luminaires(source,mode):glow(lights,x,y,a,0)
    # Shared parking and planting cast the same contact shadows in both
    # illustrations. The envelope scene only has retained surroundings.
    layers=('dc:proposed:','dc:'+mode+':')
    if mode!='parameters':layers+=('dc:illustration:',)
    for name in poses.files:
        if not name.startswith(layers):continue
        key=name.split(':')[-1]
        for x,y,_,_,_,a,sx,sy,sz in poses[name]:
            if key.startswith('street'):
                glow(lights,x,y,a,int(key.endswith('column')))
            elif key.startswith(('Hatch','Saloon','Estate')):
                fill(cars,[(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
                     for u,v in [(-2.,-.92),(2.,-.92),(2.,.92),(-2.,.92)]],.77)
            elif key.startswith(('canopy','hedge','thicket')):
                canopy=key.startswith('canopy')
                r=max(1,round(RES*sx*(3.52 if canopy else .71)))
                cv2.circle(green,pixel(x,y),r,.39 if canopy else .59,-1)
    occlusion=1.-.44*blur(solid,4.19)-.36*blur(solid,1.02)-.2*blur(solid,.325)
    occlusion-=.71*blur(green,.64)+.49*blur(green,1.38)
    park=1.-.783*blur(cars,.24)-.217*blur(cars,1.24)
    return np.dstack((park,lights,np.maximum(.08,occlusion)))

def build_contacts(out,source,study,poses):
    cv2.setNumThreads(2)
    for mode in study['obstacles']:
        values=fields(mode,study,poses,source)
        path=out/('grounds-'+mode+'.webp')
        assert cv2.imwrite(str(path),np.uint8(np.clip(values*255,0,255)),[cv2.IMWRITE_WEBP_QUALITY,101])
        print(path.name,path.stat().st_size,'bytes',flush=True)
