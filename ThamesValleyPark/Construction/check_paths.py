"""Check camera clearance at every film frame before the final render."""
import numpy as np
from views import PRESETS,CUTS,shot
from campus import WORK,SIGN_BEND,foot,setting,surface,Point,water
import json
def verify():
    forest=np.load(WORK/'site'/'forest.npy')
    tree=forest[np.linalg.norm(forest[:,:2],axis=1)<360.]
    lights=np.array(json.loads((WORK/'site'/'lights.json').read_text()))
    bulbs=lights[:,:3].copy()
    bulbs[:,2]+=np.where(lights[:,4]>0,6.79,3.89)
    cars=np.array([(b.x,b.y,surface(b.x,b.y)+1.72) for b in setting()['bays']])
    def margin(eye,target,limit=1.):
        a,b=np.array(eye),np.array(target)
        d=b-a
        small=tree[:,3]*.39
        centre=tree[:,:3].copy();centre[:,2]+=.64*tree[:,3]
        t=np.clip(((centre-a)*d).sum(1)/np.dot(d,d),0.,limit)
        near=a+t[:,None]*d
        diff=near-centre
        diff[:,2]*=tree[:,4]/small
        canopy=np.min(np.linalg.norm(diff,axis=1)-tree[:,4]*1.23)
        r=bulbs if limit==0. else np.concatenate((bulbs,cars))
        t=np.clip(((r-a)*d).sum(1)/np.dot(d,d),0.,limit)
        near=a+t[:,None]*d
        diff=near-r
        diff[:,2]=np.maximum(diff[:,2],0.)
        obstacles=np.linalg.norm(diff,axis=1)-np.where(np.arange(len(r))<len(bulbs),.37,1.6)
        return canopy,np.min(obstacles)
    def measure(view):
        eye,target,_=view
        x,y,z=eye
        envelope=min(max(g.distance(Point(x,y)),z-20.) for g in foot.values())
        return (z-surface(x,y),envelope,*margin(eye,target,0.),*margin(eye,target,.97))
    print('                    ground   shell   trees   posts   sight line')
    values=[]
    for cut in CUTS:
        checks=np.array([measure(shot(cut,t/120)) for t in range(121)])
        print(f'{cut[2]:>18}',np.round(checks.min(axis=0),1))
        values.extend(checks)
    for n,c,v in PRESETS:
        checks=measure(v)
        print(f'{n:>18}',np.round(checks,1));values.append(checks)
    assert np.array(values)[:,:4].min()>.25
    assert all(c[1]==n[0] for c,n in zip(CUTS,CUTS[1:]))
    shots={c[2]:c for c in CUTS}
    assert shots['Five buildings'][3]==shots['The lake'][-1]
    assert CUTS[0][2]=='Entrance' and 'HERE' not in shots
    rise=[eye[2] for eye,_,_ in CUTS[0][3:]]
    assert rise[0]<rise[1]<rise[2]
    # The kerb and double yellow lines are seen almost edge-on at first.
    bend=setting()['kerbs'].intersection(SIGN_BEND)
    dx,dy=np.diff(np.array(bend.coords),axis=0).T
    turns=np.diff(np.unwrap(np.arctan2(dy,dx)))
    assert np.max(np.abs(np.degrees(turns)))<1.,'Sharp corner below the entrance sign'
    lake=water(146466751).buffer(-.95)
    for t in np.linspace(0.,1.,121):
        at,aim,lens=shot(shots['On the water'],t)
        assert lake.contains(Point(*at[:2])),at
    print('Camera positions clear, entrance rise and aerial join verified')
if __name__=='__main__':verify()
