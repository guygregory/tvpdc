import { woodVertex,woodFragment } from './woodland.js';
import * as T from './vendor/engine.js';
import { offices } from './offices.js';
import { clamp, ease } from './motion.js';
import { kinds, tiles, vertex, fragment, skyVertex, skyFragment, shadowVertex, shadowFragment } from './shaders.js';

const V3=T.Vector3;
const uniform=value=>({value});
const column=(values,index)=>values.slice(index*5,index*5+5);

export async function loadMaps(done) {
    const loader=new T.TextureLoader();
    const keys=['sky','surfaces','leaf','grounds','woodland','ice'];
    const textures=await Promise.all(keys.map(async key=>{
        const map=await loader.loadAsync('./assets/'+key+'.webp'+(key==='surfaces'?'?v=2':''));
        map.colorSpace=T.NoColorSpace;
        map.anisotropy=key==='surfaces'?4:key==='leaf'?2:1;
        if(key==='sky')map.wrapS=T.RepeatWrapping;
        done(key);
        return map;
    }));
    return Object.fromEntries(keys.map((k,i)=>[k,textures[i]]));
}
function makePalette(materials) {
    if(materials.length>256)throw new Error('Finish table exceeded 256 colours');
    const pixels=new Uint8Array(256*2*4);
    materials.forEach(([name,hex,kind,roughness,metal,map,scale],i)=>{
        const tag=kinds.indexOf(kind),tile=tiles.indexOf(map);
        if(tag<0 || tile<0)throw new Error('Unknown finish for '+name);
        const color=Number.parseInt(hex,16);
        pixels.set([color>>16,(color>>8)&255,color&255,tag],4*i);
        pixels.set([Math.round(roughness*255),Math.round(metal*255),tile,
                    Math.max(1,Math.min(255,Math.round(scale*255/32)))],4*(256+i));
    });
    const map=new T.DataTexture(pixels,256,2,T.RGBAFormat,T.UnsignedByteType);
    map.minFilter=map.magFilter=T.NearestFilter;
    map.needsUpdate=true;
    return map;
}

