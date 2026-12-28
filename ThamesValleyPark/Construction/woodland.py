"""Project each of the eight native tree varieties for use beyond the foreground.

All masks reuse the actual Geometry Nodes prototypes, including the forked
winter branches. Each 13 m square is centred 5.5 m above the ground. Packing
summer and leaf-off coverage separately lets the viewer follow the seasons.
"""
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'docs'/'assets'
SRC=HERE/'.work'/'export'
N=640
SIZE=256

def raster(index,texture):
    geo=np.load(SRC/('canopy-%02d.npz'%index))
    p=geo['p']
    uv=geo['uv']
    x=(.5+p[:,:,0]/13.)*N
    y=(.5-(p[:,:,2]-5.5)/13.)*N
    z=-p[:,:,1]
    depth=np.full((N,N),-10,np.float32)
    bare=np.zeros((N,N),np.uint8)
    trunk=np.zeros_like(bare)
    tone=np.zeros_like(depth)
    for k in np.argsort(z.mean(1)):
        a,b,c=x[k];u,v,w=y[k]
        det=(b-a)*(w-u)-(c-a)*(v-u)
        if abs(det)<.012:continue
        x0,x1=max(0,int(np.ceil(min(a,b,c)))),min(N,int(max(a,b,c))+1)
        y0,y1=max(0,int(np.ceil(min(u,v,w)))),min(N,int(max(u,v,w))+1)
        if x0>=x1 or y0>=y1:continue
        i,j=np.ogrid[y0:y1,x0:x1]
        A=((j-a)*(w-u)-(i-u)*(c-a))/det
        B=((b-a)*(i-u)-(j-a)*(v-u))/det
        ii,jj=np.nonzero((A>=0)&(B>=0)&(A+B<=1))
        if not ii.size:continue
        xyz=np.column_stack((1-A[ii,jj]-B[ii,jj],A[ii,jj],B[ii,jj])).astype('f')
        ii+=y0;jj+=x0
        dv=xyz@z[k]
        front=dv>depth[ii,jj]
        if not uv[k].any():
            bare[ii,jj]=255
            trunk[ii,jj]=255
            g=74
        else:
            loc=np.int32(xyz@uv[k]*len(texture)).clip(0,len(texture)-1)
            sample=texture[-1-loc[:,1],loc[:,0]]
            g=sample[:,0]
            twig=sample[:,1]>35
            bare[ii[twig],jj[twig]]=255
            front&=sample[:,3]>=65
            g=g[front]
        depth[ii[front],jj[front]]=dv[front]
        tone[ii[front],jj[front]]=g
    # Draw ridge highlights from the projected depth. Mip levels retain
    # structure even at a distance of a kilometre.
    summer=(depth>-9).astype('f')
    def blur(a,r):return cv2.GaussianBlur(a,(0,0),r)
    v=depth*summer
    field=blur(v,7.)/np.maximum(.01,blur(summer,7.))
    shade=1.17-.676*np.linspace(0,1,N,dtype='f')[:,None]+.081*v
    shade+=.182*(v-field)+.091*(v-np.roll(field,12,axis=0))
    lum=np.clip((.46+.46*tone/255.)*shade,.18,1.)
    # Premultiplication here avoids pale contours around the winter stems.
    def reduce(a):return cv2.resize(a,(SIZE,SIZE),interpolation=cv2.INTER_AREA)
    raw=reduce(np.dstack([summer, bare/255.,lum*summer]))
    return np.uint8(255.*np.clip(raw,0.,1.)+.5)

if __name__=='__main__':
    cv2.setNumThreads(1)
    texture=np.array(Image.open(OUT/'leaf.webp'))
    trees=[raster(i,texture) for i in range(8)]
    atlas=np.vstack([np.hstack(trees[i:i+4]) for i in (0,4)])
    Image.fromarray(atlas).save(OUT/'woodland.webp',lossless=True,method=5)
    print('Tree library',atlas.shape,(OUT/'woodland.webp').stat().st_size)
