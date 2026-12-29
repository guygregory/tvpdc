// Run with "node --test tests/site.mjs". Uses the public artefacts directly.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {gunzipSync} from 'node:zlib';
import {DURATION,filmFrame,filmShot,aerialShot,angle,edgeDistance,terrain,toWeb} from '../docs/motion.js';
import {studyViews,originalViews,stillPath} from '../docs/site-views.js';
import {activeLayers,clearances,eyeFloor,fromMap,toMap} from '../docs/scenarios.js';
import {Navigation} from '../docs/navigation.js';
import {cameraAt,stops} from '../docs/visit.js';
import {Fountain} from '../docs/fountain.js';
import {Score,soundtrack} from '../docs/score.js';
import {World} from '../docs/world.js';
import {Lighting} from '../docs/lighting.js';
import {offices} from '../docs/offices.js';
import {Box3,Euler,Raycaster,Vector3} from '../docs/vendor/engine.js';
import {atmosphere,sunshine,Weather} from '../docs/weather.js';

const path=name=>new URL('../docs/'+name,import.meta.url);
const text=name=>readFileSync(path(name),'utf8');
test('SEO, sharing and HTTPS links use the configured domain',()=>{
    const host=text('CNAME').trim();
    const base='https://'+host+'/';
    const page=text('index.html');
    assert.ok(page.includes('location.hostname === \''+host+'\''));
    assert.ok(page.includes('<link rel="canonical" href="'+base+'">'));
    assert.ok(page.includes('property="og:url" content="'+base+'"'));
    assert.ok(page.includes('property="og:image" content="'+base+'assets/overview.webp'));
});
const project=JSON.parse(text('assets/campus.json'));
const data={};
const geometry=[];
for(const [name,bytes] of Object.entries(project.bundles)) {
    const b=readFileSync(path('assets/'+name+'.bin'));
    assert.equal(bytes,b.length);
    const raw=gunzipSync(b);
    const begin=raw.readUInt32LE(0)+4;
    const records=JSON.parse(raw.subarray(4,begin).toString());
    for(const d of records) {
        if(d.rows===undefined){
            const palette=raw.subarray(begin+d.mat,begin+d.mat+d.faces);
            geometry.push({...d,palette,raw,begin});
            continue;
        }
        const values=new Float32Array(d.rows*d.width);
        for(let k=0;k<d.width;k++){
            let x=0;
            for(let j=0;j<d.rows;j++){
                x+=raw.readInt32LE(begin+d.data+(k*d.rows+j)*4);
                values[j*d.width+k]=x/d.unit;
            }
        }
        data[d.name]={...d,values};
    }
}
const day=atmosphere('day'),night=atmosphere('night');
const closeto=(v,w,t=1e-4)=>assert.ok(Math.abs(v-w)<=t,`${v} differs from ${w}`);
test('nine shared views and the original visit have matching stills and thumbnails',()=>{
    const page=text('index.html');
    assert.deepEqual(studyViews.map(v=>v[1]),project.study.views.map(v=>v[0]));
    for(const [key] of studyViews){
        const alternatives=[...Object.values(project.study.scenes),['existing','']];
        for(const thumb of [true,false]){
            assert.equal(new Set(alternatives.map(([id,finish])=>stillPath(key,id,finish,thumb))).size,6);
        }
    }
    assert.deepEqual(originalViews.map(v=>v[0]),['wide','fountain','building-2','building-3','building-4','building-5']);
    for(const [id] of [...studyViews,...originalViews]){
        for(const layout of ['existing','parameters','kv33','kv132'])for(const facade of ['fins','louvres']){
            for(const thumb of [true,false]){
                const file=stillPath(id,layout,facade,thumb);
                assert.ok(statSync(path('assets/'+file)).size>1000,file);
            }
        }
    }
    assert.match(page,/id="poster" src=".\/assets\/overview.webp/);
    assert.doesNotMatch(page,/id="(gate|begin|watch|gatePanel|start)"|title\.svg|view2[-.]/);
});
test('the source camera library and five complete office meshes',()=>{
    assert.deepEqual(project.views.map(x=>x[0]),['Overview','Lake',...Array.from({length:4},(_,i)=>'Building '+(i+2))]);
    assert.equal(project.buildings.length,5);
    assert.equal(project.booms.length,2);
    assert.equal(project.overview.length,3);
    assert.equal(project.materials.length<=256,true);
    for(let i=1;i<=5;i++){
        const building=geometry.find(m=>m.name==='office'+i);
        assert.ok(building.faces>(i===1||i===5?70000:40000));
    }
    for(let i=3;i<=6;i++){
        assert.ok(statSync(path('assets/thumb'+i+'.webp')).size>3000);
        assert.ok(statSync(path('assets/view'+i+'.webp')).size>70000);
    }
    for(const m of geometry){
        assert.equal(m.sizes[2],m.faces);
        assert.ok(m.coarse<=m.sizes[0] && m.sizes[0]<=m.sizes[1] && m.sizes[1]<=m.sizes[2]);
        assert.equal(m.palette.length,m.faces);
        assert.ok(m.palette.every(i=>i<project.materials.length));
    }
});
function meshData(d){
    function column(start,n,column){
        let total=0;
        const q=j=>d.raw[d.begin+start+n*(column*4+j)+i];
        let i=0,values=[];
        for(;i<n;i++){
            const v=q(0)|(q(1)<<8)|(q(2)<<16)|(q(3)<<24);
            total+=(v>>>1)^-(v&1);
            values.push(total);
        }
        return values;
    }
    const coords=[0,1,2].map(k=>column(d.xyz,d.vertices,k));
    const index=column(d.index,d.faces*3,0);
    return {coords,index};
}
function scenePart(m){
    const {coords,index}=meshData(m);
    const position=new Float32Array(index.length*3);
    index.forEach((v,i)=>{for(let k=0;k<3;k++)position[3*i+k]=coords[k][v]/m.unit;});
    return {...m,position,stamp:new Uint8Array(index.length*4)};
}
test('roundabout sign has a single 6.03 m facing sheet on each side',()=>{
    const d=geometry.find(m=>m.name==='gateway');
    const panel=project.materials.findIndex(a=>a[0]==='Monument panel');
    const indices=[];
    d.palette.forEach((m,i)=>{if(m===panel)indices.push(i);});
    assert.equal(indices.length,12);
    const {coords,index}=meshData(d);
    const length=(a,b)=>Math.hypot(...coords.map(q=>(q[a]-q[b])/d.unit));
    const faces=indices.map(i=>index.slice(3*i,3*i+3));
    const edges=faces.flatMap(v=>v.map((a,j)=>length(a,v[(j+1)%3])));
    const widths=edges.filter(v=>Math.abs(v-6.03)<.003);
    assert.equal(widths.length,8);
    assert.equal(new Set(faces.flat()).size,8);
});
test('entrance island has a lit keep-left arrow on both approaches and yellow flanks',()=>{
    const d=geometry.find(m=>m.name==='gateway');
    const {coords:[xs,ys,zs],index}=meshData(d);
    // Work in metres along and across the splitter island in gateway.py.
    const c=Math.cos(-.143),s=Math.sin(-.143);
    const points=xs.map((x,i)=>{
        const east=x/d.unit+208.595,north=ys[i]/d.unit+41.51;
        return new Vector3(s*east-c*north,c*east+s*north-3.92,zs[i]/d.unit+3.994);
    });
    const post=[];
    d.palette.forEach((m,i)=>{
        const face=index.slice(3*i,3*i+3).map(j=>points[j]);
        if(face.every(p=>Math.hypot(p.x,p.y)<.30 && p.z>0))
            post.push([...face,project.materials[m][0]]);
    });
    const {ray}=new Raycaster(),hit=new Vector3();
    // A ray from inside the casing should hit just one finish, with no
    // remnant of the old post or overlapping sheet under a marking.
    function sample(x,z,dx,dy,finish){
        ray.origin.set(x,0,z);
        ray.direction.set(dx,dy,0);
        const names=new Set();
        for(const [a,b,c,name] of post)
            if(ray.intersectTriangle(a,b,c,false,hit))names.add(name);
        assert.deepEqual([...names],['Bollard '+finish],`At ${x}, ${z} towards ${dx}, ${dy}`);
    }
    for(const side of [-1,1]){
        const front=(x,z,name)=>sample(side*x,z,0,-side,name);
        front(-.070,.695,'opal'); // Arrow tip
        front(.055,.817,'opal');  // Shaft
        front(.064,.694,'blue');
        front(-.061,.824,'blue');
        for(const x of [-.124,.124])for(const z of [.640,.884])front(x,z,'stud');
        front(0,.42,'yellow');
        for(const z of [.25,.80])sample(0,z,side,0,'yellow');
    }
    for(const label of ['opal','blue','yellow'])
        assert.equal(project.materials.find(m=>m[0]==='Bollard '+label)[2],'lamp');
});
test('Before has two walkways at rear paving level and three right-turning undercroft approaches',()=>{
    const links=project.study.existingLinks;
    assert.equal(links.length,2);
    assert.deepEqual(clearances(project,'existing').slice(5),links);
    const faces=[];
    for(const m of geometry.filter(d=>['court','terrain','office1','office2','office4'].includes(d.name))){
        const {coords:[xs,ys,zs],index}=meshData(m);
        const p=xs.map((x,k)=>new Vector3(x/m.unit,ys[k]/m.unit,zs[k]/m.unit));
        for(let i=0;i<m.faces;i++){
            const a=p[index[3*i]],b=p[index[3*i+1]],c=p[index[3*i+2]];
            if(a.x<-65||a.x>145||a.y<-100||a.y>120)continue;
            faces.push([a,b,c,project.materials[m.palette[i]][0]]);
        }
    }
    const {ray}=new Raycaster(),hit=new Vector3();
    const offices=[
        // Flank origin, floor, angle, approach centre samples and shutter station.
        [-39.6514,-54.1249,-.03,6.36,8.32,9.85,14.85],
        [27.364,-32.3527,.50,19.68,6.92,9.04,14.15],
        [100.4157,90.2798,1.15,77.64,5.10,7.63,14.65]
    ];
    for(const [i,[x,y,z,deg,entry,bend,station]] of offices.entries()){
        const s=Math.sin(deg*Math.PI/180),c=Math.cos(deg*Math.PI/180);
        const at=(u,v,h)=>new Vector3(x+c*u-s*v,y+s*u+c*v,z+h);
        const local=faces.filter(([p])=>Math.hypot(p.x-x,p.y-y)<49);
        function cast(origin,direction){
            ray.set(origin,direction);
            let distance=Infinity,finish;
            for(const [a,b,c,name] of local){
                if(ray.intersectTriangle(a,b,c,false,hit)&&hit.distanceTo(origin)<distance){
                    distance=hit.distanceTo(origin);
                    finish=name;
                }
            }
            assert.ok(finish,'Missing surface from '+origin.toArray());
            return [distance,finish];
        }
        const down=new Vector3(0,0,-1);
        let last=0;
        for(const [u,v] of [[entry,7.9],[bend,0],[bend,-6],[bend-1.4,-11],[4,-station],[1,-station]]){
            const p=at(u,v,0);
            const [depth,material]=cast(p,down);
            assert.equal(material,'Tarmac');
            assert.ok(depth>=last-.02&&depth<=3.47);
            closeto(terrain(data.ground,p.x,p.y),z-depth,.11);
            last=depth;
        }
        closeto(last,3.45,.01);
        for(const side of [-2.88,0,2.88]){
            const [depth,finish]=cast(at(.85,side-station,0),down);
            assert.equal(finish,'Tarmac');
            closeto(depth,3.45,.01);
            for(const h of [-3.07,-1.18]){
                const [distance,material]=cast(at(1,side-station,h),new Vector3(-c,-s,0));
                assert.equal(material,'Matte black');
                closeto(distance,.92,.02);
            }
        }
        if(i===2){
            // The B4 approach in the proposal is higher. Its own camera
            // grid must still cover the road outside the development.
            const p=at(1,-station,0);
            for(const id of ['kv33','kv132','parameters'])
                assert.ok(terrain(data['ground/'+id],p.x,p.y)>z-1);
            continue;
        }
        const {xy:[a,b,,d],top}=links[i];
        closeto(top,[4.09,4.59][i]);
        for(const t of [.2,.5,.8]){
            const point=v=>new Vector3(a[0]+t*(b[0]-a[0])+v*(d[0]-a[0]),
                a[1]+t*(b[1]-a[1])+v*(d[1]-a[1]),10);
            const floor=z+t*(top-3.59-z);
            // A pair of low hoods sits either side of the B2–B3 doors.
            const [rear,paving]=cast(point(t===.5 ? -.08 : -.35),down);
            assert.equal(paving,'Flag');
            closeto(10-rear,floor,.06);
            const [roof,material]=cast(point(.5),down);
            assert.equal(material,'Roof');
            closeto(10-roof,floor+3.38,.01);
            const front=point(1.28);
            assert.ok(10-cast(front,down)[0]<floor-1.7);
            const normal=point(0).sub(point(1)).normalize();
            for(const h of [-.42,-1.6]){
                front.z=floor+h;
                const [width,finish]=cast(front,normal);
                assert.equal(finish,'Granite');
                closeto(width,1.2,.01);
            }
        }
    }
});
test('Building 1 has two side-mounted rails, an open canopy and a flush revolving door',()=>{
    const d=geometry.find(m=>m.name==='office1');
    const {coords:[xs,ys,zs],index}=meshData(d);
    const angle=186.36*Math.PI/180,c=Math.cos(angle),s=Math.sin(angle);
    const pts=xs.map((x,i)=>{
        const east=x/d.unit+64.1,north=ys[i]/d.unit+56.85;
        return [c*east+s*north,c*north-s*east,zs[i]/d.unit+.03];
    });
    const rails=new Set(),plates=new Set(),drum=new Set(),blades=new Set();
    const near=(x,y)=>Math.abs(x-y)<.001;
    for(let i=0;i<d.faces;i++){
        const mat=project.materials[d.palette[i]][0];
        const tri=index.slice(3*i,3*i+3).map(k=>pts[k]);
        const span=Math.max(...tri.map(v=>v[0]))-Math.min(...tri.map(v=>v[0]));
        for(const [x,y,z] of tri){
            // No lobby glazing, posts or frames on either side of the landing.
            if(Math.abs(x)<2.78 && y> -1.76 && y<4.01 && z>.16 && z<3.55)
                assert.fail('Enclosure below the canopy at '+[x,y,z]);
            if(mat==='Slate' && near(span,10.608) && near(Math.abs(y-3.05),.052)){
                assert.ok(i<d.coarse);
                assert.ok(near(Math.abs(x),5.304));
                rails.add(Math.round(z*1000));
            }
            if(mat==='Zinc' && near(Math.abs(x),5.304) && near(Math.abs(y-3.05),.127))
                plates.add(Math.sign(x));
            if(mat.startsWith('Sign inlay '))assert.ok(y>2.83 && y<3);
            if(mat==='Zinc' && near(z,2.55) && near(Math.hypot(x,y-5.77),1.72))
                drum.add(y);
            if(mat==='Entrance glass' && near(Math.hypot(x,y-5.77),1.673))
                blades.add(Math.round(Math.atan2(y-5.77,x)*100));
        }
    }
    assert.deepEqual([...rails].sort(),[12878,12944,13256,13322]);
    assert.deepEqual([...plates].sort(),[-1,1]);
    closeto(Math.min(...drum),4.05,.001);
    closeto(Math.max(...drum),7.49,.001);
    assert.equal(blades.size,4);
});
test('both inner walls of each recessed entrance are mostly matte silver with inset windows',()=>{
    const silver=project.materials.findIndex(([name])=>name==='Matte silver');
    assert.ok(silver>=0 && project.materials[silver][3]>.55);
    const openings=[
        [1,-64.1,-56.85,186.36,5.4,4.05,15.41,2],
        [4,95.15,66.25,257.64,5.4,1.4,15.98,1],
        [5,95.6,128.15,280.83,5.65,5.9,15.98,3],
    ];
    for(const [id,e,n,angle,width,depth,height,bays] of openings){
        const mesh=geometry.find(m=>m.name==='office'+id);
        const {coords:[xs,ys,zs],index}=meshData(mesh);
        const c=Math.cos(angle*Math.PI/180),s=Math.sin(angle*Math.PI/180);
        const point=k=>{
            const x=xs[k]/mesh.unit-e,y=ys[k]/mesh.unit-n;
            return [c*x+s*y,c*y-s*x,zs[k]/mesh.unit];
        };
        const left={area:0,windows:0},right={area:0,windows:0};
        for(let i=0;i<mesh.faces;i++){
            const panel=mesh.palette[i]===silver;
            if(!panel && project.materials[mesh.palette[i]][0]!=='Vision 1')continue;
            const tri=index.slice(i*3,i*3+3).map(point);
            const side=Math.sign(tri[0][0]);
            const wall=side<0?left:right;
            if(!tri.every(([x,y])=>Math.abs(side*x-width-(panel?-.052:.102))<.001 && y>=0 && y<=depth))continue;
            const [[,a,b],[,d,f],[,g,h]]=tri;
            const area=-side*((d-a)*(h-b)-(f-b)*(g-a))*.5;
            assert.ok(area>0);
            if(panel){
                assert.ok(i<mesh.coarse);
                wall.area+=area;
            }else wall.windows++;
        }
        for(const wall of [left,right]){
            assert.ok(wall.area>depth*height*.57 && wall.area<depth*height*.8);
            assert.equal(wall.windows,4*bays*2);
        }
        closeto(left.area,right.area,.02);
    }
    for(const id of [2,3])assert.ok(!geometry.find(m=>m.name==='office'+id).palette.includes(silver));
});
test('the atriums on 1, 4 and 5 have continuous mullions and double-height top panes',()=>{
    // Measure the actual exported faces in entrance-local metres. The roof
    // slopes away from the centre so the 2:1 proportion is set at its apex.
    const entrances=[
        [1,-64.1,-56.85,-.03,186.36,5.4,4.05,7,12.2,16.78,1.31,2],
        [4,95.15,66.25,1.15,257.64,5.4,1.4,6,12.6,16.61,1.32,1],
        [5,95.6,128.15,.28,280.83,5.65,5.9,6,12.66,18.9,.41,2]
    ];
    for(const [id,e,n,base,angle,half,back,bays,width,eave,rise,power] of entrances){
        const mesh=geometry.find(m=>m.name==='office'+id);
        const {coords:[xs,ys,zs],index}=meshData(mesh);
        const c=Math.cos(angle*Math.PI/180),s=Math.sin(angle*Math.PI/180);
        const point=k=>{
            const x=xs[k]/mesh.unit-e,y=ys[k]/mesh.unit-n;
            return [c*x+s*y,c*y-s*x-back,zs[k]/mesh.unit-base];
        };
        const roof=x=>eave+rise*(1-(2*Math.abs(x)/width)**power);
        const posts=[],rails=[],glass=[];
        const shades=Array.from({length:bays},()=>new Set());
        for(let i=0;i<mesh.faces;i++){
            const material=project.materials[mesh.palette[i]][0];
            if(material!=='Mullion' && material!=='Atrium' && material!=='Bitumen')continue;
            const tri=index.slice(i*3,i*3+3).map(point);
            const x=tri.map(p=>p[0]),z=tri.map(p=>p[2]);
            const a=Math.min(...x),b=Math.max(...x),low=Math.min(...z),high=Math.max(...z);
            const at=y=>tri.every(p=>Math.abs(p[1]-y)<.00075);
            if(material==='Bitumen'){
                // The roof deck used to intersect the glass, producing a
                // broken black stripe across this row on mobile displays.
                assert.ok(!at(0) || b<=-half+.001 || a>=half-.001);
            }else if(material==='Atrium'){
                if(!at(0))continue;
                glass.push(tri);
                if(high>eave){
                    const bay=Math.floor(((a+b)/2+half)*bays/(2*half));
                    for(let j=0;j<3;j++)shades[bay].add(mesh.raw[mesh.begin+mesh.ao+3*i+j]);
                }
            }else if(at(-.0295) && high-low>10){
                assert.ok(i<mesh.coarse,'Keep each full-height post at mobile detail');
                closeto(b-a,.058,.001);
                posts.push([(a+b)/2,high]);
            }else if(at(-.028) && Math.abs(b-a-2*half)<.001){
                assert.ok(i<mesh.coarse,'Keep the transoms at mobile detail');
                closeto(high-low,.058,.001);
                rails.push((low+high)/2);
            }
        }
        // Two triangles form each bar's uninterrupted front face.
        assert.equal(posts.length,2*(bays+1));
        posts.sort(([a],[b])=>a-b).forEach(([x,top],j)=>{
            closeto(x,-half+2*half*Math.floor(j/2)/bays,.001);
            closeto(top,roof(x)+.01,.001);
        });
        rails.sort((a,b)=>b-a);
        const [sill,,below]=rails;
        closeto(roof(0)-sill,2*(sill-below),.002);
        const panes=glass.filter(tri=>tri.some(p=>p[2]>sill+.001));
        assert.ok(panes.length>=2*bays);
        for(const pane of shades)assert.equal(pane.size,1,'One exposure per pane');
        for(const tri of panes){
            closeto(Math.min(...tri.map(p=>p[2])),sill,.001);
            for(const [x,,z] of tri){
                if(z>sill+.001)closeto(z,roof(x),.001);
            }
        }
    }
});
test('the fountain rises, falls and loops on the same clock in both renderers',()=>{
    const jet=project.materials.findIndex(m=>m[0]==='Jet');
    assert.ok(jet>=0);
    for(const tier of [0,1,2]){
        const water=new Fountain(jet,tier);
        const draw=t=>water.update(t,-9.8,7.95,3.76);
        draw(27.5);
        const frame=water.position.slice();
        assert.equal(frame.length,water.sizes[0]*9);
        assert.ok(frame.every(Number.isFinite));
        assert.equal(water.stamp[0],jet);
        draw(27.5+1/24);
        let up=0,down=0,splash=0,peak=0;
        for(let i=2;i<frame.length;i+=18){
            if(frame[i]>1 && water.position[i]-frame[i]>.08)up++;
            if(frame[i]>1 && frame[i]-water.position[i]>.08)down++;
            if(frame[i]<.14 && Math.hypot(frame[i-2],frame[i-1])>2)splash++;
            peak=Math.max(peak,frame[i]);
        }
        assert.ok(up>500 && down>500 && splash>200);
        assert.ok(peak>3.9 && peak<5.3);
        draw(27.5+DURATION);
        assert.deepEqual(water.position,frame);
    }
});
test('the roundabout sign stands on the same lawn as the lakeside trees',()=>{
    let lawn=0,verge=0;
    for(const mesh of geometry.filter(m=>m.name==='terrain')){
        const {coords:[xs,ys],index}=meshData(mesh);
        for(let i=0;i<mesh.faces;i++){
            const a=index[3*i],b=index[3*i+1],c=index[3*i+2];
            const x=(xs[a]+xs[b]+xs[c])/(3*mesh.unit);
            const y=(ys[a]+ys[b]+ys[c])/(3*mesh.unit);
            // Sample the approach through the trees, behind SG-1 and along the rail.
            if((x>-214 && x<-170 && y>-24 && y<-4) ||
               (x>-201 && x<-176 && y>-38 && y<-18) ||
               (x>-191 && x<-177 && y>-41 && y<-38)){
                assert.equal(project.materials[mesh.palette[i]][0],'Lawn');
                lawn++;
            }
            if(x>-220 && x<-180 && y>-50 && y<-49.6){
                assert.equal(project.materials[mesh.palette[i]][0],'Grass');
                verge++;
            }
        }
    }
    assert.ok(lawn>150 && verge>5);
});
test('the raised kerb below the sign follows a continuous curve',()=>{
    const d=geometry.find(m=>m.name==='gateway');
    const {coords:[xs,ys],index}=meshData(d);
    // Measure the road-facing edge in the published mesh every half metre.
    const edge=[];
    for(let i=0;i<d.sizes[0];i++){
        if(project.materials[d.palette[i]][0]!=='Kerb')continue;
        for(let j=0;j<3;j++){
            const a=index[3*i+j],b=index[3*i+(j+1)%3];
            if(xs[a]===xs[b])continue;
            edge.push([xs[a]/d.unit,ys[a]/d.unit,xs[b]/d.unit,ys[b]/d.unit]);
        }
    }
    let previous,heading;
    // Begin just beyond the separate splitter island at the roundabout.
    for(let x=-204;x<=-168.5;x+=.5){
        const y=Math.min(...edge.filter(([a,,b])=>(x-a)*(x-b)<=0)
            .map(([a,u,b,v])=>u+(x-a)*(v-u)/(b-a)));
        assert.ok(Number.isFinite(y),`Gap in entrance kerb at ${x} m`);
        if(previous!==undefined){
            const angle=Math.atan2(y-previous,.5);
            if(heading!==undefined)assert.ok(Math.abs(angle-heading)<2*Math.PI/180,`Sharp bend at ${x} m`);
            heading=angle;
        }
        previous=y;
    }
});
test('all 27 yellow bars reach both curved edge lines and stop at the splitter island',()=>{
    const d=geometry.find(m=>m.name==='gateway');
    const {coords:[xs,ys],index}=meshData(d);
    const paint=project.materials.findIndex(([name])=>name==='Ochre stripes');
    const triangles=[];
    for(let i=0;i<d.sizes[0];i++){
        if(d.palette[i]===paint)triangles.push(index.slice(i*3,i*3+3));
    }
    for(const [x,y,angle] of [[-193.997,-45.024,-.076],[-181.83,-45.24,.14],[-205.72,-43.498,-.1]]){
        const c=Math.cos(angle),s=Math.sin(angle);
        const local=xs.map((v,i)=>{
            const dx=v/d.unit-x,dy=ys[i]/d.unit-y;
            return [dx*c+dy*s,dy*c-dx*s];
        });
        // Cut across each strip just inside both long edges as well as its centre.
        for(let j=-4;j<=4;j++)for(const offset of [-.073,0,.073]){
            const u=j*.38+offset,intervals=[];
            for(const tri of triangles){
                const ends=[];
                for(let k=0;k<3;k++){
                    const [a,b]=local[tri[k]],[p,q]=local[tri[(k+1)%3]];
                    if(a===p || (a-u)*(p-u)>0)continue;
                    const v=b+(q-b)*(u-a)/(p-a);
                    if(Math.abs(v)<10)ends.push(v);
                }
                if(ends.length>=2)intervals.push([Math.min(...ends),Math.max(...ends)]);
            }
            const runs=[];
            for(const [lo,hi] of intervals.sort(([a],[b])=>a-b)){
                const last=runs.at(-1);
                if(last && lo<last[1]+.002)last[1]=Math.max(last[1],hi);
                else runs.push([lo,hi]);
            }
            const position=`Bar ${j+5} at ${x} m`;
            // One continuous painted span plus the two outer yellow lines.
            assert.ok(runs.length===3 || (x< -200 && runs.length===4),position);
            for(const k of [0,runs.length-2])closeto(runs[k+1][0]-runs[k][1],.089,.035);
            if(runs.length===4)assert.ok(runs[1][1]>1 && runs[2][0]<2.1,position);
            assert.ok(runs.at(-2)[1]-runs[1][0]>5.7,position);
        }
    }
});
test('the lake tour loops continuously without the archive sign or entrance shots',()=>{
    const cuts=project.film;
    assert.equal(cuts.length,6);
    assert.equal(cuts[0][0],0);
    assert.equal(cuts.at(-1)[1],DURATION);
    assert.deepEqual(cuts.map(c=>c[2]),['Five buildings','Across the arc','On the water','NOW','Roofscape','The lake']);
    cuts.forEach(([start,end],i)=>{
        assert.deepEqual([start,end],[7.5*i,7.5*(i+1)]);
        assert.ok(statSync(path('assets/film/'+stops[i][0]+'.webp')).size>25000);
    });
    assert.deepEqual(filmFrame(cuts,DURATION),filmFrame(cuts,0));
    const lake=cuts.at(-1),reveal=cuts[0];
    assert.deepEqual(lake[5],reveal[3]);
    const incoming=lake[4].flat(),outgoing=reveal[4].flat();
    reveal[3].flat().forEach((v,i)=>closeto(v-incoming[i],outgoing[i]-v));
    for(let frame=0;frame<24*DURATION;frame++) {
        const [eye,aim,lens]=filmFrame(cuts,frame/24);
        assert.ok([...eye,...aim,lens].every(Number.isFinite));
        assert.ok(lens>15 && lens<100);
    }
});
test('the static campus retains two lowered arms and no driving tables or moving prototypes',()=>{
    assert.equal(project.version,4);
    for(const key of ['gate','car'])assert.equal(key in project,false);
    for(const key of ['gateFilm','gateLive','route'])assert.equal(key in data,false);
    assert.ok(!geometry.some(part=>['Road body','Road wheel'].includes(part.name)));
    for(const {name,pivot,heading} of project.booms){
        assert.equal(pivot.length,3);
        assert.ok(Number.isFinite(heading));
        assert.ok(geometry.find(m=>m.name==='Arm '+name)?.faces>0);
    }
});
const survey=JSON.parse(gunzipSync(readFileSync(path('../ThamesValleyPark/Construction/Data/reading.json.gz'))));
const carPark=id=>survey.find(([kind,way])=>kind==='land' && way===id)[3];
test('adjacent parked cars differ in silhouette and paint, including the outer decks',()=>{
    const cars=[];
    for(const {name,values,width} of Object.values(data)){
        const match=/^place\/(Saloon|Estate|Hatch)-(\d+)$/.exec(name);
        if(!match)continue;
        const [,body,n]=match;
        const hex=project.materials.find(([label])=>label==='Vehicle '+Number(n))[1];
        const rgb=Array.from(Buffer.from(hex,'hex'));
        for(let i=0;i<values.length;i+=width)cars.push({name,body,rgb,x:values[i],y:values[i+1]});
    }
    assert.equal(cars.length,241);
    let pairs=0;
    for(const [i,a] of cars.entries())for(const b of cars.slice(i+1)){
        const distance=Math.hypot(a.x-b.x,a.y-b.y);
        if(distance<10.5)assert.notEqual(a.name,b.name);
        if(distance>=6)continue;
        pairs++;
        assert.notEqual(a.body,b.body);
        assert.ok(Math.hypot(...a.rgb.map((v,j)=>v-b.rgb[j]))>=55);
    }
    assert.ok(pairs>=90);
});
test('the two car parks beyond Building 5 stay empty while its front court is in use',()=>{
    const cars=Object.values(data).filter(d=>/^place\/(Saloon|Estate|Hatch)-/.test(d.name));
    function occupied(id){
        const polygon=carPark(id);
        return cars.some(({values,width})=>{
            for(let i=0;i<values.length;i+=width){
                if(edgeDistance(polygon,values[i],values[i+1])<=0)return true;
            }
            return false;
        });
    }
    assert.equal(occupied(256100405),false);
    assert.equal(occupied(905915231),false);
    assert.equal(occupied(256100003),true);
});
function navigation(){
    const canvas=Object.assign(new EventTarget(),{
        clientWidth:1280,clientHeight:488,style:{},ownerDocument:new EventTarget(),getRootNode(){return this;}
    });
    return new Navigation(canvas,project,{},()=>{},()=>{});
}
test('each plotted feature has a finite, centred camera and photographic views keep their eye height',()=>{
    const places=JSON.parse(text('map/locations.json'));
    const {features,metadata:{origin}}=JSON.parse(text('map/data/site.geojson'));
    assert.equal(features.length,85);
    assert.deepEqual(Object.keys(places),features.map(f=>f.id));
    const nav=navigation();
    nav.world.ground={...data.ground,outer:data['valley-ground']};
    assert.equal(nav.world.ground.outer.step,10);
    for(const f of features){
        const place=places[f.id],photo=f.properties.layer==='photos';
        assert.equal(place.name,f.properties.name);
        for(const [w,h] of [[1280,720],[390,844]]){
            nav.resize(w,h);
            const frame=cameraAt(place,w/h);
            nav.go(frame,true);
            nav.camera.updateMatrixWorld();
            assert.ok(frame.flat().every(Number.isFinite));
            const centre=nav.aim.clone().project(nav.camera);
            closeto(centre.x,0);closeto(centre.y,0);
            if(photo){
                const [x,y]=f.geometry.coordinates;
                closeto(nav.position.x,x-origin[0]);closeto(nav.position.z,origin[1]-y);
                closeto(nav.position.y,place.eye);
                const direction=frame[1].map((v,i)=>v-frame[0][i]);
                closeto(Math.atan2(direction[0],direction[1])*180/Math.PI,place.bearing);
                // Drag or zoom must not snap the Thames Path camera to
                // the default datum or let the southern views go underground.
                closeto(nav.position.y-nav.floor(nav.position),f.properties.lensHeightM,.12);
                nav.constrain();
                closeto(nav.position.y,place.eye);
            }else{
                assert.ok(nav.position.y>40);
                closeto(nav.aim.x,place.at[0]);closeto(-nav.aim.z,place.at[1]);
            }
        }
    }
    nav.controls.dispose();
});
test('Fountain and Campus use film framing on arrival, after resize and by direct link',()=>{
    const nav=navigation(),original=globalThis.matchMedia;
    nav.world.ground=data.ground;
    try{
        globalThis.matchMedia=()=>({matches:false});
        for(const [w,h] of [[1920,1080],[390,844],[844,323],[1024,768],[667,285],[1280,360]]){
            nav.resize(w,h);
            for(const [title,phase,time] of [['On the water',.5,18.75],['Five buildings',0,0]]){
                nav.update(0,time);
                const eye=nav.position.clone();
                const filmAim=nav.aim.clone(),filmProjection=nav.camera.projectionMatrix.clone();
                nav.goShot(title,phase,true);
                nav.camera.updateMatrixWorld();
                const aim=nav.aim.clone(),projection=nav.camera.projectionMatrix.clone();
                if(w/h<=16/9){
                    closeto(filmAim.distanceTo(aim),0);
                    assert.ok(filmProjection.equals(projection));
                }else if(title==='Five buildings'){
                    const screen=p=>new Vector3(...toWeb(p)).project(nav.camera);
                    for(const ring of project.buildings){
                        for(const [x,y] of ring){
                            const p=screen([x,y,18.3]);
                            assert.ok(Math.abs(p.x)<.95 && p.y<.64);
                        }
                    }
                    for(const landmark of [[-38,81,-5.02],[-100.54,54.28,-4.7]]){
                        const p=screen(landmark);
                        assert.ok(Math.abs(p.x)<.95 && p.y>-.57);
                    }
                }
                const verify=()=>{
                    assert.equal(nav.cut,filmShot(project.film,time));
                    closeto(eye.distanceTo(nav.position),0);
                    closeto(aim.distanceTo(nav.aim),0);
                    projection.elements.forEach((v,i)=>closeto(v,nav.camera.projectionMatrix.elements[i],1e-6));
                };
                nav.go(project.views[5][2],true);
                nav.goShot(title,phase);
                const flight=nav.flight;
                flight.start-=flight.duration*.999;
                nav.update(.016,null);
                closeto(eye.distanceTo(nav.position),0,.01);
                closeto(aim.distanceTo(nav.aim),0,.01);
                flight.start-=5;
                nav.update(.016,null);
                assert.equal(nav.flight,null);
                verify();
                nav.resize(w,h);
                verify();
                const fov=nav.camera.fov;
                nav.stop();
                assert.equal(nav.cut,null);
                closeto(nav.camera.fov,fov);
                nav.goShot(title,phase,true);
                verify();
            }
        }
    }finally{
        if(original===undefined)delete globalThis.matchMedia;
        else globalThis.matchMedia=original;
        nav.controls.dispose();
    }
});
test('each cut keeps one tree shape, branch count and reflection source throughout the move',()=>{
    // Exercise the actual layout and reflected cameras without a GPU. Only
    // the campus trees can switch between full branches and a flat crown.
    const required=new Set(['Crown',...project.booms.map(b=>'Arm '+b.name)]);
    const parts=geometry.filter(m=>required.has(m.name)||/^(canopy|far)-/.test(m.name)).map(scenePart);
    const trees=Object.values(data).filter(d=>d.name.startsWith('place/canopy-'));
    const crowns=Object.values(data).filter(d=>d.name.startsWith('place/far-')).map(d=>({...d,rows:0}));
    const renderer={domElement:{height:720},capabilities:{maxTextureSize:4096},
        getRenderTarget(){},setRenderTarget(){},render(){}};
    const nav=navigation(),camera=nav.camera;
    for(const tier of [0,1,2]){
        const ice={};
        const light=new Lighting(renderer,project,{ice},tier);
        assert.equal(project.materials[light.u.pondId.value][0],'Pond');
        const world=new World([parts,trees,crowns,[data.lamps]],project,light,tier);
        for(const [time,mode] of [[0,'explore'],[6.25,'film'],[39,'film'],[943,'explore']]){
            world.setMotion(time,mode);
            assert.equal(world.vehicles,undefined);
            assert.equal(light.halo.geometry.drawRange.count,data.lamps.rows+2);
            for(const {name,pivot,heading} of project.booms){
                const arm=world.index.get('Arm '+name);
                assert.deepEqual(arm.position.toArray(),pivot);
                assert.deepEqual(arm.rotation.toArray().slice(0,3),[0,0,heading]);
                assert.equal(world.dynamic.has(arm),false);
            }
        }
        // Droplet motion has separate tests. Only its visibility matters here.
        world.fountain.update=()=>{};
        for(const [start,,title] of project.film){
            const shapes=new Map();
            const reflected=tier>0 && ['Five buildings','On the water','Roofscape','The lake'].includes(title);
            for(const [w,h] of [[1280,720],[390,844]]){
                nav.resize(w,h);
                for(const f of [0,12,30,54,72,78,79,92,105,119,145,165,179]){
                    const t=start+f/24;
                    nav.update(0,t);
                    camera.updateMatrixWorld();
                    world.setMotion(t,'film');
                    light.reflect(null,world,camera,day,false);
                    assert.equal(light.u.useMirror.value,Number(reflected),title+' at '+t);
                    world.layout(camera,day,'main',true);
                    const visible=new Set();
                    for(const b of world.batches){
                        const a=b.instanceMatrix.array;
                        for(let j=0;j<b.count;++j){
                            const key=a[16*j+12]+','+a[16*j+13];
                            const shape=b.name+'/'+b.geometry.drawRange.count;
                            assert.ok(!visible.has(key),'duplicate tree '+key);
                            visible.add(key);
                            if(shapes.has(key))assert.equal(shape,shapes.get(key),title+' at '+t+' tree '+key);
                            shapes.set(key,shape);
                        }
                    }
                }
            }
            if(title==='On the water'){
                const detailed=[...shapes.values()].filter(s=>s.startsWith('canopy-')).length;
                assert.ok(shapes.size>20 && detailed<shapes.size);
                if(tier)assert.ok(detailed>=4,title+' must retain nearby branches');
            }
        }
        // A free camera keeps distance-based detail and the reflection budget.
        for(const [time,mirror] of [[30,false],[36,true]]){
            nav.update(0,time);
            camera.updateMatrixWorld();
            world.setMotion(time,'free');
            light.reflect(null,world,camera,day,false);
            assert.equal(light.u.useMirror.value,Number(tier>0 && mirror));
        }
        // A live refresh can cross zero while the camera, sun and weather
        // code stay fixed. Both the cached backdrop and the spray must follow.
        nav.update(0,18.75);
        camera.updateMatrixWorld();
        const noon=new Date('2026-12-28T12:00:00Z');
        for(const temp of [0,-.1,0]){
            const live=atmosphere('live',{temperature_2m:temp,weather_code:0,cloud_cover:0,precipitation:0},noon);
            const previous=light.key;
            light.set(live);
            assert.notEqual(light.key,previous);
            assert.equal(light.u.frozen.value,temp<0);
            assert.equal(light.u.ice.value,temp<0?ice:null);
            let sprays=0;
            world.fountain.update=()=>sprays++;
            world.setMotion(18.75,'explore');
            light.reflect(null,world,camera,live,true);
            world.layout(camera,live);
            assert.equal(light.u.useMirror.value,Number(tier>0 && temp>=0));
            assert.equal(world.plume.visible,temp>=0);
            assert.equal(sprays>0,temp>=0);
        }
    }
    nav.controls.dispose();
});
test('the first two native bookmarks match the lake tour in the browser',()=>{
    for(const [i,time] of [[0,0],[1,18.75]]){
        const native=project.views[i][2].flat(),browser=filmFrame(project.film,time).flat();
        for(const [j,v] of native.entries())closeto(v,browser[j]);
    }
    assert.deepEqual(stops.map(c=>c[1]),project.film.map(c=>c[2]));
});
test('camera flights ease into the same projection as direct entry',()=>{
    const nav=navigation(),original=globalThis.matchMedia;
    try{
        globalThis.matchMedia=()=>({matches:false});
        nav.resize(390,844);
        const front=project.views[2][2],other=project.views[4][2];
        for(const view of [front,other]){
            nav.go(view);
            const f=nav.flight;
            f.start-=f.duration+1;
            nav.update(.016,null);
            assert.equal(nav.flight,null);
            const last=nav.camera.projectionMatrix.clone();
            const eye=nav.position.clone(),aim=nav.aim.clone();
            nav.go(view,true);
            last.elements.forEach((v,i)=>closeto(v,nav.camera.projectionMatrix.elements[i],1e-6));
            closeto(eye.distanceTo(nav.position),0);
            closeto(aim.distanceTo(nav.aim),0);
        }
    }finally{
        if(original===undefined)delete globalThis.matchMedia;
        else globalThis.matchMedia=original;
        nav.controls.dispose();
    }
});
test('distant glazing stays in front of the walls throughout the skyline passes',()=>{
    const nav=navigation(),camera=nav.camera;
    const street=camera.near;
    const points=[574580847,81141792].flatMap(id=>{
        const [,,info,ring]=survey.find(([kind,way])=>kind==='house' && way===id);
        return ring.flatMap(([x,y])=>[info.base,info.top].map(h=>new Vector3(...toWeb([x,y,h-42]))));
    });
    const view=new Vector3(),projection=new Vector3();
    const depth=z=>Math.round((projection.set(0,0,-z).applyMatrix4(camera.projectionMatrix).z+1)*.5*0xffffff);
    for(const [w,h] of [[844,322],[390,844]]){
        nav.resize(w,h);
        for(const [start,end,name] of project.film){
            if(!aerialShot(name) && !['Across the arc','Roofscape'].includes(name))continue;
            let plane;
            for(let f=start*24;f<end*24;f++){
                nav.update(0,f/24);
                camera.updateMatrixWorld();
                plane??=camera.near;
                assert.equal(camera.near,plane);
                for(const p of points){
                    const d=-view.copy(p).applyMatrix4(camera.matrixWorldInverse).z;
                    // The window bands in city.py are offset by 39 mm.
                    // Allow for depth quantisation and shader rounding at 24 bits.
                    assert.ok(depth(d)-depth(d-.039)>=6,`${name} at frame ${f+1}, ${d} m`);
                }
            }
        }
        nav.stop();
        assert.equal(camera.near,street);
        nav.update(0,15);
        assert.equal(camera.near,street);
    }
    nav.controls.dispose();
});
test('the two lake aerial shots fit all five buildings across screen sizes',()=>{
    const nav=navigation();
    // Include the full extents of every detail level, even projecting
    // parapets, sunshades and the below-ground corners of the foundations.
    const buildings=geometry.filter(m=>m.name.startsWith('office')).flatMap(m=>{
        const [xs,ys,zs]=meshData(m).coords.map(axis=>[
            axis.reduce((a,b)=>Math.min(a,b))/m.unit,axis.reduce((a,b)=>Math.max(a,b))/m.unit
        ]);
        return xs.flatMap(x=>ys.flatMap(y=>zs.map(z=>new Vector3(...toWeb([x,y,z])))));
    });
    assert.equal(buildings.length,5*8);
    const p=new Vector3();
    for(const [w,h] of [[1280,488],[1920,1080],[3440,1440],[3840,1080],[1280,1000],[768,1024],[390,844],[280,1000]]){
        nav.resize(w,h);
        for(const [start,end,name] of project.film){
            if(!aerialShot(name))continue;
            for(let f=start*24;f<end*24;f++){
                nav.update(0,f/24);
                nav.camera.updateMatrixWorld();
                closeto(nav.camera.projectionMatrix.elements[0],nav.lens/18);
                for(const point of buildings){
                    p.copy(point).project(nav.camera);
                    assert.ok(Math.abs(p.x)<.95 && Math.abs(p.y)<.94 && Math.abs(p.z)<1,
                        `${name} cropped at ${w}×${h}, frame ${f+1}`);
                }
            }
        }
    }
    nav.controls.dispose();
});
test('Cinematic excludes the empty car parks even on a wide phone',()=>{
    const nav=navigation();
    const camera=nav.camera;
    // Sample along the edges too. A strip can appear around the side of
    // Building 5 while both ends of that strip are hidden.
    const boundary=[];
    for(const polygon of [carPark(256100405),carPark(905915231)]){
        for(let i=1;i<polygon.length;i++){
            const [x,y]=polygon[i-1],[u,v]=polygon[i];
            const steps=Math.ceil(Math.hypot(u-x,v-y)/2);
            for(let k=0;k<steps;k++){
                const a=x+(u-x)*k/steps,b=y+(v-y)*k/steps;
                boundary.push(new Vector3(...toWeb([a,b,terrain(data.ground,a,b)+.05])));
            }
        }
    }
    // Trace against the lowest detail meshes, ignoring vertical cropping.
    // Only the two aerial shots can rely on the additional tree cover.
    function obstacles(name){
        const d=geometry.find(m=>m.name===name);
        const {coords,index}=meshData(d);
        const vertex=i=>new Vector3(...toWeb(coords.map(q=>q[i]/d.unit)));
        const groups=[];
        // Skip whole groups of nearby triangles when the ray misses their box.
        for(let i=0;i<d.coarse;i+=128){
            const faces=[];
            for(let j=i;j<Math.min(d.coarse,i+128);j++){
                if(project.materials[d.palette[j]][2]==='leaf')continue;
                faces.push(index.slice(3*j,3*j+3).map(vertex));
            }
            if(faces.length)groups.push({faces,box:new Box3().setFromPoints(faces.flat())});
        }
        return groups;
    }
    const walls=['office5','office4'].flatMap(obstacles);
    const screened=[...obstacles('filmGrove'),...walls];
    const {ray}=new Raycaster(),hit=new Vector3(),p=new Vector3();
    for(let frame=0;frame<24*DURATION;frame++){
        nav.update(0,frame/24);
        camera.updateMatrixWorld();
        const scale=camera.projectionMatrix.elements[0];
        closeto(scale,nav.lens/18);
        const cover=aerialShot(filmShot(project.film,frame/24)[2])?screened:walls;
        ray.origin.copy(camera.position);
        for(const point of boundary){
            p.copy(point).applyMatrix4(camera.matrixWorldInverse);
            if(Math.abs(p.x)*scale>=-p.z)continue;
            ray.direction.subVectors(point,ray.origin).normalize();
            const distance=ray.origin.distanceToSquared(point);
            const hidden=cover.some(({box,faces})=>ray.intersectsBox(box) &&
                faces.some(([a,b,c])=>ray.intersectTriangle(a,b,c,false,hit) &&
                    ray.origin.distanceToSquared(hit)<distance));
            assert.ok(hidden,`Exposed car park at frame ${frame+1}`);
        }
    }
    nav.stop();
    assert.ok(camera.projectionMatrix.elements[0]<nav.lens/18);
    nav.controls.dispose();
});
test('night lighting follows the actual floor elevations and keeps B2 and B3 dark',()=>{
    assert.equal(offices.length,5);
    const bases=[-.03,.50,1,1.15,.28];
    for(const [index,{mesh,ceilings,on}] of offices.entries()){
        assert.equal(mesh,'office'+(index+1));
        const part=geometry.find(g=>g.name===mesh);
        assert.ok(part && part.palette.some(i=>project.materials[i][2]==='interior'));
        const levels=index<3?[4.05,8.1,12.15,15.41]:[4.04,8.08,12.11,15.98];
        assert.equal(ceilings.length,levels.length);
        levels.forEach((z,k)=>closeto(ceilings[k],bases[index]+z));
        assert.deepEqual(on,[[1,0,0,0],[0,0,0,0],[0,0,0,0],[1,0,0,0],[1,0,0,0]][index]);
    }
    assert.equal(day.lamps,0);
    assert.equal(night.lamps,1);
});
test('clock, foliage, sunrise and daylight follow Reading, including BST',()=>{
    const summer=sunshine(new Date('2026-06-21T12:00:00Z'));
    const winter=sunshine(new Date('2026-12-21T12:00:00Z'));
    assert.equal(summer.local,'13:00');
    assert.equal(winter.local,'12:00');
    assert.ok(summer.altitude>61 && winter.altitude<16);
    assert.ok(summer.crown>.99 && winter.crown<.01);
    assert.ok(summer.sunrise<'05:00' && summer.sunset>'21:00');
    assert.ok(winter.sunrise>'08:00' && winter.sunset<'16:00');
    const drizzle={temperature_2m:7.6,precipitation:.2,weather_code:51,cloud_cover:93};
    const wet=atmosphere('live',drizzle,new Date('2026-12-21T09:30:00Z'));
    assert.ok(wet.rain>0 && wet.wet>0);
    const dark=atmosphere('live',drizzle,new Date('2026-12-21T18:00:00Z'));
    assert.equal(atmosphere('mist').crown,0);
    assert.equal(atmosphere('day').crown,1);
    assert.equal(dark.lamps,1);
    assert.equal(dark.temperature,8);
});
test('only Snow and live readings strictly below freezing ice over the lake',()=>{
    const reading=(temperature_2m,weather_code=0)=>({temperature_2m,weather_code,precipitation:0,cloud_cover:70});
    assert.equal(atmosphere('snow',reading(7)).frozen,true);
    for(const key of ['day','night','sunset','mist','rain'])
        assert.equal(atmosphere(key,reading(-5)).frozen,false);
    for(const t of [-5,-.1,-0,0,.1,7])
        assert.equal(atmosphere('live',reading(t)).frozen,t<0);
    assert.equal(atmosphere('live',reading(-.1)).temperature,-.1);
    assert.equal(atmosphere('live',null).frozen,false);
    const flurries=atmosphere('live',reading(1,71));
    assert.ok(flurries.snow>0 && !flurries.frozen);
});
test('weather caching rejects stale feeds and survives service or storage failures',async()=>{
    const fetch=globalThis.fetch;
    let n=0;
    const provider=hours=>async()=>{
        n++;
        return {ok:true,json:async()=>({utc_offset_seconds:0,current:{time:new Date(Date.now()-hours*3600000).toISOString().slice(0,16),
            temperature_2m:9,weather_code:0,cloud_cover:12,precipitation:0}})};
    };
    try{
        globalThis.fetch=provider(0);
        const w=new Weather(()=>{});
        await w.refresh();
        await w.refresh();
        assert.equal(n,1);
        assert.equal(w.status,'Live');
        globalThis.fetch=provider(4);
        await w.refresh(true);
        assert.equal(w.status,'Cached');
        globalThis.fetch=async()=>{throw Error('Disconnected');};
        const offline=new Weather(()=>{});
        await offline.refresh();
        assert.equal(offline.status,'Weather offline');
        assert.equal(offline.current,null);
    }finally{globalThis.fetch=fetch;}
});
test('each tour keeps its own music even if the other track arrives late',async t=>{
    const before=soundtrack('existing'),after=soundtrack('kv33');
    assert.equal(before,'./assets/synergy-in-motion-003352.mp3');
    assert.equal(createHash('sha256').update(readFileSync(path(before))).digest('hex'),
        'ab0452dbf61e8e23562e8942cadd7be2972f5fdfd87900aa7c80b7e048078012');
    assert.equal(after,'./assets/thames-valley-blueprint.mp3');
    assert.equal(createHash('sha256').update(readFileSync(path(after))).digest('hex'),
        '2483c1b727584ce69bcfef4e6f54811fc6d60de562b2c4b864f1fae9646d3dc4');
    const score=new Score(()=>{});
    const ctx={decodeAudioData:name=>({name})};
    let finish;
    const fetch=t.mock.method(globalThis,'fetch',async name=>({
        ok:true,arrayBuffer:()=>name===after?new Promise(resolve=>{finish=()=>resolve(name);}):name
    }));
    score.cue=after;
    const late=score.prepare(ctx);
    score.cue=before;
    await score.prepare(ctx);
    finish();
    await late;
    assert.equal(score.buffer.name,before);
    for(const layout of ['kv33','parameters','kv132']){
        score.cue=soundtrack(layout);
        score.buffer=null;
        await score.prepare(ctx);
        assert.equal(score.buffer.name,after);
    }
    assert.equal(fetch.mock.callCount(),2);
});

test('a slow audio download can join the tour after the device has started',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const score=new Score(()=>{});
    score.epoch=null;
    score.playing=true;
    let finish,started;
    score.prepare=()=>new Promise(resolve=>{finish=resolve;});
    score.context={
        resume:async()=>{},currentTime:20,state:'running',
        createGain:()=>({gain:{setValueAtTime(){},linearRampToValueAtTime(){}},connect(){}}),
        createBufferSource:()=>({
            playbackRate:{},connect:gain=>gain,start:(now,offset)=>{started=[now,offset];}
        })
    };
    const pending=score.connect();
    await Promise.resolve();
    t.mock.timers.tick(11000);
    assert.ok(Number.isFinite(score.epoch));
    assert.equal(score.muted,false);
    score.epoch=performance.now()-12000;
    score.buffer={duration:DURATION};
    finish();
    await pending;
    assert.equal(started[0],20);
    assert.ok(Math.abs(started[1]-12)<.25);
});

