// Stable scenario IDs shared by the embedded map, the model and deep links.
// The two facade options are independent of the grid connection.
import { blend, clamp, ease, edgeDistance, terrain } from './motion.js';

export const layouts=['kv33','kv132','parameters','existing'];
export const illustrated=id=>id==='kv33'||id==='kv132';
export const fromMap=(view,kv)=>view==='illustration'?(Number(kv)===132?'kv132':'kv33'):view;
export const toMap=id=>illustrated(id)?'illustration':id;
export const finishName=id=>id==='louvres'?'Horizontal louvres':'Vertical fins';
export const layoutName=id=>({
    kv33:'Illustrative · 33 kV',kv132:'Illustrative · 132 kV',
    parameters:'Submitted parameters',existing:'Existing campus'
})[id];

export function activeLayers(id,facade){
    if(!layouts.includes(id) || !['fins','louvres'].includes(facade))throw Error('Unknown model option');
    const layers=new Set(['shared',id]);
    if(id!=='existing')layers.add('proposed');
    if(illustrated(id)){layers.add('illustration');layers.add(facade);}
    return layers;
}

export function clearances(plan,id){
    const old=plan.buildings.map(xy=>({xy,top:22.07}));
    return id==='existing'?[...old,...(plan.study?.existingLinks??[])]:
        [...old.slice(3),...plan.study.obstacles[id]];
}

export function eyeFloor(ground,obstacles,pos,buffer=5) {
    let min=terrain(ground,pos.x,-pos.z)+.73;
    for(const {xy,top} of obstacles){
        if(pos.y>=top+.73)continue;
        const d=edgeDistance(xy,pos.x,-pos.z);
        if(d<buffer)min=Math.max(min,blend(min,top+.73,buffer?ease(clamp(1-d/buffer)):1));
    }
    return min;
}
