// Survey meshes retain the Blender coordinate system and metre scale. There
// is one basis change at the root. Repeated meshes use the same local axes
// and XYZ Euler convention as their Geometry Nodes placement points.
import * as T from './vendor/engine.js';
import { aerialShot, filmFrame, filmShot, toWeb, traffic } from './motion.js';
import { Fountain } from './fountain.js';
import { BarrierTraffic } from './barriers.js';
const vehicle=/^(Hatch|Estate|Saloon)-/;
const spray=/^(Crown|Ripples|Falling spray)/;
const geometry=data=>{
    const q=new T.BufferGeometry();
    q.setAttribute('position',new T.BufferAttribute(data.position,3));
    q.setAttribute('stamp',new T.BufferAttribute(data.stamp,4,true));
    if(data.face)q.setAttribute('normal',new T.BufferAttribute(data.face,3,true));
    q.computeBoundingSphere();
    q.userData.ranges=data.sizes.map(count=>count*3);
    q.userData.ranges.push((data.coarse??data.sizes[0])*3);
    return q;
};
function crown(plan,key){
    const tree=Number(key.slice(-2));
    const leaf=plan.materials.findIndex(m=>m[0]==='Leaf '+[1,4,5,2,10,3,6,9][tree]);
    const position=new Float32Array([-6.5,0,-1,6.5,0,-1,6.5,0,12,-6.5,0,-1,6.5,0,12,-6.5,0,12]);
    const stamp=new Uint8Array(24);
    for(let j=0;j<6;j++)stamp.set([leaf,255,tree,0],4*j);
    return geometry({position,stamp,sizes:[2,2,2]});
}
const countFor=(mesh,level)=>{
    mesh.geometry.setDrawRange(0,mesh.geometry.userData.ranges[level]);
};

// Use the camera curve's endpoints and true midpoint even on devices that
// skip the first frame or join the tour after a tab has been in the background.
function shotDetail(cuts,shot){
    const [start,end,title,[first],,[last]]=shot;
    const [middle]=filmFrame(cuts,(start+end)/2,shot);
    const eye=p=>new T.Vector3(...toWeb(p));
    const aerial=aerialShot(title);
    const bank=aerial || title==='Roofscape';
    return {first:eye(first),middle:eye(middle),last:eye(last),
        aerial,bank,reflect:bank || title==='On the water'};
}
export function download(name,callback) {
    return new Promise((resolve,reject)=>{
        const worker=new Worker(new URL('./decode.js?v=8',import.meta.url));
        const done=()=>{worker.terminate();clearTimeout(timer);};
        const timer=setTimeout(()=>{done();reject(new Error('Model download timed out'));},55000);
        worker.onerror=e=>{done();reject(new Error(e.message||'Model decoder failed'));};
        worker.onmessage=({data})=>{
            done();
            if(data.error)reject(new Error(data.error));
            else {callback(name);resolve(data.parts);}
        };
        worker.postMessage({name});
    });
}