test('an unavailable audio device cannot start playing after the timeout',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const score=new Score(()=>{});
    score.epoch=null;
    score.playing=true;
    score.buffer={duration:DURATION};
    let resume;
    score.context={resume:()=>new Promise(done=>{resume=done;})};
    const pending=score.connect();
    t.mock.timers.tick(11000);
    assert.equal(score.muted,true);
    assert.ok(Number.isFinite(score.epoch));
    resume();
    await pending;
    assert.equal(score.source,undefined);
});

test('the software renderer is self-contained',async()=>{
    const wasm=await WebAssembly.compile(readFileSync(path('portable.wasm')));
    assert.deepEqual(WebAssembly.Module.imports(wasm),[]);
    assert.ok(WebAssembly.Module.exports(wasm).some(x=>x.name==='present'));
});
test('long louvres cannot project through the entrance in the software renderer',async()=>{
    const {instance}=await WebAssembly.instantiate(readFileSync(path('portable.wasm')));
    const gl=instance.exports;
    const w=1100,h=648,nav=navigation();
    const angle=28.888*Math.PI/180,c=Math.cos(angle),s=Math.sin(angle);
    const grid=(x,y,z)=>[x*c-y*s,x*s+y*c,z].map(n=>+n.toFixed(3));
    nav.resize(w,h);
    nav.place([grid(-40,-9.5,1.99),grid(-51.85,-20,4.68),20]);
    nav.camera.updateMatrixWorld();
    const g=geometry.find(d=>d.name==='dc-louvres');
    const {coords,index}=meshData(g);
    const xyz=[];
    // Render just the slats behind reception. They extend past the eye
    // plane but every *visible* fragment must lie beyond the lobby.
    for(let k=0;k<index.length;k+=3){
        const p=index.slice(k,k+3).map(i=>coords.map(a=>a[i]/g.unit));
        if(p.every(([x,y])=>y*c-x*s<-36.3)){
            for(const v of p)xyz.push(...toWeb(v));
        }
    }
    const state=Number(gl.__heap_base.value),model=state+512,vertices=model+64;
    const paint=vertices+xyz.length*4,depth=paint+xyz.length/3*4;
    gl.memory.grow(Math.ceil((depth+w*h*12)/65536));
    const buf=gl.memory.buffer;
    new Float32Array(buf,state,16).set(nav.camera.matrixWorld.elements);
    new Float32Array(buf,model,16).set([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
    new Float32Array(buf,vertices,xyz.length).set(xyz);
    gl.configure(state,paint,paint,0,0,0);
    const m=nav.camera.projectionMatrix.elements;
    gl.begin(w,h,m[0],m[5],nav.camera.near,depth,0,0,0);
    gl.draw(xyz.length/3,vertices,paint,model,0,1,0);
    const pixels=new Float32Array(buf,depth,w*h*3);
    let nearest=Infinity,count=0;
    for(let i=0;i<pixels.length;i+=3)if(pixels[i]){
        nearest=Math.min(nearest,1/pixels[i]);
        count++;
    }
    assert.ok(count>1000 && nearest>16,'Unexpected slat depth '+nearest+' in '+count+' samples');
});

test('registered drawing areas match the exported height zones and compound footprints',()=>{
    const raw=readFileSync(path('map/data/site.geojson'));
    const {study}=project;
    assert.equal(createHash('sha256').update(raw).digest('hex'),study.sourceHash);
    const sheets=new Map(JSON.parse(raw).features.map(f=>[f.id,f]));
    const [east,north,datum]=study.grid;
    const area=ring=>Math.abs(ring.slice(1).reduce((v,[x,y],i)=>{
        const [a,b]=ring[i];
        return v+(a-east)*(y-north)-(x-east)*(b-north);
    },0))/2;
    const drawingArea=g=>(g.type==='Polygon'?[g.coordinates]:g.coordinates)
        .reduce((sum,[outer,...holes])=>sum+area(outer)-holes.reduce((v,h)=>v+area(h),0),0);
    const roof=(name,z)=>{
        const g=geometry.find(m=>m.name===name);
        const {coords:[x,y,h],index}=meshData(g);
        let result=0;
        for(let i=0;i<index.length;i+=3){
            const a=index[i],b=index[i+1],c=index[i+2];
            if(h[a]!==Math.round(z*g.unit)||h[b]!==h[a]||h[c]!==h[a])continue;
            result+=Math.abs((x[b]-x[a])*(y[c]-y[a])-(x[c]-x[a])*(y[b]-y[a]));
        }
        return result/(2*g.unit**2);
    };
    const zones=new Map();
    for(const [id,z] of Object.entries(study.levels.tops)){
        const {geometry,properties}=sheets.get('parameters-'+id);
        closeto(z,properties.groundAOD+properties.relativeM-datum);
        zones.set(z,(zones.get(z)||0)+drawingArea(geometry));
    }
    // The model clips very small overlaps between neighbouring CAD fills.
    for(const [z,sqm] of zones)closeto(roof('dc-parameters',z),sqm,sqm*.005);
    for(const layout of ['kv33','kv132']){
        const sqm=drawingArea(sheets.get(layout+'-sub').geometry);
        closeto(roof('dc-grid-'+layout,study.levels.sub+.15),sqm,.1);
    }
});
test('submitted limits, pads and illustrative alternatives survive Blender export',()=>{
    const study=project.study;
    assert.deepEqual(study.grid,[474700,174200,42]);
    assert.deepEqual(study.levels,{main:.5,sub:3,tops:{halls:31,flues:31,admin:23,
        electrical:23,fuel:17,generators:17.5,tanks:10.5,sub:10.5}});
    assert.deepEqual(Object.keys(study.obstacles),['kv33','kv132','parameters']);
    for(const [id,figures] of Object.entries(study.counts)){
        assert.equal(figures.parking,72);
        assert.equal(figures.treeSymbols,{kv33:96,kv132:91,parameters:0}[id]);
        assert.ok(figures.joinError<.003);
        assert.ok(data['lamps/'+id].rows>=65);
        const grid=data['ground/'+id];
        // A second check in grid coordinates, independent of the diagram.
        closeto(terrain(grid,0,-70),.5);
        closeto(terrain(grid,106,-41),3);
        assert.ok(statSync(path('assets/grounds-'+id+'.webp')).size>10000);
        assert.ok(study.obstacles[id].every(v=>v.xy.length>=3 && Number.isFinite(v.top)));
    }
    const ceiling={office:23,halls:23,backup:31,fins:31,louvres:31,fuel:17,vessels:10.5,
        'grid-kv33':10.5,'grid-kv132':10.5,parameters:31};
    for(const [key,cap] of Object.entries(ceiling)){
        const entry=geometry.find(g=>g.name==='dc-'+key);
        const {coords}=meshData(entry);
        closeto(Math.max(...coords[2])/entry.unit,cap,.002);
    }
    assert.ok(study.lowerStrip>0&&study.roofArea>6000);
    for(const [tag,layer] of Object.entries(study.layers)){
        assert.ok(layer.source.length>5 && geometry.some(g=>g.name===tag),tag);
    }
});
test('layouts isolate buildings, placements, arms, light sources and treatments',()=>{
    const study=project.study;
    const existing=activeLayers('existing','fins');
    assert.deepEqual([...existing],['shared','existing']);
    assert.ok(!existing.has('proposed'));
    assert.equal(Object.keys(study.scenes).length,5);
    for(const [layout,facade] of Object.values(study.scenes)){
        const layers=activeLayers(layout,facade||'fins');
        const has=tag=>layers.has(study.layers['dc-'+tag].mode);
        const simple=layout==='parameters';
        assert.ok(!layers.has('existing') && layers.has('proposed'));
        for(const name of ['office1','office2','office3','Arm Arrival','Arm Departure','gate','court','terrain'])
            assert.ok(study.existingOnly.includes(name));
        for(const name of ['office4','office5','Crown','city','valley'])
            assert.ok(!study.existingOnly.includes(name));
        assert.equal(has('parameters'),simple);
        assert.equal(has('grid-kv33'),layout==='kv33');
        assert.equal(has('grid-kv132'),layout==='kv132');
        for(const k of ['office','halls','backup','fuel','vessels','reception'])assert.equal(has(k),!simple);
        for(const f of ['fins','louvres'])assert.equal(has(f),facade===f);
        assert.ok(has('ground-'+layout)&&has('site-'+layout)&&has('kept-terrain'));
        const parked=Object.values(data).filter(t=>/^add\/[^/]+\/(Hatch|Saloon|Estate)-/.test(t.name)&&
            layers.has(t.name.split('/')[1])).reduce((n,t)=>n+t.rows,0);
        assert.equal(parked,simple?131:150);
        assert.equal(fromMap(toMap(layout),layout==='kv132'?132:33),layout);
    }
});
test('the shared landscape joins the survey on all four sides with a single low-detail draw',()=>{
    const remote=geometry.filter(m=>m.name==='horizon');
    assert.equal(remote.length,1);
    const [m]=remote;
    assert.ok(m.faces<10000 && m.uv!==undefined);
    assert.ok(!project.study.existingOnly.includes(m.name));
    const texture=readFileSync(path('assets/horizon.webp'));
    assert.ok(texture.length<550000);
    assert.deepEqual(texture,readFileSync(path('../ThamesValleyPark/Construction/Data/horizon.webp')));
    const grid=data['valley-ground'];
    const [west,south]=grid.origin, east=west+grid.step*(grid.width-1), north=south+grid.step*(grid.rows-1);
    const margin=(x,y)=>Math.max(west-x,x-east,south-y,y-north);
    const rim=new Set();
    for(const tile of geometry.filter(g=>g.name==='valley')){
        const {coords:[xs,ys]}=meshData(tile);
        for(let i=0;i<xs.length;i++){
            const d=margin(xs[i]/tile.unit,ys[i]/tile.unit);
            assert.ok(d<=0,'Remove the former backdrop');
            if(d===0)rim.add([xs[i],ys[i]].join(','));
        }
    }
    assert.ok(rim.size>1400);
    const {coords:[x,y,z],index}=meshData(m);
    const uv=m.raw.subarray(m.begin+m.uv,m.begin+m.uv+6*m.faces);
    // Project the plan in metres and keep the byte-aligned UVs only on
    // the vertical roof and canopy sections. Check area in the XY plane.
    let area=0,profiles=0;
    for(let i=0;i<index.length;i+=3){
        const a=index[i],b=index[i+1],c=index[i+2];
        if(uv[2*i]||uv[2*i+1]){
            profiles++;
            for(let j=i;j<i+3;j++)assert.ok(uv[2*j]>=192 || uv[2*j+1]<=63);
            continue;
        }
        for(const v of [a,b,c]){
            assert.ok(margin(x[v]/m.unit,y[v]/m.unit)>=0);
            rim.delete([x[v],y[v]].join(','));
        }
        area+=Math.abs((x[b]-x[a])*(y[c]-y[a])-(x[c]-x[a])*(y[b]-y[a]))/(2*m.unit**2);
    }
    closeto(area,16000**2-(east-west)*(north-south),.05);
    assert.ok(profiles>1200 && profiles<2000);
    assert.equal(rim.size,0,'Join every mapped edge vertex');
    assert.ok(Math.max(...z)/m.unit>100 && Math.min(...z)/m.unit< -9);
});
test('turning through grid north keeps all visible landscape vertices in the draw range',()=>{
    const parts=geometry.filter(m=>m.name==='Crown'||m.name==='horizon').map(scenePart);
    const renderer={domElement:{height:720},capabilities:{maxTextureSize:4096}};
    const light=new Lighting(renderer,project,{},1);
    const world=new World([parts,[data.lamps]],project,light,1);
    const mesh=world.index.get('horizon'),point=new Vector3();
    const positions=mesh.geometry.attributes.position;
    const nav=navigation(),eye=project.study.views[0][2][0];
    nav.resize(1280,720);
    for(const degrees of [350,0,10,85,142,215,270]){
        const bearing=degrees*Math.PI/180;
        nav.place([eye,[eye[0]+1000*Math.sin(bearing),eye[1]+1000*Math.cos(bearing),eye[2]],36]);
        nav.camera.updateMatrixWorld();
        world.layout(nav.camera,night);
        assert.ok(mesh.visible);
        const {start,count}=mesh.geometry.drawRange;
        assert.ok(start%3===0 && count%3===0 && start+count<=positions.count);
        let visible=0;
        for(let i=0;i<positions.count;i++){
            point.set(positions.getX(i),positions.getZ(i),-positions.getY(i));
            if(!world.frustum.containsPoint(point))continue;
            visible++;
            assert.ok(i>=start && i<start+count,'Clipped a visible point facing '+degrees+' degrees');
        }
        assert.ok(visible>0);
    }
    nav.controls.dispose();
});
test('voltage changes only replace trees at the eastern turning head',()=>{
    const {features,metadata:{origin}}=JSON.parse(text('map/data/site.geojson'));
    const points=id=>features.find(f=>f.id===id).geometry.coordinates;
    const local=([x,y])=>[x-origin[0],y-origin[1]];
    const road=points('kv132-service')[0].map(local);
    const margin=[road,points('kv33-service')[0].map(local),points('kv132-sub')[0].map(local)];
    const trees={illustration:[],kv33:[],kv132:[]};
    for(const {name,values,rows,width} of Object.values(data)){
        const [kind,layer,key]=name.split('/');
        if(kind!=='add'||!Object.hasOwn(trees,layer))continue;
        for(let i=0;i<rows;i++){
            const pose=values.slice(i*width,(i+1)*width);
            const [x,y]=pose;
            if(key.startsWith('canopy-'))trees[layer].push([x,y]);
            if(layer==='illustration')continue;
            // Cars, reeds and the other planting must share a single set
            // of transforms including prototype, height, rotation and scale.
            assert.match(key,/^(canopy|thicket)-/);
            assert.ok(margin.some(ring=>edgeDistance(ring,x,y)<6),
                'Unrelated '+name+' placement changed at '+[x,y]);
        }
    }
    assert.equal(project.study.layers['dc-site-common'].mode,'illustration');
    assert.equal(trees.illustration.length,193);
    for(const [id,count] of [['kv33',7],['kv132',3]]){
        assert.equal(trees[id].length,count);
        const stats=project.study.counts[id];
        assert.equal(stats.retainedCanopies+stats.plantedTrees,trees.illustration.length+count);
        const symbols=points(id+'-trees').map(local);
        for(const [x,y] of trees[id]){
            assert.ok(symbols.some(([u,v])=>Math.hypot(x-u,y-v)<.002));
            const distance=edgeDistance(road,x,y);
            assert.ok(id==='kv33'?distance<0:distance>1.9 && distance<5);
        }
    }
});
test('switching at a fixed camera replaces the visible meshes, lamps and contact texture',()=>{
    const names=new Set(['Crown','horizon','office1','dc-halls','dc-grid-kv33','dc-grid-kv132','dc-parameters',
        'dc-fins','dc-louvres',...project.booms.map(b=>'Arm '+b.name)]);
    const parts=geometry.filter(m=>names.has(m.name)).map(scenePart);
    const tables=Object.values(data).filter(d=>/^(lamps|ground|valley-ground)(\/|$)/.test(d.name));
    const renderer={domElement:{height:720},capabilities:{maxTextureSize:4096}};
    const maps=Object.fromEntries(['grounds','grounds-kv33','grounds-kv132','grounds-parameters']
        .map(id=>[id,{id}]));
    const light=new Lighting(renderer,project,maps,1);
    light.set(night);
    const world=new World([parts,tables],project,light,1);
    const nav=navigation(),camera=nav.camera;
    nav.resize(1280,720);
    nav.place(project.study.views[0][2]);
    camera.updateMatrixWorld();
    const sun=light.u.sunRay.value.clone(),pose=camera.matrixWorld.clone();
    const horizon=world.index.get('horizon');
    assert.equal(horizon.material,light.horizon);
    // The tight culling boxes use the same axis change as the root.
    const vertex=new Vector3();
    for(const {mesh,bounds} of world.terrain){
        const p=mesh.geometry.attributes.position;
        for(let j=0;j<p.count;j++){
            vertex.set(p.getX(j),p.getZ(j),-p.getY(j));
            assert.ok(bounds.containsPoint(vertex),mesh.name);
        }
    }
    for(const [id,finish] of [...Object.values(project.study.scenes),['existing',''],['kv33','fins']]){
        const before=id==='existing',illustration=id.startsWith('kv');
        light.dirty=false;
        world.select(id,finish||'fins');
        assert.ok(light.dirty);
        world.setMotion(0,'explore');
        world.layout(camera,night);
        assert.ok(camera.matrixWorld.equals(pose) && light.u.sunRay.value.equals(sun));
        assert.ok(horizon.visible && world.index.get('horizon')===horizon);
        const {start,count}=horizon.geometry.drawRange;
        assert.ok(start>=0 && count>0 && count<.6*horizon.geometry.attributes.position.count,
            'Only send the sectors facing the campus camera');
        for(const pass of ['probe','shadow','mirror']){
            world.layout(camera,night,pass);
            assert.equal(horizon.visible,false,pass);
        }
        world.layout(camera,night);
        assert.deepEqual(horizon.geometry.drawRange,{start,count});
        assert.equal(light.u.contact.value,maps[before?'grounds':'grounds-'+id]);
        assert.equal(light.halo.geometry.drawRange.count,before?data.lamps.rows+2:data['lamps/'+id].rows);
        assert.equal(world.film,before?project.film:project.study.film);
        assert.equal(world.ground,before?data.ground:data['ground/'+id]);
        for(const arm of world.fixedArms)assert.equal(arm.visible,before);
        for(const [tag,visible] of Object.entries({
            office1:before,'dc-halls':illustration,'dc-parameters':id==='parameters',
            'dc-grid-kv33':id==='kv33','dc-grid-kv132':id==='kv132',
            'dc-fins':finish==='fins','dc-louvres':finish==='louvres'
        }))assert.equal(world.index.get(tag).visible,visible,id+' '+tag);
    }
    nav.controls.dispose();
});
test('only the rotating blades stay clear of snow on the cooling banks',()=>{
    const {prototype}=project.study.rotor;
    const parts=geometry.filter(m=>[prototype,'dc-cooling'].includes(m.name)).map(scenePart);
    const renderer={domElement:{height:720},capabilities:{maxTextureSize:4096}};
    const light=new Lighting(renderer,project,{},1);
    const world=new World([parts,[data.lamps,data['add/illustration/'+prototype]]],project,light,1);
    const blades=world.fans.mesh.material.uniforms;
    const fixed=world.index.get('dc-cooling').material.uniforms;
    const shower=atmosphere('live',{temperature_2m:1,weather_code:71,precipitation:.2});
    for(const weather of [atmosphere('snow'),day,shower]){
        light.set(weather);
        assert.equal(blades.snow.value,0);
        assert.equal(fixed.snow.value,weather.snow);
        assert.equal(blades.sunRay,fixed.sunRay);
        assert.equal(blades.wet,fixed.wet);
    }
});
test('the cooling banks turn at the exported speed, including with a stationary camera',()=>{
    const {prototype,rpm}=project.study.rotor;
    const axes=data['add/illustration/'+prototype];
    assert.equal(axes.rows,288);
    assert.equal(rpm,120);
    const parts=geometry.filter(m=>['Crown',prototype].includes(m.name)).map(scenePart);
    const light={offices:new Map(),addLights(){},move(){}};
    const world=new World([parts,[axes]],project,light,1);
    const {mesh}=world.fans;
    assert.ok(world.dynamic.has(mesh));
    const nav=navigation(),camera=nav.camera;
    nav.world=world;
    world.select('kv33','fins');
    nav.resize(1440,850);
    for(const time of [0,6,23,28,33,40,44.99]){
        nav.update(0,time);
        camera.updateMatrixWorld();
        world.setMotion(time,'film');
        world.layout(camera,day);
        assert.ok(mesh.visible,'Aerial shot at '+time);
    }
    nav.update(0,25);
    camera.updateMatrixWorld();
    for(const [id,finish] of [...Object.values(project.study.scenes),['existing','fins']]){
        world.select(id,finish||'fins');
        for(const time of [0,.075,.5,DURATION]){
            world.setMotion(time,'explore');
            world.layout(camera,day);
            assert.equal(mesh.visible,id.startsWith('kv'));
            if(!mesh.visible)continue;
            const mat=mesh.instanceMatrix.array;
            for(let i=0;i<axes.rows;i++){
                const j=axes.width*i,angle=axes.values[j+5]+Math.PI*rpm*time/30;
                closeto(mat[i*16],Math.cos(angle));
                closeto(mat[i*16+1],Math.sin(angle));
                for(let k=0;k<3;k++)closeto(mat[i*16+12+k],axes.values[j+k]);
                closeto(mat[i*16+10],1);
            }
        }
    }
    nav.controls.dispose();
});

test('the nine shared bookmarks and proposed camera tour clear every visible model',()=>{
    const {film,views}=project.study;
    assert.equal(film.length,6);
    assert.equal(film[0][0],0);
    assert.equal(film.at(-1)[1],45);
    assert.equal(views.length,9);
    filmFrame(film,0)[0].forEach((v,i)=>closeto(v,views[0][2][0][i]));
    const positions=views.map(v=>v[2][0]);
    for(let i=0;i<45*24;i++)positions.push(filmFrame(film,i/24)[0]);
    for(const id of ['kv33','kv132','parameters','existing']){
        const grid=id==='existing'?data.ground:{...data['ground/'+id],outer:data.ground};
        const volumes=clearances(project,id);
        for(const p of positions){
            const eye=new Vector3(...toWeb(p));
            assert.ok(eyeFloor(grid,volumes,eye,.27)<=eye.y+.005,id+' '+p.join(','));
        }
    }
    const between=new Vector3(0,25,70);
    assert.ok(eyeFloor(data['ground/kv33'],clearances(project,'kv33'),between)>between.y);
    assert.ok(eyeFloor(data.ground,clearances(project,'existing'),between)<between.y);
});

test('the roundabout monument, inlays and gravel pad belong only to Before',()=>{
    const old=geometry.find(q=>q.name==='gateway');
    const retained=geometry.find(q=>q.name==='dc-kept-gateway');
    const materials=m=>new Set(Array.from(m.palette,i=>project.materials[i][0]));
    for(const name of ['Monument panel','Sign inlay white','Sign inlay red','Brown shingle']){
        assert.ok(materials(old).has(name));
        assert.ok(!materials(retained).has(name));
    }
    assert.ok(materials(retained).has('Earley navy'));
    assert.ok(materials(retained).has('Road light'));
});

test('the surrounding office windows and walls now share edges in the exported mesh',()=>{
    // Top and bottom edges of the glass must actually meet the wall.
    // Comparing depth alone cannot detect stripes floating over a solid wall.
    for(const name of ['neighbours','city']){
        const edges=new Set(),glass=[];
        for(const m of geometry.filter(g=>g.name===name)){
            const {coords:[x,y,z],index}=meshData(m);
            const key=(a,b)=>[x[a],y[a],x[b],y[b],z[a]].join('/');
            for(let i=0;i<m.faces;i++){
                const material=project.materials[m.palette[i]][0];
                const pane=material==='Town glass'||material==='Office strip';
                if(!pane && !/^(Pearl [0-7]|Town 7|Terracotta)$/.test(material))continue;
                for(let j=0;j<3;j++){
                    const a=index[3*i+j],b=index[3*i+(j+1)%3];
                    if(z[a]!==z[b])continue;
                    if(pane)glass.push(key(a,b));
                    else edges.add(key(b,a));
                }
            }
        }
        const joined=glass.filter(edge=>edges.has(edge)).length;
        assert.ok(joined>1000);
        // Some city glass forms freestanding walls. The park offices use
        // only ribbons, with a return at the top and bottom of every pane.
        if(name==='neighbours')assert.equal(joined,glass.length);
        else assert.ok(joined>glass.length*.99);
    }
});

test('the proposal cameras keep panel depth distinct throughout all six passes',()=>{
    const nav=navigation(),camera=nav.camera;
    const {film,obstacles}=project.study;
    nav.world.film=film;
    nav.resize(1440,850);
    const points=obstacles.kv33.filter(s=>['fuel','flues'].includes(s.id)).flatMap(s=>
        s.xy.map(([x,y])=>new Vector3(x,s.top,-y)));
    const q=new Vector3();
    const depth=z=>Math.round((q.set(0,0,-z).applyMatrix4(camera.projectionMatrix).z+1)*.5*0xffffff);
    for(const [start,end,title] of film){
        let near;
        for(let f=start*24;f<end*24;f++){
            nav.update(0,f/24);
            camera.updateMatrixWorld();
            near??=camera.near;
            assert.equal(camera.near,near);
            for(const p of points){
                const d=-q.copy(p).applyMatrix4(camera.matrixWorldInverse).z;
                if(d<=near)continue;
                assert.ok(depth(d)-depth(d-.10)>=8,title+' at frame '+(f+1));
            }
        }
    }
    nav.stop();
    nav.controls.dispose();
});

test('all scenarios keep planting points out of the actual road and parking triangles',()=>{
    // Bin world-space stem origins, including the distant crown substitutes.
    // Check the decoded, quantised site with no dependency on model scripts.
    const bins=new Map(),cell=20;
    const layouts=['existing','kv33','kv132','parameters'];
    const active=layouts.map(id=>activeLayers(id,'fins'));
    const bin=(x,y)=>10000*x+y;
    const common=project.study.existingInstancesShared;
    for(const table of Object.values(data)){
        const parts=table.name.split('/'),species=parts.at(-1);
        if(!/^(canopy|cluster|far|thicket|reed|hedge)-/.test(species))continue;
        const layer=parts[0]==='add'?parts[1]:common.some(s=>species.startsWith(s))?'shared':'existing';
        const modes=active.map(set=>set.has(layer));
        for(let j=0;j<table.rows;j++){
            const x=table.values[j*table.width],y=table.values[j*table.width+1];
            const k=bin(Math.floor(x/cell),Math.floor(y/cell));
            if(!bins.has(k))bins.set(k,[]);
            bins.get(k).push({x,y,modes,species});
        }
    }
    const paving=new Set(['Tarmac','Asphalt','City street','Road blocks','Shell red','Bay pavers','DC yard','DC setts']);
    const checked=layouts.map(()=>0);
    for(const m of geometry.filter(g=>['valley','terrain','dc-kept-terrain'].includes(g.name)||g.name.startsWith('dc-ground-'))){
        const {coords:[x,y],index}=meshData(m);
        const layer=project.study.layers[m.name]?.mode??(m.name==='valley'?'shared':'existing');
        const modes=active.map(s=>s.has(layer));
        for(let i=0;i<m.faces;i++){
            if(!paving.has(project.materials[m.palette[i]][0]))continue;
            const a=index[3*i],b=index[3*i+1],c=index[3*i+2];
            const u=x[a]/m.unit,v=y[a]/m.unit;
            const x1=x[b]/m.unit-u,y1=y[b]/m.unit-v,x2=x[c]/m.unit-u,y2=y[c]/m.unit-v;
            const det=x1*y2-x2*y1;
            if(Math.abs(det)<1e-8)continue;
            const lastX=Math.floor((u+Math.max(0,x1,x2))/cell);
            const lastY=Math.floor((v+Math.max(0,y1,y2))/cell);
            for(let j=Math.floor((u+Math.min(0,x1,x2))/cell);j<=lastX;j++){
                for(let k=Math.floor((v+Math.min(0,y1,y2))/cell);k<=lastY;k++){
                    for(const point of bins.get(bin(j,k))||[]){
                        const px=point.x-u,py=point.y-v;
                        const s=(px*y2-py*x2)/det,t=(x1*py-y1*px)/det;
                        if(s>=0&&t>=0&&s+t<=1&&modes.some((on,l)=>on&&point.modes[l]))
                            assert.fail(point.species+' on '+m.name+' at '+[point.x,point.y]);
                    }
                }
            }
            for(let n=0;n<4;n++)if(modes[n])checked[n]++;
        }
    }
    assert.ok(bins.size>1000&&checked.every(n=>n>50000));
});

test('access, raised barriers and plan lighting survive all three exports',()=>{
    for(const [mode,count] of Object.entries({kv33:54,kv132:59,parameters:0})){
        const stats=project.study.counts[mode];
        assert.equal(stats.openings,4);
        assert.equal(stats.crossings,count?9:0);
        const lamps=data['lamps/'+mode];
        assert.equal(lamps.values.filter((t,i)=>i%lamps.width===4&&t===2).length,count);
        let emitters=0,raised=0;
        const layers=activeLayers(mode,'fins');
        for(const mesh of geometry.filter(m=>m.name.startsWith('dc-site-') && layers.has(project.study.layers[m.name].mode))){
            const {coords:[,,z],index}=meshData(mesh);
            for(let i=0;i<mesh.faces;i++){
                const material=project.materials[mesh.palette[i]][0];
                if(material==='DC warm lamp')emitters++;
                if(material==='Barrier red'&&z[index[3*i]]>4*mesh.unit)raised++;
            }
        }
        assert.equal(emitters,2*count);
        assert.equal(raised>0,!!count);
    }
});

test('both driveways transition continuously from the public road to the pads',()=>{
    for(const id of ['kv33','kv132','parameters']){
        const paved=new Map([['DC yard',0],['Tarmac',0],['Asphalt',0]]);
        for(const m of geometry.filter(g=>g.name==='dc-ground-'+id)){
            const {coords:[x,y,z],index}=meshData(m);
            for(let i=0;i<m.faces;i++){
                const mat=project.materials[m.palette[i]][0];
                if(!paved.has(mat))continue;
                const a=index[3*i],b=index[3*i+1],c=index[3*i+2];
                const dx=x[b]-x[a],dy=y[b]-y[a],dz=z[b]-z[a];
                const ex=x[c]-x[a],ey=y[c]-y[a],ez=z[c]-z[a];
                const area2=Math.abs(dx*ey-dy*ex);
                // Ignore very narrow slivers where quantisation dominates
                // the gradient. This guards against a step at a tie-in.
                if(area2<.08*m.unit*m.unit)continue;
                const slope=Math.hypot(dy*ez-dz*ey,dz*ex-dx*ez)/area2;
                assert.ok(slope<.18,id+' '+mat+' slope '+slope+' at '+[x[a]/m.unit,y[a]/m.unit]);
                if(slope>.01)paved.set(mat,paved.get(mat)+1);
            }
        }
        for(const [mat,n] of paved)assert.ok(n>25,id+' '+mat+' missing approach');
    }
});