export class Lighting {
    constructor(renderer, plan, maps, tier) {
        this.renderer=renderer;
        this.tier=tier;
        // Leave GPU memory free for the summer tour until ice is needed.
        this.ice=maps.ice;
        const lite=tier===0;
        const size=Math.min(renderer.capabilities.maxTextureSize,tier===2?4096:lite?1024:2048);
        const depth=new T.DepthTexture(size,size,T.UnsignedIntType);
        depth.minFilter=depth.magFilter=T.NearestFilter;
        this.shadow=new T.WebGLRenderTarget(size,size,{depthTexture:depth,depthBuffer:true,stencilBuffer:false});
        this.sun=new T.OrthographicCamera(-302,302,302,-302,10,1400);
        const id=name=>plan.materials.findIndex(m=>m[0]===name);
        this.u={
            finishes:uniform(makePalette(plan.materials)),skyPlate:uniform(maps.sky),
            relief:uniform(maps.surfaces),twigs:uniform(maps.leaf),woodland:uniform(maps.woodland),contact:uniform(maps.grounds),
            sunRay:uniform(new V3()),sunTint:uniform(new V3()),vault:uniform(new V3()),
            mistColour:uniform(new V3()),solar:uniform(0),sunPower:uniform(0),
            cloud:uniform(.26),sunset:uniform(0),daylight:uniform(1),lamps:uniform(0),
            obscurity:uniform(0),rain:uniform(0),snow:uniform(0),wet:uniform(0),
            frozen:uniform(false),ice:uniform(null),
            leaf:uniform(1),autumn:uniform(0),time:uniform(0),wind:uniform(new T.Vector2()),
            phase:uniform(0),shade:uniform(depth),depthStep:uniform(1/size),
            lightSpace:uniform(new T.Matrix4()),shadowOn:uniform(0),
            environment:uniform(null),useEnvironment:uniform(0),lakeMirror:uniform(null),
            mirrorSpace:uniform(new T.Matrix4()),useMirror:uniform(0),capturing:uniform(0),
            carA:uniform(new T.Vector4()),carB:uniform(new T.Vector4()),axle:uniform(new T.Vector2()),
            brake:uniform(new T.Vector2()),beams:uniform(0),arm:uniform(new T.Vector2()),parked:uniform(1),
            columnId:uniform(id('Road light')),pondId:uniform(id('Pond')),
            railingId:uniform(id('Balustrade')),glassId:uniform(id('Atrium')),timberId:uniform(id('Weathered oak')),
            plinthId:uniform(id('Satin plinth')),panelId:uniform(id('Monument panel')),
            screen:uniform(768)
        };
        this.sky=new T.Mesh(new T.SphereGeometry(50,38,22),new T.ShaderMaterial({
            uniforms:this.u,vertexShader:skyVertex,fragmentShader:skyFragment,
            side:T.BackSide,depthWrite:false,depthTest:true
        }));
        this.sky.renderOrder=5;
        this.sky.frustumCulled=false;
        this.depth=new T.ShaderMaterial({
            uniforms:{twigs:this.u.twigs,leaf:this.u.leaf},
            vertexShader:shadowVertex,fragmentShader:shadowFragment,side:T.DoubleSide,
            colorWrite:false,blending:T.NoBlending
        });
        const material=(layer=0,actor=0,transparent=false)=>{
            const m=new T.ShaderMaterial({
                uniforms:{...this.u,layer:uniform(layer),actor:uniform(actor),
                    ceilings:uniform(new T.Vector4(0,0,0,0)),lightsOn:uniform(new T.Vector4(0,0,0,0))},
                vertexShader:vertex,fragmentShader:fragment,defines:lite?{LITE:1}:{},
                side:T.DoubleSide,transparent,depthWrite:!transparent
            });
            m.forceSinglePass=true;
            return m;
        };
        const botanical=(crown,shadow)=>new T.ShaderMaterial({
            uniforms:this.u,
            vertexShader:woodVertex,fragmentShader:woodFragment,
            defines:{...(crown?{CROWN:1}:{}),...(shadow?{DEPTH_PASS:1}:{})},
            side:T.DoubleSide,colorWrite:!shadow,blending:T.NoBlending
        });
        this.plant=botanical(false,false);
        this.crown=botanical(true,false);
        this.plantDepth=botanical(false,true);
        this.crownDepth=botanical(true,true);
        this.normal=material();
        this.offices=new Map(offices.map(({mesh,ceilings,on},i)=>{
            const m=material();
            m.uniforms.ceilings.value.fromArray(ceilings);
            m.uniforms.lightsOn.value.fromArray(on);
            m.userData.office=i+1;
            return [mesh,m];
        }));
        this.earth=material(1);
        this.cars=[material(0,1),material(0,2)];
        this.spray=material(0,0,true);
        this.effects=new T.Group();
        this.drops=precipitation(this.u,lite?2900:8200);
        this.effects.add(this.drops);
        if(!lite){
            this.cubeMap=new T.WebGLCubeRenderTarget(tier===2?384:192,{
                generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter
            });
            this.cube=new T.CubeCamera(.25,4400,this.cubeMap);
            this.mirror=new T.PerspectiveCamera();
            this.reflected=new T.WebGLRenderTarget(768,432,{minFilter:T.LinearFilter});
        }
        this.dirty=true;
    }
    addLights(table){
        this.halo=haloLights(this.u,table);
        this.effects.add(this.halo);
    }
    set(s) {
        const u=this.u;
        const key=[Math.round(s.azimuth*2),Math.round(s.altitude*2),Math.round(s.crown*20),
                   Math.round(s.day*30),Math.round(s.cloud*10),s.wet,s.snow,s.frozen,s.mist,s.traffic].join('/');
        if(key!==this.key){this.key=key;this.dirty=true;}
        const d=s.day,over=ease((s.cloud-.24)/.79);
        const set=ease(1-Math.abs(s.altitude-2.68)/14.5);
        const warmth=set*(1-.76*over);
        const power=(1-over*.972)*ease((s.altitude+.92)/7.7);
        u.daylight.value=d;
        u.solar.value=Math.atan2(s.sun[0],-s.sun[2]);
        u.sunRay.value.fromArray(s.sun);
        u.sunPower.value=power*1.108;
        u.sunTint.value.set(1,.921,.808).lerp(new V3(1.34,.572,.211),warmth);
        u.vault.value.set(.051,.082,.152).lerp(new V3(.497+.272*over,.594+.213*over,.758+.086*over),d)
            .lerp(new V3(.592,.388,.36),warmth*.69);
        u.mistColour.value.set(.019,.04,.079).lerp(new V3(.531+.129*over,.66+.04*over,.842-.087*over),d)
            .lerp(new V3(.898,.463,.227),warmth*.69);
        u.wind.value.set(-Math.sin(s.bearing*Math.PI/180),Math.cos(s.bearing*Math.PI/180))
            .multiplyScalar(clamp(s.wind/10,.23,2.32));
        u.cloud.value=s.cloud;
        u.lamps.value=s.lamps;
        u.sunset.value=set;
        u.obscurity.value=1/2840+s.mist*s.mist/111+s.rain/1005+s.snow/1170;
        u.wet.value=s.wet;
        u.leaf.value=s.crown;
        u.autumn.value=s.autumn;
        u.snow.value=s.snow;
        u.frozen.value=s.frozen;
        u.ice.value=s.frozen?this.ice:null;
        u.rain.value=s.rain;
        u.parked.value=s.traffic?1:.12;
        u.beams.value=s.headlights;
        this.drops.visible=!!(s.rain||s.snow);
        this.drops.geometry.setDrawRange(0,Math.floor(this.drops.geometry.attributes.position.count*Math.max(s.rain,s.snow)));
    }
    move(t,cars) {
        const u=this.u;
        u.time.value=t%900;u.phase.value=(t%45)*Math.PI*2/45;
        u.arm.value.fromArray(cars.arms);
        u.screen.value=this.renderer.domElement.height;
        for(let i=0;i<2;i++){
            const c=cars.vehicles[i],spot=i?u.carB.value:u.carA.value;
            if(c)spot.set(c[0],-c[1],Math.cos(c[5]),-Math.sin(c[5]));
            else spot.set(9999,9999,0,0);
            u.axle.value.setComponent(i,c?.[2]||0);
            u.brake.value.setComponent(i,c?.[7]||0);
        }
        this.halo?.userData.traffic(cars.vehicles,!!cars.paints);
        if(this.halo)this.halo.visible=u.lamps.value>.005||u.beams.value>.01||cars.vehicles.length>0;
    }
    bake(scene,world,weather) {
        const u=this.u,r=this.renderer;
        const target=r.getRenderTarget?.();
        this.effects.visible=false;
        u.useMirror.value=0;
        u.environment.value=null;
        u.useEnvironment.value=0;
        u.shadowOn.value=0;
        if(u.sunPower.value>.043){
            const c=this.sun,focus=new V3(-10,4,-21);
            c.position.copy(focus).addScaledVector(u.sunRay.value,690);
            c.lookAt(focus);c.updateMatrixWorld(true);
            u.lightSpace.value.multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse);
            this.sky.visible=false;
            world.layout(c,weather,'shadow');
            if(this.tier===0)r.renderWorld(world,c,true);
            else{
                for(const m of world.root.children){
                    const current=m.material;
                    m.userData.beauty=current;
                    m.material=current===this.plant?this.plantDepth:current===this.crown?this.crownDepth:this.depth;
                }
                r.setRenderTarget(this.shadow);
                r.render(scene,c);
                r.setRenderTarget(target);
                for(const m of world.root.children)m.material=m.userData.beauty;
            }
            this.sky.visible=true;
            u.shadowOn.value=1;
        }
        if(this.cube){
            // A single low-frequency reflection probe looking across the
            // water. Actual sky and direct highlights are evaluated per pixel.
            const probe=this.cube;
            probe.position.set(-22,6.4,-27);
            probe.updateMatrixWorld(true);
            u.capturing.value=1;
            world.layout(probe,weather,'probe');
            probe.update(r,scene);
            u.capturing.value=0;
            u.environment.value=this.cubeMap.texture;
            u.useEnvironment.value=1;
        }
        this.effects.visible=true;
        this.dirty=false;
    }
    reflect(scene,world,camera,weather,force) {
        const u=this.u,r=this.renderer,p=camera.position;
        u.useMirror.value=0;
        if(!this.mirror || weather.frozen)return;
        // Keep the same reflection source through each camera move. In
        // particular, Roofscape starts outside the free camera's 156 m limit.
        if(world.shot && !world.shot.reflect)return;
        if(!world.shot && (p.y< -4.97 || p.y>66 || Math.hypot(p.x+45,p.z+67)>156))return;
        const direction=camera.getWorldDirection(new V3());
        if(!world.shot && direction.dot(new V3(-38,-5,-81).sub(p).normalize())<.49)return;
        if(!force && this.lastShot===world.shot && this.lastMatrix?.equals(camera.matrixWorld) && this.lastLens.equals(camera.projectionMatrix)){
            u.useMirror.value=1;
            return;
        }
        this.lastShot=world.shot;
        this.lastMatrix=camera.matrixWorld.clone();
        this.lastLens=camera.projectionMatrix.clone();
        const target=r.getRenderTarget(),cam=this.mirror;
        const w=this.tier===2?800:448;
        this.reflected.setSize(w,Math.min(990,Math.round(w/camera.aspect)));
        cam.copy(camera);
        cam.position.y=-10.04-p.y;
        direction.y=-direction.y;
        cam.up.set(0,-1,0);
        cam.lookAt(direction.add(cam.position));
        cam.updateMatrixWorld(true);
        // Clip the reflected scene at the waterline. An oblique near plane
        // keeps opaque geometry eligible for early depth rejection.
        const plane=new T.Plane(new V3(0,1,0),5.002).applyMatrix4(cam.matrixWorldInverse);
        const clip=new T.Vector4(plane.normal.x,plane.normal.y,plane.normal.z,plane.constant);
        const e=cam.projectionMatrix.elements;
        const far=new T.Vector4((Math.sign(clip.x)+e[8])/e[0],(Math.sign(clip.y)+e[9])/e[5],-1,(1+e[10])/e[14]);
        clip.multiplyScalar(2/clip.dot(far));
        e[2]=clip.x;e[6]=clip.y;e[10]=clip.z+1;e[14]=clip.w;
        cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
        u.mirrorSpace.value.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
        this.effects.visible=false;
        u.capturing.value=2;u.lakeMirror.value=null;
        world.layout(cam,weather,'mirror');
        r.setRenderTarget(this.reflected);
        r.render(scene,cam);
        r.setRenderTarget(target);
        u.lakeMirror.value=this.reflected.texture;
        u.capturing.value=0;u.useMirror.value=1;
        this.effects.visible=true;
    }
}

