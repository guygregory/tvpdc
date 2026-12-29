// Compact material parameters are decoded per vertex from the shared finish
// library. Coordinates below are in WebGL metres, with -Z towards grid north.
export const kinds = [
    'solid','glass','solar','clear','spandrel','road','soil','grass','shrub',
    'bark','water','spray','sign','interior','lamp','windscreen','tail','head',
    'paint','leaf','copse','bloom','town','rooftop','land','district','status'
];
export const tiles = [
    '','leafy_grass','grass_ground','asphalt_02','concrete_pavers_02','granite_tile_04',
    'brushed_concrete_03','gravel_floor_02','pavement_03','tree_bark_03'
];
const names=kinds.map((name,i)=>'#define '+name.toUpperCase()+'_M '+i).join('\n');
// The architecture, distant survey and tree crowns use the same two
// weights for surface colour and atmospheric light. In clear air we can
// see successive hills, in thick mist the entire horizon fades away.
export const atmosphereWeights=`
vec2 airWeights(float range){
    float air=range*obscurity;
    float haze=1.;
    if(range>1000.){
        float clearAir=1.-smoothstep(.00038,.0011,obscurity);
        air-=.000242*(range-1000.)*clearAir;
        haze-=.13*smoothstep(1300.,6200.,range)*clearAir;
    }
    float visibility=exp(-air*(.56+min(1.,air)));
    return vec2(visibility,haze*(1.-visibility));
}
`;
const common=`
uniform sampler2D skyPlate;
uniform vec3 sunRay;
uniform vec3 sunTint;
uniform vec3 vault;
uniform vec3 mistColour;
uniform float solar;
uniform float sunPower;
uniform float cloud;
uniform float sunset;
uniform float daylight;
uniform float lamps;
uniform float obscurity;
uniform float rain;
uniform float snow;
uniform float wet;
uniform float leaf;
uniform float autumn;
uniform float time;
uniform vec2 wind;
uniform float phase;

float sat(float v) {return clamp(v,0.0,1.0);}
${atmosphereWeights}
vec3 aerialPerspective(vec3 lit,float range){
    vec2 weights=airWeights(range);
    return lit*weights.x+mistColour*weights.y;
}
float noiseHash(vec2 p){
    vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float noise2(vec2 p){
    vec2 id=floor(p),f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(noiseHash(id),noiseHash(id+vec2(1,0)),f.x),
        mix(noiseHash(id+vec2(0,1)),noiseHash(id+vec2(1)),f.x),f.y);
}
vec3 displayColour(vec3 c){
    // Soft highlight roll-off. Leave the toe open in blue-hour shadows.
    c=max(c,vec3(0.));
    vec3 x=max(c-.69,vec3(0.));
    c=min(c,vec3(.69))+.31*x/(x+.31);
    return mix(c*12.92,1.055*pow(c,vec3(.41666667))-.055,step(vec3(.0031308),c));
}
vec3 skyRadiance(vec3 d) {
    float height=clamp(d.y,.002,1.);
    float a=atan(d.x,-d.z)-solar;
    vec2 tc=vec2(.5+a*.159154943,clamp(asin(height)*.63661977,.005,.996)*.33333333);
    // Longitude jumps by one turn at due south. RepeatWrapping handles the
    // coordinates, but the mip filter also needs the short distance across
    // that meridian. Otherwise it averages the entire atlas for a 2px strip.
    vec2 dx=dFdx(tc),dy=dFdy(tc);
    dx.x-=round(dx.x);
    dy.x-=round(dy.x);
    vec3 blue=textureGrad(skyPlate,tc+vec2(0.,.66666667),dx,dy).rgb;
    vec3 gray=textureGrad(skyPlate,tc+vec2(0.,.33333333),dx,dy).rgb;
    vec3 dusk=textureGrad(skyPlate,tc,dx,dy).rgb;
    // The textures are filmic LDR versions of linear environment maps.
    vec3 c=mix(blue*blue*vec3(.94,1.091,1.225),gray*gray,smoothstep(.28,.985,cloud));
    float s=max(.0,dot(d,sunRay));
    c=mix(c,dusk*dusk*vec3(1.03,.83,.84),sunset*(1.-.79*cloud));
    vec3 night=mix(vec3(.042,.069,.117),vec3(.0028,.008,.029),pow(height,.51));
    night+=gray*gray*vec3(.015,.023,.042)*(.44+.56*cloud);
    c=mix(night,c,daylight);
    c+=sunTint*(.16*pow(s,18.)+.38*pow(s,187.)+1.78*smoothstep(.99990,.99999,s))*sunPower;
    if(daylight<.5 && d.y>.013){
        vec3 md=normalize(vec3(.48,.354,-.718));
        float k=max(dot(d,md),0.);
        float star=noiseHash(floor(d.xz*1390./(d.y+1.)));
        float stars=smoothstep(.99943,1.,star)*.76*smoothstep(.04,.42,d.y);
        c+=(stars+smoothstep(.99987,.99993,k)+.082*pow(k,230.))*
            vec3(.82,.88,1.)*(1.-1.99*daylight)*pow(1.-cloud,2.);
    }
    c=mix(mistColour,c,smoothstep(-.1,.13,d.y));
    return mix(c,mistColour,clamp(obscurity*113.-.04,0.,.92)*(1.-.43*height));
}
`;
export const skyVertex=`
varying vec3 ray;
void main(){
    ray=position;
    vec4 p=projectionMatrix*viewMatrix*vec4(cameraPosition+position,1.);
    gl_Position=p.xyww;
}
`;
export const skyFragment=common+`
varying vec3 ray;
void main(){
    gl_FragColor=vec4(displayColour(skyRadiance(normalize(ray))),1.);
}
`;
const attributes=`
attribute vec4 stamp;
uniform highp sampler2D finishes;
vec4 pointWorld(){
    vec4 pos=vec4(position,1.);
    #ifdef USE_INSTANCING
        pos=instanceMatrix*pos;
    #endif
    return modelMatrix*pos;
}
`;

