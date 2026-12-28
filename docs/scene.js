import { Scene, WebGLRenderer } from './vendor/engine.js';
import { World, download } from './world.js';
import { loadMaps, Lighting } from './lighting.js';
import { Navigation } from './navigation.js';

function performanceTier(gl){
    const ext=gl.getExtension('WEBGL_debug_renderer_info');
    const gpu=ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : '';
    if(/software|swiftshader|llvmpipe|softpipe|lavapipe/i.test(gpu))return 0;
    if(gl.getParameter(gl.MAX_TEXTURE_SIZE)<8192 ||
        (navigator.deviceMemory||8)<6 || matchMedia('(pointer: coarse)').matches)return 1;
    return 2;
}
export async function manifest(){
    const r=await fetch('./assets/campus.json?v=8');
    if(!r.ok)throw new Error('Campus plan unavailable');
    return r.json();
}
export async function init(canvas,plan,{progress,manual,ask,failure,tier:override}){
    if(!window.DecompressionStream || !window.Worker)throw new Error('Model decoder unavailable');
    const pref={antialias:true,alpha:false,powerPreference:'high-performance',preserveDrawingBuffer:false};
    // A canvas can only be bound to a single type of context. Test a tiny
    // separate surface before choosing the renderer for the actual view.
    const levels={portable:0,balanced:1,high:2};
    const requested=new URLSearchParams(location.search).get('graphics');
    const preferred=Object.hasOwn(levels,requested)?levels[requested]:undefined;
    let tier=override??preferred;
    if(tier===undefined){
        const test=document.createElement('canvas');
        test.width=test.height=1;
        const gl=test.getContext('webgl2',pref);
        tier=gl?performanceTier(gl):0;
        gl?.getExtension('WEBGL_lose_context')?.loseContext();
    }
    const context=tier?canvas.getContext('webgl2',pref):null;
    if(!context)tier=0;
    const renderer=tier?new WebGLRenderer({canvas,context,...pref}):
        await (await import('./portable.js')).software(canvas);
    let issue=false;
    renderer.debug.onShaderError=(gl,program,vertex,fragment)=>{
        console.error('3D shader',gl.getShaderInfoLog(vertex),gl.getShaderInfoLog(fragment),gl.getProgramInfoLog(program));
        issue=true;
    };
    canvas.addEventListener('webglcontextlost',event=>{
        event.preventDefault();
        failure(new Error('3D context lost'));
    });
    progress(6);
    let score=6;
    const bump=key=>progress(score+=({campus:20,landscape:15,reading:18})[key]||5);
    const [maps,...parts]=await Promise.all([loadMaps(bump),...Object.keys(plan.bundles).map(k=>download(k,bump))]);
    await new Promise(requestAnimationFrame);
    const scene=new Scene();
    const light=new Lighting(renderer,plan,maps,tier);
    const world=new World(parts,plan,light,tier);
    if(!tier)renderer.prepare(maps,plan,light);
    scene.add(world.root,light.sky,light.effects);
    const nav=new Navigation(canvas,plan,world,ask,manual);
    const camera=nav.camera;
    if(tier)renderer.setClearColor(0x91abc7);
    let width=0,height=0,resize=true;
    let scale=1,frameCount=0,elapsed=0;
    let climate=null,trafficAt=0,secondCar=true;
    const start=performance.now();
    const detail=fast=>{
        const w=canvas.clientWidth,h=canvas.clientHeight;
        if(w<1||h<1)return;
        if(resize)nav.resize(w,h);
        const budget=tier===2 ? (fast?2250000:4150000) : tier===1 ? (fast?975000:1890000) : fast?220000:805000;
        const factor=Math.min(devicePixelRatio||1,tier===0?1:2.2,Math.sqrt(budget/(w*h)))*(fast?scale:1);
        const x=Math.round(w*factor),y=Math.round(h*factor);
        if(x!==width || y!==height){renderer.setSize(width=x,height=y,false);}
        resize=false;
    };
    const sceneAPI={
        nav,tier,renderer,
        resize:()=>{resize=true;ask();},
        climate:s=>{
            climate=s;
            light.set(s);
            ask();
        },
        render(dt,now,mode,shotTime,still=false) {
            const film=mode==='film',visit=mode==='gate';
            const fast=(film || nav.moving || nav.flight || nav.orbit)&&!still;
            if(fast && !still && dt>0 && dt<.48){
                frameCount++;elapsed+=dt;
                if(frameCount>=32){
                    if(elapsed>1.44 && scale>.69)scale*=.895;
                    else if(elapsed<.76 && scale<1)scale=Math.min(1,scale*1.065);
                    frameCount=0;elapsed=0;
                }
            }
            detail(fast);
            nav.update(dt,film?shotTime:null);
            camera.updateMatrixWorld(true);
            if(!climate)return;
            const rolling=film||visit ? shotTime : (now-start)/1000;
            if(!visit && !film && now>trafficAt){
                // Add a single passing car in the morning and afternoon.
                // All cars are suppressed when the sun sets in Reading.
                const hour=Number(climate.local.slice(0,2));
                secondCar=!climate.description|| (hour>=7&&hour<10 || hour>=15&&hour<18);
                trafficAt=now+60000;
            }
            world.setMotion(rolling,mode,climate,secondCar,nav.cut);
            const refresh=light.dirty;
            if(refresh)light.bake(scene,world,climate);
            light.reflect(scene,world,camera,climate,refresh);
            world.layout(camera,climate,'main',Boolean(fast));
            if(tier)renderer.render(scene,camera);
            else renderer.renderWorld(world,camera,false,!fast);
            if(issue)throw new Error('3D shader unavailable');
        }
    };
    progress(91);
    await new Promise(requestAnimationFrame);
    return sceneAPI;
}
