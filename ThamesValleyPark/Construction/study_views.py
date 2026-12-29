"""Shared Z-up bookmarks and quadratic real-time tour paths (36 mm gate)."""
from math import cos, radians, sin

ANGLE=28.888
ANGLE_RAD=radians(ANGLE)

def point(p):
    x,y,z=p
    c,s=cos(ANGLE_RAD),sin(ANGLE_RAD)
    return (round(x*c-y*s,4),round(x*s+y*c,4),z)

def pose(eye,target,lens):
    return point(eye),point(target),lens

OVERVIEW=pose((-84.,239.,85.),(-43.,-10.,1.),29.5)
OBLIQUE=pose((-121.,161.,72.),(-41.,-53.,6.),27.)
FRONT=pose((-85.,63.,26.),(-38.,-30.,12.),27.8)
CORNER=pose((-115.,2.,3.45),(-82.,-28.,10.),24.5)
COOLING=pose((32.,-17.,74.),(-41.,-67.,22.),22.5)
POWER=pose((171.,-115.,67.),(50.,-74.,9.),24.2)
BACK=pose((-122.,-253.,69.),(-44.,-128.,11.),23.9)
SITE=pose((-44.,-72.,352.),(-44.,-86.,2.),22.)
GLANCE=pose((-39.,-8.,2.1),(-50.,-20.,4.8),23.5)
BOOKMARKS=[
    ('Overview','The site across the lake',OVERVIEW),
    ('Frontage','The lake-facing offices and roof screen',FRONT),
    ('Corner','The curved office corner and loading area',CORNER),
    ('Entrance','Under the office canopy',GLANCE),
    ('Cooling','The roof and its plant area',COOLING),
    ('Power','Substation and eastern access',POWER),
    ('Generators','The rear service yard and flues',BACK),
    ('Site plan','The development from above',SITE),
    ('Approach','Main approach and service doors',OBLIQUE)
]
# Six passes share a 45-second clock with the existing visit.
TRAVEL=[
    ('Across the lake',OVERVIEW,pose((-101,210,78),(-42,-23,3),28.),
     OBLIQUE),
    ('Lake frontage',pose((-25,56,23),(-33,-22,12),29.),
     pose((-58,50,21),(-44,-25,12),28.),pose((-84,43,18),(-52,-27,12),27.)),
    ('Office corner',pose((-113,17,14),(-73,-24,11),29.),CORNER,
     pose((-99,6,7.5),(-67,-19,10),25.)),
    ('Rooftop plant',pose((-107,-4,69),(-52,-67,19),23.5),
     pose((-43,3,83),(-43,-65,20),23.),COOLING),
    ('Service yard',pose((57,-220,66),(-18,-125,12),24.),
     pose((26,-228,61),(-43,-132,12),24.),pose((-15,-235,56),(-54,-131,13),23.5)),
    ('The whole site',pose((129,83,95),(-13,-60,9),26.),
     pose((58,137,95),(-18,-51,7),26.),pose((-23,161,99),(-34,-46,7),26.))
]
TOUR=[(i*7.5,(i+1)*7.5,*cut) for i,cut in enumerate(TRAVEL)]
