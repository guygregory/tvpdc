import { PerspectiveCamera, OrbitControls, Vector3, Spherical, MathUtils } from './vendor/engine.js';
import { aerialShot, angle, blend, clamp, ease, filmFrame, filmShot, terrain, toWeb } from './motion.js';
import { clearances, eyeFloor } from './scenarios.js';

const fromSite=point=>new Vector3(...toWeb(point));
const reduce=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
const polar=(eye,aim)=>new Spherical().setFromVector3(eye.clone().sub(aim));
const NEAR=.114, AERIAL_NEAR=8;
const skyline=new Set(['Across the arc','Roofscape']);
// Stable across each pass, including on tall screens. At long ranges
// a street-level near plane cannot resolve the panel joints on the fuel
// buildings and flue housings. Preserve the original visit's framing.
const studyNear=new Map([
    ['Across the lake',16],['Lake frontage',5],['Office corner',1.2],
    ['Rooftop plant',14],['Service yard',14],['The whole site',18]
]);
export class Navigation {
    constructor(canvas, plan, world, ask, manual) {
        this.plan=plan;
        this.world=world;
        this.ask=ask;
        this.camera=new PerspectiveCamera(48,1,NEAR,9400);
        this.lens=32;
        this.cut=null;
        this.filming=false;
        this.controls=new OrbitControls(this.camera,canvas);
        Object.assign(this.controls,{
            enabled:false,minDistance:2.2,maxDistance:3150,
            minPolarAngle:.028,maxPolarAngle:2.08,
            zoomSpeed:1.15,rotateSpeed:.54,panSpeed:.772,
            screenSpacePanning:true
        });
        this.aim=this.controls.target;
        this.controls.addEventListener('start',()=>{manual();this.moving=true;});
        this.controls.addEventListener('end',()=>{this.moving=false;ask();});
        this.controls.addEventListener('change',()=>{
            if(this.driving)return;
            this.constrain();
            ask();
        });
        this.resize(canvas.clientWidth,canvas.clientHeight);
        this.place(plan.overview);
    }
    get position(){return this.camera.position;}
    get heading(){
        return Math.atan2(this.position.x-this.aim.x,this.position.z-this.aim.z);
    }
    resize(w,h) {
        this.camera.aspect=Math.max(.28,w/Math.max(1,h));
        this.focus(this.lens,this.cut?.[2]);
    }
    focus(lens,shot=null) {
        this.lens=lens;
        // Unlike the tour, a preset keeps its controls on screen. Give the
        // bridge and the base of the spray space above the row on wide phones.
        const a=this.cut?Math.min(2.12,this.camera.aspect):this.camera.aspect;
        const aerial=aerialShot(shot);
        // The high passes have clear foreground. Restore close focus
        // for free navigation at street level.
        this.camera.near=aerial?AERIAL_NEAR:skyline.has(shot)?4:studyNear.get(shot)??NEAR;
        if(aerial){
            // Fit Blender's full 36 mm horizontal frame, even in portrait.
            this.camera.fov=MathUtils.radToDeg(2*Math.atan(18/(a*lens)));
        }else{
            // The moving shots retain the original horizontal film gate.
            const gate=36/Math.max(1.32,shot?a:Math.min(2.12,a));
            let fov=2*Math.atan(gate/(2*lens));
            if(a<1.32)fov*=1+.58*clamp(1.32-a);
            if(shot==='On the water')fov=Math.max(fov,2*Math.atan(10/(a*lens)));
            this.camera.fov=Math.min(94,MathUtils.radToDeg(fov));
        }
        this.camera.updateProjectionMatrix();
    }
    freeDepth(){
        if(this.filming || this.cut)return;
        // Above the plant screens there is space for a deeper near plane.
        // Ease it back to street precision before approaching a building.
        const p=this.position;
        const height=Math.min(p.y,p.y-this.floor(p));
        const near=NEAR+15.886*ease(clamp((height-34)/40));
        if(near!==this.camera.near){
            this.camera.near=near;
            this.camera.updateProjectionMatrix();
        }
    }
    place(view,shot=null) {
        const [eye,target,lens]=view;
        this.position.copy(fromSite(eye));
        this.aim.copy(fromSite(target));
        this.focus(lens,shot);
        if(this.cut && shot==='Five buildings'){
            // Retain the exact aerial viewpoint. On short screens tilt down
            // a little towards the lake while keeping the roofs in frame.
            const amount=.24*clamp((this.camera.aspect-16/9)/.42);
            this.aim.x=blend(this.aim.x,this.position.x,amount);
            this.aim.z=blend(this.aim.z,this.position.z,amount);
        }else if(shot==='On the water'){
            // Match the 3.6 mm vertical shift of the film camera, keeping
            // both the crown and the splash in the frame on a wide screen.
            const p=this.position,d=Math.hypot(this.aim.x-p.x,this.aim.z-p.z);
            const shift=3.6+2.34*clamp((this.camera.aspect-16/9)/.84);
            this.aim.y=p.y+d*Math.tan(Math.atan2(this.aim.y-p.y,d)-Math.atan(shift/lens));
        }
        this.camera.lookAt(this.aim);
        this.ask();
    }
    floor(pos){return terrain(this.world.ground,pos.x,-pos.z);}
    constrain() {
        const p=this.position,a=this.aim;
        a.x=clamp(a.x,-4050,816);a.z=clamp(a.z,-2100,942);
        // The aerial camera aims a few centimetres below the sloping lawn.
        // During a preset flight keep the eye clear and let the target follow
        // its exact path, including on the last frame before landing.
        if(!this.flight)a.y=clamp(a.y,this.floor(a)+.03,143);
        const y=eyeFloor(this.world.ground,this.world.clearances??clearances(this.plan,'existing'),p);
        p.y=clamp(p.y,y,2170);
        if(p.distanceToSquared(a)>.0001)this.camera.lookAt(a);
    }
    stop(){
        this.flight=null;
        this.orbit=null;
        this.moving=false;
        // Release the film's distant clipping plane without changing the
        // field of view when somebody starts to drag or zoom in portrait.
        this.cut=null;
        if(this.filming){
            this.filming=false;
            this.focus(this.lens);
        }else{
            this.camera.near=NEAR;
            this.camera.updateProjectionMatrix();
        }
        this.ask();
    }
    goShot(title,fraction,jump=false) {
        const film=this.world.film||this.plan.film;
        const cut=film.find(s=>s[2]===title);
        const time=blend(cut[0],cut[1],fraction);
        this.go(filmFrame(film,time,cut),jump,cut);
    }
    go(view,jump=false,cut=null) {
        this.stop();
        const start=this.position.clone(),current=this.aim.clone(),lens=this.lens,fov=this.camera.fov;
        this.cut=cut;
        this.place(view,cut?.[2]);
        if(jump || reduce())return;
        const end=this.position.clone(),dest=this.aim.clone(),len=this.lens,endFov=this.camera.fov;
        const dist=start.distanceTo(end);
        if(dist<.05 && current.distanceTo(dest)<.1)return;
        const a=polar(start,current), b=polar(end,dest);
        this.cut=null;
        this.position.copy(start);this.aim.copy(current);
        this.lens=lens;
        this.camera.fov=fov;this.camera.near=NEAR;
        this.camera.updateProjectionMatrix();
        this.camera.lookAt(current);
        this.flight={
            a,b,current,dest,lens,len,fov,endFov,view,cut,start:performance.now(),
            duration:clamp(685+5.65*dist,680,2020),
            lift:clamp(current.distanceTo(dest)*.385,0,139)
        };
        this.ask();
    }
    lookNorth() {
        const p=polar(this.position,this.aim);
        p.theta=0;
        this.position.setFromSpherical(p).add(this.aim);
        this.constrain();
        this.ask();
    }
    zoom(factor) {
        const c=this.controls,r=this.position.distanceTo(this.aim);
        this.position.sub(this.aim).setLength(clamp(r*factor,c.minDistance,c.maxDistance)).add(this.aim);
        this.constrain();
        this.ask();
    }
    rotate(x,y){
        if(x)this.controls.rotateLeft(x);
        if(y)this.controls.rotateUp(y);
        this.ask();
    }
    auto(){
        this.stop();
        const p=polar(this.position,this.aim);
        this.orbit={a:p,t:0,raise:Math.min(p.phi,1.26),radius:Math.max(17,p.radius)};
        this.ask();
    }
    update(dt,seconds) {
        this.driving=true;
        try {
            if(seconds!==null){
                this.cut=null;
                this.filming=true;
                const film=this.world.film||this.plan.film;
                const shot=filmShot(film,seconds);
                this.place(filmFrame(film,seconds,shot),shot[2]);
                return;
            }
            const f=this.flight;
            if(f){
                const k=ease((performance.now()-f.start)/f.duration);
                if(k===1){
                    this.flight=null;
                    this.cut=f.cut;
                    this.place(f.view,f.cut?.[2]);
                    return;
                }
                const lift=f.lift*Math.sin(Math.PI*k)**1.55;
                this.aim.lerpVectors(f.current,f.dest,k);
                this.position.setFromSphericalCoords(
                    blend(f.a.radius,f.b.radius,k),blend(f.a.phi,f.b.phi,k),
                    f.a.theta+k*angle(f.b.theta-f.a.theta)
                ).add(this.aim);
                this.position.y+=lift;
                // The film and free cameras have different sensor fits.
                // Blend the actual projection to arrive without a final snap.
                this.lens=blend(f.lens,f.len,k);
                this.camera.fov=blend(f.fov,f.endFov,k);
                this.camera.updateProjectionMatrix();
                this.constrain();
            } else if(this.orbit){
                const o=this.orbit;
                o.t+=dt;
                const k=ease(o.t/3.5);
                this.position.setFromSphericalCoords(
                    blend(o.a.radius,o.radius,k),blend(o.a.phi,o.raise,k),o.a.theta+.102*o.t
                ).add(this.aim);
                this.constrain();
            }
        } finally {
            this.driving=false;
        }
    }
}
