import { fromMap, toMap, illustrated, finishName, layoutName } from './scenarios.js';
import { findView, originalViews, studyViews, studySlides, stillPath } from './site-views.js';
import { SiteMap } from './site-map.js';
import { asset, packaged } from './resources.js';
import { stops, locationById, cameraAt } from './visit.js';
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
let views=[];
const lights=Array.from(document.querySelectorAll('[data-light]'));
const canvas=$('world'),poster=$('poster'),guide=$('guide');
const rail=$('explorer').querySelector('nav');
const trays={explore:'explorer',compare:'comparison'};
const meter=document.querySelector('progress');
const filmLine=document.querySelector('#filmLine b');
const desired=new URLSearchParams(location.search).get('weather');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const weather=new Weather(report);
const score=new Score(sound);

let api,plan,ready=false,flat=false,opening=true,mode='explore';
let selected='campus',setting='day',environment;
let notifyTimer,hideTimer,skipTimer,frameId,previous=0,dirty=true,concealed=false;
let currentPoster='campus',currentSlide=null,requestShot=false,failed=false;
const usable=()=>!!api && !flat;
const touring=()=>mode==='film';

let visit=null,requestId=0;
const map=new SiteMap({
    stills:()=>flat,
    pause(){
        tray(null);
        panel(false);
        if(touring() || mode==='orbit' || api?.nav.flight)manual();
        if(api)api.nav.controls.enabled=false;
        cancelAnimationFrame(frameId);
        frameId=0;
    },
    resume(id){
        previous=performance.now();
        if(api)api.nav.controls.enabled=usable();
        chooseLayout(fromMap(map.view,map.voltage),facade,{location:id});
        if(!id&&!clearance.open)$('openMap').focus({preventScroll:true});
        ask();
    }
});
const clearance=$('clearance');
const layouts=Array.from(document.querySelectorAll('[data-layout]'));
const finishes=Array.from(document.querySelectorAll('[data-facade]'));
const initial=new URLSearchParams(location.search);
const legacyLink=findView(originalViews,location.hash.slice(1))>=0;
let layout=!initial.has('plan') && legacyLink?'existing':fromMap(map.view,map.voltage);
let facade=initial.get('facade')==='louvres'?'louvres':'fins';
let proposed=layout==='existing'?fromMap('illustration',map.voltage):layout;
let pending=null,posterState=null;

