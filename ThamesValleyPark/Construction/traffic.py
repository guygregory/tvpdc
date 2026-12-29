"""Parked cars in the forecourts and rear parking areas."""
from campus import *
from collections import Counter
P=Pack('vehicles','14 | Cars')
R=random.Random(825)

def car(style,paint):
    # The three silhouettes share wheels and a common +X forward convention.
    name=['Saloon','Estate','Hatch'][style]+'-%02d'%paint
    d=P.part('Fleet / '+name,prototype=name)
    m='Vehicle %d'%paint
    W=[.884,.919,.853][style]
    L=[2.228,2.296,2.025][style]
    r=[.327,.349,.313][style]
    waist=[.887,.944,.86][style]
    roof=[1.45,1.61,1.454][style]
    def section(x,w,h,l):
        return [(x,y,z) for y,z in [(-w*.67,l),(w*.67,l),(w*.92,l+.055),(w,l+.228),(w,h-.128),
                (w*.955,h-.049),(w*.814,h-.005),(w*.52,h+.026),(-w*.52,h+.026),(-w*.814,h-.005),
                (-w*.955,h-.049),(-w,h-.128),(-w,l+.228),(-w*.92,l+.055)]]
    body=[]
    for x,w,h in [(-1,.769,-.084),(-.948,.953,.017),(-.782,1.,.031),(-.428,.993,.028),
                  (.052,.981,.016),(.452,.998,-.021),(.718,1.,-.073),(.92,.938,-.187),(.994,.811,-.282)]:
        body.append(section(x*L,w*W,waist+h,.168+(.032 if abs(x)>.75 else 0)))
    d.loft(m,body)
    d.block('Matte black',0,0,.203,L*1.87,W*1.766,.117)
    def glass_section(x,width,z):
        h=z-waist
        q=width*W
        return [(x*L,y,u) for y,u in [(-q,waist-.052),(q,waist-.052),(q,z-h*.814),(q-.056,z-h*.41),
                        (q-.154,z-.043),(q-.302,z-.01),(0,z+.028),(-q+.302,z-.01),(-q+.154,z-.043),
                        (-q+.056,z-h*.41),(-q,z-h*.814)]]
    rear=[-.753,-.949,-.933][style]
    crest=[-.436,-.717,-.691][style]
    upright=crest+.14
    cabin=[(rear,.889,waist+.12),(crest,.934,roof-.045),(upright,.945,roof-.01),(-.129,.94,roof),(.154,.919,roof-.04),(.536,.912,waist+.045)]
    d.loft('Windscreen',[glass_section(*q) for q in cabin])
    for i in range(1,4):
        a,b=cabin[i:i+2]
        def rib(p):
            x,w,z=p
            return [(x*L,y,z+k) for y,k in [(-W*w+.123,-.045),(-.506,.015),(0,.045),(.506,.015),(W*w-.123,-.045)]]
        a0=rib(a);b0=rib(b)
        d.mesh(a0+b0,[(k,k+5,k+6,k+1) for k in range(4)],m)
    for k in [-1,1]:
        w=W*k
        ends=(-L*.785,L*.76)
        d.bar('Rubber',(ends[0],w*.992,.256),(ends[1],w*.992,.256),.066,.071)
        d.bar('Zinc',(rear*L,w*.944,waist+.019),(.506*L,w*.944,waist+.019),.023)
        for x,b,q,z,mat,size in [(rear,crest,.802,roof-.062,m,.151),(crest,upright,.807,roof-.02,m,.093),
                               (-.099,-.11,.824,roof-.029,'Rubber',.091),(.551,.146,.805,roof-.083,m,.073)]:
            d.bar(mat,(x*L,w*.936,waist-.016),(b*L,w*q,z),size,.083)
        for x in (-.405,.023):
            X=x*L
            d.block('Steel',X,w*.998,waist-.122,.156,.033,.036)
            d.bar('Joint',(X-.146,w*.999,.386),(X-.14,w*.993,waist-.098),.011)
        d.bar(m,(.873,w*.896,waist+.037),(.844,w*1.112,waist+.086),.062,.054)
        d.ellip(m,.83,w*1.104,waist+.094,.119,.154,.071,7,4)
        d.block('Windscreen',.763,w*1.112,waist+.085,.038,.209,.081)
        # Segmented headlamp and wraparound taillight.
        d.bar('Headlight',(L-.009,w*.489,.613),(L-.183,w*.902,.716),.083,.108)
        d.bar('Indicator',(L-.18,w*.891,.696),(L-.257,w*.928,.719),.045,.065)
        d.bar('Brake',(-L-.017,w*.438,waist-.217),(-L+.178,w*.923,waist-.151),.082,.158)
        d.bar('Brake',(-L+.181,w*.925,waist-.145),(-L+.28,w*.968,waist-.152),.061,.118)
        if style==1:
            d.bar('Slate',(crest*L,w*.641,roof+.018),(.081*L,w*.641,roof+.086),.056,.044)
    for s in [-1,1]:
        x=s*L
        d.block('Rubber',x-s*.033,0,.293,.086,1.361,.113)
        d.block('Matte black',x,0,.46,.059,.758,.151)
        d.block('White paint' if s==1 else 'Licence plate',x+s*.044,0,.448,.041,.522,.117)
        for j in range(7):
            d.block('Graphite',x+s*.067,-.197+j*.065+(.022 if j>3 else 0),.45,.014,.032,.063)
    for z in [.553,.596,.639]:
        d.block('Graphite',L+.008,0,z,.043,.688,.027)
    d.block('Steel',L+.024,0,.626,.031,.115,.068)
    for X in (-L*.637,L*.616):
        for side in (-1,1):
            y0=side*(W-.09);y1=y0+.167*side
            def tire(material,ra,a,b,n):
                d.beam(material,(X,y0+side*a,r),(X,y0+side*b,r),ra,n)
            tire('Rubber',r*1.038,-.119,.119,14)
            tire('Matte black',r*.966,.109,.145,14)
            tire('Mullion',r*.762,.144,.151,14)
            tire('Joint',r*.652,.148,.154,14)
            tire('Steel',r*.246,.152,.166,9)
            for i in range(5):
                a=tau*i/5+.181
                d.bar('Zinc',(X,y1,r),(X+r*.681*cos(a),y1,r+r*.681*sin(a)),.026,.058)
            # Wheel arch lip and dark opening.
            for j in range(8):
                a=pi*j/8;b=pi*(j+1)/8
                h=r*1.108
                d.bar('Rubber',(X+h*cos(a),W*side,r+h*sin(a)),(X+h*cos(b),W*side,r+h*sin(b)),.042,.054)
    return name