function haloLights(u,table) {
    const count=table.rows+2,geo=new T.BufferGeometry();
    const pts=new T.BufferAttribute(new Float32Array((count+8)*3),3).setUsage(T.DynamicDrawUsage);
    const type=new T.BufferAttribute(new Float32Array(count+8),1);
    for(let i=0;i<table.rows;i++){
        const [x,y,z,a,high]=column(table.values,i);
        const sign=x< -186 && y< -40 && y> -55;
        const reach=high?(sign?.326:1.103):0;
        pts.setXYZ(i,x+reach*Math.cos(a),z+(high?(sign?8.759:6.505):3.676),-y-reach*Math.sin(a));
    }
    pts.setXYZ(count-2,-122.38,3.534,61.284);
    pts.setXYZ(count-1,-121.75,-.633,62.557);
    for(let i=0;i<8;i++)type.setX(count+i,i<4?1:2);
    geo.setAttribute('position',pts);
    geo.setAttribute('lampKind',type);
    const sprite=new T.Points(geo,new T.ShaderMaterial({
        uniforms:u,transparent:true,depthWrite:false,blending:T.AdditiveBlending,
        vertexShader:`
        attribute float lampKind;
        uniform float screen,lamps,beams;
        uniform vec2 brake;
        varying vec3 hue;
        void main(){
            bool rear=lampKind>1.5;
            bool car=lampKind>.5;
            float stop=lampKind==3.?brake.x:lampKind==4.?brake.y:max(brake.x,brake.y);
            float intensity=car?(rear?max(stop*.61,beams*.35):beams):lamps;
            hue=(rear?vec3(1.,.063,.012):car?vec3(.827,.926,1.):vec3(1.,.707,.405))*intensity;
            vec4 p=viewMatrix*vec4(position,1.);
            float scale=screen*projectionMatrix[1][1]/max(1.,-p.z);
            gl_PointSize=clamp(scale*(car?.774:1.815),3.,car?61.:94.);
            gl_Position=projectionMatrix*p;
            gl_Position.z-=.061/max(1.,-p.z);
        }`,
        fragmentShader:`
        varying vec3 hue;
        void main(){
            float q=2.*length(gl_PointCoord-.5);
            gl_FragColor=vec4(hue,(.29*pow(max(0.,1.-q),3.)+.853*exp(-q*q*104.)));
        }`
    }));
    sprite.frustumCulled=false;sprite.renderOrder=8;
    let separate=false;
    sprite.userData.traffic=(vehicles,gate)=>{
        // A queued car can be braking while the driver ahead accelerates.
        // Use rear halos 3 and 4 for those independent brakes. Restore the
        // original lamp groups when leaving the lodge demonstration.
        if(gate!==separate){
            separate=gate;
            type.array.set(gate?[1,1,3,3,1,1,4,4]:[1,1,1,1,2,2,2,2],count);
            type.needsUpdate=true;
        }
        for(let i=0;i<vehicles.length;i++){
            const [x,y,z,,,yaw]=vehicles[i],a=Math.cos(yaw),b=Math.sin(yaw);
            let j=count+i*4;
            for(const direction of [1,-1])for(const side of [1,-1]){
                pts.setXYZ(j++,x+2.312*a*direction-.622*b*side,z+.665,-y-2.312*b*direction-.622*a*side);
            }
        }
        geo.setDrawRange(0,count+vehicles.length*4);
        pts.needsUpdate=true;
    };
    return sprite;
}
function precipitation(u,count) {
    const p=new Float32Array(count*3);
    for(let i=0;i<p.length;i++)p[i]=Math.random()*40.;
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.BufferAttribute(p,3));
    const effect=new T.Points(geo,new T.ShaderMaterial({
        uniforms:u,transparent:true,depthWrite:false,
        vertexShader:`
        uniform float time,screen,snow,daylight;
        uniform vec2 wind;
        varying float gain;
        void main(){
            bool flake=snow>.01;
            vec3 v=position;
            v.xz+=wind*time*(flake?.913:2.87);
            v.y-=time*(flake?.921+position.x*.01:12.2);
            if(flake)v.xz+=.422*sin(position.xy*2.3+time*2.);
            vec3 current=mod(v-cameraPosition+20.,40.)-20.;
            vec4 p=viewMatrix*vec4(current+cameraPosition,1.);
            gl_Position=projectionMatrix*p;
            gl_PointSize=clamp(screen*(flake?.037:.116)/max(1.,-p.z),2.,flake?7.:28.);
            gain=(1.-smoothstep(14.,21.,length(current)))*smoothstep(.418,4.,-p.z)*(.53+.39*daylight);
        }`,
        fragmentShader:`
        uniform float snow;
        varying float gain;
        void main(){
            vec2 s=gl_PointCoord-.5;
            float a=snow>.01?.81*(1.-smoothstep(.1,.47,length(s))):.48*(1.-smoothstep(.003,.09,abs(s.x-s.y*.173)))*(1.-smoothstep(.05,.48,abs(s.y)));
            gl_FragColor=vec4(.873,.941,1.,a*gain);
        }`
    }));
    effect.frustumCulled=false;effect.renderOrder=9;
    return effect;
}