function syncPlan(){
    map.view=toMap(layout);
    if(illustrated(layout))map.voltage=layout==='kv132'?132:33;
    if(!map.active)map.write();
    if(location.protocol!=='file:'){
        const url=new URL(location.href);
        if(facade==='louvres')url.searchParams.set('facade',facade);
        else url.searchParams.delete('facade');
        if(url.href!==location.href)history.replaceState(history.state,'',url);
    }
}
function buildRail(){
    const existing=layout==='existing';
    const entries=existing?[studyViews[0],...originalViews]:studyViews;
    rail.classList.toggle('original',existing);
    write('exploreTitle',existing?'Explore the existing campus':'Explore the site');
    views=entries.map(([key,text],i)=>{
        const b=document.createElement('button');
        b.dataset.view=key;
        b.title=text+' ('+(i+1)+')';
        const image=new Image();
        image.alt='';
        image.src=asset('./assets/'+stillPath(key,layout,facade,true)+'?v=13');
        const label=document.createElement('span');
        label.textContent=text;
        b.append(image,label);
        b.addEventListener('click',()=>go(key));
        pressed(b,selected===key);
        return b;
    });
    rail.replaceChildren(...views);
}
function showLayout(){
    const existing=layout==='existing';
    const description=layoutName(layout)+(illustrated(layout)?' · '+finishName(facade):'');
    caption('sceneLabel',description+(flat?' · Stills':''));
    icon('sceneLabel',flat?'camera':'box');
    pressed($('before'),existing);
    pressed($('proposal'),!existing);
    write('proposal',proposed==='parameters'?'Parameters':'Proposed');
    $('proposal').title='Show '+layoutName(proposed).toLowerCase()+' (B)';
    write('compareTitle',flat?'Compare still views':'Compare in 3D');
    write('compareHint',flat?'Compare the same preset where available.':'Change the layout from the same viewpoint.');
    layouts.forEach(b=>pressed(b,b.dataset.layout===layout));
    finishes.forEach(b=>pressed(b,b.dataset.facade===facade));
    show('treatments',illustrated(layout));
    write('modelNote',existing?'The five existing office buildings and their surroundings.':
        layout==='parameters'?'Volumes show submitted height limits. The 30.5 m limit includes roof plant.':
        'Both layouts and façade treatments are illustrative. The final design and power connection remain unconfirmed.');
    document.body.dataset.layout=layout;
    document.body.dataset.facade=facade;
}
function applyLayout(id,finish,options={}){
    const changed=id!==layout;
    const sceneChanged=changed||facade!==finish;
    layout=id;
    facade=finish;
    if(layout!=='existing')proposed=layout;
    syncPlan();
    if(sceneChanged||!views.length)buildRail();
    showLayout();
    // Returning from the map without changing layout keeps the shadow
    // map, reflection probe and stationary software frame valid.
    if(api&&sceneChanged)api.scenario(layout,facade);
    if(options.location){
        goLocation(options.location);
    }else if(options.overview){
        go('campus',true);
    }else if(flat){
        const key=findView(studyViews,currentPoster)>=0?currentPoster:'campus';
        still(key);indicate(key);writeLink(key);
    }else if(changed && selected && !selected.startsWith('location-') && findView(studyViews,selected)<0){
        // Preserve the exact free camera when a legacy-only bookmark is
        // no longer listed. Do not re-fly it during the next resize.
        indicate(null);writeLink('');
    }else indicate(selected);
    ask();
}
function chooseLayout(id,finish=facade,options={}){
    if(opening)return;
    if(touring()||mode==='orbit'||api?.nav.flight)manual();
    if(id!==layout && !options.location && usable() && api.obstructed(id)){
        pending={id,finish};
        write('clearanceNote','This camera would be inside a building or below ground in the other view. Switch to the lake overview to compare both layouts from there.');
        clearance.returnValue='';
        clearance.showModal();
        return;
    }
    applyLayout(id,finish,options);
}
clearance.addEventListener('close',()=>{
    const next=pending;
    pending=null;
    if(!next)return;
    if(clearance.returnValue==='overview')applyLayout(next.id,next.finish,{overview:true});
    else syncPlan();
});
function toggleBefore(){chooseLayout(layout==='existing'?proposed:'existing');}
on('before',()=>chooseLayout('existing'));
on('proposal',()=>chooseLayout(proposed));
layouts.forEach(b=>b.addEventListener('click',()=>chooseLayout(b.dataset.layout)));
finishes.forEach(b=>b.addEventListener('click',()=>chooseLayout(layout,b.dataset.facade)));
buildRail();
showLayout();