def parking():
    s=setting()
    # Building 5's rear car park and the neighbouring lot are usually empty.
    # Rear bays use the one-based position of the mapped car park in REAR.
    empty_rear={REAR.index(i)+1 for i in (256100405,905915231)}
    palette=[(0,i) for i in (0,3,4,5,6,7)]+[(1,i) for i in (7,1,8,10,3)]+[(2,i) for i in (3,4,7,9,6,11)]
    keys=[car(*args) for args in palette]
    c=Counter();taken=[]
    for b in s['bays']:
        # Occupancy is illustrative. No real registrations are reproduced.
        chance={1:.395,2:.174,3:.094,4:.29,5:.38}.get(b.office,.313)
        if b.zone:chance*=.77
        if b.access:chance=.08
        if R.random()>chance:continue
        x,y,angle=b.x,b.y,b.angle
        angle+=R.uniform(-.032,.032)+R.choice((0,0,0,pi))
        if any(hypot(x-X,y-Y)<2.303 for X,Y in taken):continue
        if any(lang.distance(Point(x,y))<1.017+w*.5 for lang,w,h in s['hedges']):continue
        key=R.choice(keys+[keys[0],keys[4],keys[9],keys[2]])
        z=surface(x,y)
        pitch,roll=grade(x,y,angle,1.19)
        if abs(pitch)>.129 or abs(roll)>.129:continue
        # Wheels rest on local grade, including crossfall towards the drain.
        ht=[surface(*Frame(x,y,0,angle).xy(dx,dy)) for dx in (-1.351,1.351) for dy in (-.793,.793)]
        if np.ptp(ht)>.42:continue
        z=np.mean(ht)
        # Finish the seeded draws before filtering so other cars stay put.
        scale=R.uniform(.953,1.014)
        if b.zone and b.office in empty_rear:continue
        group='Rear parking' if b.zone else 'Front courts'
        P.instance(key,(x,y,z+.004),angle,scale,group,pitch,roll)
        taken.append((x,y));c[b.office]+=1
    print('Parking',sum(c.values()),c,flush=True)
    P.save()

if __name__=='__main__':
    parking()
