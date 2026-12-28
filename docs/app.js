import { Weather, atmosphere, scenes } from './weather.js';
import { Score } from './score.js';
import { DURATION, wrap } from './motion.js';

const $=id=>document.getElementById(id);
const on=(id,fn)=>$(id).addEventListener('click',fn);
const show=(id,state)=>{$(id).hidden=!state;};
const style=(name,on)=>document.body.classList.toggle(name,Boolean(on));
const label=(id,text)=>{$(id).title=text;$(id).setAttribute('aria-label',text);};
const pressed=(el,on)=>el.setAttribute('aria-pressed',String(Boolean(on)));
const write=(id,text)=>{$(id).textContent=text;};
const icon=(id,name)=>$(id).querySelector('use').setAttribute('href','#'+name);
const caption=(id,text)=>{$(id).querySelector('span').textContent=text;};
const views=Array.from(document.querySelectorAll('[data-view]'));
const lights=Array.from(document.querySelectorAll('[data-light]'));
// The shortcut order comes from the controls. Buildings 2–4 remain addressable
// by their existing links, independently of which six views are on the rail.
const library=['entrance','building-1','building-2','building-3','building-4','building-5'];
const gateAngles=['Rear car park','From the approach','From the woodland'];
const canvas=$('world'),poster=$('poster'),guide=$('guide');
const frontPoster=poster.getAttribute('src');
const frontSources=Array.from(poster.parentElement.querySelectorAll('source'),s=>[s,s.media]);
const rail=document.querySelector('.bookmarks nav');
const meter=document.querySelector('progress');
const filmLine=document.querySelector('#filmLine b');
const desired=new URLSearchParams(location.search).get('weather');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
// These stills follow the nine cuts even when neither 3D renderer is available.
const slides=[
    ['entrance','The Microsoft sign at the entrance to Thames Valley Park'],
    ['campus','The five offices around the lake'],
    ['building-1','The entrance to Microsoft UK headquarters'],
    ['building-1','The roof of Building 1'],
    [null,'Across the crescent of offices'],
    ['fountain','The lake fountain and the lawn'],
    ['building-4','The entrance to Building 4'],
    [null,'The rooftops seen from above'],
    ['campus','The lake and all five buildings']
];
const posters=new Map([
    ['campus','film/2.webp?v=9'],
    ['fountain','film/6.webp?v=9'],
    ['barriers','view-barriers.webp?v=3']
]);
const weather=new Weather(report);
const score=new Score(sound);

let api,plan,ready=false,flat=false,opening=true,mode='explore';
let selected='entrance',gateAngle=0,gateStart=0,setting='day',environment;
let notifyTimer,hideTimer,skipTimer,frameId,previous=0,dirty=true,concealed=false;
let currentPoster='building-1',currentSlide=null,requestShot=false,failed=false;
const usable=()=>!!api && !flat;
const touring=()=>mode==='film';

