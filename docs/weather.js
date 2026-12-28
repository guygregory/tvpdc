// Time in the viewer is civil time in Reading. Sun position uses UTC, so
// British Summer Time never introduces a one-hour jump in the illumination.
export const LAT = 51.46113, LON = -.92695;
const DEG = Math.PI/180, TAU=2*Math.PI;
const clamp = n=> Math.min(1, Math.max(0,n));
function ease(a,b,t) {
    const x = clamp((t-a)/(b-a));
    return x*x*(3-2*x);
}
const clock = new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/London',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
export function sunshine(when) {
    // NOAA fractional-year approximation, conventional azimuth from north.
    const year = when.getUTCFullYear(), start = Date.UTC(year,0,1);
    const position = (when.getTime()-start)/86400000;
    const gamma = TAU*(position-.5)/((Date.UTC(year+1,0,1)-start)/86400000);
    const h = (position%1)*24;
    const {sin,cos}=Math;
    const eq=229.18*(.000075+.001868*cos(gamma)-.032077*sin(gamma)-.014615*cos(2*gamma)-.040849*sin(2*gamma));
    const dec=.006918-.399912*cos(gamma)+.070257*sin(gamma)-.006758*cos(2*gamma)
        +.000907*sin(2*gamma)-.002697*cos(3*gamma)+.00148*sin(3*gamma);
    const hour=(h*15+eq/4+LON-180)*DEG;
    const lat=LAT*DEG;
    const up=sin(lat)*sin(dec)+cos(lat)*cos(dec)*cos(hour);
    const east=-cos(dec)*sin(hour);
    const north=cos(lat)*sin(dec)-sin(lat)*cos(dec)*cos(hour);
    const altitude=Math.asin(Math.min(1,Math.max(-1,up)))/DEG;
    const azimuth=(360+Math.atan2(east,north)/DEG)%360;
    const crown=ease(76,134,position)*(1-ease(273,329,position));
    const autumn=ease(232,286,position)*(1-ease(299,336,position));
    const hours=Math.acos(Math.min(1,Math.max(-1,(Math.sin(-.833*DEG)-Math.sin(lat)*Math.sin(dec))/(Math.cos(lat)*Math.cos(dec)))))*12/Math.PI;
    const noon=12-(eq+4*LON)/60;
    const times=[noon-hours,noon+hours].map(hr=>clock.format(new Date(start+86400000*Math.floor(position)+hr*3600000)));
    return {altitude,azimuth,crown,autumn,local:clock.format(when),sunrise:times[0],sunset:times[1]};
}
export const scenes = {
    day:    {name:'Daylight',icon:'sun',altitude:32,azimuth:300,cloud:.26},
    sunset: {name:'Golden hour',icon:'sunset',altitude:4.3,azimuth:274,cloud:.21,autumn:.4},
    night:  {name:'Night',icon:'moon',altitude:-22,azimuth:316,cloud:.18},
    rain:   {name:'Rain',icon:'rain',altitude:9.1,azimuth:225,cloud:1,wet:1,rain:.87,mist:.28,wind:14,crown:.68,autumn:.32},
    mist:   {name:'Winter mist',icon:'mist',altitude:6.7,azimuth:140,cloud:.98,wet:.27,mist:.86,crown:0,wind:1.8},
    snow:   {name:'Snow',icon:'snow',altitude:12.4,azimuth:195,cloud:.95,mist:.28,snow:.87,wet:.21,crown:0,wind:5},
    live:   {name:'Live',icon:'live'}
};
function conditions(c) {
    const code=c.weather_code;
    const thundery=code>=95, freezing=[56,57,66,67].includes(code);
    const snowing=(code>=71 && code<=77)||code===85||code===86;
    const foggy=code===45||code===48;
    const raining=!snowing && (code>=51||c.precipitation>.06);
    const amount=clamp(Math.sqrt(Math.max(c.precipitation||0,0))*.61+.13);
    const cloud=clamp((c.cloud_cover??(code===0?0:85))/100);
    const vis=Number.isFinite(c.visibility)?c.visibility:20000;
    const mist=Math.max(foggy?.7:0,1-ease(130,9800,vis));
    const description=thundery?'Thunderstorms':snowing?'Snow':foggy?'Fog':freezing?'Freezing rain':
        raining?(code<60?'Drizzle':code>=80?'Showers':'Rain'):['Clear','Mostly clear','Partly cloudy','Overcast'][code]||'Cloudy';
    return {cloud,rain:raining?Math.max(.27,amount):0,snow:snowing?Math.max(.32,amount):0,
        wet:raining?Math.max(.62,amount):snowing?.21:foggy?.24:0,mist,
        wind:c.wind_speed_10m||0,bearing:c.wind_direction_10m||0,
        // Keep the sign visible near freezing, where rounding could show 0 °C on ice.
        description,temperature:Math.abs(c.temperature_2m)<1?c.temperature_2m:Math.round(c.temperature_2m),
        icon:snowing?'snow':raining?'rain':foggy?'mist':cloud>.64?'cloud':'sun'};
}
export function atmosphere(name, record, now=new Date()) {
    const solar=sunshine(now);
    const data={crown:1,autumn:0,rain:0,snow:0,mist:0,wet:0,wind:6,bearing:250,
        local:solar.local,sunset:solar.sunset,sunrise:solar.sunrise};
    if (name==='live') {
        Object.assign(data,solar,record?conditions(record):{cloud:.34,description:'Local daylight',icon:'live'});
        if (data.altitude<0 && data.icon==='sun')data.icon='moon';
    } else Object.assign(data,scenes[name]||scenes.day);
    // A live snow shower can fall above freezing. Use the observation itself.
    data.frozen=name==='snow' || (name==='live' && Number.isFinite(record?.temperature_2m) && record.temperature_2m<0);
    data.day=ease(-7.2,5.5,data.altitude);
    data.lamps=1-ease(-1,5.13,data.altitude);
    data.lamps=Math.max(data.lamps,data.mist*.57,.34*data.rain);
    data.traffic=data.altitude>=-.83;
    data.headlights=data.traffic ? clamp(Math.max(1-ease(4.,11.,data.altitude),data.rain*1.6,data.snow*1.44,data.mist*1.52)):0;
    // Apparent sun against British National Grid north.
    const az=(data.azimuth-.84)*DEG, el=data.altitude*DEG;
    data.sun=[Math.sin(az)*Math.cos(el),Math.sin(el),-Math.cos(az)*Math.cos(el)];
    return data;
}
const key='tvp-weather-1';
const freshness=900000, expiry=90*60000;
const url='https://api.open-meteo.com/v1/forecast?latitude='+LAT+'&longitude='+LON+
    '&current=temperature_2m,weather_code,wind_speed_10m,wind_direction_10m,cloud_cover,precipitation,visibility,relative_humidity_2m&timezone=Europe%2FLondon&wind_speed_unit=mph';
