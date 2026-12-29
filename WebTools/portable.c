/*
 * Small software path for machines with no hardware WebGL. Uses the same
 * streamed triangles, placements, palette, sky maps and camera as Three.
 * Rasterise visibility first and evaluate lighting only on visible samples.
 * Build with npm run portable (see README for the freestanding compiler).
 */
typedef unsigned char byte;
typedef unsigned int u32;
typedef struct { float x,y,z; } V;
typedef struct { float x,y,z,w; } Vec4;
typedef struct { float m[16]; } M;
typedef struct { float z; u32 normal, stamp; } Pixel;
typedef struct { float x,y,z,u,v; } Point;
typedef struct { V base; float kind,rough,metal,tile,scale; } Paint;
typedef struct { Vec4 ceilings,on; } Office;
typedef struct {
    M eye, sunProjection;
    V sun, light, sky, mist;
    float power, solar, day, cloud, sunset, leaf, autumn, snow;
    float fog, wet, lamps, t;
    float plinthId, panelId, atriumId;
    float railingId;
    Office offices[5];
    float frozenPondId;
    float studyGlass[4];
} State;
_Static_assert(sizeof(State)<=512,"Increase the renderer state buffer in portable.js");
enum {
    SOLID,GLASS,SOLAR,CLEAR,SPANDREL,ROAD,SOIL,GRASS,SHRUB,BARK,WATER,SPRAY,SIGN,OFFICE,LAMP,
    CAR_GLASS,TAIL,HEAD,PAINT,LEAF,COPSE,BLOOM,TOWN,ROOF,LAND,DISTRICT,STATUS
};
enum {NORMAL,TREE,BRANCH,HORIZON,IMPELLER,PROFILE};
#define API __attribute__((visibility("default")))
#define F(x) __builtin_fabsf(x)
#define ROOT(x) __builtin_sqrtf(x)
#define FLOOR(x) __builtin_floorf(x)
#define CEIL(x) __builtin_ceilf(x)
#define MAX(a,b) __builtin_fmaxf((a),(b))
#define MIN(a,b) __builtin_fminf((a),(b))
#define V3(a,b,c) ((V){(a),(b),(c)})
#define SUN_SIZE 1536
#define TAU 6.28318530718f

