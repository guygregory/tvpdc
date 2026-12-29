"""Cut ribbon glazing into its wall for the browser's depth buffer.

The campus master positions each pane 39 mm off a complete wall. At the
far side of the lake they can occupy the same depth value. Replace only
matching pairs from city.office with an edge-to-edge elevation. Retain
the original UV-free materials, triangle winding and baked exposure.
"""
from collections import defaultdict

import numpy as np
from scipy.spatial import cKDTree

from kit import codes

GLASS=('Town glass','Office strip')
WALL=('Terracotta','Town 7',*(f'Pearl {n}' for n in range(8)))


def upright_quads(p,m):
    """Locate the source quads by their two consecutive loop triangles."""
    candidates=np.isin(m,[codes[name] for name in GLASS+WALL])
    i=np.flatnonzero(candidates[:-1] & (m[1:]==m[:-1]))
    a,b=p[i],p[i+1]
    same=((a[:,0,2]==a[:,1,2]) & (a[:,1,:2]==a[:,2,:2]).all(1) &
          (a[:,2,2]>a[:,1,2]) & (a[:,0]==b[:,0]).all(1) &
          (a[:,2]==b[:,1]).all(1) & (a[:,0,:2]==b[:,2,:2]).all(1))
    ids=i[same]
    glass=np.isin(m[ids],[codes[name] for name in GLASS])
    return ids[~glass],ids[glass]


def ribbon_windows(key,p,m,detail,ao):
    walls,panes=upright_quads(p,m)
    a,b=p[walls,:2,:2].transpose(1,0,2)
    along=b-a
    along/=np.linalg.norm(along,axis=1)[:,None]
    shift=along[:,::-1]*[.039,-.039]
    inset=.104*along
    edges=np.column_stack([a+inset+shift,b-inset+shift])
    distance,match=cKDTree(edges).query(p[panes,:2,:2].reshape(-1,4))
    # The remote station enclosure and a few civic buildings have glass
    # as a wall material in their own right. Leave them intact.
    storeys=defaultdict(list)
    for pane,k in zip(panes[distance<.005],match[distance<.005]):
        wall=walls[k]
        if p[wall,0,2]<p[pane,0,2]<p[pane,2,2]<p[wall,2,2]:
            storeys[k].append(pane)
    total=sum(len(group) for group in storeys.values())
    if key=='neighbours':
        assert total==len(panes), (total,len(panes))
    print(key,'glazed bands inset',total,flush=True)
    added=[]
    sources=[]
    keep=np.ones(len(p),bool)
    def panel(left,right,lo,hi,source):
        assert hi>lo
        a0,b0,a1,b1=(*left,lo),(*right,lo),(*left,hi),(*right,hi)
        added.extend(((a0,b0,b1),(a0,b1,a1)))
        sources.extend((source,source+1))
        keep[source:source+2]=False
    for k,group in storeys.items():
        wall=walls[k]
        left,right=a[k]+inset[k],b[k]-inset[k]
        lo,top=p[wall,0,2],p[wall,2,2]
        panel(a[k],left,lo,top,wall)
        panel(right,b[k],lo,top,wall)
        for pane in sorted(group,key=lambda i:p[i,0,2]):
            bottom,head=p[pane,0,2],p[pane,2,2]
            panel(left,right,lo,bottom,wall)
            panel(left,right,bottom,head,pane)
            lo=head
        panel(left,right,lo,top,wall)
    xyz=np.concatenate([p[keep],np.asarray(added,dtype=p.dtype)])
    indices=np.concatenate([np.flatnonzero(keep),sources])
    return xyz,m[indices],detail[indices],None if ao is None else ao[indices]
