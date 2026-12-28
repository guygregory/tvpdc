"""Assign the fleet after occupancy has been set, including the neighbouring decks."""
from math import dist
from random import Random
from palette import finishes

STYLES=('Saloon-', 'Estate-', 'Hatch-')

def vary_parking(packs,prototypes):
    """Change only the linked meshes. Keep the bays, wheel heights and orientations."""
    choices=sorted(k for k in prototypes if k.startswith(STYLES))
    def colour(key):
        index=int(key.split('-')[1])
        return bytes.fromhex(finishes[f'Vehicle {index}']['color'])
    rgb={key:colour(key) for key in choices}
    body={key:key.split('-')[0] for key in choices}
    bays=[]
    for pack in packs:
        other=[]
        for entry in pack['instances']:
            key=entry['key']
            if not key.startswith(STYLES):
                other.append(entry)
                continue
            for pose in entry['poses']:
                bays.append((tuple(round(v,3) for v in pose[:2]),key,pose,entry['group'],pack))
        pack['instances']=other

    # A 6 m radius also covers paired rows and bays either side of a vacant space.
    # Work from the densest clusters outwards, with a fixed tie-break for rebuilds.
    neighbours={p:[q for q,*_ in bays if p!=q and dist(p,q)<6] for p,*_ in bays}
    assert len(neighbours)==len(bays)
    placed={}
    rng=Random(524)
    groups={}
    for p,original,pose,section,pack in sorted(bays,key=lambda b:(-len(neighbours[b[0]]),b[0])):
        nearby=[placed[q] for q in neighbours[p] if q in placed]
        used={k for q,k in placed.items() if dist(p,q)<10.5}
        candidates=[k for k in choices if k not in used and
                    all(body[k]!=body[other] and dist(rgb[k],rgb[other])>=55 for other in nearby)]
        if not candidates:
            raise ValueError(f'No contrasting fleet variant for parking bay {p}')
        picked=original if original in candidates else rng.choice(candidates)
        placed[p]=picked
        label=(pack['tag'],section,picked)
        if label not in groups:
            entry=dict(key=picked,group=section,poses=[])
            pack['instances'].append(entry)
            groups[label]=entry
        groups[label]['poses'].append(pose)
    return placed