static inline V plus(V a,V b){return V3(a.x+b.x,a.y+b.y,a.z+b.z);}
static inline V sub(V a,V b){return V3(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V times(V a,float b){return V3(a.x*b,a.y*b,a.z*b);}
static inline V mul(V a,V b){return V3(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline V lerp(V a,V b,float k){return plus(a,times(sub(b,a),k));}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V unit(V a){return times(a,1.f/ROOT(1e-23f+dot(a,a)));}
static inline V cross(V a,V b){return V3(a.y*b.z-b.y*a.z,a.z*b.x-b.z*a.x,a.x*b.y-b.x*a.y);}
static inline V col(const M* a,int j){const float *m=a->m+j*4;return V3(m[0],m[1],m[2]);}
static inline V transform(const M* a,V p){
    return plus(plus(times(col(a,0),p.x),times(col(a,1),p.y)),plus(times(col(a,2),p.z),col(a,3)));
}
static inline float frac(float x){return x-FLOOR(x);}
static inline float sat(float x){return MAX(0.f,MIN(1.f,x));}
static inline float ease(float a,float b,float x){x=sat((x-a)/(b-a));return x*x*(3.f-2.f*x);}
static inline float r(u32 c){return (c&255)*(1.f/255.f);}
static inline float g(u32 c){return ((c>>8)&255)*(1.f/255.f);}
static inline float b(u32 c){return ((c>>16)&255)*(1.f/255.f);}
static inline V color(u32 rgb){return V3(r(rgb),g(rgb),b(rgb));}
static inline u32 norm(V q){
    const V n=times(unit(q),127.f);
    return (u32)(128.5f+n.x) | ((u32)(128.5f+n.y)<<8) | ((u32)(128.5f+n.z)<<16);
}
static inline V unorm(u32 rgb){
    return V3(((int)(rgb&255)-128)*(1.f/127.f),((int)((rgb>>8)&255)-128)*(1.f/127.f),
        ((int)((rgb>>16)&255)-128)*(1.f/127.f));
}
static inline u32 encode(float x){
    x=MAX(0.f,x);
    if(x>.69f)x=1.f-.0961f/(x-.38f);
    return (u32)(ROOT(x)*255.f+.5f);
}
static inline u32 srgb(V c){return 0xff000000|encode(c.x)|(encode(c.y)<<8)|(encode(c.z)<<16);}
static inline float random(int x,int y) {
    u32 k=(u32)x*18992317u+(u32)y*8728391u;
    k=(k^(k>>15))*49779329u;
    return (k&65535)*(1.f/65536.f);
}
static State *s;
static Paint *paints;
static Pixel *samples;
static u32 *image,*maps[7];
static float *sunmap;
static int W,H,shadow,shadows;
static Pixel *steady;
static u32 *backdrop;
static float sx,sy,zmin;
static V origin,right,up,back,stepX,stepY,topLeft;
API void configure(State *state, Paint *palette, u32 **textures, float *depth, Pixel *surface, u32 *saved){
    steady=surface;backdrop=saved;
    s=state;
    paints=palette;
    for(unsigned k=0;k<sizeof(maps)/sizeof(*maps);k++)maps[k]=textures[k];
    sunmap=depth;
}
API void begin(int w,int h,float fx,float fy,float near,Pixel *buf,u32 *out,int pass,int cast){
    W=w;H=h;sx=w*fx*.5f;sy=h*fy*.5f;zmin=near;shadow=pass==1;shadows=cast;
    samples=buf;image=out;
    if(shadow){
        for(int i=0;i<w*h;i++)sunmap[i]=0.f;
    } else {
        right=col(&s->eye,0);up=col(&s->eye,1);back=col(&s->eye,2);origin=col(&s->eye,3);
        stepX=times(right,1.f/sx);stepY=times(up,-1.f/sy);
        topLeft=sub(plus(times(stepX,.5f-.5f*w),times(stepY,.5f-.5f*h)),back);
        if(pass==0)for(int i=0;i<w*h;i++)samples[i].z=0.f;
    }
}
static inline Point eye(V p,u32 stamp) {
    if(shadow){
        V v=transform(&s->sunProjection,p);
        return (Point){v.x*sx,-v.y*sy,1.f-v.z,b(stamp),1.f-(stamp>>24)*(1.f/255.f)};
    }
    V v=sub(p,origin);
    return (Point){dot(v,right)*sx,-dot(v,up)*sy,-dot(v,back),b(stamp),1.f-(stamp>>24)*(1.f/255.f)};
}
static inline Point divide(Point p) {
    if(!shadow){p.z=1.f/p.z;p.x*=p.z;p.y*=p.z;}
    p.x+=(W-1)*.5f;p.y+=(H-1)*.5f;
    return p;
}
static inline void swap(Point *a,Point *b){Point t=*a;*a=*b;*b=t;}
static inline float foliage(float u,float v,int tree) {
    if(tree){
        u32 texel=maps[0][((int)v&511)*1024+((int)u&1023)];
        float opacity=g(texel)+(r(texel)-g(texel))*s->leaf;
        if(opacity<.07f+.17f*s->leaf)return -1.f;
        float brightness=b(texel)/MAX(.015f,r(texel));
        return (g(texel)>.95f&&brightness<.31f)?0.f:MAX(.03f,sat(brightness));
    }
    u32 texel=maps[1][((int)(v*512.f)&511)*512+((int)(u*512.f)&511)];
    if(g(texel)*(1.f-s->leaf)+(texel>>24)*(.0039215686f*s->leaf)<.095f+.124f*s->leaf)return -1.f;
    return MAX(.03f,r(texel));
}
// Screen scanlines with reciprocal depth in perspective, linear in sunlight.
static void raster(Point a,Point b,Point c,u32 tag,u32 normal,int leaf) {
    a=divide(a);b=divide(b);c=divide(c);
    if(a.y>b.y)swap(&a,&b);
    if(b.y>c.y)swap(&b,&c);
    if(a.y>b.y)swap(&a,&b);
    int y0=(int)MAX(0.f,CEIL(a.y)),y1=(int)MIN((float)H,CEIL(c.y));
    if(y0>=y1 || MAX(MAX(a.x,b.x),c.x)<0 || MIN(MIN(a.x,b.x),c.x)>=W)return;
    float ax=b.x-a.x,ay=b.y-a.y,bx=c.x-a.x,by=c.y-a.y;
    float det=ax*by-ay*bx;
    if(F(det)<.000001f)return;
    float inv=1.f/det;
    float zx=((b.z-a.z)*by-(c.z-a.z)*ay)*inv;
    float zy=((c.z-a.z)*ax-(b.z-a.z)*bx)*inv;
    float ux=0,uy=0,vx=0,vy=0;
    if(leaf){
        ux=((b.u-a.u)*by-(c.u-a.u)*ay)*inv;
        uy=((c.u-a.u)*ax-(b.u-a.u)*bx)*inv;
        vx=((b.v-a.v)*by-(c.v-a.v)*ay)*inv;
        vy=((c.v-a.v)*ax-(b.v-a.v)*bx)*inv;
    }
    float ac=bx/by,ab=ay>0?ax/ay:0.f,bc=c.y>b.y?(c.x-b.x)/(c.y-b.y):0.f;
    for(int y=y0;y<y1;y++){
        float dy=y-a.y;
        float l=a.x+ac*dy;
        float k=y<b.y?a.x+ab*dy:b.x+bc*(y-b.y);
        int x0=(int)MAX(0.f,CEIL(MIN(l,k))),x1=(int)MIN((float)W,CEIL(MAX(l,k)));
        if(x0>=x1)continue;
        int i=y*W+x0;
        float start=a.z+zy*dy;
        if(!leaf && !shadow) {
            for(int x=x0;x<x1;x++,i++){
                float z=start+zx*(x-a.x);
                if(z>=samples[i].z)samples[i]=(Pixel){z,normal,tag};
            }
        } else if(!leaf){
            for(int x=x0;x<x1;x++,i++)sunmap[i]=MAX(sunmap[i],start+zx*(x-a.x));
        } else if(leaf==PROFILE){
            // Preserve the sampled colour in the normal slot. Only opaque
            // portions of each distant section contribute to depth.
            float u=a.u+uy*dy,v=a.v+vy*dy;
            for(int x=x0;x<x1;x++,i++){
                float dx=x-a.x,z=start+zx*dx;
                if(z<samples[i].z)continue;
                int ix=(int)MIN(1019.f,MAX(0.f,u+dx*ux)),iy=(int)MIN(1019.f,MAX(0.f,v+dx*vx));
                u32 texel=maps[6][iy*1020+ix];
                if((texel>>24)>=100)samples[i]=(Pixel){z,texel,tag};
            }
        } else {
            float u=a.u+uy*dy,v=a.v+vy*dy;
            for(int x=x0;x<x1;x++,i++){
                float dx=x-a.x, z=start+zx*dx;
                if(z<(shadow?sunmap[i]:samples[i].z))continue;
                float alpha=foliage(u+dx*ux,v+dx*vx,leaf==2);
                if(alpha<0.f)continue;
                if(shadow)sunmap[i]=z;
                else samples[i]=(Pixel){z,normal,(tag&0xffff00ffu)|((u32)(alpha*255.f)<<8)};
            }
        }
    }
}
static inline float distanceToPlane(Point p,int side){
    if(side==0)return p.z-zmin;
    if(side<3)return W*.5f*p.z+(side==1?p.x:-p.x);
    return H*.5f*p.z+(side==3?p.y:-p.y);
}
// Long, thin slats crossing the near plane can otherwise leave endpoints
// hundreds of thousands of pixels offscreen. Clip in camera space before
// division to keep the depth plane well-conditioned at the visible end.
static void clipped(Point *q,u32 tag,u32 n,int leaf){
    Point buffers[2][8]; // A triangle gains at most one vertex per plane.
    int count=3;
    for(int side=0;side<5;side++){
        Point *out=buffers[side&1];
        int m=0;
        Point a=q[count-1];
        float da=distanceToPlane(a,side);
        for(int k=0;k<count;k++){
            Point b=q[k];
            float db=distanceToPlane(b,side);
            if((da<0.f && db>0.f)||(da>0.f && db<0.f)){
                float t=da/(da-db);
                out[m++]=(Point){a.x+t*(b.x-a.x),a.y+t*(b.y-a.y),
                    side==0?zmin:a.z+t*(b.z-a.z),a.u+t*(b.u-a.u),a.v+t*(b.v-a.v)};
            }
            if(db>=0.f)out[m++]=b;
            a=b;da=db;
        }
        if(m<3)return;
        q=out;count=m;
    }
    for(int i=2;i<count;i++)raster(q[0],q[i-1],q[i],tag,n,leaf);
}
static void tree(const M *model,const M *pose,u32 stamp){
    V root=transform(model,col(pose,3));
    float w=ROOT(dot(col(pose,0),col(pose,0))),h=ROOT(dot(col(pose,2),col(pose,2)));
    Point mid=eye(plus(root,V3(0,h*5.5f,0)),0);
    if(!shadow && mid.z<zmin)return;
    float width=w*sx*6.5f,height=(shadow?h:h*.76f+h*F(up.y)*.24f)*sy*6.5f;
    // Orthographic widths are in the 604 m light frustum.
    if(shadow){width/=302.f;height/=302.f;}
    int species=(stamp>>16)&7;
    u32 id=(stamp&255)|(TREE<<16);
    float u0=(species%4)*256.f+1.f,v0=(species/4)*256.f+1.f;
    float u1=u0+253.f,v1=v0+253.f;
    if(col(pose,1).y<0){float t=u1;u1=u0;u0=t;}
    Point a={mid.x-width,mid.y-height,mid.z,u0,v0},b={mid.x+width,mid.y-height,mid.z,u1,v0};
    Point c={mid.x+width,mid.y+height,mid.z,u1,v1},d={mid.x-width,mid.y+height,mid.z,u0,v1};
    u32 normal=norm(V3(.16f,1.f,0.f));
    raster(a,b,c,id,normal,2);raster(a,c,d,id,normal,2);
}
API void draw(int count,const V *xyz,const u32 *stamp,const M *model,const M *poses,int instances,int actor){
    for(int j=0;j<instances;j++){
        const M *pose=poses?poses+j:(void*)0;
        if(actor==TREE && pose){tree(model,pose,stamp[0]);continue;}
        for(int i=0;i<count;i+=3){
            V p[3];Point v[3];
            for(int k=0;k<3;k++) {
                V x=xyz[i+k];
                if(pose)x=transform(pose,x);
                p[k]=transform(model,x);
                v[k]=eye(p[k],stamp[i+k]);
            }
            if(!shadow && (v[0].z<zmin && v[1].z<zmin && v[2].z<zmin))continue;
            if(!shadow){
                float maxZ=MAX(MAX(v[0].z,v[1].z),v[2].z);
                float x=maxZ*W*.5f,y=maxZ*H*.5f;
                if(MIN(v[0].x,MIN(v[1].x,v[2].x))>x || MAX(v[0].x,MAX(v[1].x,v[2].x))< -x ||
                   MIN(v[0].y,MIN(v[1].y,v[2].y))>y || MAX(v[0].y,MAX(v[1].y,v[2].y))< -y)continue;
            }
            u32 normal=0;
            if(!shadow)normal=norm(cross(sub(p[1],p[0]),sub(p[2],p[0])));
            int leaf=actor==BRANCH && (stamp[i]>>16)!=0;
            u32 exposure=(((stamp[i]>>8)&255)+((stamp[i+1]>>8)&255)+((stamp[i+2]>>8)&255)+1)/3;
            u32 tag=(stamp[i]&255)|(exposure<<8)|((u32)actor<<16);
            if(actor==HORIZON && (stamp[i]>>16)!=0){
                leaf=PROFILE;
                tag=(tag&65535)|(PROFILE<<16);
                for(int k=0;k<3;k++){v[k].u*=1020.f;v[k].v*=1020.f;}
            }
            if(!shadow&&MIN(MIN(v[0].z,v[1].z),v[2].z)<zmin)clipped(v,tag,normal,leaf);
            else raster(v[0],v[1],v[2],tag,normal,leaf);
        }
    }
}


// A quadrant-reduced polynomial is adequate for the sky strip. All
// lighting below is in linear RGB until the final display transfer.
static inline float bearing(float a,float b) {
    float x=F(a),y=F(b);
    float q=MIN(x,y)/MAX(1.e-6f,MAX(x,y));
    float v=q*(.7853982f+.273f*(1.f-q));
    if(x>y)v=1.57079633f-v;
    if(b<0)v=3.14159265f-v;
    return a<0?-v:v;
}
static inline float horizon(float y) {
    return 1.f-ROOT(MAX(.0f,1.f-y))*(1.f+y*(-.134808f+y*(.047756f-.011927f*y)));
}
static inline V skySample(const u32 *row,int x,float a,float b) {
    // The next longitude after the final texel is in the same row.
    int next=x==1535?0:x+1;
    return lerp(lerp(color(row[x]),color(row[next]),a),
                lerp(color(row[1536+x]),color(row[1536+next]),a),b);
}
static inline V sky(V ray) {
    float h=MAX(0.f,ray.y);
    float a0=1536.f*frac(.5f+(bearing(ray.x,-ray.z)-s->solar)/TAU);
    float b0=382.f*(1.f-horizon(h));
    int x=(int)a0;
    int y=(int)b0;
    const u32 *row=maps[2]+1536*y;
    float a1=frac(a0),b1=frac(b0);
    V blue=skySample(row,x,a1,b1);
    V day=mul(mul(blue,blue),V3(.94f,1.08f,1.21f));
    if(s->cloud>.28f){
        V gray=skySample(row+1536*384,x,a1,b1);
        day=lerp(day,mul(gray,gray),ease(.28f,.985f,s->cloud));
    }
    if(s->sunset>.01f){
        V red=skySample(row+1536*768,x,a1,b1);
        day=lerp(day,mul(mul(red,red),V3(1.f,.83f,.84f)),s->sunset*(1.f-.79f*s->cloud));
    }
    V night=lerp(V3(.042f,.069f,.117f),V3(.003f,.008f,.029f),ROOT(h));
    V light=lerp(night,day,s->day);
    float a=MAX(0.f,dot(ray,s->sun));
    float glow=a*a;glow*=glow;glow*=glow;glow*=glow;
    light=plus(light,times(s->light,s->power*(.12f*glow+2.f*ease(.9996f,1.f,a))));
    return lerp(s->mist,light,ease(-.108f,.13f,ray.y)*(1.f-.84f*sat(s->fog*108.f-.038f)));
}
static inline V reflectLight(V ray) {
    float h=ease(-.08f,.16f,ray.y);
    V land=lerp(V3(.01f,.018f,.032f),V3(.053f,.108f,.114f),s->day);
    if(h<=0.f)return land;
    return lerp(land,sky(ray),h);
}
static inline float sunlight(V p,V n) {
    if(!shadows)return 1.f;
    V k=transform(&s->sunProjection,plus(p,times(n,.291f)));
    float x=(.5f+.5f*k.x)*SUN_SIZE-.5f,y=(.5f-.5f*k.y)*SUN_SIZE-.5f;
    if(x<0.f||x>=SUN_SIZE-1||y<0.f||y>=SUN_SIZE-1)return 1.f;
    int i=(int)y*SUN_SIZE+(int)x;
    float q=1.f-k.z+.00031f;
    float a=q>=sunmap[i],b=q>=sunmap[i+1],c=q>=sunmap[i+SUN_SIZE],d=q>=sunmap[i+SUN_SIZE+1];
    float h=a+(b-a)*frac(x),v=c+(d-c)*frac(x);
    return h+(v-h)*frac(y);
}
static inline V tile(V p,V n,Paint mat){
    int j=(int)mat.tile-1;
    float x=F(n.z)>.65f?p.x:F(n.x)>.65f?p.z:p.x;
    float y=F(n.y)>.65f?p.z:p.y;
    int u=(j%3)*256+4+(int)(248.f*frac(x/mat.scale));
    int v=(j/3)*256+251-(int)(248.f*frac(y/mat.scale));
    return color(maps[3][v*768+u]);
}
static inline float storeyLight(const Office *office,float y){
    if(!office)return 1.f;
    if(y<office->ceilings.x)return office->on.x;
    if(y<office->ceilings.y)return office->on.y;
    if(y<office->ceilings.z)return office->on.z;
    return y<office->ceilings.w?office->on.w:0.f;
}
// The software copy of the frost map has eight samples per metre. Use
// bilinear filtering so the fixed ice sheet stays smooth close to the pier.
static inline float frostAt(V p){
    float u=8.f*(128.f+.8f*p.x-.6f*p.z)-.5f;
    float v=8.f*(112.f+.6f*p.x+.8f*p.z)-.5f;
    if(u<0.f||v<0.f||u>=1535.f||v>=383.f)return .84f;
    const u32 *row=maps[5]+(int)v*1536+(int)u;
    float a=r(row[0])+(r(row[1])-r(row[0]))*frac(u);
    float b=r(row[1536])+(r(row[1537])-r(row[1536]))*frac(u);
    return a+(b-a)*frac(v);
}
static inline float iceGrain(float u,float v){
    int i=(int)FLOOR(u),j=(int)FLOOR(v);
    float x=ease(0,1,frac(u)),y=ease(0,1,frac(v));
    float a=random(i,j)*(1.f-x)+random(i+1,j)*x;
    float b=random(i,j+1)*(1.f-x)+random(i+1,j+1)*x;
    return a+(b-a)*y-.5f;
}
static inline V shade(V p,V ray,float distance,Pixel cell){
    int id=cell.stamp&255,actor=(cell.stamp>>16)&255,building=cell.stamp>>24;
    const Office *office=building?&s->offices[building-1]:0;
    Paint mat=paints[id];
    int kind=(int)mat.kind;
    V n=unorm(cell.normal);
    if(dot(n,ray)>0.f)n=times(n,-1.f);
    float ao=g(cell.stamp);
    V base=mat.base;
    int ground=kind==ROAD||kind==SOIL||kind==GRASS||kind==LAND;
    int glass=kind==GLASS||kind==SOLAR||kind==CLEAR||kind==SPANDREL||kind==CAR_GLASS||kind==DISTRICT;
    float bulb=0;
    if(actor==HORIZON||actor==PROFILE){
        // The portable copy has half the atlas resolution. The upper left
        // 768 square covers 16 km in survey axes, with north at the top.
        V rgb;
        if(actor==PROFILE)rgb=color(cell.normal);
        else {
            float u=MIN(766.999f,MAX(0.f,(p.x+8000.f)*.048f-.5f));
            float v=MIN(766.999f,MAX(0.f,(p.z+8000.f)*.048f-.5f));
            const u32 *row=maps[6]+1020*(int)v+(int)u;
            rgb=lerp(lerp(color(row[0]),color(row[1]),frac(u)),
                     lerp(color(row[1020]),color(row[1021]),frac(u)),frac(v));
        }
        float crown=ease(.018f,.15f,rgb.y-rgb.x);
        base=lerp(mul(rgb,rgb),V3(.34f,.131f,.035f),s->autumn*crown*.87f);
        base=lerp(base,V3(.131f,.105f,.069f),crown*(1.f-s->leaf)*.85f);
        if(actor==PROFILE)base=times(base,.88f);
        n=V3(0.f,1.f,0.f);
    }else if(kind==LEAF||kind==SHRUB||kind==COPSE){
        float pick=frac(id*.38432f);
        V fire=lerp(V3(.41f,.076f,.012f),V3(.61f,.36f,.034f),pick);
        base=lerp(base,fire,sat(s->autumn*(pick+.59f)*(kind==SHRUB?.24f:.92f)));
        if(kind==LEAF){
            V winter=times(V3(.104f,.082f,.061f),.7f+.2f*pick);
            float gain=actor==TREE?.274f+1.32f*ao*ao:.48f+.62f*ao;
            base=lerp(winter,times(base,gain),ao<.02f?0.f:s->leaf);
            ao=.88f;
            n=V3(.04f,.91f,.04f);
        }else base=times(base,.63f+.43f*pick);
    }else if(kind==GRASS){
        base=lerp(base,V3(.17f,.194f,.11f),.3f*(1.f-s->leaf));
    }
    if(mat.tile>.1f && distance<271.f){
        V sample=tile(p,n,mat);
        base=times(base,1.f+(sample.x-.5f)*(kind==GRASS?1.11f:.675f)*(1.f-ease(87.f,271.f,distance)));
    }
    if(s->snow>.01f && actor!=IMPELLER && !glass && kind!=WATER) {
        float dust=actor==PROFILE?.18f:actor==HORIZON?.84f:kind==ROAD?.26f:kind==LEAF?.24f:1.f;
        base=lerp(base,V3(.873f,.92f,1.f),s->snow*dust*ease(.32f,.95f,n.y));
    }
    if((ground||p.y<2.f) && n.y>.06f && MAX(F(p.x),F(p.z))<299.9f){
        int ix=(int)((.5f+p.x/600.f)*1024.f),iy=(int)((.5f+p.z/600.f)*1024.f);
        u32 contact=maps[4][iy*1024+ix];
        if(ground){
            ao*=(.17f+.83f*r(contact))*b(contact);
        }
        bulb=g(contact)*s->lamps*n.y;
    }
    float top=.5f+.5f*n.y,diffuse=sat(dot(s->sun,n));
    float shadowRatio=s->power>.04f && actor!=TREE && diffuse>.01f && id!=(int)s->plinthId && id!=(int)s->panelId?sunlight(p,n):1.f;
    V ambient=mul(s->sky,lerp(V3(.48f,.435f,.32f),V3(1.f,1.f,1.f),top));
    V sun=times(s->light,diffuse*s->power*shadowRatio);
    V lighting=plus(times(ambient,ao),times(sun,.32f+.68f*ao));
    lighting=plus(lighting,times(V3(1.23f,.78f,.408f),bulb));
    V lit=mul(base,lighting);
    if(glass||kind==WATER||kind==PAINT||(ground&&s->wet>.01f&&kind==ROAD)){
        float cos=sat(-dot(ray,n)),edge=1.f-cos;edge*=edge;edge*=edge;
        V ref=plus(ray,times(n,2.f*cos));
        if(id==(int)s->frozenPondId){
            float frost=frostAt(p);
            float footprint=distance/(sy*MAX(.01f,cos));
            if(footprint<.135f)
                frost=sat(frost+.114f*iceGrain(p.x*12.f,p.z*12.f)*(1.f-ease(.046f,.135f,footprint)));
            float dust=s->snow*ease(.28f,.76f,frost);
            V sheet=lerp(V3(.109f,.254f,.356f),V3(.69f,.824f,.898f),frost);
            sheet=lerp(sheet,V3(.905f,.947f,1.f),dust);
            float sheen=(.048f+.39f*edge)*(1.f-.82f*dust);
            lit=lerp(mul(sheet,lighting),s->mist,sheen);
            float x=p.x+38.f,z=p.z+81.f;
            lit=times(lit,.61f+.39f*ease(.61f,.91f,ROOT(x*x+z*z)));
        }else if(kind==WATER){
            float wave=random((int)FLOOR(p.x*4.f+s->t*.412f),(int)FLOOR(p.z*16.f))-.5f;
            ref.y+=.27f*wave;
            lit=lerp(times(lit,.61f),reflectLight(ref),.294f+edge*.61f);
        } else if(glass){
            float specifier=kind==SOLAR?.225f:kind==CAR_GLASS?.316f:kind==SPANDREL?.344f:.506f;
            V reflection=mul(reflectLight(ref),V3(.48f,.72f,.93f));
            float lining=1.f;
            if(id==s->studyGlass[0] || id==s->studyGlass[1] || id==s->studyGlass[2] || id==s->studyGlass[3]){
                // As in shaders.js, keep the recess behind the curtain wall
                // visible as the camera passes the office. Skip fine strips.
                float floorY=p.y<6.1f?.5f:p.y<14.f?6.56f:14.9f;
                float topY=p.y<6.1f?5.9f:p.y<14.f?13.3f:22.13f;
                float depth=3.45f/MAX(.23f,cos);
                V hit=plus(p,times(ray,depth));
                float column=F(frac((hit.x*n.z-hit.z*n.x)*.125f+.5f)-.5f);
                float wall=.43f+.42f*(1.f-ease(.024f,.046f,column))+.125f*ease(floorY,topY,hit.y);
                lining=wall+(1.21f-wall)*ease(topY-.16f,topY,hit.y)+.3f*(1.f-ease(floorY,floorY+.11f,hit.y));
                lining+=(.76f-lining)*ease(80.f,190.f,distance);
                base=times(base,lining);
                reflection=mul(reflection,V3(1.39f,1.11f,1.f));
                specifier=.404f+.15f*edge;
            }
            lit=plus(mul(base,plus(times(ambient,.847f),times(sun,.19f))),times(reflection,(specifier+.28f*edge)*ao));
            if(s->lamps>.01f && kind!=SOLAR && kind!=SPANDREL && kind!=CAR_GLASS && id!=(int)s->railingId){
                if(office){
                    float height=p.y-office->ceilings.x+4.04f;
                    float wash=.20f+.12f*ease(.15f,2.9f,height);
                    lit=plus(lit,times(V3(1.f,.793f,.55f),ao*s->lamps*storeyLight(office,p.y)*wash));
                }else{
                    float level=FLOOR((p.y-.17f)/3.91f);
                    float glow=kind==DISTRICT?(.025f+.075f*(frac(level*.618f+.37f)>=.61f)):.17f;
                    lit=plus(lit,times(V3(1.f,.765f,.49f),s->lamps*glow*ao*lining));
                }
            }
        } else if(kind==PAINT)lit=plus(lit,times(reflectLight(ref),.065f+.245f*edge));
        else if(n.y>.49f)lit=lerp(times(lit,1.f-.33f*s->wet),reflectLight(ref),s->wet*(.044f+.451f*edge));
    }else if(kind==LAMP||kind==OFFICE||kind==SIGN){
        float flux=kind==SIGN?.24f+s->lamps*.24f:kind==LAMP?2.11f*s->lamps:.48f*s->lamps*storeyLight(office,p.y);
        lit=plus(lit,times(base,flux));
    }else if(kind==STATUS)lit=V3(1.74f,.056f,.02f);
    else if(kind==SPRAY)lit=plus(lit,times(V3(.21f,.261f,.31f),.31f+.69f*s->day));
    float air=distance*s->fog;
    V mist=s->mist;
    if(distance>1000.f){
        float clearAir=1.f-ease(.00038f,.0011f,s->fog);
        air-=.000242f*(distance-1000.f)*clearAir;
        mist=times(mist,1.f-.13f*ease(1300.f,6200.f,distance)*clearAir);
    }
    float t=air*(.55f+sat(air));
    float fade=1.f-1.f/(1.f+t*(1.f+t*(.49f+t*.19f)));
    return lerp(lit,mist,fade);
}
// For a static camera retain an opaque colour/depth pass beneath the fountain.
API void restore(void){
    for(int i=0;i<W*H;i++)samples[i]=steady[i];
}
API void present(int mode){
    int i=0;
    for(int y=0;y<H;y++){
        V start=plus(topLeft,times(stepY,y));
        for(int x=0;x<W;x++,i++){
            Pixel hit=samples[i];
            V direction=plus(start,times(stepX,x));
            float depth=hit.z>0.f?1.f/hit.z:0.f;
            V p=plus(origin,times(direction,depth));
            if(mode==2 && hit.z==steady[i].z) {
                if(hit.z<=0.f){image[i]=backdrop[i];continue;}
                int id=hit.stamp&255,kind=(int)paints[id].kind;
                if(kind!=WATER || id==(int)s->frozenPondId){
                    image[i]=backdrop[i];continue;
                }
            }
            float d=ROOT(dot(direction,direction));
            V ray=times(direction,1.f/d);
            if(hit.z<=0.f)image[i]=srgb(sky(ray));
            else image[i]=srgb(shade(p,ray,d*depth,hit));
        }
    }
    if(mode==1){
        for(int j=0;j<W*H;j++){
            steady[j]=samples[j];backdrop[j]=image[j];
        }
    }
}
API int lightAt(int x,int y,float distance){
    if(x<0||y<0||x>=W||y>=H)return 0;
    return (distance-.28f)*samples[y*W+x].z<1.f;
}