export const vertex=attributes+`
varying vec3 point;
varying vec3 face;
varying vec4 paint;
varying vec4 finish;
varying vec4 detail;
varying float instanceHeight;
varying vec2 bio;
uniform vec2 wind;
uniform float time;
uniform float phase;
uniform float leaf;
void main(){
    int num=int(stamp.x*255.+.5);
    paint=texelFetch(finishes,ivec2(num,0),0);
    finish=texelFetch(finishes,ivec2(num,1),0);
    paint.a=floor(paint.a*255.+.5);
    finish.z=floor(finish.z*255.+.5);
    finish.w*=32.;
    detail=vec4(stamp.yzw,float(num));
    vec4 p=pointWorld();
    instanceHeight=0.;
    bio=vec2(.48,.5);
    #ifdef USE_INSTANCING
        instanceHeight=position.z;
        vec2 centre=instanceMatrix[3].xy;
        bio.x=fract(dot(centre,vec2(.6719,.2439)));
        bio.y=clamp(length(position.xy)*.23,0.,1.);
        if(stamp.z+stamp.w>.001){
            float sweep=dot(centre,vec2(.16,-.27));
            float h=min(1.,.12*max(0.,position.z));
            float sway=.013+.037*h*h;
            p.xz+=wind*sway*(.74*sin(sweep+phase*13.)+.26*sin(phase*31.+position.z*.9+sweep));
        }
    #endif
    vec3 outward=normal;
    #ifdef USE_INSTANCING
        outward=mat3(instanceMatrix)*outward;
    #endif
    face=mat3(modelMatrix)*outward;
    point=p.xyz;
    gl_Position=projectionMatrix*viewMatrix*p;
}
`;
export const shadowVertex=attributes+`
void main(){
    gl_Position=projectionMatrix*viewMatrix*pointWorld();
}
`;
export const shadowFragment=`
void main(){gl_FragColor=vec4(1.);}
`;
export const fragment=names+common+`
uniform sampler2D relief;
uniform sampler2D twigs;
uniform sampler2D contact;
uniform highp sampler2D shade;
uniform mat4 lightSpace;
uniform float depthStep;
uniform float shadowOn;
uniform float layer;
uniform samplerCube environment;
uniform float useEnvironment;
uniform sampler2D lakeMirror;
uniform bool frozen;
uniform sampler2D ice;
uniform mat4 mirrorSpace;
uniform float useMirror;
uniform float capturing;
uniform float pondId;
uniform float columnId;
uniform float glassId;
uniform vec4 studyGlass;
uniform float railingId;
uniform vec4 ceilings;
uniform vec4 lightsOn;
uniform float timberId,plinthId,panelId;
varying vec3 point;
varying vec3 face;
varying vec4 paint;
varying vec4 finish;
varying vec4 detail;
varying float instanceHeight;
varying vec2 bio;

float sampleSun(vec3 p,vec3 normal,float diffuse){
    if(shadowOn<.5 || diffuse<.001 || sunPower<.01)return 1.;
    float area=depthStep*604.;
    vec3 k=(lightSpace*vec4(p+normal*area*mix(1.18,.425,diffuse),1.)).xyz*.5+.5;
    vec2 border=abs(k.xy-.5);
    if(max(border.x,border.y)>.5)return 1.;
    k.z-=.000026+area*.00022*(1.-diffuse);
    vec2 q=k.xy/depthStep-.5;
    vec2 uv=(floor(q)+.5)*depthStep;
    vec2 t=fract(q);
    vec3 stepper=vec3(depthStep,depthStep,0.);
    float a=step(k.z,texture2D(shade,uv).r);
    float b=step(k.z,texture2D(shade,uv+stepper.xz).r);
    float c=step(k.z,texture2D(shade,uv+stepper.zy).r);
    float d=step(k.z,texture2D(shade,uv+stepper.xy).r);
    float cover=mix(mix(a,b,t.x),mix(c,d,t.x),t.y);
    #ifndef LITE
        vec2 j=vec2(.673,.892)*depthStep;
        float e=step(k.z,texture2D(shade,k.xy+j).r)+step(k.z,texture2D(shade,k.xy-j).r)
            +step(k.z,texture2D(shade,k.xy+vec2(-j.y,j.x)).r)+step(k.z,texture2D(shade,k.xy+vec2(j.y,-j.x)).r);
        cover=mix(cover,.25*e,.318);
    #endif
    return mix(cover,1.,smoothstep(.454,.499,max(border.x,border.y)));
}
vec3 reflected(vec3 dir,float blur){
    if(useEnvironment>.5){
        vec3 e=textureCube(environment,dir,blur).rgb;
        e=e*e;
        if(dir.y<.08)return e;
        return mix(e,skyRadiance(dir),.46*smoothstep(.08,.45,dir.y));
    }
    // Retain the horizon when a device is too small for the reflection map.
    vec3 up=skyRadiance(dir);
    float line=.027+.12*noise2(dir.xz*16.)+.032*noise2(dir.xz*119.);
    vec3 land=mix(vec3(.009,.023,.037),vec3(.079,.129,.115),daylight);
    return mix(land*(.56+.49*noise2(dir.xz*29.)),up,smoothstep(line-.014,line+.014,dir.y));
}
vec3 surfaceMap(vec2 uv, float index){
    vec2 cell=vec2(mod(index,3.),2.-floor(index/3.));
    vec2 pos=cell/3.+(vec2(8.)+fract(uv)*496.)/1536.;
    vec2 scale=vec2(496./1536.);
    return textureGrad(relief,pos,dFdx(uv)*scale,dFdy(uv)*scale).rgb;
}
float storeyLight(float y){
    // Atrium panes can cross several slabs. Use height at the fragment,
    // so the same switch serves the glass and the fittings behind it.
    if(ceilings.w==0.)return 1.;
    if(y<ceilings.x)return lightsOn.x;
    if(y<ceilings.y)return lightsOn.y;
    if(y<ceilings.z)return lightsOn.z;
    return y<ceilings.w?lightsOn.w:0.;
}
// Approximate the 3.45 m deep perimeter lining in the native model. A
// view ray meets either the backing, floor or soffit behind each pane.
// All distances here are local metres, independent of the power layout.
float perimeter(vec3 eye,vec3 normal,float depth,float range){
    float floorY=point.y<6.1?.5:point.y<14.?6.56:14.9;
    float topY=point.y<6.1?5.9:point.y<14.?13.3:22.13;
    float hit=clamp(point.y-eye.y*depth,floorY,topY);
    float along=min(depth,abs(point.y-hit)/max(.001,abs(eye.y)));
    vec2 p=point.xz-along*eye.xz;
    float lateral=dot(p,vec2(normal.z,-normal.x));
    float edge=min(.22,.012+range*.0015);
    float pier=1.-smoothstep(.19,.19+edge,abs(mod(lateral+4.,8.)-4.));
    float drop=along*max(.1,dot(eye,normal));
    float strip=1.-smoothstep(.055,.055+edge,abs(mod(drop+.52,1.04)-.52));
    float ceiling=smoothstep(topY-.16,topY,hit);
    float floorLight=1.-smoothstep(floorY,floorY+.11,hit);
    float wall=.43+.42*pier+.125*smoothstep(floorY,topY,hit);
    return mix(mix(wall,.98+.83*strip,ceiling)+.30*floorLight,.76,smoothstep(80.,190.,range));
}
void main(){
    int kind=int(paint.a+.5);
    vec3 dc=cameraPosition-point;
    float range=max(.01,length(dc));
    vec3 eye=dc/range;
    vec3 raw=face*sign(dot(face,eye));
    vec3 N=raw*inversesqrt(max(dot(raw,raw),1.e-25));
    bool leaves=kind==LEAF_M;
    bool green=leaves||kind==SHRUB_M||kind==COPSE_M;
    bool water=kind==WATER_M;
    bool windowPane=kind==GLASS_M||kind==CLEAR_M||kind==SPANDREL_M||kind==DISTRICT_M;
    bool ground=kind==ROAD_M||kind==GRASS_M||kind==LAND_M||kind==SOIL_M||layer==1.;
    float ao=detail.x,metal=finish.y,rough=finish.x;
    vec3 base=paint.rgb*paint.rgb;
    vec3 original=N;

    if(green) {
        float shift=clamp(bio.x*.76+.24*fract(detail.w*.381),0.,1.);
        float warmth=kind==SHRUB_M?.156:.955;
        vec3 orange=mix(vec3(.42,.088,.011),vec3(.687,.411,.042),shift);
        float lum=.7+.55*base.g;
        base=mix(base,orange*lum,sat(warmth*autumn*(shift+.57)));
        float brown=kind==COPSE_M?.77:kind==SHRUB_M?.085:1.;
        base=mix(base,vec3(.115,.082,.061)*(.67+.78*shift),brown*(1.-leaf));
        float high=smoothstep(1.54,9.45,instanceHeight);
        if(leaves||kind==COPSE_M){
            N=normalize(N*.48+vec3(0.,1.1,0.));
            base*=.61+.48*high+.19*bio.y;
            ao*=.72+.28*high;
        } else {
            base*=.694+.503*shift;
            if(range<160.)base*=.745+.53*noise2((point.xy+point.yz*.85)*11.8);
        }
    }
    if(kind==GRASS_M){
        float variety=noise2(point.xz*.082)*.74+noise2(point.xz*.182)*.26;
        base*=mix(vec3(.565,.68,.62),vec3(1.38,1.203,1.),variety);
        base=mix(base,vec3(.177,.198,.106),.34*(1.-leaf));
    }
    if(finish.z>.1 && range<423.){
        vec3 axis=abs(N);
        vec2 here=axis.y>=max(axis.x,axis.z)?point.xz:axis.x>axis.z?point.zy:point.xy;
        if(abs(detail.w-timberId)<.1)here.y*=.314;
        vec2 uv=here/max(.05,finish.w);
        vec3 tile=surfaceMap(uv,finish.z-1.);
        float power=1.-smoothstep(145.,423.,range);
        float strength=kind==GRASS_M?1.43:kind==BARK_M?1.51:.856;
        base*=max(.31,1.+(tile.r-.5)*strength*power);
        vec2 bump=(tile.gb-.5)*power*(ground?.36:.165);
        vec3 micro=axis.y>=max(axis.x,axis.z)?vec3(bump.x,0.,bump.y):axis.x>axis.z?vec3(0.,bump.y,bump.x):vec3(bump,0.);
        N=normalize(N+micro);
    }
    vec3 shadeData=vec3(1.,0.,1.);
    if(max(abs(point.x),abs(point.z))<300.){
        shadeData=texture2D(contact,vec2(.5)+point.xz*vec2(1.,-1.)/600.).rgb;
        if(ground && original.y>.18)ao*=mix(.15,1.,shadeData.r)*shadeData.b;
    }
    if(snow>.005 && original.y>.2 && !water && !windowPane){
        float dust=snow*smoothstep(.31,.96,original.y)*(kind==ROAD_M?.31:1.);
        float grain=noise2(point.xz*1.291+point.y);
        base=mix(base,vec3(.865,.91,.998),sat(dust*(grain+.76)));
    }
    float sun=sat(dot(sunRay,N));
    // The monolith and base are uninterrupted, satin-finished slabs.
    // A broad shadow texel here would cause bands across the lettering.
    bool monument=abs(detail.w-panelId)<.1||abs(detail.w-plinthId)<.1;
    float direct=monument?.72:sampleSun(point,original,sun);
    float up=N.y*.5+.5;
    vec3 ambient=mix(vault*vec3(.482,.433,.324),vault,up);
    vec3 fullSun=sunTint*sunPower*sun*direct;
    float occlusion=mix(.32,1.,ao);
    vec3 illumination=ambient*ao+fullSun*occlusion;
    float pole=shadeData.g*lamps*smoothstep(-.13,.65,N.y);
    if(ground || point.y<3.){
        illumination+=vec3(1.,.638,.33)*pole*1.21;
    }
    vec3 lit=base*illumination;
    float cosEye=sat(dot(eye,N));
    float edge=pow(1.-cosEye,4.);
    if(green){
        lit+=base*(.071*daylight+.087*sunPower*direct*sat(dot(-sunRay,original)));
    }else if(windowPane||kind==WINDSCREEN_M||kind==SOLAR_M){
        float variation=fract(detail.w*.713);
        vec2 plane=vec2(dot(point.xz,vec2(original.z,-original.x)),point.y);
        if(kind==GLASS_M || kind==CLEAR_M){
            float ripple=(noise2(plane*.62+variation)-.5)*.013;
            N=normalize(N+vec3(N.z*ripple,ripple*.58,-N.x*ripple));
        }
        vec3 r=reflect(-eye,N);
        vec3 image=reflected(r,rough*5.4);
        image=mix(image,vec3(dot(image,vec3(.25,.5,.25))),.45)*.78;
        bool atrium=abs(detail.w-glassId)<.3;
        float reflectivity=kind==SOLAR_M?.237:kind==WINDSCREEN_M?.382:kind==SPANDREL_M?.362:kind==DISTRICT_M?.515:kind==CLEAR_M?.687:atrium?.592:.556;
        reflectivity+=edge*.32;
        vec3 tint=kind==CLEAR_M?vec3(.77,.91,.94):vec3(.418,.674,.918);
        vec3 room=base*(ambient*.918+fullSun*.284);
        bool studyPane=any(lessThan(abs(studyGlass-detail.w),vec4(.3)));
        float lining=1.;
        if(studyPane){
            lining=perimeter(eye,original,3.45/max(cosEye,.23),range);
            room=room*lining+vec3(.087,.084,.076)*max(0.,lining-.62)*daylight;
            tint=vec3(.684,.802,.917);
            reflectivity=.405+.43*edge;
        }
        lit=room+image*tint*reflectivity*occlusion*(.882+.181*variation);
        if(lamps>.01 && windowPane && kind!=SPANDREL_M && abs(detail.w-railingId)>.3) {
            if(ceilings.w>0.){
                float height=point.y-ceilings.x+4.04;
                float wash=.20+.12*smoothstep(.15,2.9,height);
                lit+=vec3(1.,.793,.55)*lamps*storeyLight(point.y)*wash*ao;
            }else{
                // Surrounding buildings retain a quieter, floor-wide glow.
                float level=floor((point.y-.17)/3.91);
                float glow=kind==DISTRICT_M?(.025+.075*step(.61,fract(level*.618+.37))):.17;
                lit+=vec3(1.,.765,.49)*lamps*glow*ao*lining;
            }
        }
    }else if(water && frozen && abs(detail.w-pondId)<.25){
        // Match the 192 x 48 metre frost map in maps.py. Scatter skylight
        // through the ice instead of reflecting a moving lake surface.
        vec2 uv=vec2(128.+.8*point.x-.6*point.z, -.8*point.z-.6*point.x-64.)/vec2(192.,48.);
        float frost=texture2D(ice,uv).r;
        // Resolve fine crystals at the shore without shimmer from above.
        float footprint=length(fwidth(point.xz));
        float grain=(noise2(point.xz*12.)-.5)*(1.-smoothstep(.046,.135,footprint));
        grain+=(noise2(point.xz*47.)-.5)*(1.-smoothstep(.009,.044,footprint));
        frost=sat(frost+.114*grain);
        float dust=snow*smoothstep(.28,.76,frost);
        vec3 sheet=mix(vec3(.109,.254,.356),vec3(.69,.824,.898),frost);
        sheet=mix(sheet,vec3(.905,.947,1.),dust);
        float sheen=(.048+.39*edge)*(1.-.82*dust);
        lit=mix(sheet*illumination,mistColour,sheen);
        float glint=pow(sat(dot(sunRay,reflect(-eye,N))),94.);
        lit+=glint*sunTint*sunPower*direct*(1.-frost)*.49;
        // Occlusion at the base of the stationary aerator.
        float radius=length(point.xz-vec2(-38.,-81.));
        lit*=.61+.39*smoothstep(.61,.91,radius);
    }else if(water) {
        vec2 p=point.xz;
        float len=length(p-vec2(-38.,-81.));
        vec2 disturb=vec2(cos(phase*3.),sin(phase*3.));
        vec2 perturb=vec2(noise2(p*vec2(.75,2.5)+disturb*1.78),noise2(p*vec2(2.4,8.)-disturb*2.5))-.5;
        perturb+=vec2(.14,.33)*sin(len*10.-phase*36.)*(1.-smoothstep(1.,12.,len));
        N=normalize(vec3(perturb.x*.18,1.,perturb.y*.115));
        vec3 r=reflect(-eye,N);
        vec3 image;
        // The pond extends beyond 260 m in the roof shot. Select it by
        // material so the reflection cannot sweep across the far shore.
        if(useMirror>.5 && abs(detail.w-pondId)<.25){
            vec4 q=mirrorSpace*vec4(point,1.);
            vec2 uv=q.xy/q.w*.5+.5+perturb*.032;
            image=texture2D(lakeMirror,clamp(uv,.002,.998)).rgb;
            image*=image;
        } else image=reflected(r,.8);
        lit=mix(lit*vec3(.47,.71,.695),image,clamp(.287+.681*edge,.133,.92));
        lit+=sunTint*sunPower*direct*pow(sat(dot(sunRay,r)),376.)*2.;
        if(len<5. && point.y< -4.97){
            // Short ripples and bubbles follow the two landing zones.
            vec2 q=p-vec2(-37.85,-80.935);
            float radius=length(q);
            float drift=noise2(q*5.+disturb*2.)-.5;
            float wave=sin(radius*23.-phase*107.+3.*drift);
            float bubbles=noise2(q*31.+vec2(cos(phase*17.),sin(phase*17.))*3.);
            float ring=1.-smoothstep(.06,.56,abs(radius-3.11+.36*drift));
            float foam=max(ring,1.-smoothstep(.16,.75,abs(radius-.92)));
            float air=foam*smoothstep(.26,.88,bubbles+.1*wave);
            lit*=1.+.073*wave*(1.-smoothstep(3.,4.7,radius));
            lit=mix(lit,vec3(.68,.81,.90)*(.08+.88*daylight),.64*air);
        }
    }else if(kind==SPRAY_M){
        lit=vec3(.82,.92,1.)*(.12+.81*ao)*(.06+.94*daylight)+vec3(.045,.072,.107)*lamps;
    }else if(kind==LAMP_M || kind==INTERIOR_M){
        float strength=kind==INTERIOR_M?.47*storeyLight(point.y):abs(detail.w-columnId)<.3?2.1:1.134;
        lit+=base*(lamps*strength+.073*daylight);
    }else if(kind==STATUS_M){
        lit=vec3(1.74,.042,.023);
    }else if(kind==SIGN_M){
        lit+=base*(.24+.25*lamps);
    }else{
        if((metal>.057||rough<.44) && !ground){
            float gloss=pow(sat(dot(normalize(eye+sunRay),N)),mix(96.,3.,rough));
            lit+=gloss*(.245+.67*metal)*(1.-rough)*sunTint*sunPower*direct;
            lit+=vault*(.028+.089*metal)*edge*ao;
            if(kind==PAINT_M)lit+=reflected(reflect(-eye,N),1.18)*(.073+.292*edge);
        }
        if(wet>.001 && ground && kind!=GRASS_M && kind!=SOIL_M && original.y>.48){
            vec3 env=reflected(reflect(-eye,N),2.53);
            float gloss=wet*(.051+.53*edge)*(.591+.64*noise2(point.xz*.515));
            lit=mix(lit*(1.-.336*wet),env,gloss);
        }
    }
    float alpha=1.;
    if(kind==SPRAY_M){
        vec2 offset=abs(2.*detail.yz-1.);
        alpha=.73*(1.-smoothstep(.21,1.,offset.y))*(1.-smoothstep(.66,1.,offset.x));
    }
    gl_FragColor=vec4(displayColour(aerialPerspective(lit,range)),alpha);
}
`;

