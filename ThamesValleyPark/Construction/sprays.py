"""Bake original leafy twig clusters into an alpha texture for the tree library.
Each quarter is a separate spray. UVs run from the stalk upwards. Individual
leaves have a tip, midrib, two planes and seeded variations in orientation.
"""
from PIL import Image,ImageDraw
from math import cos,sin,pi,sqrt
import numpy as np
import random
from pathlib import Path

def cluster(index,r,px):
    scale=2*px
    img=Image.new('RGBA',(scale,scale),(0,0,0,0))
    draw=ImageDraw.Draw(img)
    leaves=[]
    def point(x,y):return (int((x*.833+.0835)*scale+.5),int((.985-y*.931)*scale+.5))
    def offset(o,a,b,theta):
        return o[0]+a*cos(theta)-b*sin(theta),o[1]+a*sin(theta)+b*cos(theta)
    def branch(o,u,angle,l,w):
        xy=[o]
        for j in range(4):
            angle+=r.uniform(-.23,.23)
            x,y=offset(xy[-1],l/4,0,angle)
            if ((x-.5)/.485)**2+((y-.465)/.499)**2>1.0:break
            if u<=1:
                for sign in (-1,1):
                    a=angle+r.uniform(.26,1.52)*sign
                    z=offset((x,y),r.uniform(.006,.023),0,a)
                    leaves.append((r.random(),z,a))
            if u>0 and j>=int(u==3):
                theta=angle+(-1)**j*r.uniform(.46,1.04)
                branch((x,y),u-1,theta,l*r.uniform(.41,.76),w*.56)
            xy.append((x,y))
        draw.line([point(*q) for q in xy],(131,111,83,255),max(1,int(scale*w)))
        if u<3:
            for i in (-1,0,1):leaves.append((r.random(),xy[-1],angle+.62*i))
    for i in range(3):
        branch((.5,.023),2,pi/2+(i-1)*(.436+.034*index)+r.uniform(-.22,.22),r.uniform(.55,.90)*(1-.118*abs(i-1)),.005)
    for i in range(2):
        branch((.5,.045),1,pi/2+(-1)**i*1.04,.448,.003)
    # Winter is the same branching structure, with all blades removed.
    # Keep the fine wood visible through the higher texture mips.
    skeleton=img.getchannel('A').resize((px,px),Image.Resampling.LANCZOS)
    for z,o,a in sorted(leaves):
        if r.random()<.526:continue
        # Vary leaf size and foreshortening. Build two halves with a crease.
        l=r.uniform(.041,.082)*(1.16 if index==2 else .93)
        w=l*r.uniform(.127,.36)
        if index==3:w*=.65
        w*=r.uniform(.54,1.34)
        tip=r.uniform(-.63,.63)*w
        A=point(*o);B=point(*offset(o,l,tip,a));C=point(*offset(o,.497*l,-tip*.35,a))
        lum=r.uniform(.71,1.17)*(.82+.33*z)
        grey=177*lum
        for side in (-1,1):
            b=[point(*offset(o,t*l,side*w*sin(pi*t)**.73-tip*.37,a)) for t in [.045,.16,.32,.47,.6,.73,.85,.95]]
            k=int(max(44,min(247,grey*(1+side*.108))))
            draw.polygon([A,*b,B,C],(k,min(255,int(k*r.uniform(.97,1.066))),int(k*.88),255))
        if z>.36:draw.line([A,C,B],(184,181,159,255),max(1,scale//650))
    return img.resize((px,px),Image.Resampling.LANCZOS),skeleton
def hedge_map():
    # A tiling texture of leaflets beneath the loose shoots of clipped hedges.
    n=1024
    rng=random.Random(841)
    pic=Image.new('RGB',(n,n),(72,88,71))
    d=ImageDraw.Draw(pic)
    for j in range(15200):
        x,y=rng.uniform(0,n),rng.uniform(0,n)
        a=rng.uniform(-pi,pi)
        l=rng.uniform(5,28)
        w=l*rng.uniform(.241,.58)
        k=rng.uniform(81,219)
        for dx in (-n,0,n):
            for dy in (-n,0,n):
                if x+dx<-43 or x+dx>n+42 or y+dy<-43 or y+dy>n+43:continue
                for sign in (-1,1):
                    points=[]
                    for u in np.linspace(0,pi,8):
                        b=cos(u)*l;c=sign*sin(u)*w
                        points.append((x+dx+b*cos(a)-c*sin(a),y+dy+b*sin(a)+c*cos(a)))
                    m=int(k+sign*16)
                    d.polygon(points,(m,m,max(0,m-21)))
    pic.save(Path(__file__).resolve().parent.parent/'Assets'/'Surfaces'/'hedge.jpg',quality=94)

def bake(size=1536):
    rng=random.Random(4192)
    out=Image.new('RGBA',(size,size))
    wood=Image.new('L',(size,size))
    for j in range(4):
        im,branch=cluster(j,rng,size//2)
        wood.paste(branch,(j%2*size//2,j//2*size//2))

        out.paste(im,(j%2*size//2,j//2*size//2))
    wood.save(Path(__file__).resolve().parent.parent/'Assets'/'Surfaces'/'twigs.png',optimize=True)
    out.save(Path(__file__).resolve().parent.parent/'Assets'/'Surfaces'/'canopy.png',optimize=True)
if __name__=='__main__':bake();hedge_map()
