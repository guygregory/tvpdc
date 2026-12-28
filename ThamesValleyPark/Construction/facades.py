"""The five envelopes. Dimensions are metres. Surveyed vertical datums are
kept separate from inferred repeat dimensions across the returns."""
from sitegrid import *
from lettering import sign,label

def handrail(d,a,b,height=1.02,spacing=1.45,mid=2,mat='Steel',size=.025,base=True):
    n=max(1,ceil(hypot(a[0]-b[0],a[1]-b[1])/spacing))
    if base:
        for i in range(n+1):
            p=pathmean(a,b,i/n)
            d.cyl(mat,*p,p[2]+height,size,8)
            d.cyl(mat,*p,p[2]+.045,size*1.82,8)
    for j in range(mid+1):
        q=(0,0,height-j*(height-.12)/(mid+1))
        d.beam(mat,add(a,q),add(b,q),size*(.57 if j else 1.17),8)
def sloped(d,m,x0,x1,y0,y1,z0,z1,th):
    d.loft(m,[[(x,y,z) for x,y,z in [(x,y0,z0-th),(x,y1,z1-th),(x,y1,z1),(x,y0,z0)]] for x in (x0,x1)])
def drip(d,a,b,z,h=.05):
    d.box('Zinc',a,-.053,z-h,b,.142,z)
def glasswall(d,trim,rng,x0,x1,y,z0,z1,cols,rows=1,mat=None,bar=.048,sill=True,night=None,opening=None,crown=None):
    # Single skins over dark liners avoid coincident transparent surfaces.
    # An optional central opening runs from the sill to the door head, between mullions.
    half,head=opening or (0,z0)
    levels=np.linspace(z0,z1,rows+1)
    if crown:
        # Keep the established lower transoms. Split the remaining height
        # 1:2 between the last regular row and the uninterrupted top lights.
        levels=levels[:-1]
        levels[-1]=levels[-2]+(crown(0)-levels[-2])/3
    for a,b in segments(x0,x1,cols,.01):
        for lower,upper in zip(levels,levels[1:]):
            c,e=lower+.004,upper-.004
            if opening and abs((a+b)/2)<half:
                c=max(c,head)
                if e<=c:continue
            d.front(mat or 'Vision %d'%rng.randrange(6),a,b,c,e,y)
        if crown:
            # The last pane in each bay terminates at the roof. Subdivision
            # follows the curve without adding any extra vertical joints.
            for x,X in segments(a,b,4):
                d.face(mat,(x,y,levels[-1]),(X,y,levels[-1]),(X,y,crown(X)),(x,y,crown(x)))
        if night and rng.random()<night:
            trim.top('Office lamp',a+.12,y+.26,b-.12,y+.5,z1-.27)
    for j,x in enumerate(np.linspace(x0,x1,cols+1)):
        base=head if opening and abs(x)<half-.001 else z0
        cap=crown(x) if crown else z1
        trim.block('Mullion',x,y+.021,(base+cap)/2,bar,.101,cap-base+.02)
    for z in levels:
        for a,b in ([(x0,-half),(half,x1)] if opening and z<head else [(x0,x1)]):
            trim.block('Mullion',(a+b)/2,y+.022,z,b-a,.10,bar)
    if sill:trim.box('Zinc',x0,y-.08,z0-.042,x1,y+.11,z0)
    return levels[-1]
def planted(d,rng,x,y,z,w=.65,h=.49):
    d.cyl('Graphite',x,y,z,z+h*.64,w*.32,9,w*.41)
    d.ellip('Hedge %d'%rng.randrange(9),x,y,z+h,w*.52,w*.48,h*.66,8,5)
    for j in range(9):
        a=rng.random()*tau
        d.ellip('Hedge %d'%rng.randrange(9),x+cos(a)*w*.32,y+sin(a)*w*.32,z+h*1.25,w*.19,w*.19,h*rng.uniform(.2,.5),5,3)
def cladding(d,rng,a,b,l,u,y=0,depth=.075,step=1.5,high=.67,gap=.019,mode=0):
    if b-a<=.03 or u-l<=.03:return
    # Silver cassettes sit on open shadow joints. Matte and reflective squares
    # in the refurbished elevations follow the distribution in the photographs.
    d.front('Joint',a,b,l,u,y+depth-.004)
    dx=max(1,round((b-a)/step));dz=max(1,round((u-l)/high))
    for i,(x,X) in enumerate(segments(a,b,dx,gap)):
        for j,(z,Z) in enumerate(segments(l,u,dz,gap)):
            hue='Pearl %d'%rng.randint(0,7)
            if mode and (z<8.25 or (mode==5 and z<12.1)):
                q=clamp((9-z)*.056+(rng.random()-.4)*.5)
                if rng.random()<q:
                    d.panel(hue,x,X,z,Z,y,depth)
                    for xa,xb in segments(x,X,max(1,round((X-x)*3.1)),.004):
                        for za,zb in segments(z,Z,2,.004):
                            if rng.random()<.58:
                                d.front('Tile %d'%rng.randint(0,7),xa,xb,za,zb,y-.005)
                    continue
            d.panel(hue,x,X,z,Z,y,depth)
def shadowfin(d,x0,x1,z):
    # Brise-soleil over an individual bay. Cantilevered aluminium blades.
    for x in [x0+.085,x1-.085]:
        d.bar('Mullion',(x,.06,z-.04),(x,-.98,z+.02),.065,.10)
        d.beam('Steel',(x,.03,z+.44),(x,-.84,z+.03),.018,6)
    for y in np.linspace(-.97,-.06,7):
        d.box('Fascia',x0,y-.05,z-.012-y*.06,x1,y+.045,z+.028-y*.06)
    d.box('Mullion',x0,-1.05,z-.015,x1,-1,z+.075)