function tray(name,focus=false){
    if(name)panel(false);
    for(const [id,target] of Object.entries(trays)){
        const active=id===name;
        show(target,active);
        $(id).setAttribute('aria-expanded',String(active));
        if(active && focus)($(target).querySelector('[aria-pressed=true]')||$(target).querySelector('button')).focus();
    }
    if(name==='explore')indicate(selected);
}
function toggleTray(id,event){
    if(touring() || mode==='orbit')manual();
    tray($(trays[id]).hidden?id:null,event.detail===0);
}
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
    if(value){panel(false);tray(null);}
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
        tray(null);
        clearTimeout(hideTimer);
        if(!packaged || setting==='live')weather.refresh();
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
    const key=touring()?'day':setting;
    const state=key==='live'?(r||atmosphere('live',weather.current)):atmosphere(key);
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
function writeLink(part=location.hash) {
    const url=new URL(location.href);
    url.hash=part;
    // File URLs can change their fragment but cannot rewrite the query.
    if(location.protocol!=='file:'){
        if(setting==='day')url.searchParams.delete('weather');
        else url.searchParams.set('weather',setting);
    }
    if(url.href!==location.href)history.replaceState(history.state,'',url);
}
function chooseLight(key){
    panel(false);
    if(touring())manual();
    setting=key;
    writeLink();
    applyLight();
    if(key==='live')weather.refresh(weather.failed);
    $('mode').focus({preventScroll:true});
    wake();
}
function indicate(key){
    selected=key;
    const location=key?.startsWith('location-') && visit;
    show('locationName',location);
    show('locationNote',location);
    show('tip',!location);
    if(location){
        write('locationName',visit.name);
        write('locationNote',visit.bearing===undefined?'Selected on the site map':'Approximate direction · Perspective view');
    }
    const b=views.find(button=>button.dataset.view===key);
    views.forEach(button=>pressed(button,button===b));
    if(!opening && !$('explorer').hidden && b && rail.scrollWidth>rail.clientWidth+1) {
        const viewport=rail.getBoundingClientRect(),rect=b.getBoundingClientRect();
        if(rect.left<viewport.left+5 || rect.right>viewport.right-5)
            rail.scrollBy({left:rect.left-viewport.left+(rect.width-viewport.width)*.5,behavior:reduced.matches||b===views[0]?'instant':'smooth'});
    }
}
function still(key,slide=null){
    const state=layout+'-'+facade;
    if(currentPoster===key && currentSlide===slide && posterState===state)return;
    currentPoster=key;
    currentSlide=slide;
    posterState=state;
    const old=slide!==null && layout==='existing';
    const image=old?'film/'+stops[slide][0]+'.webp':stillPath(key,layout,facade);
    poster.src=asset('./assets/'+image+'?v=13');
    const entry=[...studyViews,...originalViews].find(([id])=>id===key);
    poster.alt=old?stops[slide][3]:layoutName(layout)+' · '+(entry?.[1]||'Overview');
}
function reveal(){
    opening=false;
    style('opening',false);
    show('intro',false);
    $('title').disabled=false;
    canvas.focus({preventScroll:true});
}
function sync(){
    const film=touring();
    style('touring',film);
    style('flat',flat);
    pressed($('cinematic'),film);
    pressed($('orbit'),mode==='orbit');
    icon('cinematic',film?'pause':'play');
    caption('cinematic',film?'Stop':flat?'Slides':'Tour');
    label('cinematic',film?'Stop tour (Esc)':flat?'Slideshow (C)':'Tour (C)');
    show('sound',film);
    show('filmLine',film);
    show('fallback',flat && !opening && !film);
    showLayout();
    map.sync();
    $('retry').disabled=!ready&&!failed;
    write('retry',failed?'Retry 3D':ready?'Explore in 3D':'Loading 3D…');
    label('photo',flat?'Download this view':'Download a snapshot');
    if(api)api.nav.controls.enabled=usable()&&!opening&&!map.active;
    sound();
}
function change(next){
    requestId++;
    tray(null);
    const before=mode;
    panel(false);
    api?.nav.stop();
    if(touring())score.stop();
    mode=next;
    if(mode!=='explore')indicate(null);
    if(opening)reveal();
    if(touring())score.start(layout);
    if(touring() || before==='film')applyLight();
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
    if(key?.startsWith('location-') && visit)
        api.nav.go(cameraAt(visit,canvas.clientWidth/Math.max(1,canvas.clientHeight)),true);
    else if(key==='wide')api.nav.goShot('Five buildings',0,jump);
    else if(key==='fountain')api.nav.goShot('On the water',.5,jump);
    else if(findView(studyViews,key)>=0)api.nav.go(plan.study.views[findView(studyViews,key)][2],jump);
    else api.nav.go(plan.views[findView(originalViews,key)][2],jump);
}
function go(key,immediate=false){
    if(!ready && !flat)return;
    const jump=opening||immediate||api?.tier===0;
    change('explore');
    if(flat)still(key);
    else position(key,jump);
    indicate(key);
    writeLink(key);
}
async function goLocation(id){
    const ticket=++requestId;
    try{
        const place=await locationById(id);
        // A shared map link can include a 3D camera destination. Finish
        // positioning it behind the dialog so returning from Map works
        // even if the location index arrived after the map opened.
        if(ticket!==requestId)return;
        if(!place || !usable())throw new Error('Unavailable location');
        visit=place;
        go('location-'+id,true);
        if(!map.active)canvas.focus({preventScroll:true});
    }catch{
        if(ticket!==requestId)return;
        message('This location could not be loaded. Showing the campus overview.');
        go('campus',true);
    }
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
        if(opening)api.nav.place(plan.study.views[0][2]);
        change('orbit');
        api.nav.auto();
    }
}
function home(){
    go('campus');
    canvas.focus({preventScroll:true});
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
    if(part.startsWith('location-') && usable()){
        if(opening)change('explore');
        goLocation(part.slice(9));
    }else if(part==='building-1' || part==='entrance'){
        // Old links now arrive at the area in context.
        if(usable()){
            if(opening)change('explore');
            goLocation(part==='building-1'?'campus-b1':'access-main');
        }else go('campus',true);
    }else if(findView(studyViews,part)>=0 || (layout==='existing'&&findView(originalViews,part)>=0))go(part,true);
    else go('campus',true);
}
function enter(){
    const linked=new URLSearchParams(location.search).get('mode')==='map';
    syncPlan();
    link();
    if(linked)map.open(undefined,undefined,false);
}
function ask(){
    dirty=true;
    schedule();
}
function schedule(){
    if(!frameId && !opening && !document.hidden && !map.active)frameId=requestAnimationFrame(tick);
}
function tick(now){
    frameId=0;
    if(opening || map.active || document.hidden || !ready && !flat)return;
    const elapsed=now-previous;
    const seconds=touring()?wrap(score.seconds,DURATION):
        0;
    if(touring())filmLine.style.transform=`scaleX(${seconds/DURATION})`;
    if(flat){
        if(touring()){
            const slide=Math.floor(seconds*stops.length/DURATION);
            if(slide!==currentSlide || selected!==currentPoster){
                still(layout==='existing'?stops[slide][2]:studySlides[slide],slide);
                indicate(currentPoster);
            }
            schedule();
        }
        return;
    }
    const moving=touring() || api.nav.flight || api.nav.orbit || api.nav.moving;
    const effects=api.spinning || environment.rain || environment.snow || (selected==='fountain' && !environment.frozen);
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
            // A flight can finish during nav.update(), after the renderer
            // picked its lower resolution for motion. Draw one settled frame
            // even if reduced motion stops the normal animation loop.
            dirty=Boolean(moving && !touring() && !api.nav.flight && !api.nav.orbit && !api.nav.moving);
        }catch(e){
            fallback(e);
        }
    }
    // With reduced motion, hold a settled view until a control, weather
    // change or resize asks for another frame. An explicit tour still plays.
    if(touring() || !flat && (moving || !reduced.matches))schedule();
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
        const key=selected && !selected.startsWith('location-')?selected:'campus';
        change('explore');
        still(key);
        indicate(key);
    }
    sync();
    if(opening)enter();
    if(touring())ask();
}
function skip(){
    flat=true;
    sync();
    enter();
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
    if(mode==='explore' && selected!==null){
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
    tray(null);
    guide.showModal();
}
function keyboard(e){
    if(map.active || guide.open || clearance.open || e.ctrlKey || e.altKey || e.metaKey || e.defaultPrevented)return;
    const key=e.key.toLowerCase();
    if(key==='escape' && (!$('explorer').hidden || !$('comparison').hidden)){
        const id=$('explorer').hidden?'compare':'explore';
        tray(null);
        $(id).focus({preventScroll:true});
    }else if(key==='escape' && !$('options').hidden){
        panel(false);
        $('mode').focus();
        wake();
    } else if(key==='?' || key==='i')about();
    else if(!ready&&!flat)return;
    else if(/^[1-9]$/.test(key)&&Number(key)<=views.length)go(views[Number(key)-1].dataset.view);
    else if(key==='0')go('campus');
    else if(key==='home')home();
    else if(key==='p')map.open();
    else if(key==='b')toggleBefore();
    else if(key==='c')toggleFilm();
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

for(const id of Object.keys(trays))on(id,e=>toggleTray(id,e));
on('closeViews',()=>{tray(null);$('explore').focus();});
on('closeComparison',()=>{tray(null);$('compare').focus();});
on('openMap',()=>map.open());
on('skip',skip);
on('retry',retry);
on('title',home);
on('cinematic',toggleFilm);
on('orbit',toggleOrbit);
on('sound',()=>{score.toggle();wake();});
on('home',home);
on('north',()=>move(n=>n.lookNorth()));
on('near',()=>move(n=>n.zoom(.79)));
on('far',()=>move(n=>n.zoom(1/.79)));
on('hide',()=>hide(true));
on('reveal',wake);
on('about',about);
on('dismiss',()=>guide.close());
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
lights.forEach(b=>b.addEventListener('click',()=>chooseLight(b.dataset.light)));
document.addEventListener('pointerdown',e=>{
    if(!e.target.closest('.picker'))panel(false);
    if(!e.target.closest('.tray,#compare,#explore'))tray(null);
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
reduced.addEventListener('change',ask);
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
        report();
        if(!packaged || setting==='live')weather.refresh();
    }
},30000);
if(matchMedia('(pointer: coarse)').matches){
    write('dragTip','Drag to orbit');
    write('zoomTip','Pinch to zoom');
}
async function load(){
    try {
        progress(2);
        skipTimer=setTimeout(()=>{if(!ready && !failed)show('skip',true);},7500);
        const scene=await import('./scene.js');
        plan=await scene.manifest();
        api=await scene.init(canvas,plan,{progress,ask,manual,failure:fallback});
        if(failed)return;
        clearTimeout(skipTimer);
        progress(100);
        ready=true;
        api.scenario(layout,facade);
        sync();
        if(Object.hasOwn(scenes,desired))setting=desired;
        applyLight();
        if(setting==='live')weather.refresh();
        if(!flat)enter();
    }catch(e){fallback(e);}
}
load();
