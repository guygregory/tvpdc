import { asset } from './resources.js';

// The browser tour visits the lake, the landscape and surrounding buildings.
export const stops=[
    [2,'Five buildings','campus','The five offices around the lake'],
    [5,'Across the arc','building-2','Across the crescent of offices'],
    [6,'On the water','fountain','The lake fountain and the lawn'],
    [7,'NOW','building-4','The entrance to Building 4'],
    [8,'Roofscape',null,'The rooftops seen from above'],
    [9,'The lake','campus','The lake and all five buildings']
];

let locations;
export async function locationById(id) {
    if(!locations){
        const response=await fetch(asset('./map/locations.json'));
        if(!response.ok)throw new Error('Location index unavailable');
        locations=await response.json();
    }
    return Object.hasOwn(locations,id)?locations[id]:null;
}

export function cameraAt(place,aspect) {
    const [x,y]=place.at;
    if(place.bearing!==undefined){
        // These are approximate directions from the summer sheets. Keep the
        // eye at the recorded height above the existing terrain in all views.
        const angle=place.bearing*Math.PI/180;
        return [[x,y,place.eye],[x+60*Math.sin(angle),y+60*Math.cos(angle),place.eye],18];
    }
    // Look down across the lake towards the site. A high minimum distance
    // leaves the eye clear of intervening roofs, even for a single tree.
    const size=Math.max(85,place.span*1.38);
    const reach=size*Math.max(1,1.43/aspect);
    return [[x-reach*.24,y+reach*.57,reach*.86+8],[x,y,6],29];
}