export class World {
    constructor(groups,plan,light,tier) {
        this.plan=plan;this.light=light;this.tier=tier;
        this.shots=new Map(plan.film.map(s=>[s,shotDetail(plan.film,s)]));
        this.root=new T.Group();
        this.root.name='Thames Valley Park';
        this.root.rotation.x=-Math.PI*.5;
        this.terrain=[];
        this.index=new Map();
        this.library=new Map();
        this.actors=[];
        this.cells=[];
        this.batches=[];
        this.frustum=new T.Frustum();
        this.projection=new T.Matrix4();
        this.tables={};
        this.vehicles=[];
        this.paints=new Map();
        const parts=groups.flat();
        const poses=new Map();
        for(const p of parts)if(p.rows!==undefined) {
            if(p.name.startsWith('place/'))poses.set(p.name.slice(6),p);
            else this.tables[p.name]=p;
        }
        this.ground=this.tables.ground;
        for(const part of parts) {
            if(!part.position)continue;
            const {name}=part;
            // Replace the individual Blender preview meshes with one
            // time-resolved spray, including its splash at the lake surface.
            if(spray.test(name) && name!=='Crown')continue;
            if(name==='Crown')this.fountain=new Fountain(plan.materials.findIndex(m=>m[0]==='Jet'),tier);
            const g=geometry(name==='Crown'?this.fountain:part);
            if(name===plan.car.body || name===plan.car.wheel){this.library.set(name,g);continue;}
            if(poses.has(name)){this.library.set(name,name.startsWith('far-')?crown(this.plan,name):g);continue;}
            const material=spray.test(name)?light.spray:['terrain','valley'].includes(name)?light.earth:
                light.offices.get(name)??light.normal;
            // Use the botanical shader for the aerial grove's cutout leaves.
            const mesh=name==='filmGrove'?new T.InstancedMesh(g,light.plant,1):new T.Mesh(g,material);
            this.root.add(mesh);
            mesh.name=name+(part.tile?' '+part.tile:'');
            this.index.set(mesh.name,mesh);
            if(name==='filmGrove'){
                this.grove=mesh;
                mesh.visible=false;
            } else if(spray.test(name)) {
                mesh.position.set(-38,81,-5.02);
                this.plume=mesh;
                mesh.renderOrder=6;
                g.boundingSphere.set(new T.Vector3(0,0,1.5),5);
            } else if(name.startsWith('Arm ')){
                const pivot=plan.booms.find(p=>'Arm '+p.name===name);
                mesh.position.fromArray(pivot.pivot);
                mesh.rotation.order='ZYX';
                mesh.rotation.z=pivot.heading;
                this.actors.push(mesh);
            } else {
                const s=g.boundingSphere;
                const sphere=new T.Sphere(new T.Vector3(s.center.x,s.center.z,-s.center.y),s.radius);
                this.terrain.push({name,mesh,sphere,office:name.startsWith('office')});
                mesh.frustumCulled=false;
                mesh.matrixAutoUpdate=false;
            }
        }
        this.booms=plan.booms.map(b=>this.index.get('Arm '+b.name));
        this.prepareInstances(poses);
        for(let j=0;j<2;j++){
            const car=new T.Mesh(this.library.get(plan.car.body),light.cars[j]);
            car.name='On the road '+(j+1);
            for(const hub of plan.car.hubs){
                const wheel=new T.Mesh(this.library.get(plan.car.wheel),light.normal);
                wheel.position.fromArray(hub);
                car.add(wheel);
            }
            this.root.add(car);
            this.vehicles.push(car);
        }
        this.dynamic=new Set([this.plume,...this.vehicles,...this.actors]);
        if(this.grove)this.dynamic.add(this.grove);
        this.poses=[];
        light.addLights(this.tables.lamps);
        this.root.updateMatrixWorld(true);
    }