function valid(record) {
    return record&&Number.isFinite(record.temperature_2m)&&Number.isFinite(record.weather_code)
        &&Number.isFinite(record.cloud_cover)&&Number.isFinite(record.precipitation);
}
export class Weather {
    constructor(update) {
        this.update=update;
        this.entry=null;
        this.retryAfter=0;
        this.loading=false;
        this.failed=false;
        try {
            const stored=JSON.parse(localStorage.getItem(key));
            if(valid(stored?.data) && Number.isFinite(stored?.at) && stored.at<=Date.now())this.entry=stored;
        } catch { /* A private window can disable storage. */ }
    }
    get age(){return this.entry ? Date.now()-this.entry.at : Infinity;}
    get current(){return this.age<expiry ? this.entry.data : null;}
    get status(){
        if(this.current)return this.age>freshness || this.failed?'Cached':'Live';
        return this.loading?'Connecting…':'Weather offline';
    }
    async refresh(force=false) {
        if (this.loading || (!force && (this.age<freshness || Date.now()<this.retryAfter)))return;
        this.loading=true;
        this.update();
        const controller=new AbortController();
        const timer=setTimeout(()=>controller.abort(),9000);
        try {
            const r=await fetch(url,{signal:controller.signal,cache:'no-cache',referrerPolicy:'no-referrer'});
            if(!r.ok)throw new Error('Weather temporarily unavailable');
            const packet=await r.json();
            if(!valid(packet.current))throw new Error('Incomplete weather report');
            // Do not present an old intermediary response as a live observation.
            const observed=Date.parse(packet.current.time+'Z')-(packet.utc_offset_seconds||0)*1000;
            if(!Number.isFinite(observed)||Math.abs(observed-Date.now())>expiry)throw new Error('Stale observation');
            this.entry={at:Date.now(),data:packet.current};
            this.failed=false;
            try{localStorage.setItem(key,JSON.stringify(this.entry));}catch{}
        } catch {
            this.failed=true;
            this.retryAfter=Date.now()+120000;
        } finally {
            clearTimeout(timer);
            this.loading=false;
            this.update();
        }
    }
}