function message(text) {
    clearTimeout(notifyTimer);
    write('toast',text);show('toast',true);
    notifyTimer=setTimeout(()=>show('toast',false),3400);
}
function progress(value){
    const percent=Math.min(100,Math.round(value));
    write('percent',percent+'%');
    meter.value=percent;
    if(percent>=90)write('loadLabel','Preparing the scene');
}
function hide(value) {
    if(value)panel(false);
    style('quiet',value);
    show('reveal',value && !touring());
    pressed($('hide'),value);
    concealed=value;
}
function wake() {
    clearTimeout(hideTimer);
    if(concealed)hide(false);
    if(touring() && $('options').hidden && !guide.open) {
        hideTimer=setTimeout(()=>{
            if(touring() && !guide.open && $('options').hidden)hide(true);
        },2100);
    }
}
function panel(open,focus=false){
    show('options',open);
    $('mode').setAttribute('aria-expanded',String(open));
    if(open){
        clearTimeout(hideTimer);
        weather.refresh();
        report();
        if(focus)lights.find(el=>el.getAttribute('aria-pressed')==='true')?.focus();
    }
}
function sound(note){
    icon('sound',score.muted?'silent':'speaker');
    label('sound',score.muted?'Play music (M)':'Mute music (M)');
    if(note)message(note);
}
function report(){
    const r=atmosphere('live',weather.current);
    write('conditions',r.temperature!==undefined ? `${r.description} · ${r.temperature} °C`:'Reading, UK');
    write('clock',`${r.local} in Reading · ${weather.status}`);
    write('times',`Sunrise ${r.sunrise} · Sunset ${r.sunset}`);
    if(setting==='live' && !touring())applyLight(r);
}
function applyLight(r){
    let key=touring()?'day':setting;
    let state=key==='live'?(r||atmosphere('live',weather.current)):atmosphere(key);
    // A live night remains traffic-free everywhere. The gate demonstration
    // uses daylight in that case, restoring the previous setting on exit.
    if(mode==='gate' && !state.traffic){
        key='day';
        state=atmosphere(key);
    }
    environment=state;
    const live=key==='live';
    const name=live && state.temperature!==undefined?`Live · ${state.temperature}°`:scenes[key].name;
    $('mode').dataset.setting=key;
    icon('mode',live?state.icon:scenes[key].icon);
    caption('mode',name);
    label('mode','Lighting and weather, '+name+(live?', '+weather.status:''));
    for(const b of lights)pressed(b,b.dataset.light===key);
    if(usable())api.climate(state);
}
// A direct URL is also useful for approaching the gate in a specific season.
function writeLink(part=location.hash) {
    const url=new URL(location.href);
    url.hash=part;
    if(setting==='day')url.searchParams.delete('weather');
    else url.searchParams.set('weather',setting);
    if(url.href!==location.href)history.replaceState(null,'',url);
}
function chooseLight(key){
    panel(false);
    if(touring()||mode==='gate'&&!atmosphere(key,weather.current).traffic)manual();
    setting=key;
    writeLink();
    applyLight();
    if(key==='live')weather.refresh(weather.failed);
    $('mode').focus({preventScroll:true});
    wake();
}
function indicate(key){
    selected=key;
    style('campus',key==='campus');
    const b=views.find(button=>button.dataset.view===key);
    views.forEach(button=>pressed(button,button===b));
    if(!opening && b && rail.scrollWidth>rail.clientWidth+1) {
        const viewport=rail.getBoundingClientRect(),rect=b.getBoundingClientRect();
        if(rect.left<viewport.left+5 || rect.right>viewport.right-5)
            rail.scrollBy({left:rect.left-viewport.left+(rect.width-viewport.width)*.5,behavior:reduced.matches||b===views[0]?'instant':'smooth'});
    }
}
function still(key,slide=null){
    if(currentPoster===key && currentSlide===slide)return;
    currentPoster=key;
    currentSlide=slide;
    // A matching <source> would otherwise override the other stills
    // and the first slide on phones and ultrawide displays.
    const index=library.indexOf(key);
    const front=slide===null && key==='building-1';
    for(const [source,media] of frontSources)source.media=front?media:'not all';
    const image=slide!==null?'film/'+(slide+1)+'.webp?v=9':
        posters.get(key)||'view'+(index+1)+'.webp?v=9';
    poster.src=front?frontPoster:'./assets/'+image;
    poster.alt=slides[slide]?.[1]||plan?.views[index]?.[1]||
        views.find(b=>b.dataset.view===key)?.textContent.trim()||'The campus at Thames Valley Park';
}
function splash(open) {
    opening=open;
    style('opening',open);
    show('intro',open);
    $('title').disabled=open;
    if(api)api.nav.controls.enabled=usable() && !open;
    if(open){
        style('headquarters',false);
        still('building-1');
        show('toast',false);
        hide(false);
    } else {
        canvas.focus({preventScroll:true});
    }
    sync();
}
function sync(){
    const film=touring(),gate=mode==='gate';
    style('touring',film);
    style('at-gate',gate);
    style('flat',flat);
    pressed($('cinematic'),film);
    pressed($('gate'),gate);
    pressed($('orbit'),mode==='orbit');
    icon('cinematic',film?'pause':'film');
    caption('cinematic',film?'Stop tour':flat?'Slideshow':'Cinematic');
    label('cinematic',film?'Stop tour (Esc)':flat?'Slideshow (C)':'Cinematic (C)');
    show('gatePanel',gate);
    show('sound',film);
    show('filmLine',film);
    show('quick',usable());
    show('fallback',flat && !opening && !film);
    show('start',ready||flat);
    show('loading',!ready&&!flat);
    caption('begin',flat?'Play slideshow':'Play cinematic');
    caption('explore',flat?'Still views':'Explore in 3D');
    icon('explore',flat?'camera':'box');
    $('retry').disabled=!ready&&!failed;
    write('retry',failed?'Retry 3D':ready?'Explore in 3D':'Loading 3D…');
    label('photo',flat?'Download this view':'Download a snapshot');
    if(api)api.nav.controls.enabled=usable()&&!opening;
    sound();
}
function change(next){
    const before=mode;
    panel(false);
    api?.nav.stop();
    if(touring())score.stop();
    mode=next;
    if(mode!=='explore'){style('headquarters',false);indicate(null);}
    if(opening)splash(false);
    if(touring())score.start();
    if(touring() || before==='film' || next==='gate' || before==='gate')applyLight();
    wake();
    sync();
    ask();
}
function manual(){
    if(opening)return;
    change('explore');
    indicate(flat?currentPoster:null);
}
function position(key,jump){
    if(key==='campus')api.nav.goShot('Five buildings',0,jump);
    else if(key==='fountain')api.nav.goShot('On the water',.5,jump);
    else api.nav.go(plan.views[library.indexOf(key)][2],jump);
}
function go(key,immediate=false){
    if(!ready && !flat)return;
    if(key==='barriers' && usable()){gate();return;}
    const jump=opening||immediate||api?.tier===0;
    change('explore');
    style('headquarters',key==='building-1');
    if(flat)still(key);
    else position(key,jump);
    indicate(key);
    writeLink(key);
}
function toggleFilm(){
    if(!ready && !flat)return;
    if(touring())manual();
    else change('film');
}
function toggleOrbit(){
    if(!usable())return;
    if(mode==='orbit')manual();
    else {
        if(opening)api.nav.place(plan.overview);
        change('orbit');
        api.nav.auto();
    }
}
function angleGate(i){
    gateAngle=i%plan.gate.length;
    api.nav.place(plan.gate[gateAngle]);
    write('gateName',gateAngles[gateAngle]);
    writeLink(['barriers','lodge','woodland'][gateAngle]);
    ask();
}
function gate(i=0){
    if(!usable())return;
    // All three angles watch the same visit, including cars in the queue.
    if(mode!=='gate')gateStart=performance.now();
    change('gate');
    indicate('barriers');
    angleGate(i);
    if(!atmosphere(setting,weather.current).traffic)message('Daylight preview · Traffic stops at night');
}
function home(){
    if(opening)return;
    change('explore');
    splash(true);
    writeLink('');
    indicate('entrance');
    $('begin').focus({preventScroll:true});
}
function move(fn) {
    if(!usable()||opening)return;
    manual();
    fn(api.nav);
    ask();
}
function link(){
    if(!ready && !flat)return;
    const part=location.hash.slice(1).toLowerCase();
    if(!part)return;
    if(library.includes(part)||posters.has(part))go(part,true);
    else if(['gate','lodge','woodland'].includes(part)){
        if(flat)go('barriers');
        else gate(part==='lodge'?1:part==='woodland'?2:0);
    }
}


