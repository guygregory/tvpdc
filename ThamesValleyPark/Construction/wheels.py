"""Bake the two steering angles and four rolling distances in survey metres.

All car origins follow the approved centre paths. +X points forward, +Y left.
Both Blender and the web sampler use these exact 20 Hz wheel tracks.
"""
from math import atan2,cos,sin,tau
import numpy as np

REAR=-2.228*.637
FRONT=2.228*.616
TRACK=.794
RADIUS=.327
HUBS=[(x,y,RADIUS) for x in (REAR,FRONT) for y in (-TRACK,TRACK)]
BODY='Road body'
WHEEL='Road wheel'

def rolling_path(data):
    """Return one closed lap including its final key for subframe interpolation."""
    n=len(data)
    path=np.zeros((n+1,16))
    path[:n,:data.shape[1]]=data
    path[n]=path[0]
    step=np.diff(path[:,:2],axis=0)
    moving=np.linalg.norm(step,axis=1)>1.e-8
    # Solve heading so the rear axle travels along its own forward direction.
    # The lateral centre displacement in the mid-step frame is twice the
    # rear offset times sin(half the turn). Settle through one lap first.
    yaw=data[0,5]
    for lap in range(2):
        path[0,5]=yaw
        for j,(dx,dy) in enumerate(step):
            c,s=cos(yaw),sin(yaw)
            yaw+=2*atan2(dy*c-dx*s,dx*c+dy*s-2*REAR)
            path[j+1,5]=yaw
    path[:,5]-=round((path[0,5]-data[0,5])/tau)*tau
    assert abs(np.sin((path[-1,5]-path[0,5])*.5))<1.e-8

    roll,pitch,yaw=path[:,3:6].T
    cr,cp,cy=np.cos([roll,pitch,yaw])
    sr,sp,sy=np.sin([roll,pitch,yaw])
    forward=np.stack([cp*cy,cp*sy,-sp],axis=1)
    left=np.stack([sr*sp*cy-cr*sy,sr*sp*sy+cr*cy,sr*cp],axis=1)
    up=np.cross(forward,left)
    for k,(x,y,z) in enumerate(HUBS):
        hub=path[:,:3]+x*forward+y*left+z*up
        delta=np.diff(hub,axis=0)
        # Ignore the tiny residual smoothing of the terrain at a full stop.
        distance=np.where(moving,np.linalg.norm(delta,axis=1),0.)
        travel=np.r_[0.,np.cumsum(distance)]
        # Effective rolling radius compensates for tyre compression. Choose
        # the nearest complete turn so the pair can exchange places on a cut.
        turns=round(travel[-1]/(tau*RADIUS))
        radius=travel[-1]/(turns*tau)
        assert abs(radius-RADIUS)<.0007
        path[:,10+k]=travel/radius
        assert np.diff(path[:,10+k]).max()<np.pi
        if x==FRONT:
            # Each front contact patch follows its own tangent. The inside
            # wheel steers further than the outside one on the same bend.
            turn=2*np.sin(.5*np.diff(yaw))
            mid=(yaw[1:]+yaw[:-1])*.5
            dx=step[:,0]*np.cos(mid)+step[:,1]*np.sin(mid)-y*turn
            steer=np.arctan2((FRONT-REAR)*turn,dx)
            samples=np.flatnonzero(moving)
            path[:,12+k]=np.interp(np.arange(n+1),samples+.5,steer[moving],period=n)
    return path