// The distant survey and its oblique canopy/roof sections share one
// unshadowed draw. Centroid UVs keep subpixel edges within their own
// strip on multisampled displays, avoiding stray lines in the sky.
export const horizonVertex=`
attribute vec4 stamp;
centroid varying vec2 mapUV;
varying float section;
varying vec3 point;
void main(){
    section=step(.001,stamp.z+stamp.w);
    vec2 grid=position.xy/16000.+.5;
    mapUV=mix((grid-vec2(0.,1.))*(1536./2040.)+vec2(0.,1.),stamp.zw,section);
    vec4 p=modelMatrix*vec4(position,1.);
    point=p.xyz;
    gl_Position=projectionMatrix*viewMatrix*p;
}
`;
export const horizonFragment=common+`
uniform sampler2D district;
centroid varying vec2 mapUV;
varying float section;
varying vec3 point;
void main(){
    vec4 tex=texture(district,mapUV);
    // Each 16-pixel profile has one clear row above the highest return.
    // Reject that row and require majority coverage so a neighbouring
    // roof in a lower mip level cannot draw a line through the sky.
    float row=fract((1.-mapUV.y)*(2040./16.));
    if(section>.5 && (row<.085 || tex.a<.55))discard;
    float coverage=section>.5?smoothstep(.35,.76,tex.a):1.;
    vec3 base=tex.rgb*tex.rgb;
    float crown=smoothstep(.018,.15,tex.g-tex.r);
    base=mix(base,vec3(.34,.131,.035),autumn*crown*.87);
    base=mix(base,vec3(.131,.105,.069),crown*(1.-leaf)*.85);
    base=mix(base,vec3(.84,.89,.98),snow*mix(.84,.18,section));
    vec3 lit=base*(vault+sunTint*sunPower*max(.0,sunRay.y))*mix(1.,.88,section);
    gl_FragColor=vec4(displayColour(aerialPerspective(lit,distance(cameraPosition,point))),coverage);
}
`;
