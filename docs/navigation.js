import { PerspectiveCamera, OrbitControls, Vector3, Spherical, MathUtils } from './vendor/engine.js';
import { aerialShot, angle, blend, clamp, ease, edgeDistance, filmFrame, filmShot, terrain, toWeb } from './motion.js';

const fromSite=point=>new Vector3(...toWeb(point));
const reduce=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
const polar=(eye,aim)=>new Spherical().setFromVector3(eye.clone().sub(aim));
const NEAR=.114, AERIAL_NEAR=8;
const skyline=new Set(['Headquarters','Across the arc','Roofscape']);
export class Navigation {
    constructor(canvas, plan, world, ask, manual) {
        this.plan=plan;
        this.world=world;
        this.ask=ask;
        this.camera=new PerspectiveCamera(48,1,NEAR,9400);
        this.lens=32;
        this.front=0;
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
        this.place(plan.views[0][2]);
    }
    get position(){return this.camera.position;}
    get heading(){
        return Math.atan2(this.position.x-this.aim.x,this.position.z-this.aim.z);
    }
    resize(w,h) {
        this.camera.aspect=Math.max(.28,w/Math.max(1,h));
        this.focus(this.lens,this.cut?.[2],this.front,this.fullWidth);
    }
    focus(lens,shot=null,front=0,fullWidth=false) {
        this.lens=lens;
        this.fullWidth=fullWidth;
        this.front=front;
        // Unlike the tour, a preset keeps its controls on screen. Give the
        // bridge and the base of the spray space above the row on wide phones.
        const a=this.cut?Math.min(2.12,this.camera.aspect):this.camera.aspect;
        const aerial=aerialShot(shot);
        // At 400 m the neighbours' windows sit just 39 mm off the walls.
        // A street-level near plane rounds both to the same depth on phones.
        // The high passes have clear foreground. Keep the plane fixed within
        // each pass and restore close focus for the sign and free navigation.
        this.camera.near=aerial?AERIAL_NEAR:skyline.has(shot)?4:NEAR;
        if(aerial || fullWidth){
            // Fit Blender's full 36 mm horizontal frame, even in portrait.
            this.camera.fov=MathUtils.radToDeg(2*Math.atan(18/(a*lens)));
        }else{
            // The moving shots retain the original horizontal film gate.
            const gate=36/Math.max(1.32,shot?a:Math.min(2.12,a));
            let fov=2*Math.atan(gate/(2*lens));
            if(a<1.32)fov*=1+.58*clamp(1.32-a);
            // Keep at least 20 mm of the horizontal frame for the sign.
            if(shot==='Entrance')fov=Math.max(fov,2*Math.atan(10/(a*lens)));
            if(shot==='On the water')fov=Math.max(fov,2*Math.atan(10/(a*lens)));
            this.camera.fov=Math.min(94,MathUtils.radToDeg(fov));
            if(front){
                // Frame both wings of Building 1 from the exact title camera.
                // Give portrait screens a little less space on either side
                // and leave room above the bookmarks on wide phones.
                const width=clamp(.8+.3/a,1,1.22);
                const fit=2*Math.atan(18/(lens*Math.min(a*width,2.06)));
                this.camera.fov=blend(this.camera.fov,MathUtils.radToDeg(fit),front);
            }
        }
        this.camera.updateProjectionMatrix();
    }
    place(view,shot=null) {
        const [eye,target,lens]=view;
        this.position.copy(fromSite(eye));
        this.aim.copy(fromSite(target));
        this.focus(lens,shot,view===this.plan.views[1][2]?1:0);
        // Follow the sign throughout the rise, including above the height
        // of the entrance bookmark. Keep its base clear of the film controls.
        if(shot==='Entrance'){
            const width=2*lens/this.camera.projectionMatrix.elements[0];
            this.aim.z=blend(this.aim.z,37.449,clamp((36-width)/18));
            this.aim.y=blend(this.aim.y,-2.76,clamp((this.camera.aspect-2.24)/1.44));
        }else if(this.cut && shot==='Five buildings'){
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
        }else if(this.camera.aspect<1.16 && eye[0]<-201 && eye[1]<-40 && eye[2]<1){
            this.aim.x=blend(this.aim.x,-189.62,clamp((1.16-this.camera.aspect)*1.82));
            this.aim.z=blend(this.aim.z,37.45,clamp((1.16-this.camera.aspect)*1.82));
            this.aim.y=blend(this.aim.y,-2.61,clamp((1.16-this.camera.aspect)*1.82));
        }
        const gate=this.plan.gate.findIndex(view=>view[0]===eye);
        this.camera.userData.lodgeClearance=gate===2?35:16;
        if(gate===2){
            // Look over the woodland. Both queues fit between the bends,
            // with the start and end of each route outside the frame.
            this.position.set(-151,13,53);
            this.aim.set(-120,-2.47,62.42);
            this.focus(49.5,null,0,true);
        }else if(gate>=0){
            const amount=clamp((1.13-this.camera.aspect)*1.94);
            if(gate===0){
                // Pull back along the same approach so the second car can
                // stop behind the first without disappearing under the rail.
                this.position.lerp(this.aim,-.35);
                this.aim.x-=.87;this.aim.y-=1.35;this.aim.z-=2.36;
                this.aim.lerp(this.position,.1);
            }else{
                // Sight along both lanes. The lodge screens the distant
                // bend where cars join and leave the visible road.
                this.position.x-=7.32;this.position.z+=1.5;
                this.aim.z-=amount*1.18;
            }
            const a=this.camera.aspect;
            this.focus(gate===0?lens*.96*(1-amount*.125):blend(lens,20,amount));
            // Limit the visible half-width at unit distance to keep the start
            // of the approach off screen. The high car park camera can
            // also hide that corner below the bottom edge on wide screens.
            const width=gate===0 ? Math.max(.53,.46*a) : .87;
            const half=a*Math.tan(MathUtils.degToRad(this.camera.fov/2));
            if(half>width)this.focus(this.lens*half/width);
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
        let y=this.floor(p)+.73;
        if(p.y<27 && Math.abs(p.x)<192 && Math.abs(p.z)<193) {
            for(const poly of this.plan.buildings){
                const d=edgeDistance(poly,p.x,-p.z);
                if(d<5)y=Math.max(y,blend(y,22.8,ease(1-d/5)));
            }
        }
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
            this.focus(this.lens,null,this.front);
        }else{
            this.camera.near=NEAR;
            this.camera.updateProjectionMatrix();
        }
        this.ask();
    }
    goShot(title,fraction,jump=false) {
        const cut=this.plan.film.find(s=>s[2]===title);
        const time=blend(cut[0],cut[1],fraction);
        this.go(filmFrame(this.plan.film,time,cut),jump,cut);
    }
    go(view,jump=false,cut=null) {
        this.stop();
        const start=this.position.clone(),current=this.aim.clone(),lens=this.lens,front=this.front,fov=this.camera.fov;
        this.cut=cut;
        this.place(view,cut?.[2]);
        if(jump || reduce())return;
        const end=this.position.clone(),dest=this.aim.clone(),len=this.lens,endFront=this.front,endFov=this.camera.fov;
        const dist=start.distanceTo(end);
        if(dist<.05 && current.distanceTo(dest)<.1)return;
        const a=polar(start,current), b=polar(end,dest);
        this.cut=null;
        this.position.copy(start);this.aim.copy(current);
        this.lens=lens;this.front=front;
        this.camera.fov=fov;this.camera.near=NEAR;
        this.camera.updateProjectionMatrix();
        this.camera.lookAt(current);
        this.flight={
            a,b,current,dest,lens,len,front,endFront,fov,endFov,view,cut,start:performance.now(),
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
                const shot=filmShot(this.plan.film,seconds);
                this.place(filmFrame(this.plan.film,seconds,shot),shot[2]);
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
                this.front=blend(f.front,f.endFront,k);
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
