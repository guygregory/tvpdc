// Water in metres relative to the aerator, in the site's east/north/up axes.
// Use the same trajectories in the GPU renderer and the software fallback.
// Each short ribbon is the distance a droplet travels while the shutter is open.
import { DURATION, TAU, wrap } from './motion.js';

const gravity=9.81;
const steps=19;
const shutter=.375/24;
const corners=[[0,0],[1,0],[1,1],[0,0],[1,1],[0,1]];

export class Fountain {
    constructor(material,tier){
        let seed=92311;
        const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)>>>8)/16777216;
        const spread=()=>rand()+rand()+rand()-1.5;
        const perJet=[285,336,490][tier];
        this.jets=[];
        this.drops=[];
        // Central nozzle, a ring of nine high jets and a lower, wider crown.
        for(let i=0;i<32;i++){
            const high=i<10;
            const angle=.17+TAU*(high?(i-1)/9:(i-10)/22);
            const x=Math.cos(angle),y=Math.sin(angle);
            const start=i===0?0:high?.118:.267;
            const peak=i===0?4.1:high?3.18+.68*rand():1.68+.37*rand();
            const reach=i===0?.05:high?.57+.45*rand():2.86+.5*rand();
            const jet={x,y,start,peak,reach,angle};
            this.jets.push(jet);
            const count=i===0?perJet*3:high?Math.round(perJet*1.5):perJet;
            for(let j=0;j<count;j++){
                const splash=j%6===0;
                const dx=reach*x+.41*spread(),dy=reach*y+.41*spread();
                // An integer number of flights per loop avoids a discontinuity
                // at 45 s. Vary the pressure and entrained air between streams.
                const h=splash?.025+.107*rand():peak*(1+.145*spread());
                const cycles=Math.round(DURATION/Math.sqrt(8*Math.max(.02,h-(splash?0:.095))/gravity));
                const duration=DURATION/cycles;
                const x0=splash?dx:x*start,y0=splash?dy:y*start;
                this.drops.push({
                    x0,y0,z0:splash?.006:.19,
                    dx:splash?.44*spread():dx-x0,dy:splash?.44*spread():dy-y0,
                    rise:gravity*duration*duration/2,cycles,phase:rand(),
                    half:shutter/(2*duration),radius:(.005+.012*rand())*(tier===0?.83:1.86)
                });
            }
        }
        const segments=this.jets.length*steps+this.drops.length;
        this.position=new Float32Array(segments*18);
        this.face=new Int8Array(segments*18);
        this.stamp=new Uint8Array(segments*24);
        this.sizes=[segments*2,segments*2,segments*2];
        for(let j=0;j<segments;j++){
            const brightness=85+Math.round(rand()*170);
            for(let k=0;k<6;k++){
                const n=j*6+k;
                this.stamp.set([material,brightness,255*corners[k][0],255*corners[k][1]],n*4);
                this.face[n*3+2]=127;
            }
        }
        this.update(0,-10,8,3.8);
    }
    stripe(x,y,z,dx,dy,dz,width){
        // Build a strip around the 3D path, perpendicular to the viewing ray.
        const a=this.ex-x,b=this.ey-y,c=this.ez-z;
        let u=b*dz-c*dy,v=c*dx-a*dz,w=a*dy-b*dx;
        const scale=width/Math.sqrt(u*u+v*v+w*w+1e-12);
        u*=scale;v*=scale;w*=scale;
        const p=this.position;
        let i=this.cursor;
        p[i++]=x-u;p[i++]=y-v;p[i++]=z-w;
        p[i++]=x+dx-u;p[i++]=y+dy-v;p[i++]=z+dz-w;
        p[i++]=x+dx+u;p[i++]=y+dy+v;p[i++]=z+dz+w;
        p[i++]=x-u;p[i++]=y-v;p[i++]=z-w;
        p[i++]=x+dx+u;p[i++]=y+dy+v;p[i++]=z+dz+w;
        p[i++]=x+u;p[i++]=y+v;p[i++]=z+w;
        this.cursor=i;
    }
    update(seconds,ex,ey,ez){
        this.ex=ex;this.ey=ey;this.ez=ez;this.cursor=0;
        const clock=wrap(seconds,DURATION)/DURATION;
        const pressure=1+.012*Math.sin(clock*TAU*54);
        // The first part of the arc stays together, then breaks up into spray.
        for(const jet of this.jets){
            const {x,y,start,reach,peak,angle}=jet;
            let px=start*x,py=start*y,pz=.19;
            for(let j=1;j<=steps;j++){
                const u=j*.396/steps;
                const r=start+u*(reach-start);
                const wobble=.057*u*Math.sin(clock*TAU*101+angle*7-u*22);
                const nx=x*r-y*wobble,ny=y*r+x*wobble;
                const nz=(.19+4*(peak-.095)*pressure*u)*(1-u);
                this.stripe(px,py,pz,nx-px,ny-py,nz-pz,.043-.086*u);
                px=nx;py=ny;pz=nz;
            }
        }
        for(const d of this.drops){
            const birth=clock*d.cycles+d.phase;
            const t=birth-Math.floor(birth);
            const u=Math.max(0,t-d.half),v=Math.min(1,t+d.half);
            const z=(d.z0+d.rise*u)*(1-u),end=(d.z0+d.rise*v)*(1-v);
            const x=d.x0+d.dx*u+.15*u*u,y=d.y0+d.dy*u-.065*u*u;
            this.stripe(x,y,z,(d.dx+.15*(v+u))*(v-u),(d.dy-.065*(v+u))*(v-u),end-z,d.radius);
        }
    }
}