function ask(){
    dirty=true;
    schedule();
}
function schedule(){
    if(!frameId && !opening && !document.hidden)frameId=requestAnimationFrame(tick);
}
function tick(now){
    frameId=0;
    if(opening || document.hidden || !ready && !flat)return;
    const elapsed=now-previous;
    const seconds=touring()?wrap(score.seconds,DURATION):
        mode==='gate'?Math.max(0,now-gateStart)/1000:0;
    if(touring())filmLine.style.transform=`scaleX(${seconds/DURATION})`;
    if(flat){
        if(touring()){
            const slide=Math.floor(seconds*slides.length/DURATION);
            if(slide!==currentSlide || selected!==currentPoster){
                still(slides[slide][0],slide);
                indicate(currentPoster);
            }
            schedule();
        }
        return;
    }
    const moving=touring() || api.nav.flight || api.nav.orbit || api.nav.moving;
    const effects=environment.rain || environment.snow || mode==='gate' || (selected==='fountain' && !environment.frozen);
    const hz=api.tier===0?(moving||effects?24:12):moving?60:effects?36:reduced.matches?10:24;
    if(dirty || elapsed>=1000/hz-.7){
        try{
            previous=now;
            api.render(Math.max(0,Math.min(elapsed*.001,.25)),now,mode,seconds,requestShot);
            $('needle').style.transform=`rotate(${api.nav.heading}rad)`;
            if(requestShot){
                requestShot=false;
                canvas.toBlob(saveBlob,'image/png');
            }
            dirty=false;
        }catch(e){
            fallback(e);
        }
    }
    if(!flat||touring())schedule();
}
function download(url,name){
    const a=document.createElement('a');
    a.href=url;a.download='Thames-Valley-Park-'+name;
    document.body.append(a);a.click();a.remove();
}
function saveBlob(blob){
    if(!blob){message('Snapshot unavailable');return;}
    const url=URL.createObjectURL(blob);
    download(url,new Date().toISOString().replace(/[.:]/g,'-')+'.png');
    setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function shot(){
    if(flat)download(poster.currentSrc||poster.src,currentSlide===null?`View-${currentPoster}.webp`:`Scene-${currentSlide+1}.webp`);
    else{requestShot=true;ask();}
}
function fallback(error){
    if(failed)return;
    clearTimeout(skipTimer);
    failed=true;
    ready=false;
    console.warn('Using the rendered stills.',error);
    flat=true;
    if(!opening && !touring()){
        change('explore');
        const key=selected??'entrance';
        style('headquarters',key==='building-1');
        still(key);
        indicate(key);
    }
    sync();
    if(opening)link();
    if(touring())ask();
}
function skip(){
    flat=true;
    sync();
    go('entrance');
}
function retry(){
    if(failed){location.reload();return;}
    if(!ready)return;
    flat=false;
    sync();
    applyLight();
    go(currentPoster??'campus',true);
}
function resize(){
    if(!api)return;
    api.resize();
    if(!usable()||opening)return;
    const nav=api.nav;
    nav.resize(canvas.clientWidth,canvas.clientHeight);
    if(mode==='gate')nav.place(plan.gate[gateAngle]);
    else if(mode==='explore' && selected!==null){
        position(selected,true);
        indicate(selected);
    }
}
function fullscreen(){
    const full=!!document.fullscreenElement;
    icon('full',full?'shrink':'expand');
    label('full',full?'Exit fullscreen':'Enter fullscreen');
    resize();
}
async function toggleFull(){
    try{
        if(document.fullscreenElement)await document.exitFullscreen();
        else await document.documentElement.requestFullscreen();
    } catch {message('Fullscreen is unavailable in this browser.');}
}
function about(){
    if(guide.open){guide.close();return;}
    panel(false);
    clearTimeout(hideTimer);
    guide.showModal();
}
function inspect(fn){
    guide.close();fn();
}
function keyboard(e){
    if(guide.open || e.ctrlKey || e.altKey || e.metaKey || e.defaultPrevented)return;
    const key=e.key.toLowerCase();
    if(key==='escape' && !$('options').hidden){
        panel(false);
        $('mode').focus();
        wake();
    } else if(key==='?' || key==='i')about();
    else if(!ready&&!flat)return;
    else if(/^[1-6]$/.test(key))go(views[Number(key)-1].dataset.view);
    else if(key==='0')go('campus');
    else if(key==='home')go('entrance');
    else if(key==='c')toggleFilm();
    else if(key==='g' && usable())mode==='gate'?manual():gate();
    else if(key==='o' && usable())toggleOrbit();
    else if(opening)return;
    else if(key==='h')hide(!concealed);
    else if(key==='escape')manual();
    else if(key==='m' && touring()){score.toggle();wake();}
    else if(key===' ' && !e.target.closest('a,button'))toggleFilm();
    else if(!usable())return;
    else if(key==='-' || key==='_')move(n=>n.zoom(1.22));
    else if(key==='+' || key==='=')move(n=>n.zoom(.82));
    else if(key==='arrowup')move(n=>n.rotate(0,.048));
    else if(key==='arrowdown')move(n=>n.rotate(0,-.048));
    else if(key==='arrowleft')move(n=>n.rotate(.062,0));
    else if(key==='arrowright')move(n=>n.rotate(-.062,0));
    else return;
    e.preventDefault();
}

on('begin',toggleFilm);
on('explore',()=>go('entrance'));
on('skip',skip);
on('retry',retry);
on('title',home);
on('cinematic',toggleFilm);
on('orbit',toggleOrbit);
on('sound',()=>{score.toggle();wake();});
on('gate',()=>mode==='gate'?manual():gate());
on('reverse',()=>angleGate(gateAngle+1));
on('closeGate',manual);
on('home',()=>go('entrance'));
on('overview',()=>go('campus'));
on('north',()=>move(n=>n.lookNorth()));
on('near',()=>move(n=>n.zoom(.79)));
on('far',()=>move(n=>n.zoom(1/.79)));
on('hide',()=>hide(true));
on('reveal',wake);
on('about',about);
on('dismiss',()=>guide.close());
on('fromAbove',()=>inspect(()=>go('campus')));
on('watch',()=>inspect(()=>gate()));
on('mode',e=>panel($('options').hidden,e.detail===0));
on('photo',shot);
on('poster',()=>{if(touring())manual();});
guide.addEventListener('click',e=>{
    if(e.target!==guide)return;
    const r=guide.getBoundingClientRect();
    if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom)guide.close();
});
guide.addEventListener('close',wake);
show('full',!!document.fullscreenEnabled);
on('full',toggleFull);
document.addEventListener('fullscreenchange',fullscreen);
views.forEach(b=>b.addEventListener('click',()=>go(b.dataset.view)));
lights.forEach(b=>b.addEventListener('click',()=>chooseLight(b.dataset.light)));
document.addEventListener('pointerdown',e=>{
    if(!e.target.closest('.picker'))panel(false);
    if(touring())wake();
},{capture:true});
// OrbitControls owns wheel zoom over the 3D canvas. A wheel gesture
// over the rest of the page still interrupts automated camera movement.
document.addEventListener('wheel',e=>{
    if(!opening && !guide.open && e.target!==canvas && !e.target.closest('.menu') &&
       (touring()||mode==='orbit'))manual();
},{passive:true});
document.addEventListener('pointermove',()=>{if(touring())wake();},{passive:true});
document.addEventListener('focusin',e=>{
    if(e.target.closest('button,a') && e.target.matches(':focus-visible') && !opening)wake();
});
document.addEventListener('keydown',keyboard);
window.addEventListener('resize',resize);
window.addEventListener('hashchange',link);
document.addEventListener('visibilitychange',()=>{
    score.hidden(document.hidden);
    if(document.hidden){
        cancelAnimationFrame(frameId);
        frameId=0;
    } else {
        previous=performance.now();
        if(setting==='live'){report();weather.refresh();}
        ask();
    }
});
window.addEventListener('pagehide',()=>score.hidden(true));
window.addEventListener('pageshow',e=>{if(e.persisted){score.hidden(false);ask();}});
setInterval(()=>{
    if(!document.hidden && (setting==='live'||!$('options').hidden)){
        report();weather.refresh();
    }
},30000);
if(matchMedia('(pointer: coarse)').matches){
    write('dragTip','Drag to orbit');
    write('zoomTip','Pinch to zoom');
}
async function load(){
    try {
        progress(2);
        if(!navigator.connection?.saveData)score.preload();
        skipTimer=setTimeout(()=>{if(!ready && !failed)show('skip',true);},7500);
        const scene=await import('./scene.js');
        plan=await scene.manifest();
        api=await scene.init(canvas,plan,{progress,ask,manual,failure:fallback});
        if(failed)return;
        clearTimeout(skipTimer);
        progress(100);
        ready=true;
        sync();
        if(Object.hasOwn(scenes,desired))setting=desired;
        applyLight();
        if(setting==='live')weather.refresh();
        if(!flat)link();
        // Prepare the first frame behind the Building 1 poster. Leave both
        // clocks stopped until Play can unlock audio on the visitor's tap.
        if(opening && usable() && setting==='day')api.render(0,performance.now(),'film',0);
    }catch(e){fallback(e);}
}
load();