    // Rooms, roads and gardens are tiled already. Partition individual trees
    // and furniture separately so an orbit doesn't revisit the whole valley.
    prepareInstances(poses) {
        const frame=new T.Object3D(),cells=new Map(),counts=new Map();
        for(const [key,table] of poses){
            const tree=key.startsWith('canopy-'),mid=key.startsWith('cluster-');
            const far=key.startsWith('far-');
            const car=vehicle.test(key),hedge=key.startsWith('hedge-');
            const brush=key.startsWith('thicket-'),reed=key.startsWith('reed-');
            const id=key.slice(-2);
            const next=null,low=tree||mid?'far-'+id:null;
            const sqr=far?217:mid?92:48;
            const t=table.values;
            const role=tree?1:mid?2:far?3:car?4:brush?5:hedge?6:reed?7:8;
            const span=this.library.get(low||key).boundingSphere;
            for(const name of [key,next,low]){
                if(name)counts.set(name,(counts.get(name)||0)+table.rows);
            }
            const matrices=new Float32Array(table.rows*16);
            for(let j=0;j<table.rows;j++){
                const i=j*9;
                const x=t[i],y=t[i+1],z=t[i+2];
                const v=Math.floor(x/sqr),w=Math.floor(y/sqr);
                const index=sqr+'/'+v+'/'+w;
                if(!cells.has(index)){
                    const sphere=new T.Sphere(new T.Vector3((v+.5)*sqr,0,-(w+.5)*sqr),sqr*.735+(far?98:25));
                    cells.set(index,{sphere,items:[]});
                }
                frame.position.set(x,y,z);
                frame.rotation.set(t[i+3],t[i+4],t[i+5],'ZYX');
                frame.scale.set(t[i+6],t[i+7],t[i+8]);
                frame.updateMatrix();
                frame.matrix.toArray(matrices,j*16);
                const centre=span.center.clone().applyMatrix4(frame.matrix);
                const sphere=new T.Sphere(new T.Vector3(centre.x,centre.z,-centre.y),
                    span.radius*Math.max(t[i+6],t[i+7],t[i+8])+.45);
                cells.get(index).items.push({role,name:key,next,low,sphere,
                    data:matrices.subarray(j*16,j*16+16),seed:(x*27.497+y*91.111)%1});
            }
        }
        this.cells=Array.from(cells.values());
        const lookup=new Map();
        for(const [key,count] of counts) {
            const g=this.library.get(key);
            if(!g)throw new Error('Missing prototype '+key);
            if(key.startsWith('cluster-'))continue;
            const plant=/^(canopy|thicket|hedge|reed)-/.test(key);
            const mat=key.startsWith('far-')?this.light.crown:plant?this.light.plant:this.light.normal;
            const batch=new T.InstancedMesh(g,mat,count);
            batch.name=key;
            batch.count=0;batch.frustumCulled=false;batch.visible=false;
            batch.instanceMatrix.setUsage(T.DynamicDrawUsage);
            batch.matrixAutoUpdate=false;
            this.root.add(batch);
            this.batches.push(batch);
            lookup.set(key,batch);
        }
        for(const cell of this.cells)for(const item of cell.items){
            item.high=lookup.get(item.name);
            item.mid=lookup.get(item.next);
            item.far=lookup.get(item.low);
        }
    }