def headquarters_sign(d,g,back):
    # The sign spans the recess between the two wings. The reference photo
    # shows a plate on each inward-facing return, clear of the glass behind it.
    z,h,depth=12.653,1.20,.165
    y=back-1.0
    lower,upper=z+.215*h,z+.53*h
    for side in (-1,1):
        # Seat each plate on the silver panel of the corresponding return.
        d.box('Zinc',side*(g-.096),y-.127,lower-.101,side*(g-.052),y+.127,upper+.101)
        for level in (lower,upper):
            for dy in (-.088,.088):
                d.beam('Steel',(side*(g-.096),y+dy,level),(side*(g-.113),y+dy,level),.015,6)
    # Two full-width metal box sections directly behind the logo and letters.
    # Their ends bear on the plates and there are no ties to the front glazing.
    for level in (lower,upper):
        d.box('Slate',-g+.096,y-.052,level-.033,g-.096,y+.052,level+.033)
    sign(d,0,y-.052-depth,z,h,depth)
    # A narrow tab behind the i carries its separate dot from the upper rail.
    d.block('Slate',(2.099-4.6898/2)*h,y-.037,(upper+z+.764*h)/2,.028,.03,z+.764*h-upper)

class Office:
    def __init__(self,i):
        self.i=i; self.f=buildings[i]
        self.p=Pack('office'+str(i),f'0{i} | Building {i}'+{1:' · Headquarters',4:' · NOW',5:' · HERE'}.get(i,''))
        self.r=random.Random(50503+i)
        self.floor=[0,4.05,8.1,12.15,15.41] if i<4 else [0,4.04,8.08,12.11,15.98]
        self.edge=self.floor[-1]
        self.x=[0,24.6,28.35,24.6,24.6,24.25][i]
        self.g=[0,5.4,6.15,5.4,5.4,5.65][i]
        self.depth=[0,41.65,56.7,49.8,40.2,48.5][i]
        self.back=[0,4.05,0,0,1.40,5.90][i]
        self.bays=7 if i==1 else 6
        # Width, springing, rise and profile of the glazed entrance roofs.
        self.lantern={1:(12.2,16.78,1.31,2),4:(12.6,16.61,1.32,1),5:(12.66,18.9,.41,2)}.get(i)
    def roofline(self,x):
        width,eave,rise,power=self.lantern
        return eave+rise*(1-(2*abs(x)/width)**power)
    def part(self,title,detail=0,frame=None,bev=0):
        return self.p.part(title,frame or self.f,detail,None,bev)
    def shell(self):
        i=self.i
        plan=Polygon(outline[i])
        d=self.part('Structure / Set-back and core')
        # Construction behind the outer glass represents visual depth only.
        for q in polys(plan.buffer(-1.2,join_style=2)):
            if i==1:
                # The revolving drum sits inside the façade. Clear the dark
                # interior backing behind the opening up to the first floor.
                void=Polygon([(-2.48,self.back),(2.48,self.back),(2.48,self.back+4.55),(-2.48,self.back+4.55)])
                d.polygon('Air',q.intersection(void),self.edge-.73,self.edge-.73-3.89)
                q=q.difference(void)
            d.polygon('Air',q,self.edge-.73,self.edge+2.3)
        d.polygon('Stone',plan.buffer(-.49,join_style=2),-.095,4.75)
        for k,z in enumerate(self.floor):
            p=plan.buffer((-.28,-.10,-.10,-.055,-.58)[k],join_style=2)
            d.polygon('Slate' if k in [0,4] else 'Soffit',p,z-.065,.22)
        d.polygon('Graphite',plan.buffer(-.09,join_style=2),self.edge-.40,.42)
    def facade(self,a,b,name,style=None,n=None):
        """Strip from an outer corner to a return, face on the right of a->b."""
        f=self.f.along(a,b)
        L=hypot(b[0]-a[0],b[1]-a[1]);i=self.i;rng=self.r
        style=style or ('link' if L<7 else 'wing')
        root=name+' / '
        def part(s,k=0):return self.part(root+s,k,frame=f)
        metal=part('Rainscreen')
        skin=part('Window glass')
        fine=part('Frames and flashings',1)
        inner=part('Reveals and blinds',1)
        fin=part('Sunbreaks and railing',1)
        struct=part('Upper floor and colonnade')
        top=self.edge
        if style=='stair':
            return self.stairwall(f,name,L)
        if style=='link':
            glasswall(skin,fine,rng,0,L,.014,.06,top-.39,max(1,round(L/1.45)),7,'Atrium',.066,False)
            for z in self.floor[1:4]:
                struct.box('Slate',.128,.114,z-.42,L-.128,.63,z+.1)
            return
        n=n or max(1,round((L+3.18)/7.5))
        if L<9:n=1
        # Column centres in the side elevations follow a typical 7.5 m pitch.
        pitch=min(7.5,L/max(n-.42,1))
        if n==1:pitch=L
        centres=[L/2+(j-(n-1)/2)*pitch for j in range(n)]
        cols=sorted(set([0.,*centres,L]))
        fy=.395 if i!=4 else .23
        # Continuous lintel shadow, inset shopfront and base.
        struct.box('Slate',0,fy+.12,-3.55,L,1.43,0)
        struct.box('Window liner',.123,.734,2.80,L-.123,.96,12.48)
        struct.box('Soffit',0,.012,2.738,L,.61,2.816)
        struct.box('Granite',0,fy-.035,-.19,L,.7,.095)
        for c,e in zip(cols,cols[1:]):
            if e-c<.18:continue
            glasswall(skin,fine,rng,c,e,fy,.09,2.796,max(1,round((e-c)/1.52)),1,bar=.072,night=.16)
            glasswall(skin,fine,rng,c,e,.70,12.58,top-.31,max(1,round((e-c)/1.5)),1,bar=.055,night=.13)
            fine.block('Mullion',(c+e)/2,fy-.019,2.06,e-c,.12,.038)
            fine.block('Mullion',(c+e)/2,.67,top-.93,e-c,.119,.048)
        for x in centres:
            struct.cyl('Zinc',x,.184,-.18,2.752,.265,14)
            fine.cyl('Steel',x,.184,.021,.172,.28,14)
            for z in [1.37,2.62]:
                fine.cyl('Graphite',x,.184,z,z+.018,.267,14)
            struct.cyl('Zinc',x,.12,12.46,top-.22,.197,14)
            fine.cyl('Slate',x,.12,top-.47,top-.38,.218,14)
            if i<=3:
                for z in (2.79,6.84,10.92):
                    fine.box('Joint',x-.269,-.013,z,x+.269,.027,z+.024)
                fine.box('Pearl 4',x-.248,-.052,2.77,x+.248,.026,12.61)
                for z in np.arange(2.75,12.59,1.344):
                    fine.box('Mullion',x-.251,-.058,z,x+.251,.015,z+.017)
            if i in (4,5):
                struct.box('Pearl 1',x-.324,.018,12.72,x+.324,.562,top-.32)
                fine.box('Joint',x-.328,.011,13.43,x+.328,.056,13.47)
        if i==5 and name.startswith('01'):
            for x in (.535,L/2,L-.535):
                cladding(metal,rng,x-.50,x+.50,.04,2.775,.021,.415,1.1,.67,mode=5)
            # Narrow external louvres carried on matching white outriggers.
            for x in (L*.25,L*.75):
                shadowfin(fin,x-3.55,x+3.55,2.788)
        # Recessed upper terrace or set-back upper storey. soffit and roof edge.
        struct.box('Soffit',-.055,-.844,top-.37,L+.055,1.11,top-.28)
        struct.box('Fascia',-.06,-.866,top-.313,L+.06,.92,top+.056)
        fine.box('Joint',0,-.882,top-.34,L,-.86,top-.286)
        for x in spread(0,L,1.54,False):
            fine.box('Slate',x-.007,-.879,top-.3,x+.007,-.844,top+.046)
            fine.box('Slate',x-.009,-.797,top-.379,x+.009,.69,top-.35)
        if i==4:
            handrail(fin,(.18,-.11,12.27),(L-.18,-.11,12.27),1,1.6,2,'Steel')
        if i==5:
            struct.box('Pearl 3',0,-.12,12.38,L,.6,13.02)
            fin.panel('Balustrade',0,L,13.02,13.39,.117,.018)
            fin.box('Steel',0,.081,13.376,L,.15,13.42)
        # Two repeated storeys, open-jointed silver cassettes with inset lights.
        wtop=10.92 if i<4 else (11.12 if i==4 else 10.70)
        wbot=4.14 if i<4 else (4.08 if i==4 else 4.88)
        hei=2.73 if i<4 else (2.75 if i==4 else 2.)
        # 5 has paired single lights straddling the structure on side walls
        # and four individually shaded openings in each principal wing.
        if i==5 and name.startswith('01'):
            windows=[]
            for k in range(4):
                c=(k+.5)*L/4
                windows.append((c-1.415,c+1.415,2))
        elif i==4 and name.startswith('01'):
            windows=[(.04,1.32,1),(2.68,8.89,4),(10.31,16.52,4),(17.88,L-.04,1)]
        else:
            windows=[]
            for x in centres:
                for signum in (-1,1):
                    u,v=(x-2.39,x-.364) if signum<0 else (x+.364,x+2.39)
                    if i in [2,3,4]:u,v=(x-2.743,x-.339) if signum<0 else (x+.339,x+2.743)
                    if i==5:u,v=(x-3.018,x-.736) if signum<0 else (x+.736,x+3.018)
                    u=max(.025,u);v=min(L-.025,v)
                    if v-u>.30:windows.append((u,v,2 if v-u>1.72 else 1))
        # Opaque backing behind individual openings is cut away for glass.
        for l,u in ((2.775,wbot),(wbot+hei,wtop-hei),(wtop,12.68 if i!=5 else 12.50)):
            if u>l+.01:cladding(metal,rng,.005,L-.005,l,u,0,.087,1.485,.68 if i==5 else 1.28,mode=i if i>=4 else 0)
        for level,low in enumerate((wbot,wtop-hei)):
            high=low+hei;start=0
            for A,B,C in windows:
                # top lights and reveals are in front of the weather line.
                if A-start>.03:cladding(metal,rng,start,A,low,high,0,.092,1.38,.68 if i==5 else 1.35,mode=i if i>=4 else 0)
                glasswall(skin,fine,rng,A,B,.08,low,high,C,bar=.05,night=.17)
                for x in (A,B):fine.block('Zinc',x,.031,(high+low)/2,.04,.115,hei)
                if i!=4:
                    for z in ([low+.66,high-.67] if i<4 else [high-.60]):
                        fine.block('Mullion',(A+B)/2,.061,z,B-A,.061,.034)
                if rng.random()<.44:
                    drop=rng.uniform(.08,.85)
                    inner.front('Blind',A+.026,B-.026,high-drop,high,.116)
                if rng.random()<.46:
                    inner.top('Office lamp',A+.4,.39,B-.4,.58,high-.275)
                if i==5 and (name.startswith('01') or name.endswith('garden')):
                    shadowfin(fin,A-.11,B+.11,high+.058)
                start=B
            if L-start>.03:cladding(metal,rng,start,L,low,high,0,.088,1.38,.68 if i==5 else 1.35,mode=i if i>=4 else 0)
        drip(fine,0,L,12.708 if i!=5 else 13.035)
        for x in centres:
            fin.box('Slate',x-.093,-.134,3.37,x+.093,.05,3.465)
            fin.box('Downlight',x-.071,-.117,3.36,x+.071,-.04,3.38)
    def stairwall(self,f,name,L):
        i=self.i;z=self.edge
        glass=self.part(name+' / Stair glazing',0,frame=f)
        bar=self.part(name+' / Stair framing',1,frame=f)
        if i==5:
            # The end stair shafts have a distinct small-square glass grid.
            glass.front('Glass block',0,L,-.25,z,.055)
            for x in spread(0,L,.408):
                bar.block('Mullion',x,.02,(z-.25)/2,.026,.074,z+.25)
            for h in spread(-.25,z,.40):
                bar.block('Mullion',L/2,.016,h,L,.09,.021)
        else:
            glasswall(glass,bar,self.r,0,L,.028,-.18,z-.02,max(1,round(L/1.35)),9,'Atrium',.056,False)
        for x in [.08,L-.08]:
            bar.box('Zinc',x-.069,-.055,-.2,x+.069,.099,z+.075)
        bar.box('Fascia',-.05,-.09,z-.12,L+.05,.25,z+.08)
        glass.box('Graphite',0,.02,-3.9,L,.37,-.20)
    def entrance_return(self,side):
        """Inward-facing walls of the recessed entrances, from court to glass."""
        i=self.i
        depth=self.back
        # Work in distances from the front corner on BOTH sides. Reverse the
        # right wall's local X axis to give the two skins opposing normals.
        foot,head=(self.g*side,0),(self.g*side,depth)
        f=self.f.along(foot,head) if side<0 else self.f.along(head,foot)
        prefix='02 Atrium reveal '+('L' if side<0 else 'R')+' / '
        skin=self.part(prefix+'Window glass',frame=f)
        frame=self.part(prefix+'Frames and flashings',1,frame=f)
        wall=self.part(prefix+'Upper floor and colonnade',frame=f)
        def span(a,b):
            return (a,b) if side<0 else (depth-b,depth-a)
        # These windows follow the sills and heads of the adjacent wing.
        # B4 has a short return. B5 has space for a third window bay.
        bays={1:[(.13,1.43),(2.19,3.18)],
              4:[(.10,.87)],
              5:[(.17,1.43),(2.16,3.44),(4.16,5.27)]}[i]
        levels={1:[(.13,2.775),(4.14,6.87),(8.19,10.92),(13.56,15.04)],
                4:[(.13,2.775),(4.08,6.83),(8.37,11.12),(12.68,15.61)],
                5:[(.13,2.775),(4.88,6.88),(8.70,10.70),(13.02,15.61)]}[i]
        # Open joints expose a dark backing between individual matte cassettes.
        def panels(a,b,low,high,cols=1,rows=1):
            x,X=span(a,b)
            wall.front('Joint',x,X,low,high,.029)
            for p,q in segments(a,b,cols,.016):
                x,X=span(p,q)
                for z,Z in segments(low,high,rows,.019):
                    wall.panel('Matte silver',x,X,z,Z,-.052,.079)
        # The main bands wrap the corner at each floor. The uppermost one
        # on B1 also carries both rail ends, between the vertical seams.
        last=-.07
        for low,high in levels:
            if i==1 and low==13.56:
                panels(0,depth,last,12.68,3)
                panels(0,depth,12.68,low,3)
            else:
                panels(0,depth,last,low,max(1,round(depth/1.35)))
            a=0
            for p,q in bays:
                panels(a,p,low,high,rows=max(1,round((high-low)/1.33)))
                x,X=span(p,q)
                # Recess the glass and expose a narrow, shadowed metal reveal.
                skin.front('Vision 1',x,X,low,high,.102)
                for u in (x,X):
                    frame.box('Mullion',u-.028,.006,low,u+.028,.142,high)
                for z in (low,high-.59,high):
                    frame.block('Mullion',(x+X)/2,.065,z,X-x,.116,.047)
                frame.box('Zinc',x,-.069,low-.026,X,.152,low+.008)
                a=q
            panels(a,depth,low,high,rows=max(1,round((high-low)/1.33)))
            last=high
        panels(0,depth,last,self.edge,max(1,round(depth/1.35)))
    def elevations(self):
        i=self.i
        x=self.x;g=self.g;dep=self.depth
        self.facade((-x,0),(-g,0),'01 North court · left' if i<=3 else '01 West court · left',n=3 if i!=2 else 3)
        self.facade((g,0),(x,0),'01 North court · right' if i<=3 else '01 West court · right',n=3)
        if self.back>0:
            for side in (1,-1):self.entrance_return(side)
        ring=outline[i]
        a=ring.index((x,0))
        for j,(p,q) in enumerate(zip(ring[a:],ring[a+1:]+ring[:1])):
            typ=None
            if i==1 and j in (1,2,3,8,9,10):typ='stair'
            if i==2 and j in (2,3,4,6,7,8):typ='stair'
            if i==3 and j in (2,3,4,11,12,13):typ='stair'
            if i in [4,5] and j in (1,2,3,7,8,9):typ='stair'
            l=hypot(p[0]-q[0],p[1]-q[1])
            side='Flank' if p[0]==q[0] else 'Rear'
            title='%02d %s'%(3+j,side)+(' · stair' if typ else ' · garden' if i==5 and l>18 and p[0]==q[0] else '')
            self.facade(p,q,title,typ)
            if typ!='stair' and l>=7:
                t=self.part('Eaves / Returns')
                for X,Y in [p,q]:
                    t.box('Fascia',X-.864,Y-.86,self.edge-.319,X+.864,Y+.86,self.edge+.052)
    def roof(self):
        i=self.i;h=self.edge
        p=Polygon(outline[i])
        zinc=self.part('Roof / Hipped zinc surfaces')
        ribs=self.part('Roof / Raised seams',1)
        plant=self.part('Roof / Louvred weather screens')
        kit=self.part('Roof / Plant and rainwater',1)
        if self.lantern:
            # The edge of the roofing felt must sit behind the curtain wall.
            # A flush edge competes with the glass in the depth buffer.
            g=self.g
            recess=self.back+.62
            p=p.difference(Polygon([(-g,0),(g,0),(g,recess),(-g,recess)]))
        zinc.polygon('Bitumen',p,h-.025,.22)
        def hip(x,y,w,d,pitch=.234,rise=2.34):
            # Half-hips use four planes meeting a central weathering strip.
            r=min(w*.455,d*.455,rise/pitch)
            H=h+r*pitch
            zinc.box('Bitumen',x+r,y+r,h-.04,x+w-r,y+d-r,H)
            for X,Y,ang,l in [(x,y,0,w),(x+w,y,pi/2,d),(x+w,y+d,pi,w),(x,y+d,-pi/2,d)]:
                z=zinc.at(X,Y,0,ang);tr=ribs.at(X,Y,0,ang)
                z.face('Zinc',(0.,0,h),(l,0,h),(l-r,r,H),(r,r,H))
                tr.bar('Seam',(0,0,h),(r,r,H),.076,.061)
                tr.bar('Slate',(0,0,h+.022),(l,0,h+.022),.092,.068)
                for t in spread(0,l,.64,False):
                    v=min(t,l-t,r)
                    tr.bar('Seam',(t,0,h+.013),(t,v,h+v*pitch+.013),.024,.042)
        def boxplant(x,y,w,d,top,low=False):
            plant.box('Slate',x,y,h-.16,x+w,y+d,top-.11)
            plant.box('Roof',x-.08,y-.08,top-.14,x+w+.08,y+d+.08,top)
            for X,Y,ang,l in [(x,y,0,w),(x+w,y,pi/2,d),(x+w,y+d,pi,w),(x,y+d,-pi/2,d)]:
                z=kit.at(X,Y,0,ang)
                z.box('Graphite',.02,-.02,top-1.18,l-.02,.06,top-.185)
                for q in np.arange(top-1.125,top-.155,.131):
                    z.box('Zinc',0,-.11,q,l,0,q+.066)
                for a in spread(0,l,2.08):
                    z.box('Steel',a-.032,-.15,top-1.24,a+.032,0,top-.10)
                z.box('Fascia',-.08,-.135,top-.09,l+.086,.14,top+.04)
            for a in spread(y+.14,y+d-.15,1.5):
                kit.bar('Slate',(x,a,top+.006),(x+w,a,top+.006),.039,.018)
        def ac(x,y,w=2.43,d=1.33,H=18.54,n=2):
            plant.box('Slate',x,y,h,x+w,y+d,H-.12)
            plant.box('Soffit',x-.039,y-.039,H-.72,x+w+.039,y+d+.039,H)
            for t in np.linspace(H-.65,H-.12,6):
                kit.box('Slate',x+.08,y-.065,t,x+w-.08,y,t+.041)
            for j in range(n):
                X=x+(j+.5)*w/n;Y=y+d/2;R=min(w/n,d)*.396
                kit.cyl('Slate',X,Y,H,H+.096,R,16)
                kit.cyl('Matte black',X,Y,H+.09,H+.102,R*.86,16)
                kit.cyl('Seam',X,Y,H+.099,H+.123,R*.21,10)
                for ang in np.linspace(0,pi,6,endpoint=False):
                    rx=R*.91*cos(ang);ry=R*.91*sin(ang)
                    kit.beam('Zinc',(X-rx,Y-ry,H+.128),(X+rx,Y+ry,H+.128),.013,4)
        def barrel(c,a,b,w,eave,rise,pitched=False):
            # The front glass and mullions of 1, 4 and 5 belong to the
            # curtain wall below. Keep the overhanging roof separate and
            # put its longitudinal seams on the same bay centres.
            if self.lantern:
                H=self.roofline
                divisions=[c-w/2,*np.linspace(-self.g,self.g,self.bays+1),c+w/2]
            else:
                def H(x):return eave+rise*(1-(abs(x-c)*2/w)**2)
                divisions=np.linspace(c-w/2,c+w/2,13)
            for left,right in zip(divisions,divisions[1:]):
                ribs.bar('Zinc',(left,a,H(left)+.035),(left,b,H(left)+.035),.075,.11)
                inner=self.lantern and -self.g<=left and right<=self.g
                for y in ((b,) if self.lantern else (a,b)):
                    ribs.bar('Steel',(left,y,h-.5),(left,y,H(left)),.062)
                for x,X in segments(left,right,4 if inner and not pitched else 1):
                    zinc.face('Atrium',(x,a,H(x)),(X,a,H(X)),(X,b,H(X)),(x,b,H(x)))
                    for y in (a,b):
                        if y==b or not inner:
                            zinc.face('Atrium',(x,y,h-.5),(X,y,h-.5),(X,y,H(X)),(x,y,H(x)),flip=y==b)
                        zinc.bar('Fascia',(x,y,H(x)+.04),(X,y,H(X)+.04),.2,.184)
                    for y in spread(a,b,1.6,False):
                        ribs.bar('Mullion',(x,y,H(x)+.027),(X,y,H(X)+.027),.083,.075)
                        ribs.beam('Zinc',(x,y,H(x)-.22),(X,y,H(X)-.22),.063,6)
            for x in (c-w/2,c+w/2):
                zinc.box('Spandrel',x-.07,a,h-.29,x+.07,b,eave)
                zinc.bar('Fascia',(x,a,H(x)),(x,b,H(x)),.152,.14)
        if i==1:
            hip(-25.4,-.83,21,58.43)
            hip(-5.4,17,30.83,25.49)
            hip(4.71,-.83,20.72,28.4)
            boxplant(-18.16,22.6,34.23,11.75,20.)
            boxplant(-18.18,14.75,10.48,8.12,19.88)
            barrel(0,3.99,23,*self.lantern[:3])
            for y in [9.15,12.48,15.8,19.1]:
                ac(7.1,y,2.4,1.6,18.82);ac(11.6,y,3.03,1.6,18.7)
            for x in [7,10.4,14.05]:
                kit.box('Zinc',x,9.2,17.53,x+.58,23.,18.17)
        elif i==2:
            hip(-29.2,-.83,58.4,58.36)
            boxplant(-19.05,15.1,10.1,31.2,19.98)
            boxplant(8.95,15.1,10.1,31.2,19.98)
            boxplant(-9,37.,18,9.3,19.98)
            barrel(0,14.5,37.2,17.92,18.38,.47)
            barrel(0,-2.39,14.6,11.7,16.59,1.2)
            for j in range(5):
                for x in [-17.,7.]:ac(x+j*2.04,10.78,1.85,2.18,18.64,1)
        elif i==3:
            hip(-25.43,-.83,50.86,20.86)
            hip(4.57,9.8,20.86,40.84)
            boxplant(-17.4,7.4,34.7,8.57,20.18)
            boxplant(.5,15.6,16.8,7.31,20.18)
            for j in range(2):
                ac(8.6,27+j*4.01,3.2,1.6,18.33)
                ac(13.3,27+j*4.01,3.2,1.6,18.33)
            # Lower square return inside the elbow.
            zinc.box('Roof',-5.98,19.2,12.,5.46,31.13,13.2)
        elif i==4:
            hip(-25.43,-.83,20.84,41.86,.255)
            hip(4.59,-.83,20.84,41.86,.255)
            hip(-9.95,18.77,19.90,22.26)
            barrel(0,1.38,23.15,*self.lantern[:3],pitched=True)
            boxplant(-10.96,19.46,21.92,12.32,19.58)
            for x in [-15.61,12.11]:
                for j in range(3):ac(x,16.9+j*3.62,3.02,1.85,18.62)
        else:
            hip(-25.07,-.83,20.32,50.16,.328,3.14)
            hip(4.75,-.83,20.32,50.16,.328,3.14)
            hip(-15.,29.32,30.,19.98,.326,3.14)
            barrel(0,4.04,39.71,*self.lantern[:3])
            for x in [-9.72,8.67]:
                kit.box('Slate',x,6.,16.,x+1.09,37.,18.82)
                for y in np.arange(7.,37.,1.3):kit.box('Zinc',x,y,18.82,x+1.11,y+.12,18.89)
            for y in [26.9,29.36,31.9,34.44]:
                ac(-15.67,y,3.34,1.56,19.33)
            for x in [-27.6,25.22]:
                plant.box('Roof',x,24.12,h,x+2.42,32.9,h+.2)
        # Downpipes, drain rims and roof guards are editable separately.
        for k in range(2):
            x=(-1)**k*(self.x-1.85)
            D=self.depth if i!=3 or k==0 else 19.2
            if i==1 and k==1:D=56.8
            kit.cyl('Steel',x,1.81,h,h+1.06,.068,9)
            kit.cyl('Mullion',x,D-1.82,h,h+1.41,.082,9)
    def doors(self,y,wide=4.4,revolve=False):
        d=self.part('Entrance / Doors and lobbies')
        f=self.part('Entrance / Pulls, decals and threshold',1)
        h=2.65;w=wide/2
        d.box('Steel',-w-.12,y-.24,-.014,w+.12,y+.63,.043)
        flush=self.i==1 and revolve
        for x in (-w,w):d.box('Graphite',x-.061,y if flush else y-.12,0,x+.061,y+.19,h+.215)
        if flush:
            d.box('Zinc',-w-.068,y,h-.084,w+.068,y+.24,h+.215)
            d.box('Slate',-w,y+.24,h-.056,w,y+1.73,h+.18)
        else:d.block('Graphite',0,y,h+.137,wide+.19,.25,.28)
        if revolve:
            r=min(1.72,w-.12)
            cy=y+(r if flush else .29)
            d.cyl('Zinc',0,cy,h-.1,h+.18,r,28)
            d.cyl('Slate',0,cy,.017,.058,r,28)
            (d if flush else f).cyl('Fascia' if flush else 'Steel',0,cy,.057,h,.072,12)
            if flush:
                # Fixed sidelights and short returns to the drum are all
                # behind the atrium plane. Only the canopy and mat project.
                d.box('Granite',-2.46,y+.63,-.09,2.46,y+4.55,.025)
                # Brushed circular threshold and recessed ceiling lights.
                for a,b in segments(0,tau,40):
                    d.face('Zinc',*((rad*cos(t),cy+rad*sin(t),.061) for rad,t in
                           ((r-.105,a),(r,a),(r,b),(r-.105,b))))
                for x in (-.56,.56):
                    f.cyl('Office lamp',x,cy-.85,h-.112,h-.096,.093,12)
                for side in (-1,1):
                    x=side*r*cos(.9)
                    d.front('Entrance glass',min(x,side*w),max(x,side*w),.045,h-.08,y)
                    d.box('Mullion',x-.04,y,.039,x+.04,y+.089,h-.07)
                    d.face('Entrance glass',(x,y+.089,.045),(x,cy-r*sin(.9),.045),
                           (x,cy-r*sin(.9),h-.1),(x,y+.089,h-.1))
                    f.block('Steel',(x+side*w)/2,y+.031,.126,w-abs(x),.062,.152)
                    for z in (1.01,1.48):
                        for a in np.linspace(x*1.1,side*(w-.15),8):
                            f.front('Fascia',a-.024,a+.024,z-.024,z+.024,y-.001)
            for a in np.linspace(.39,tau+.39,4,endpoint=False):
                wng=d.at(0,cy,0,a)
                wng.front('Entrance glass',0,r-.047,.05,h-.121)
                wng.box('Zinc' if flush else 'Steel',r-.1,-.026,.04,r,.026,h-.1)
                wng.bar('Fascia' if flush else 'Steel',(.32,0,1.15),(r-.09,0,1.15),.062)
                if flush:
                    wng.box('Slate',.05,-.021,.058,r-.06,.021,.151)
                    wng.box('Steel',.05,-.021,h-.16,r-.06,.021,h-.1)
                    for height in (1.01,1.48):
                        for u in np.arange(.20,r-.12,.17):
                            wng.front('Fascia',u-.023,u+.023,height-.023,height+.023,-.003)
            for a in [0,pi]:
                for t,T in segments(a-.9,a+.9,7):
                    A=(r*cos(t),cy+r*sin(t));B=(r*cos(T),cy+r*sin(T))
                    d.face('Entrance glass',(*A,.071),(*B,.071),(*B,h-.1),(*A,h-.1))
                    f.cyl('Mullion',*A,.058,h-.09,.027,6)
        else:
            for j,(x,X) in enumerate(segments(-w,w,4,.012)):
                d.front('Entrance glass',x,X,.052,h,y-.009)
                for a in (x,X):f.block('Steel',a,y-.02,h/2,.04,.086,h)
                f.block('Steel',(x+X)/2,y-.02,.106,X-x,.082,.118)
                for z in [.98,1.49]:
                    for v in np.arange(x+.076,X-.03,.144):
                        f.front('Fascia',v-.026,v+.026,z-.024,z+.024,y-.045)
                if j in [1,2]:
                    a=X-.098 if j==1 else x+.098
                    f.cyl('Steel',a,y-.187,.53,1.88,.031,10)
                    for z in [.63,1.76]:f.beam('Steel',(a,y-.187,z),(a,y-.034,z),.019)
        f.box('Rubber',-w-.06,y-1.49,.018,w+.06,y-.206,.037)
        for x in spread(-w,w,.074):f.box('Slate',x-.006,y-1.471,.037,x+.006,y-.223,.042)
    def lobby(self):
        i=self.i;g=self.g;back=self.back;rng=self.r
        shell=self.part('Atrium / Glazed screen')
        detail=self.part('Atrium / Mullions and suspension rods',1)
        over=self.part('Entrance / Canopy',0,bev=.018)
        signboard=self.part('Entrance / Raised lettering')
        edge=self.edge
        if i!=2:
            mat='Atrium'
            height={1:16.83,3:15.17,4:16.82,5:18.89}[i]
            N=self.bays
            opening=(3*g/N,2.865) if i==1 else None
            head=glasswall(shell,detail,rng,-g,g,back,.04,height,N,8 if i==1 else 9,
                           mat,.058,False,opening=opening,crown=self.roofline if self.lantern else None)
            if i in (1,4,5):
                # Visible trusses and dark inner framing give the atrium depth.
                for x in (-g+.32,g-.32):
                    shell.cyl('Slate',x,back+.56,.13,height-.21,.135,12)
                    for z in (4.14,8.18,12.22):
                        detail.bar('Zinc',(x,back+.39,z),(x,back+1.1,z+.55),.055)
                for z in (3.96,8.02,12.06):
                    detail.bar('Soffit',(-g,back+.73,z),(g,back+.73,z),.41,.26)
                    for x in (-3.4,3.4):
                        detail.bar('Office lamp',(x-.66,back+.51,z-.14),(x+.66,back+.51,z-.14),.13,.052)
                # Keep the ties behind the last transom so the roof glazing
                # reads as a single tall pane from inside and outside.
                for y in (back+.21,back+.88):
                    detail.bar('Zinc',(-g,y,head),(g,y,head),.12,.058)
                for x in np.linspace(-g,g,N+1):
                    detail.beam('Steel',(x,back+.06,head),(x,back+.91,head),.035)
            if i==1:
                for x in (-5.37,5.37):
                    detail.box('Mullion',x-.08,back-.13,0,x+.08,back+.14,height)
                headquarters_sign(signboard,g,back)
                for x in (-1.78,1.78):
                    for y in (-1.34,1.08):
                        detail.beam('Graphite',(x*.79,back-.184,7.52),(x,y,4.12),.036,9)
                        detail.beam('Steel',(x,back-.27,4.05),(x,y,4.11),.064,8)
                    detail.cyl('Steel',x,.17,3.94,4.23,.077,9)
                for j,(x,X) in enumerate(segments(-2.82,2.82,6,.012)):
                    for y,Y in segments(-1.76,back,5,.024):
                        sloped(over,'Balustrade',x,X,y,Y,4.17-.041*(y+1.74),4.17-.041*(Y+1.74),.034)
                for x in (-2.52,-1.79,0,1.79,2.52):
                    detail.bar('Steel',(x,-1.60,4.07),(x,back,3.852),.087,.163)
                for y in (-1.47,.27,2.35,3.81):
                    detail.bar('Graphite',(-2.67,y,3.93-.041*y),(2.67,y,3.93-.041*y),.118,.167)
                # Open on both sides beneath the suspended glass canopy.
                self.doors(back,2*opening[0],revolve=True)
                for x in (-1.75,0,1.75):detail.cyl('Downlight',x,.107,3.84,3.907,.108)
            elif i in (4,5):
                deep=back+.08
                for side in [-1,1]:
                    # Edge members of the planted canopy run along the returns.
                    x=side*(g-.043)
                    over.box('Graphite',x-.085,-1.48,3.69,x+.085,deep,4.12)
                over.box('Canopy',-g-.135,-1.64,3.644,g+.135,deep,4.332)
                over.box('Western cedar',-g+.005,-1.542,3.605,g-.005,deep,3.684)
                for x in spread(-g,g,.374):
                    detail.box('Birch',x-.056,-1.57,3.493,x+.056,deep,3.623)
                for v in np.arange(-1.3,deep,1.9):
                    for x in (-4,-2,0,2,4): detail.cyl('Downlight',x,v,3.483,3.577,.082)
                over.box('Planting bed',-g+.11,-1.496,4.32,g-.11,-.545,4.41)
                for x in np.linspace(-g+.32,g-.32,26):
                    over.ellip('Hedge %d'%rng.randrange(6),x,-.84,4.445,rng.uniform(.14,.46),.31,rng.uniform(.14,.31),7,4)
                if i==5:
                    # A three-bay horizontal louvre over the top of the glazed lantern.
                    for x in np.linspace(-3.37,3.37,4):
                        over.bar('Slate',(x,.08,18.45),(x,4.23,18.96),.116,.204)
                    for y in np.linspace(.16,3.9,10):
                        over.bar('Zinc',(-3.36,y,18.52+.122*y),(3.36,y,18.52+.122*y),.24,.064)
                label(signboard,'Matte black','H E R E' if i==5 else 'N O W',0,-1.632,4.873,3.98 if i==5 else 3.6,1.02,.065,'regular')
                for x in (-1.35,1.35):detail.box('Matte black',x-.028,-1.552,4.32,x+.028,-1.51,4.59)
                for x in [-4.42,4.42]:
                    over.box('Western cedar',x-.87,-.69,0,x+.87,1.1,.61)
                    for a in np.linspace(x-.53,x+.53,4):planted(detail,rng,a,.19,.37,.69,1.065)
                self.doors(back-.351,4.25,True)
                for x in [-3.4,3.4]:
                    detail.block('Steel',x,back-.1,1.435,.063,.165,2.89)
            else:
                over.box('Balustrade',-4.3,-3.46,3.944,4.3,.196,4.02)
                for x in (-3.93,0,3.93):
                    detail.beam('Steel',(x,-3.35,3.94),(x,-.115,6.22),.044)
                    detail.bar('Graphite',(x,-3.44,3.89),(x,.04,3.89),.15,.151)
                over.box('Fascia',-g,-.85,edge-.33,g,.752,edge+.04)
                self.doors(-.17)
        else:
            # Rolled curved bands on the former reception drum.
            rr=10.1;theta=.649;cy=rr*cos(theta)
            def arc(a,r):return (r*sin(a),cy-r*cos(a))
            for k,(a,b) in enumerate(segments(-theta,theta,12)):
                for j,(lo,hi) in enumerate([(0,3.81),(3.81,5.22),(5.22,8.32),(8.32,9.53),(9.53,12.31),(12.31,13.49),(13.49,15.71)]):
                    solid=j%2==1
                    if j<=2 and 3<=k<9:continue
                    R=rr if solid else rr-.22
                    A=arc(a,R);B=arc(b,R)
                    shell.face('Pearl %d'%rng.randint(0,7) if solid else 'Vision %d'%rng.randrange(4),(*A,lo),(*B,lo),(*B,hi),(*A,hi))
                    detail.bar('Slate' if solid else 'Mullion',(*A,lo),(*A,hi),.028 if solid else .063)
                    if not solid:
                        for h in (lo+.071,lo+.71,hi-.075):detail.bar('Mullion',(*A,h),(*B,h),.062,.046)
                    else:
                        for z in (lo,hi):
                            shell.face('Soffit',(*A,z),(*B,z),(*arc(b,R-.8),z),(*arc(a,R-.8),z),flip=z==lo)
                shell.face('Atrium',(*arc(a,rr-.22),15.71),(*arc(b,rr-.22),15.71),(*arc(b,rr-.22),16.73),(*arc(a,rr-.22),16.73))
            # Glazing is recessed below the drum, between the two short returns.
            w=rr*sin(theta*.5)
            glasswall(shell,detail,rng,-w,w,.022,.08,8.25,5,4,'Atrium')
            for k in [-1,1]:
                a=k*theta*.5
                x,y=arc(a,rr)
                shell.box('Spandrel',x-.066,y,.02,x+.066,.14,8.41)
                detail.cyl('Steel',x,y,0,8.41,.087)
                shell.box('Pearl 3',x-.10,y,3.81,x+.10,.08,5.22)
            # A thin, curved overhanging cap projects beyond the principal roof.
            for a,b in segments(-6.73,6.73,18):
                def high(x):return 17.96-1.12*(x/6.73)**2
                shell.face('Fascia',(a,-3.19,high(a)),(b,-3.19,high(b)),(b,.38,high(b)),(a,.38,high(a)))
                detail.bar('Fascia',(a,-3.19,high(a)),(b,-3.19,high(b)),.135,.139)
                detail.bar('Slate',(a,-3.15,high(a)-.08),(a,.36,high(a)-.08),.066,.108)
            for x in (-3.08,3.08):
                detail.cyl('Steel',x,.33,15.4,22.15,.062,8,.04)
                detail.ellip('Zinc',x,.33,22.18,.11,.11,.11,8,4)
            over.box('Balustrade',-3.05,-4.091,3.43,3.05,.21,3.5)
            for x in [-2.95,-1.34,1.34,2.95]:
                detail.bar('Steel',(x,-4.02,3.33),(x,.15,3.33),.068,.136)
            self.doors(-.15,4.6)
    def platform(self):
        i=self.i; f=self.f;r=self.r
        floor=self.part('Entrance / Forecourt and steps')
        trim=self.part('Entrance / Handrails and nosings',1)
        back=max(.4,self.back+.16)
        g=self.g
        level=ground(*f.xy(0,-8.6))-f.z+LIFT+.017
        # Steps fall towards the paving, split at the broad landing.
        w=3.08 if i in [1,2] else 4.67
        S=-3.295 if i==2 else (-2.045 if i==1 else -1.82)
        floor.box('Granite',-g-.4,S,-1.42,g+.4,back,.015)
        for a,b in segments(-g-.35,g+.35,round(g*1.77),.014):
            for y,Y in segments(S+.012,back-.02,max(3,round((back-S)/.89)),.012):
                floor.top('Flag',a,y,b,Y,.022)
        count=max(3,round(abs(level)/.149));dz=level/count
        side=[-w+.09,w-.09]
        if i in (1,2):side.append(0)
        v=S
        for j in range(count):
            h=.013+dz*j;deep=1.72 if j==count//2 and i in [1,2] else .377
            floor.box('Granite',-w,v-deep,h-1.382,w,v+.006,h)
            trim.box('Flag',-w-.012,v-deep-.017,h-.052,w+.012,v,h+.006)
            trim.box('Zinc',-w+.04,v-deep+.017,h+.006,w-.04,v-deep+.053,h+.010)
            if j==0 or j==count-1 or deep>1:
                for x in side:trim.cyl('Steel',x,v-.25,h-.035,h+.91,.023,8)
            for x in side:trim.beam('Steel',(x,v,h+.94),(x,v-deep,h+dz+.94),.028,8)
            v-=deep
        for x in side:
            trim.beam('Steel',(x,v,level+.953),(x,v-.36,level+.953),.028,8)
            trim.cyl('Steel',x,v-.35,level,level+.964,.026,8)
        for k in [-1,1]:
            floor.box('Granite',k*(w+.021),v+.04,level-1,k*(w+.42),S+.01,.078)
            floor.box('Stone',k*w,v+.058,.068,k*(w+.45),S+.02,.181)
            handrail(trim,(k*(w+.29),v+.1,.18),(k*(w+.29),back-.25,.18),.94,1.452,2)
            # Low retaining wall and accessible ramp along the building front.
            aa=k*(g+.382);bb=k*(self.x-1.245)
            z=ground(*f.xy(bb,-1.62))-f.z+.096
            floor.box('Granite',aa,-2.79,-3.22,bb,.042,z-.157)
            ramp=floor.at(aa,-1.47,0,k*pi/2)
            yend=abs(bb-aa)
            sloped(ramp,'Flag',-1.24,1.24,0,-yend,.022,z,.235)
            for xx in (-1.207,1.207):
                ramp.face('Granite',(xx,0,.02),(xx,-yend,z-.01),(xx,-yend,z-1.65),(xx,0,-1.65))
            for y in (-2.591,-.435):
                handrail(trim,(aa,y,.021),(bb,y,z),1.01,1.47,2)
            handrail(trim,(k*(w+.41),S,.036),(k*(g+.4),S,.036),1.01,1.5,2)
        # Clear pedestrian axis from the gap in parking to the main doors.
        end=v-2.44
        def pav(y,x):
            return lerp(level+.012,ground(*f.xy(x,y))-f.z+.023,clamp((v-y)/2.44))
        for y,Y in segments(end,v+.001,round(v-end),.009):
            for a,b in segments(-1.812,1.812,4,.007):
                floor.face('Flag',(a,y,pav(y,a)),(b,y,pav(y,b)),(b,Y,pav(Y,b)),(a,Y,pav(Y,a)))
                if abs(a)>1.77 or abs(b)>1.77:
                    x=a if a<0 else b
                    floor.face('Granite',(x,y,pav(y,x)),(x,Y,pav(Y,x)),(x,Y,pav(Y,x)-.385),(x,y,pav(y,x)-.385))
        for x in [-2.02,2.02]:
            a=ground(*f.xy(x,v-1.22))-f.z+.06
            trim.cyl('Graphite',x,v-1.22,a,a+.74,.087)
            trim.cyl('Downlight',x,v-1.22,a+.71,a+.78,.077)
        for x in [-1.325,1.325]:
            if i==5:
                y=-6.01;z=ground(*f.xy(x,y))-f.z
                trim.cyl('Steel',x,y,z,z+4.31,.047,10)
                trim.cyl('Fascia',x,y,z+4.31,z+4.42,.124,10)
    def build(self):
        self.shell();self.elevations();self.roof();self.lobby();self.platform()
        self.p.save()
if __name__=='__main__':
    import sys
    for k in list(map(int,sys.argv[1:])) or range(1,6):Office(k).build()
