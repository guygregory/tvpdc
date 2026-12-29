// Shared Three.js scene and camera with a second renderer for browsers
// without hardware acceleration. The freestanding module has no imports.
import { Vector3 } from './vendor/engine.js';
import { offices } from './offices.js';
import { kinds,tiles } from './shaders.js';
import { asset } from './resources.js';

const shadowSize=1536, capacity=1200000;
const frame=(exe,location,array)=>new Float32Array(exe.memory.buffer,location,array.length).set(array);

export async function software(canvas){
    const r=await fetch(asset('./portable.wasm?v=11'));
    if(!r.ok)throw Error('Software graphics unavailable');
    const {instance}=await WebAssembly.instantiate(await r.arrayBuffer());
    return new Portable(canvas,instance.exports);
}
class Portable {
    constructor(canvas,exe){
        this.domElement=canvas;
        this.ctx=canvas.getContext('2d',{alpha:false});
        if(!this.ctx)throw Error('Drawing surface unavailable');
        this.capabilities={maxTextureSize:2048};
        this.debug={};
        this.exe=exe;
        this.top=Number(exe.__heap_base.value);
        this.state=this.reserve(512);
        this.palette=this.reserve(256*32);
        this.sun=this.reserve(shadowSize*shadowSize*4);
        this.cbuf=this.reserve(4*capacity);
        this.base=this.reserve(12*capacity);
        this.saved=this.reserve(4*capacity);
        this.depth=this.reserve(12*capacity);
        this.model=this.reserve(64);
        this.placements=this.reserve(4*1024*1024);
        this.cache=new WeakMap();
        this.info={render:{frame:0}};
    }
    reserve(bytes){
        const start=this.top=(this.top+15)&~15;
        const n=this.top+=bytes;
        const memory=this.exe.memory;
        if(n>memory.buffer.byteLength)
            memory.grow(Math.ceil((n-memory.buffer.byteLength)/65536)+8);
        return start;
    }
    upload(data){
        const start=this.reserve(data.byteLength);
        new Uint8Array(this.exe.memory.buffer,start,data.byteLength)
            .set(new Uint8Array(data.buffer,data.byteOffset,data.byteLength));
        return start;
    }
    prepare(maps,plan,light){
        this.light=light;
        this.storeys=offices.flatMap(({ceilings,on})=>[...ceilings,...on]);
        const palette=[];
        for(const [,color,kind,rough,metal,map,scale] of plan.materials){
            for(let i=0;i<6;i+=2)palette.push((Number.parseInt(color.slice(i,i+2),16)/255)**2);
            palette.push(kinds.indexOf(kind),rough,metal,tiles.indexOf(map),scale);
        }
        frame(this.exe,this.palette,palette);
        const src=document.createElement('canvas');
        const c=src.getContext('2d',{willReadFrequently:true});
        const images=[
            ['woodland',1024,512],['leaf',512,512],['sky',1536,1152],['surfaces',768,768],['grounds',1024,1024],
            ['ice',1536,384],['horizon',1020,1020]
        ].map(([key,w,h])=>{
            src.width=w;src.height=h;
            c.drawImage(maps[key].image,0,0,w,h);
            return this.upload(c.getImageData(0,0,w,h).data);
        });
        src.width=src.height=1;
        this.contactAddress=images[4];
        this.contact=maps.grounds;
        const textures=this.upload(new Uint32Array(images));
        this.exe.configure(this.state,this.palette,textures,this.sun,this.base,this.saved);
    }
    changeLayout(){
        this.last=null;
        const contact=this.light.u.contact.value;
        if(this.contact===contact)return;
        this.contact=contact;
        const src=document.createElement('canvas');
        src.width=src.height=1024;
        const ctx=src.getContext('2d');
        ctx.drawImage(contact.image,0,0,1024,1024);
        const data=ctx.getImageData(0,0,1024,1024).data;
        new Uint8Array(this.exe.memory.buffer,this.contactAddress,data.length).set(data);
        src.width=src.height=1;
    }
    setSize(w,h){
        if(w*h>capacity)throw new Error('Canvas too large');
        this.last=null;
        this.width=this.domElement.width=w;
        this.height=this.domElement.height=h;
    }
    renderWorld(world,camera,shadow,fixed=false){
        const gl=this.exe;
        const u=this.light.u;
        const state=[
            ...camera.matrixWorld.elements,...u.lightSpace.value.elements,
            ...u.sunRay.value,...u.sunTint.value,...u.vault.value,...u.mistColour.value,
            u.sunPower.value,u.solar.value,u.daylight.value,u.cloud.value,u.sunset.value,
            u.leaf.value,u.autumn.value,u.snow.value,u.obscurity.value,u.wet.value,u.lamps.value,
            u.time.value,u.plinthId.value,u.panelId.value,u.glassId.value,
            u.railingId.value,...this.storeys,
            u.frozen.value?u.pondId.value:-1,...u.studyGlass.value
        ];
        frame(gl,this.state,state);
        world.root.updateMatrixWorld(true);
        const w=shadow?shadowSize:this.width,h=shadow?shadowSize:this.height;
        const m=camera.projectionMatrix.elements;
        const useCache=fixed && this.last && this.last.equals(camera.matrixWorld) &&
            this.lastLens.equals(camera.projectionMatrix) && this.key===this.light.key;
        if(!fixed)this.last=null;
        gl.begin(w,h,shadow?1:m[0],shadow?1:m[5],camera.near,this.depth,this.cbuf,
            shadow?1:useCache?2:0,u.shadowOn.value);
        let triangles=0,calls=0;
        const draw=mesh=>{
            const g=mesh.geometry;
            const a=g.attributes;
            const start=g.drawRange.start;
            const count=Math.min(g.drawRange.count,a.position.count-start);
            if(!count)return;
            let record=this.cache.get(a.position);
            if(!record){
                record=[this.upload(a.position.array),this.upload(a.stamp.array)];
                this.cache.set(a.position,record);
            }else if(mesh===world.plume)frame(gl,record[0],a.position.array);
            frame(gl,this.model,mesh.matrixWorld.elements);
            const repeated=!!mesh.instanceMatrix,n=repeated?mesh.count:1;
            if(repeated)frame(gl,this.placements,mesh.instanceMatrix.array.subarray(0,n*16));
            const actor=mesh.material===this.light.crown?1:mesh.material===this.light.plant?2:
                mesh.material===this.light.horizon?3:mesh.material===this.light.impeller?4:0;
            const office=mesh.material.userData.office||0;
            gl.draw(count,record[0]+12*start,record[1]+4*start,this.model,
                repeated?this.placements:0,n,actor|(office<<8));
            triangles+=n*count;
            calls++;
        };
        const pass=mobile=>{
            for(const mesh of world.root.children){
                if(!mesh.visible || fixed && mobile!==world.dynamic.has(mesh))continue;
                draw(mesh);
            }
        };
        if(!useCache){
            pass(false);
            if(shadow)return;
            if(fixed){
                gl.present(1);
                this.last=camera.matrixWorld.clone();
                this.lastLens=camera.projectionMatrix.clone();
                this.key=this.light.key;
            }
        }else gl.restore();
        if(fixed)pass(true);
        gl.present(fixed?2:0);
        const data=new Uint8ClampedArray(gl.memory.buffer,this.cbuf,4*w*h);
        this.ctx.putImageData(new ImageData(data,w,h),0,0);
        this.overlay(camera,u);
        this.info.render={frame:this.info.render.frame+1,triangles:triangles/3,calls};
    }
    overlay(camera,u){
        const c=this.ctx,w=this.width,h=this.height;
        const halo=this.light.halo,positions=halo.geometry.attributes.position;
        const vec=new Vector3();
        c.save();
        c.globalCompositeOperation='lighter';
        if(halo.visible)for(let i=0;i<halo.geometry.drawRange.count;i++){
            const strength=u.lamps.value;
            if(strength<.01)continue;
            vec.fromBufferAttribute(positions,i).applyMatrix4(camera.matrixWorldInverse);
            if(vec.z>=-.2)continue;
            const d=-vec.z;
            vec.applyMatrix4(camera.projectionMatrix);
            const x=(vec.x+1)*.5*w,y=(1-vec.y)*.5*h;
            if(!this.exe.lightAt(Math.floor(x),Math.floor(y),d))continue;
            const size=Math.min(51,Math.max(2.2,h*camera.projectionMatrix.elements[5]*.92/d));
            const g=c.createRadialGradient(x,y,0,x,y,size);
            const color='255,188,114';
            g.addColorStop(0,`rgba(${color},.9)`);
            g.addColorStop(.19,`rgba(${color},.15)`);
            g.addColorStop(1,`rgba(${color},0)`);
            c.globalAlpha=strength;c.fillStyle=g;c.fillRect(x-size,y-size,2*size,2*size);
        }
        const snow=u.snow.value,amount=snow||u.rain.value;
        if(amount>0){
            const t=u.time.value;
            c.globalAlpha=snow?.67:.25;
            c.fillStyle='#e6efff';
            for(let j=0;j<Math.ceil(w*h*amount/755);j++){
                const rate=(j%7)*.07+.68;
                const x=((j*17.618+238+t*rate*(.007+u.wind.value.x*.04))%1)*w;
                const y=((j*103.38+t*rate*(snow?.13:.95))%1)*h;
                c.fillRect(x,y,snow?rate*2:1,snow?rate*2:rate*6);
            }
        }
        c.restore();
    }
}
