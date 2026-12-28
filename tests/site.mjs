// Run with "node --test tests/site.mjs". Uses the public artefacts directly.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {DURATION,filmFrame,filmShot,aerialShot,traffic,pose,angle,edgeDistance,terrain,toWeb} from '../docs/motion.js';
import {Navigation} from '../docs/navigation.js';
import {BarrierTraffic} from '../docs/barriers.js';
import {Fountain} from '../docs/fountain.js';
import {World} from '../docs/world.js';
import {Lighting} from '../docs/lighting.js';
import {offices} from '../docs/offices.js';
import {Box3,Euler,Raycaster,Vector3} from '../docs/vendor/engine.js';
import {atmosphere,sunshine,Weather} from '../docs/weather.js';

const path=name=>new URL('../docs/'+name,import.meta.url);
const text=name=>readFileSync(path(name),'utf8');
test('SEO, sharing and HTTPS links use the published Pages domain',()=>{
    const host=text('CNAME').trim();
    const base='https://'+host+'/';
    const page=text('index.html');
    assert.ok(page.includes('location.hostname === \''+host+'\''));
    assert.ok(page.includes('<link rel="canonical" href="'+base+'">'));
    assert.ok(page.includes('property="og:url" content="'+base+'"'));
    assert.ok(page.includes('property="og:image" content="'+base+'assets/reading.jpg'));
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
test('the web rail uses six distinct views and supplies matching previews',()=>{
    const page=text('index.html');
    const buttons=[...page.matchAll(/data-view="([^"]+)"[^>]*><img src="\.\/assets\/([^"?]+)/g)];
    assert.deepEqual(buttons.map(m=>m[1]),['entrance','building-1','building-5','fountain','barriers','campus']);
    assert.deepEqual(buttons.map(m=>m[2]),['thumb1.webp','thumb2.webp','thumb6.webp',
        'thumb-fountain.webp','thumb-barriers.webp','thumb-campus.webp']);
    for(const [,,file] of buttons)assert.ok(statSync(path('assets/'+file)).size>3000);
    assert.ok(statSync(path('assets/view-barriers.webp')).size>70000);
});
test('the original camera library, secondary gate cameras and five complete office meshes',()=>{
    assert.deepEqual(project.views.map(x=>x[0]),['Entrance',...Array.from({length:5},(_,i)=>'Building '+(i+1))]);
    assert.equal(project.gate.length,3);
    assert.equal(project.buildings.length,5);
    assert.equal(project.booms.length,2);
    assert.equal(project.overview.length,3);
    assert.equal(project.materials.length<=256,true);
    for(let i=1;i<=5;i++){
        const building=geometry.find(m=>m.name==='office'+i);
        assert.ok(building.faces>(i===1||i===5?70000:40000));
    }
    for(let i=1;i<=6;i++){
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
            if(mat.startsWith('MS '))assert.ok(y>2.83 && y<3);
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
test('45-second tour closes exactly, including traffic, with no repeated final frame',()=>{
    assert.equal(project.film.length,9);
    assert.equal(project.film[0][0],0);
    assert.equal(project.film.at(-1)[1],DURATION);
    assert.deepEqual(project.film.map(c=>c[2]),['Entrance','Five buildings','Headquarters',
        'Crown','Across the arc','On the water','NOW','Roofscape','The lake']);
    project.film.forEach(([start,end],i)=>{
        assert.deepEqual([start,end],[5*i,5*(i+1)]);
        assert.ok(statSync(path('assets/film/'+(i+1)+'.webp')).size>25000);
    });
    assert.deepEqual(filmFrame(project.film,DURATION),filmFrame(project.film,0));
    // The aerial move resumes after the entrance cutaway at the same
    // position, velocity and zoom as the end of the lake shot.
    const lake=project.film.at(-1),reveal=project.film[1];
    assert.deepEqual(lake[5],reveal[3]);
    const incoming=lake[4].flat(),outgoing=reveal[4].flat();
    reveal[3].flat().forEach((v,i)=>closeto(v-incoming[i],outgoing[i]-v));
    for(let frame=0;frame<24*DURATION;frame++) {
        const sec=frame/24;
        const [eye,aim,lens]=filmFrame(project.film,sec);
        assert.ok([...eye,...aim,lens].every(Number.isFinite));
        assert.ok(lens>15 && lens<100);
        if(frame%9)continue;
        const a=traffic(data,sec,'film',day),b=traffic(data,sec+DURATION,'film',day);
        for(let k=0;k<2;k++){
            closeto(a.arms[k],b.arms[k]);
            for(let c=0;c<8;c++)closeto(a.vehicles[k][c],b.vehicles[1-k][c]);
        }
    }
});
test('wheels roll by each hub’s travel, steer through bends and rest at the gate',()=>{
    const {body,wheel,hubs}=project.car;
    assert.equal(hubs.length,4);
    const moving=geometry.find(g=>g.name===body),rim=geometry.find(g=>g.name===wheel);
    assert.ok(moving && rim);
    const {coords:[x,,z]}=meshData(rim);
    const radius=Math.max(...x.map((v,i)=>Math.hypot(v,z[i])))/rim.unit;
    closeto(radius,.327,.001);
    const hub=(p,k)=>new Vector3(...hubs[k]).applyEuler(new Euler(p[3],p[4],p[5],'ZYX'))
        .add(new Vector3(...p.slice(0,3)));
    for(const track of [data.gateFilm,data.gateLive,data.route]){
        let bends=0,stops=0;
        assert.equal(track.width,16);
        for(let i=0;i<track.rows;++i){
            const a=pose(track,i/20),b=pose(track,(i+1)/20),mid=pose(track,(i+.5)/20);
            const rest=a[6]===0 && b[6]===0;
            if(rest)stops++;
            for(let k=0;k<4;++k){
                const turn=angle(b[10+k]-a[10+k]);
                const d=hub(a,k).distanceTo(hub(b,k));
                closeto(turn*radius,d,.0018);
                closeto(angle(mid[10+k]-a[10+k]),turn*.5);
                if(rest)closeto(turn,0);
            }
            if(Math.abs(a[14])>.1){
                bends++;
                const direction=Math.sign(a[14]);
                assert.ok(a[14]*a[15]>0 && a[15]>a[14]);
                assert.ok(direction*angle(b[5]-a[5])>0);
                assert.ok(direction*(angle(b[10]-a[10])-angle(b[11]-a[11]))>0);
            }
        }
        assert.ok(bends>50);
        if(track!==data.route)assert.ok(stops>=100);
    }
    for(let i=0;i<2;++i){
        const a=traffic(data,0,'film',day).vehicles[i];
        const b=traffic(data,DURATION,'film',day).vehicles[1-i];
        for(let k=10;k<16;++k)closeto(a[k],b[k]);
    }
});
function seededTraffic(seed){
    const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
    return new BarrierTraffic(data.gateLive,random);
}
test('lodge traffic varies gaps, paint and direction, independently of the frame rate',()=>{
    const stream=seededTraffic(2931148),sparse=seededTraffic(2931148);
    const gaps=new Set(),colours=new Set(),queued=new Set();
    let previous,cycles=0,waiting=0;
    for(let i=0;i<=1200*20;i++){
        const t=i/20;
        const state=stream.sample(t);
        if(i%137===0)assert.deepEqual(sparse.sample(t),state);
        const {vehicles,paints,arms}=state;
        assert.ok(vehicles.length<=2 && paints.length===vehicles.length);
        assert.equal(new Set(paints).size,paints.length);
        assert.ok(!paints.includes(0)||!paints.includes(7));
        const active=stream.cars.filter(c=>c.start<=t);
        for(const [index,p] of vehicles.entries()){
            const car=active[index],{lane,queue}=car;
            const id=lane.id,arm=arms[id],boom=project.booms[id];
            const dx=p[0]-boom.pivot[0],dy=p[1]-boom.pivot[1];
            const u=dx*Math.cos(boom.heading)+dy*Math.sin(boom.heading);
            const v=dy*Math.cos(boom.heading)-dx*Math.sin(boom.heading);
            assert.equal(paints[index],car.paint);
            colours.add(car.paint);
            if(Math.abs(u)<=2.34 && v>.32 && v<3.79)assert.ok(arm>.999);
            if(t>=car.stop && t<car.stop+.05){
                if(previous!==undefined)gaps.add(Math.round(10*(car.stop-previous)));
                previous=car.stop;
                cycles++;
                assert.equal(arm,0);
                assert.ok(p[6]<.01 && p[7]===1);
            }
            if(!queue)continue;
            queued.add(id);
            const dt=t-car.leader;
            if(dt>=queue.wait && dt<queue.release){
                waiting++;
                assert.equal(p[6],0);
                assert.equal(p[7],1);
                assert.ok(u<-9.2);
                const q=pose(data.gateLive,lane.reader-lane.behind(queue.gap));
                for(const k of [0,1,5,10,11,12,13])closeto(p[k],q[k],1e-6);
            }
            if(dt>=queue.release && t<car.stop){
                assert.ok(queue.release>lane.closed+.4);
                assert.equal(arm,0);
            }
        }
    }
    assert.ok(cycles>60 && waiting>1000 && gaps.size>20);
    assert.equal(colours.size,12);
    assert.equal(queued.size,2);
    assert.notDeepEqual(seededTraffic(1).sample(4),seededTraffic(2931148).sample(4));
});
test('cars stop, wait, pass under a raised arm and clear the rear bumper before closing',()=>{
    const range=0.05;
    for(const table of [data.gateLive,data.gateFilm]){
        const duration=table.rows/20;
        for(let i=0;i<2;i++){
            const boom=project.booms[i];
            const [x,y]=boom.pivot;
            let stopped=-1,opening=-1,raised=-1,leaving=-1,clear=-1,closing=-1,down=-1;
            let crossed=0;
            for(let sample=0;sample<table.rows;sample++){
                const t=sample/20;
                const p=pose(table,t);
                const a=p[8+i];
                const u=(p[0]-x)*Math.cos(boom.heading)+(p[1]-y)*Math.sin(boom.heading);
                const v=-(p[0]-x)*Math.sin(boom.heading)+(p[1]-y)*Math.cos(boom.heading);
                // The 90 s camera loop and 126 s real-time lap have different timings.
                assert.ok(p[6]>=0 && p[6]<(table===data.gateFilm?9.25:7.16));
                assert.ok(a>=0 && a<=1);
                if(p[6]<.03 && u<0 && u> -7 && v>.3 && v<3.9 && stopped<0)stopped=t;
                if(a>.001 && opening<0)opening=t;
                if(a>.999 && raised<0)raised=t;
                if(raised>0 && p[6]>.03 && leaving<0)leaving=t;
                if(Math.abs(u)<=2.34 && v>.32 && v<3.79){
                    assert.ok(a>=.999);
                    crossed++;
                }
                if(leaving>0 && u>3.35 && clear<0)clear=t;
                if(raised>0 && a<.999 && closing<0)closing=t;
                if(closing>0 && a<.001 && down<0)down=t;
            }
            assert.ok(crossed>4);
            assert.ok(stopped>0 && opening>stopped+.65 && opening<stopped+1.1);
            assert.ok(raised>opening+1.44 && leaving>=raised);
            assert.ok(clear>leaving && closing>=clear+.39 && down>closing+1.8 && down<duration);
            const p=pose(table,stopped+range);
            for(let t=stopped+range;t<raised;t+=range){
                const sample=pose(table,t);
                closeto(sample[0],p[0],.02);
                closeto(sample[1],p[1],.02);
            }
        }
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
test('both waiting cars fit the lodge cameras in portrait and landscape',()=>{
    const nav=navigation(),stream=seededTraffic(1);
    for(const [w,h] of [[1920,1080],[390,844],[844,323],[320,750],[1024,768]]){
        nav.resize(w,h);
        for(const shot of project.gate){
            nav.place(shot);
            nav.camera.updateMatrixWorld();
            for(const lane of stream.lanes){
                for(const gap of [0,7.25]){
                    const p=pose(data.gateLive,lane.reader-lane.behind(gap));
                    const centre=new Vector3(...toWeb(p));
                    centre.y+=.75;
                    centre.project(nav.camera);
                    assert.ok(Math.abs(centre.x)<.95 && Math.abs(centre.y)<.95 && Math.abs(centre.z)<1);
                }
            }
        }
    }
});
test('cars enter and leave the woodland view beyond the edges of the picture',()=>{
    const nav=navigation();
    nav.place(project.gate[2]);
    for(const [w,h] of [[1920,1080],[390,844],[844,323],[768,1024],[640,640]]){
        nav.resize(w,h);
        nav.camera.updateMatrixWorld();
        for(const lane of seededTraffic(1).lanes){
            for(const dt of [-lane.approach,lane.exit]){
                const [x,y,z,,,yaw]=pose(data.gateLive,lane.reader+dt);
                const a=Math.cos(yaw),b=Math.sin(yaw);
                for(const u of [-2.35,2.35])for(const v of [-.97,.97])for(const height of [0,1.55]){
                    const corner=new Vector3(...toWeb([x+u*a-v*b,y+u*b+v*a,z+height]));
                    assert.ok(Math.abs(corner.project(nav.camera).x)>1);
                }
            }
        }
    }
});
test('Fountain and Campus use film framing on arrival, after resize and by direct link',()=>{
    const nav=navigation(),original=globalThis.matchMedia;
    nav.world.ground=data.ground;
    try{
        globalThis.matchMedia=()=>({matches:false});
        for(const [w,h] of [[1920,1080],[390,844],[844,323],[1024,768],[667,285],[1280,360]]){
            nav.resize(w,h);
            for(const [title,phase,time] of [['On the water',.5,27.5],['Five buildings',0,5]]){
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
    const required=new Set([project.car.body,project.car.wheel,'Crown',...project.booms.map(b=>'Arm '+b.name)]);
    const parts=geometry.filter(m=>required.has(m.name)||/^(canopy|far)-/.test(m.name)).map(m=>{
        const {coords,index}=meshData(m);
        const position=new Float32Array(index.length*3);
        index.forEach((v,i)=>{for(let k=0;k<3;k++)position[3*i+k]=coords[k][v]/m.unit;});
        const stamp=new Uint8Array(index.length*4);
        if(m.name===project.car.body)index.forEach((_,i)=>{stamp[4*i]=m.palette[Math.floor(i/3)];});
        return {...m,position,stamp};
    });
    const trees=Object.values(data).filter(d=>d.name.startsWith('place/canopy-'));
    const crowns=Object.values(data).filter(d=>d.name.startsWith('place/far-')).map(d=>({...d,rows:0}));
    const renderer={domElement:{height:720},capabilities:{maxTextureSize:4096},
        getRenderTarget(){},setRenderTarget(){},render(){}};
    const nav=navigation(),camera=nav.camera;
    for(const tier of [0,1,2]){
        const ice={};
        const light=new Lighting(renderer,project,{ice},tier);
        assert.equal(project.materials[light.u.pondId.value][0],'Pond');
        const world=new World([parts,trees,crowns,[data.lamps,data.gateFilm,data.gateLive]],project,light,tier);
        // The barrier pair must have different body paint and its own rear
        // brake lights. All other surfaces and the cinematic car stay intact.
        const stock=world.library.get(project.car.body);
        const stamp=stock.attributes.stamp.array.slice();
        world.barriers=seededTraffic(2931148);
        world.setMotion(6.25,'gate',day);
        for(const [i,colour] of [6,9].entries()){
            const changed=world.vehicles[i].geometry.attributes.stamp.array;
            const paint=project.materials.findIndex(m=>m[0]==='Vehicle '+colour);
            const source=project.materials.findIndex(m=>m[0]==='Vehicle 0');
            assert.ok(changed.includes(paint));
            assert.ok(changed.every((v,k)=>v===(k%4===0&&stamp[k]===source?paint:stamp[k])));
        }
        const lampKinds=()=>Array.from(light.halo.geometry.attributes.lampKind.array.slice(-8));
        assert.deepEqual(lampKinds(),[1,1,3,3,1,1,4,4]);
        world.setMotion(8,'film',day);
        assert.equal(world.barriers,null);
        assert.deepEqual(world.poses,traffic(data,8,'film',day).vehicles);
        assert.deepEqual(lampKinds(),[1,1,1,1,2,2,2,2]);
        assert.ok(world.vehicles.every(m=>m.geometry===stock));
        assert.deepEqual(stock.attributes.stamp.array,stamp);
        // Droplet motion has separate tests. Only its visibility matters here.
        world.fountain.update=()=>{};
        for(const [start,,title] of project.film){
            const shapes=new Map();
            const reflected=tier>0 && ['Five buildings','On the water','Roofscape','The lake'].includes(title);
            for(const [w,h] of [[1280,720],[390,844]]){
                nav.resize(w,h);
                for(const f of [0,12,30,54,72,78,79,92,105,119]){
                    const t=start+f/24;
                    nav.update(0,t);
                    camera.updateMatrixWorld();
                    world.setMotion(t,'film',day);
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
            if(['Headquarters','On the water'].includes(title)){
                const detailed=[...shapes.values()].filter(s=>s.startsWith('canopy-')).length;
                assert.ok(shapes.size>20 && detailed<shapes.size);
                if(tier)assert.ok(detailed>=4,title+' must retain nearby branches');
            }
        }
        // A free camera keeps distance-based detail and the reflection budget.
        for(const [time,mirror] of [[35,false],[39,true]]){
            nav.update(0,time);
            camera.updateMatrixWorld();
            world.setMotion(time,'free',day,false);
            light.reflect(null,world,camera,day,false);
            assert.equal(light.u.useMirror.value,Number(tier>0 && mirror));
        }
        // A live refresh can cross zero while the camera, sun and weather
        // code stay fixed. Both the cached backdrop and the spray must follow.
        nav.update(0,27.5);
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
            world.setMotion(27.5,'explore',live,false);
            light.reflect(null,world,camera,live,true);
            world.layout(camera,live);
            assert.equal(light.u.useMirror.value,Number(tier>0 && temp>=0));
            assert.equal(world.plume.visible,temp>=0);
            assert.equal(sprays>0,temp>=0);
        }
    }
    nav.controls.dispose();
});
test('Building 1 looks straight down the entrance path and fits from phone to desktop',()=>{
    const nav=navigation(),camera=nav.camera;
    const angle=186.36*Math.PI/180,c=Math.cos(angle),s=Math.sin(angle);
    const projectPoint=(x,y,z)=>new Vector3(...toWeb([
        -64.1+c*x-s*y,-56.85+s*x+c*y,z-.03
    ])).project(camera);
    const view=project.views[1][2];
    for(const [w,h] of [[1920,1280],[1920,1080],[320,568],[393,852],[390,672],[844,323],[820,1120],[3440,1440]]){
        nav.resize(w,h);
        nav.go(view,true);
        nav.stop();
        camera.updateMatrixWorld();
        const sign=projectPoint(0,2.833,13.253),steps=projectPoint(0,-6.027,-.982);
        const crown=projectPoint(0,3.89,18.224);
        const left=projectPoint(-25.40,-.83,15.41),right=projectPoint(25.43,-.83,15.41);
        for(const p of [sign,steps,crown])closeto(p.x,0);
        closeto(left.y,right.y);
        assert.ok(left.x>-.94 && right.x<.94 && right.x>.53);
        assert.ok(crown.y<.63 && steps.y>-.57);
        assert.ok(crown.y>sign.y && sign.y>steps.y);
        if(w===1920 && h===1280){
            // Landmarks in the supplied 3:2 view, in screen pixels.
            closeto((left.x+1)*w/2,249,3);
            closeto((1-crown.y)*h/2,363,2);
            closeto((1-sign.y)*h/2,488,2);
            closeto((1-steps.y)*h/2,895,2);
        }
        const preset=camera.projectionMatrix.clone();
        nav.update(0,0);
        assert.ok(nav.position.x < -200);
        nav.go(view,true);
        assert.ok(camera.projectionMatrix.equals(preset));
    }
    nav.controls.dispose();
});
test('the flight to the headquarters eases into the same projection as direct entry',()=>{
    const nav=navigation(),original=globalThis.matchMedia;
    try{
        globalThis.matchMedia=()=>({matches:false});
        nav.resize(390,844);
        const front=project.views[1][2],other=project.views[4][2];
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
            if(!aerialShot(name) && !['Headquarters','Across the arc','Roofscape'].includes(name))continue;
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
        nav.update(0,0);
        assert.equal(camera.near,street);
    }
    nav.controls.dispose();
});
test('the sign stays in frame throughout the rise and the aerial shots fit all five buildings',()=>{
    const nav=navigation();
    const sign=geometry.find(m=>m.name==='gateway');
    const {coords,index}=meshData(sign);
    const panel=[];
    sign.palette.forEach((m,i)=>{
        if(['Monument panel','Satin plinth'].includes(project.materials[m][0]))
            for(const j of index.slice(i*3,i*3+3))
                panel.push(new Vector3(...toWeb(coords.map(q=>q[j]/sign.unit))));
    });
    assert.ok(panel.length);
    // Include the full extents of every detail level, even projecting
    // parapets, sunshades and the below-ground corners of the foundations.
    const buildings=geometry.filter(m=>m.name.startsWith('office')).flatMap(m=>{
        const [xs,ys,zs]=meshData(m).coords.map(axis=>[
            axis.reduce((a,b)=>Math.min(a,b))/m.unit,axis.reduce((a,b)=>Math.max(a,b))/m.unit
        ]);
        return xs.flatMap(x=>ys.flatMap(y=>zs.map(z=>new Vector3(...toWeb([x,y,z])))));
    });
    assert.equal(buildings.length,5*8);
    const parks=[256100405,905915231].flatMap(carPark).map(([x,y])=>
        new Vector3(...toWeb([x,y,terrain(data.ground,x,y)])));
    const p=new Vector3();
    for(const [w,h] of [[1280,488],[1920,1080],[3440,1440],[3840,1080],[1280,1000],[768,1024],[390,844],[280,1000]]){
        nav.resize(w,h);
        let previous=-Infinity;
        for(const [start,end,name] of project.film){
            if(!['Entrance','Five buildings','The lake'].includes(name))continue;
            const entrance=name==='Entrance';
            for(let f=start*24;f<end*24;f++){
                nav.update(0,f/24);
                nav.camera.updateMatrixWorld();
                if(entrance){
                    assert.ok(nav.position.y>previous);
                    previous=nav.position.y;
                    // Portrait framing follows the sign, without panning
                    // far enough to reveal the distant car parks on the left.
                    for(const corner of parks)assert.ok(p.copy(corner).project(nav.camera).x < -1);
                }else closeto(nav.camera.projectionMatrix.elements[0],nav.lens/18);
                for(const point of entrance?panel:buildings){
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
test('sparse traffic by day and closed, empty lanes after sunset',()=>{
    for(let i=0;i<252;i++){
        const t=i*.5;
        for(const second of [false,true]){
            const moving=traffic(data,t,'explore',day,second);
            assert.equal(moving.vehicles.length,second?2:1);
            assert.deepEqual(traffic(data,t,'explore',night,second),{arms:[0,0],vehicles:[]});
        }
    }
    assert.ok(day.lamps===0 && night.lamps===1);
    for(const key of ['mist','rain','snow','sunset'])assert.ok(atmosphere(key).headlights>.1);
    assert.equal(atmosphere('mist').crown,0);
    assert.equal(atmosphere('day').crown,1);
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
    assert.ok(wet.rain>0 && wet.headlights>0 && wet.traffic);
    const dark=atmosphere('live',drizzle,new Date('2026-12-21T18:00:00Z'));
    assert.equal(dark.traffic,false);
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
test('route direction stays continuous at the end of each lap',()=>{
    for(const t of [data.route,data.gateFilm,data.gateLive]){
        const a=pose(t,t.rows/20-.001),b=pose(t,0);
        assert.ok(Math.hypot(a[0]-b[0],a[1]-b[1])<.015);
        assert.ok(Math.abs(angle(a[5]-b[5]))<.01);
    }
});
test('the software renderer is self-contained',async()=>{
    const wasm=await WebAssembly.compile(readFileSync(path('portable.wasm')));
    assert.deepEqual(WebAssembly.Module.imports(wasm),[]);
    assert.ok(WebAssembly.Module.exports(wasm).some(x=>x.name==='present'));
});
