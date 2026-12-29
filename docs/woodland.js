import { atmosphereWeights } from './shaders.js';

// Branch cards and the projected crowns use a compact program of their
// own. No need to run the architectural glass and road optics per leaf.
export const woodVertex=`
attribute vec4 stamp;
uniform highp sampler2D finishes;
uniform vec3 sunRay,sunTint,vault,mistColour;
uniform float obscurity,phase,leaf,autumn,daylight,sunPower,snow;
uniform mat4 lightSpace;
uniform vec2 wind;
varying vec2 vTex;
varying vec3 hue;
varying vec3 wood;
varying vec3 shadeUV;
varying vec2 distanceFog;
varying float kind;
${atmosphereWeights}
void main(){
    vec3 pos=position;
    int key=int(stamp.x*255.+.5);
    vec4 paint=texelFetch(finishes,ivec2(key,0),0);
    vec2 centre=instanceMatrix[3].xy;
    float id=fract(dot(centre,vec2(.6719,.2439)));
    float f=clamp(position.z*.102,0.,1.);
    kind=floor(paint.a*255.+.5);
    vec3 p;
    vTex=stamp.zw;
    #ifdef CROWN
        // A tree's anchor is fixed on the survey. Rotate the distant crown
        // about its trunk, easing towards a plan view above the lake.
        float h=length(instanceMatrix[2].xyz);
        float w=(length(instanceMatrix[0].xyz)+length(instanceMatrix[1].xyz))*.5;
        vec3 root=(modelMatrix*instanceMatrix[3]).xyz;
        vec3 right=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]);
        vec3 up=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);
        float top=1.-abs(up.y);
        vec3 vertical=normalize(mix(vec3(0.,1.,0.),up,smoothstep(.04,.69,top)));
        p=root+vec3(0.,5.5*h,0.)+right*position.x*w+vertical*(position.z-5.5)*mix(h,w*.83,top);
        vTex=vec2(position.x/13.+.5,(position.z+1.)/13.);
        if(id<.5)vTex.x=1.-vTex.x;
        float n=stamp.z*255.;
        vTex=(vTex+vec2(mod(n,4.),1.-floor(n*.25)))*vec2(.25,.5);
        kind=19.;
    #else
        p=(modelMatrix*instanceMatrix*vec4(pos,1.)).xyz;
        if(kind==19.){
            float sweep=dot(centre,vec2(.16,-.27));
            p.xz+=wind*(.012+.032*f*f)*(.74*sin(sweep+phase*13.)+.26*sin(phase*31.+position.z*.9+sweep));
        }
    #endif
    gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
    #ifndef DEPTH_PASS
        distanceFog=airWeights(length(cameraPosition-p));
        float tint=id*.75+.25*fract(float(key)*.381);
        vec3 direct=sunTint*sunPower*(.38+.48*max(.0,sunRay.y));
        vec3 base=paint.rgb*paint.rgb;
        bool bough=kind==19.;
        if(bough||kind==8.){
            vec3 autumnTint=mix(vec3(.35,.074,.014),vec3(.64,.336,.04),tint);
            base=mix(base,autumnTint,clamp(autumn*(tint+.57)*(bough?.92:.203),0.,1.));
            base*=.79+.32*tint;
            if(bough)base*=.54+.68*f;
            else base*=.76+.18*f;
            base=mix(base,vec3(.71,.76,.84),snow*(bough?.187:.48)*f);
        }
        hue=base*(vault*.755+direct*.752);
        wood=vec3(.114,.084,.059)*(.66+.44*id)*(vault*.68+direct*.39);
        shadeUV=(lightSpace*vec4(p,1.)).xyz*.5+.5;
    #endif
}
`;

export const woodFragment=`
uniform sampler2D twigs,woodland;
uniform highp sampler2D shade;
uniform float shadowOn,leaf,sunPower,snow,depthStep;
uniform vec3 mistColour;
varying vec2 vTex;
varying vec3 hue;
varying vec3 wood;
varying vec3 shadeUV;
varying vec2 distanceFog;
varying float kind;
void main(){
    vec3 lit=hue;
    if(abs(kind-19.)<.25){
        #ifdef CROWN
            vec3 tree=texture2D(woodland,vTex).rgb;
            float cover=mix(tree.g,tree.r,leaf);
            if(cover<mix(.088,.253,leaf))discard;
            #ifndef DEPTH_PASS
                float m=tree.b/max(.03,tree.r);
                float stem=smoothstep(.72,.98,tree.g)*(1.-smoothstep(.28,.48,m));
                lit=mix(wood,hue*(.392+1.94*m*m)*(1.-.21*tree.g),leaf*(1.-stem));
            #endif
        #else
            vec4 tuft=texture2D(twigs,vTex);
            float cover=mix(tuft.g,tuft.a,leaf);
            if(cover<mix(.11,.26,leaf))discard;
            #ifndef DEPTH_PASS
                lit=mix(wood,hue*(.39+.86*tuft.r),leaf);
            #endif
        #endif
    }
    #ifdef DEPTH_PASS
        gl_FragColor=vec4(1.);
    #else
        if(shadowOn>.5 && max(abs(shadeUV.x-.5),abs(shadeUV.y-.5))<.5){
            float bias=depthStep*.69+.00009;
            float visible=step(shadeUV.z-bias,texture2D(shade,shadeUV.xy).r);
            lit*=1.-.402*sunPower*(1.-visible);
        }
        gl_FragColor=vec4(sqrt(max(vec3(0.),lit*distanceFog.x+mistColour*distanceFog.y)),1.);
    #endif
}
`;