    carBody(paint){
        const body=this.library.get(this.plan.car.body);
        if(!paint)return body;
        // The mesh holds a palette index per vertex. Cache one variant per
        // finish for both renderers and leave the original film car intact.
        if(!this.paints.has(paint)){
            const colour=n=>this.plan.materials.findIndex(m=>m[0]==='Vehicle '+n);
            const original=colour(0),replacement=colour(paint);
            const copy=body.clone(),stamp=copy.attributes.stamp.array;
            for(let i=0;i<stamp.length;i+=4)if(stamp[i]===original)stamp[i]=replacement;
            this.paints.set(paint,copy);
        }
        return this.paints.get(paint);
    }
    setMotion(clock,mode,weather,second=true,cut=null) {
        // Fixed views from the film keep its trees, screened car parks and
        // reflections while the fountain and traffic run on the live clock.
        this.shot=this.shots.get(mode==='film'?filmShot(this.plan.film,clock):cut)??null;
        this.waterTime=clock;
        const atGate=mode==='gate' && !!weather.traffic;
        if(atGate!==!!this.barriers)this.last=null;
        if(atGate)this.barriers??=new BarrierTraffic(this.tables.gateLive);
        else this.barriers=null;
        const cars=this.barriers?this.barriers.sample(clock):traffic(this.tables,clock,mode,weather,second);
        this.poses=cars.vehicles;
        for(let i=0;i<2;++i) {
            const arm=this.booms[i];
            arm.rotation.x=this.plan.booms[i].angle*cars.arms[i];
            const p=this.poses[i];
            const mesh=this.vehicles[i];
            mesh.geometry=this.carBody(cars.paints?.[i]);
            mesh.visible=!!p;
            if(p){
                mesh.position.fromArray(p);
                mesh.rotation.set(p[3],p[4],p[5],'ZYX');
                // Both rims face out. The common wheel axis for forward
                // travel is +Y in body coordinates, including the right pair.
                mesh.children.forEach((wheel,k)=>{
                    const right=wheel.position.y<0;
                    const steer=k>=2?p[k+12]:0;
                    wheel.rotation.set(0,right?-p[10+k]:p[10+k],steer+(right?Math.PI:0),'ZYX');
                });
            }
        }
        this.light.move(clock,cars);
    }
    layout(camera,weather,pass='main',fast=false) {
        const probe=pass==='probe',depth=pass==='shadow',main=pass==='main';
        const lite=this.tier===0;
        const cost=main?this.tier:0;
        // The real camera still drives visibility, perspective and spray.
        // Distance thresholds stay fixed for both views of a shot, including
        // the trees on the far bank seen in the surface of the lake.
        const shot=(main || pass==='mirror')?this.shot:null;
        // From above, the lake reflects the banks, trees, bridge and sky.
        // Save a second draw of the campus and city. The lower fountain
        // camera still needs the distant buildings in its reflection.
        const bank=pass==='mirror' && shot?.bank;
        const eye=depth?new T.Vector3(-10,0,-21):(shot?.middle ?? camera.position);
        if(shot && lite)fast=true;
        if(this.grove)this.grove.visible=main && !!shot?.aerial;
        for(const car of this.vehicles)car.visible=main&&!!this.poses[this.vehicles.indexOf(car)];
        for(const arm of this.actors)arm.visible=main;
        const field=this.frustum;
        if(!probe)field.setFromProjectionMatrix(this.projection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
        this.plume.visible=!weather.frozen && (main || pass==='mirror') && eye.distanceToSquared(WATER)<360*360 &&
            field.intersectsSphere(SPRAY_BOUNDS);
        if(this.plume.visible){
            const p=camera.position;
            this.fountain.update(this.waterTime,p.x-WATER.x,WATER.z-p.z,p.y-WATER.y);
            this.plume.geometry.attributes.position.needsUpdate=true;
        }
        if(main && this.last===pass && this.lastShot===this.shot && this.fast===fast && this.hasTraffic===weather.traffic &&
            this.lastCamera.equals(camera.matrixWorld) && this.lastProjection.equals(camera.projectionMatrix))return;
        this.last=pass;
        if(main){
            this.lastShot=this.shot;
            this.lastCamera=camera.matrixWorld.clone();
            this.lastProjection=camera.projectionMatrix.clone();
            this.fast=fast;this.hasTraffic=weather.traffic;
        }
        for(const obj of this.terrain) {
            const {sphere,name,mesh,office}=obj;
            mesh.visible=false;
            if(bank && name!=='terrain' && name!=='trees' && name!=='lake')continue;
            if(!probe && !field.intersectsSphere(sphere))continue;
            const dst=eye.distanceTo(sphere.center);
            const margin=Math.max(0,dst-sphere.radius);
            if(depth && (['city','valley','terrain'].includes(name) || margin>324))continue;
            if(probe && (margin>487 || name==='city'))continue;
            if(!main && !depth && !probe && margin>799)continue;
            if(name==='city'&& margin>(lite?1320:cost===2?4100:2780))continue;
            if(name==='neighbours'&& margin>1480)continue;
            if(name==='gate'&& margin>(lite?226:450))continue;
            if(name==='gateway' && margin>(lite?125:284))continue;
            mesh.visible=true;
            let level=0;
            if(main){
                if(office)level=dst<(lite?86:135)?2:dst<(lite?177:376)?1:0;
                else if(['court','lake','trees','gateway'].includes(name))
                    level=margin<(lite?32:98)?2:margin<(lite?113:219)?1:0;
                else if(name==='neighbours')level=dst<135?1:0;
                if(lite && fast && margin>22)level=0;
            }
            if(office && (lite?margin>(fast?36:114):margin>470))level=3;
            if(lite){
                if((name==='gate'||name==='gateway') && margin>65)level=3;
                if((name==='court'||name==='lake') && margin>(fast?44:142))level=3;
                if(name==='neighbours' && margin>45)level=3;
                if(name==='city' && margin>(fast?650:1150))mesh.visible=false;
                if(eye.y<7 && margin>665 && name!=='valley')mesh.visible=false;
            }
            countFor(mesh,level);
        }
        for(const b of this.batches){b.count=0;b.userData.min=Infinity;}
        const near=main?(lite?(fast?0:31):cost===2?87:59):depth&&!lite?41:0;

        const far=main?(lite?1050:cost===2?2670:1650):depth?333:532;
        const shrub=main?(lite?(fast?48:87):cost===2?247:156):depth?230:73;
        const cars=main?(lite?(fast?136:244):cost===2?515:350):depth?282:244;
        const highest=Math.max(far,461);
        const origin=eye;
        // Two lodge cameras sit inside tree canopies. Keep their foreground
        // clear without changing the trees in Explore, the film or shadows.
        const clearance=main && this.barriers?camera.userData.lodgeClearance:0;
        for(const c of this.cells){
            if(!probe && !field.intersectsSphere(c.sphere))continue;
            if(c.sphere.distanceToPoint(origin)>highest)continue;
            for(const item of c.items) {
                if(!probe && !field.intersectsSphere(item.sphere))continue;
                const distance=item.sphere.center.distanceTo(origin),seed=Math.abs(item.seed);
                if(distance<clearance && (item.role===1 || item.role===5))continue;
                let batch=item.high;
                switch(item.role){
                    case 1: {
                        if(distance>far)continue;
                        // Keep the detailed tree if either end of the move
                        // also brings it close. Never draw two copies to fade.
                        const limit=near*(.91+.19*seed);
                        const close=shot && near>0 && (item.sphere.center.distanceToSquared(shot.first)<=limit*limit ||
                            item.sphere.center.distanceToSquared(shot.last)<=limit*limit);
                        if(distance>limit && !close)batch=item.far;
                        break;
                    }
                    case 2:
                        if(distance>far)continue;
                        batch=item.far;
                        break;
                    case 3:
                        if(distance>far)continue;
                        break;
                    case 4:
                        if(bank || distance>cars || (!weather.traffic&&seed>.075) || (lite&&fast&&distance>138&&seed>.54))continue;
                        break;
                    case 5:
                        if(distance>Math.min(96,shrub*1.1) || distance>35 && seed>(lite?.09:.185) || lite && seed>(fast?.035:.12))continue;
                        break;
                    case 6:
                        if(distance>shrub || (distance>near && seed>(lite?.33:.73)))continue;
                        break;
                    case 7:
                        if(distance>shrub*.91)continue;
                        break;
                    case 8:
                        if(distance>(lite?209:465))continue;
                        break;
                }
                batch.instanceMatrix.array.set(item.data,16*batch.count++);
                if(distance<batch.userData.min)batch.userData.min=distance;
            }
        }
        for(const b of this.batches) {
            b.visible=b.count>0;
            if(!b.visible)continue;
            const d=b.userData.min;
            const coarse=(lite && fast && vehicle.test(b.name) && d>40);
            // A nearer tree entering the frustum must not change the branch
            // count of every other visible tree sharing the same prototype.
            const plant=shot && b.material===this.light.plant;
            const level=(plant || d<(lite?27:67))?2:d<154?1:0;
            countFor(b,coarse?3:!main||fast&&lite?0:level);
            b.instanceMatrix.clearUpdateRanges();
            b.instanceMatrix.addUpdateRange(0,b.count*16);
            b.instanceMatrix.needsUpdate=true;
        }
    }
}
const WATER=new T.Vector3(-38,-5.02,-81);
const SPRAY_BOUNDS=new T.Sphere(new T.Vector3(-38,-3.52,-81),5);
