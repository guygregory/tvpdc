// Traffic for the three lodge cameras only. Both directions use the slower
// live road trace, including its steering, braking, wheels and boom motion.
import { blend, clamp, ease, pose } from './motion.js';

// Group similar finishes so even pearl and plain white can't arrive together.
const finishes=[[0,7],[1,11],[2,4],[3,8],[5,9],[6],[10]];
const hz=20;

function lane(table,id){
    // Locate the stationary reader position and the first fully closed frame
    // after the car has passed. Times are relative to the stop at the reader.
    const {values:v,width:w,rows}=table;
    const arm=i=>v[i*w+8+id];
    let up=0;
    while(up<rows && !arm(up))up++;
    let stop=up,down=up;
    while(stop>0 && v[(stop-1)*w+6]<.01)stop--;
    while(down<rows && arm(down))down++;
    if(stop===0 || down===rows)throw Error('Incomplete barrier cycle');

    // Map distance behind the reader back to the measured path. The inbound
    // approach turns a corner, so a queued driver cannot just translate back.
    const distance=[0];
    for(let n=0;n<rows && distance.at(-1)<19;n++){
        const i=((stop-n+rows)%rows)*w;
        const j=i===0?(rows-1)*w:i-w;
        distance.push(distance.at(-1)+Math.hypot(v[i]-v[j],v[i+1]-v[j+1]));
    }
    if(distance.at(-1)<19)throw Error('Incomplete barrier approach');
    const behind=metres=>{
        let a=0,b=distance.length-1;
        while(b-a>1){
            const mid=(a+b)>>1;
            if(distance[mid]<metres)a=mid;
            else b=mid;
        }
        return (a+(metres-distance[a])/(distance[b]-distance[a]))/hz;
    };
    return {id,behind,reader:stop/hz,closed:(down-stop)/hz,
        approach:id?11.5:7.1,exit:id?8.5:14};
}

// A following vehicle slows to a second stop, waits through a complete
// lowering cycle, then eases up to the reader for its own normal cycle.
function follow(table,lane,random){
    const gap=blend(6.65,7.25,random());
    const braking=lane.id?10.6:3.8;
    const before=lane.behind(gap+braking);
    const duration=2*braking/pose(table,lane.reader-before)[6];
    const wait=blend(1.5,3.6,random());
    const brake=wait-duration;
    const release=lane.closed+blend(.42,1.25,random());
    const drive=blend(4.35,5.1,random());
    return {gap,braking,brake,wait,release,drive,offset:brake+before};
}

function vehicle(table,car,now){
    const {lane,stop,queue}=car;
    if(!queue || now>=stop)return pose(table,lane.reader+now-stop);
    const {gap,braking,brake,wait,release,drive,offset}=queue;
    const t=now-car.leader;
    if(t<brake)return pose(table,lane.reader+t-offset);
    const decel=clamp((wait-t)/(wait-brake));
    const roll=clamp((t-release)/drive);
    const metres=gap*(1-ease(roll))+braking*decel*decel;
    const p=pose(table,lane.reader-lane.behind(metres));
    p[6]=2*braking*decel/(wait-brake)+6*gap*roll*(1-roll)/drive;
    p[7]=Number(t<release || roll>.5);
    return p;
}

export class BarrierTraffic {
    constructor(table,random=Math.random){
        this.table=table;
        this.lanes=[lane(table,0),lane(table,1)];
        this.random=random;
        this.reset(0);
    }
    reset(time){
        this.time=time;
        this.next=this.random()<.5?0:1;
        this.singles=0;
        this.colours=[];
        this.cars=[];
        this.free=[-Infinity,-Infinity];
        this.last=null;
    }
    paint(){
        const available=finishes.filter(group=>!this.colours.includes(group));
        const group=available[Math.floor(this.random()*available.length)];
        this.colours=[group,this.colours[0]];
        return group[Math.floor(this.random()*group.length)];
    }
    plan(){
        const lane=this.lanes[this.next];
        this.next=1-this.next;
        const pair=this.singles>=2 || this.random()<.44;
        this.singles=pair?0:this.singles+1;
        const queue=pair?follow(this.table,lane,this.random):null;
        // Reserve the two existing moving bodies until they are clear of
        // the lodge. Short gaps allow opposing lanes to operate independently.
        const arrival=this.last===null?this.time+blend(3.2,4.6,this.random()):
            this.last+blend(4.3,12.8,this.random());
        const earliest=queue?Math.max(this.free[0],this.free[1]-queue.offset):this.free[0];
        const leader=Math.max(arrival,earliest+lane.approach+blend(.2,2.8,this.random()));
        const add=(i,q)=>{
            const start=leader-lane.approach+(q?.offset??0);
            const stop=leader+(q?q.release+q.drive:0);
            const end=stop+lane.exit;
            this.cars.push({lane,start,leader,stop,end,queue:q,paint:this.paint()});
            this.free[i]=end;
            this.last=stop;
        };
        add(0,null);
        if(pair)add(1,queue);
        this.free.sort((a,b)=>a-b);
    }
    sample(t){
        // Plan by elapsed time, never by frame count. A camera switch or a
        // missed frame must not change the car already waiting at a barrier.
        if(t<this.time || t-this.time>120)this.reset(t);
        while(this.last===null || this.last<t+12)this.plan();
        this.time=t;
        const vehicles=[],paints=[],arms=[0,0];
        this.cars=this.cars.filter(car=>t<car.end);
        for(const car of this.cars){
            if(t<car.start)continue;
            const p=vehicle(this.table,car,t);
            const id=car.lane.id;
            arms[id]=Math.max(arms[id],p[8+id]);
            vehicles.push(p);
            paints.push(car.paint);
        }
        return {vehicles,paints,arms};
    }
}
