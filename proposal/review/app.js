'use strict';
(async () => {
  const byId=id=>document.getElementById(id);
  const plan=byId('plan'), panel=byId('panel'), stage=byId('stage');
  const media=matchMedia('(max-width:800px), (max-height:540px)');
  const landscape=matchMedia('(max-height:540px) and (min-width:600px)');
  const icon=Evidence.icon;
  const s={...Atlas.defaults};
  const embedded=location.href==='about:srcdoc' && window.REVIEW_FILES && window.frameElement?.id==='mapFrame';
  const query=new URLSearchParams(embedded?window.frameElement.dataset.plan:location.search);
  const viewerOrigin=embedded?parent.location.origin:location.origin;
  const diskFrame=embedded && parent.location.protocol==='file:';
  const linked=window.parent!==window && query.has('linked') && (embedded || location.origin!=='null');
  const send=(type,id)=>{if(linked) parent.postMessage({
    channel:'tvpdc-map',type,id,view:s.view,voltage:s.voltage
  },diskFrame?'*':viewerOrigin);};
  const layerLabels={
    boundary:'Application boundary',
    green:'Landscape & planting',
    roads:'Access & parking',
    demolition:'Demolition outlines',
    zones:'Development zones',
    grade:'Ground levels',
    constraints:'Walls, fence & gas zone',
    impact:'Tree changes', photos:'Summer viewpoints',
  };
  const modes={
    illustration:'The reported 132 kV preference is unconfirmed. Both plans are illustrative.',
    parameters:'Heights above proposed ground, in metres. Purple hatching marks development zones.',
    existing:'Solid building outlines show the existing model. Red hatching marks demolition.',
  };
  const groups={application:'Site boundary',campus:'Existing campus',demolition:'Demolition',
    parameters:'Submitted parameters',kv33:'Illustration · 33 kV',kv132:'Illustration · 132 kV',
    access:'Access',constraints:'Constraints',grade:'Platforms',edge:'Existing level labels',
    photos:'Summer viewpoints · 25 August 2026',zones:'Development zones',impact:'Additional removals for 132 kV'};
  let data, frame, camera, layout, pending=0, fitMode='site';
  let previewURL;
  const stored={};
  const pointers=new Map();
  let gesture, moved=false;

  function initDownload() {
    if (!window.REVIEW_FILES?.pdf) return;
    const link=byId('download');
    link.addEventListener('click',()=>{
      if (!previewURL) {
        const bytes=Uint8Array.from(atob(window.REVIEW_FILES.pdf),c=>c.charCodeAt(0));
        previewURL=URL.createObjectURL(new Blob([bytes],{type:'application/pdf'}));
      }
      link.href=previewURL;
    });
  }

  function dimensions() {
    const w=stage.clientWidth,h=stage.clientHeight;
    const mobile=media.matches, wide=landscape.matches;
    const margin=parseFloat(getComputedStyle(panel).left);
    const reserve=mobile?(wide?panel.offsetWidth+16:0):panel.offsetWidth+margin+8;
    const right=mobile?(wide?46:0):65;
    const header=mobile?(wide?5:45):12;
    const footer=mobile?(wide?18:byId('option').closest('.modes').offsetHeight+28):71;
    const innerW=w-reserve-right,innerH=h-header-footer;
    const cx=reserve+innerW/2,cy=header+innerH/2;
    byId('inspect').style.left=cx+'px';
    return {w,h,cx,cy,innerW,innerH,ratio:Math.min(window.devicePixelRatio||1,2.5)};
  }

  function fitted(mode) {
    const bounds=mode==='area'?Atlas.areaBounds:mode==='photos'?Atlas.photoBounds:Atlas.siteBounds;
    return Atlas.fit(layout.innerW,layout.innerH,bounds,media.matches?10:16);
  }

  function align() {
    if (!stage.clientWidth || !stage.clientHeight) return;
    layout=dimensions();
    if (!camera || fitMode) camera=fitted(fitMode);
    requestDraw();
  }
  function fit(mode) {
    fitMode=mode;
    camera=fitted(mode);
    clearDetail();
    collapse();
    requestDraw();
  }
  function requestDraw() {
    if (!pending) pending=requestAnimationFrame(paint);
  }
  function paint() {
    pending=0;
    if (!data || !layout || !camera) return;
    frame=Atlas.draw(plan,data,s,camera,layout);
    const lengths=[1,2,5,10,20,25,50,100,200,250,500,1000,2000,5000];
    const scale=lengths.filter(a=>a*camera.z<105).pop()||1;
    byId('scale').textContent=scale>=1000?scale/1000+' km':scale+' m';
    byId('scale').style.width=scale*camera.z+'px';
    byId('out').disabled=camera.z<=fitted('area').z+.0001;
    byId('in').disabled=camera.z>=18;
    coordinates(camera.x,camera.y);
  }
  function coordinates(e,n) {
    const [x,y]=data.info.origin;
    byId('position').textContent='E '+Math.round(e+x)+'   ·   N '+Math.round(n+y);
  }
  function move(x,y,z=camera.z) {
    fitMode=null;
    const [l,b,r,t]=Atlas.areaBounds;
    const minZ=fitted('area').z;
    if (z<=minZ) {
      camera=fitted('area'); fitMode='area';
    } else {
      camera={x:Atlas.constrain(x,l,r),y:Atlas.constrain(y,b,t),z:Math.min(18,z)};
    }
    hideTip();
    requestDraw();
  }
  function zoom(factor,x=layout.cx,y=layout.cy) {
    const z=Atlas.constrain(camera.z*factor,fitted('area').z,18);
    move(camera.x+(x-layout.cx)*(1/camera.z-1/z),
         camera.y-(y-layout.cy)*(1/camera.z-1/z),z);
  }
  function local(event) {
    const rect=plan.getBoundingClientRect();
    return [event.clientX-rect.left,event.clientY-rect.top];
  }

  function enabled(key) {
    if (key==='photos') return true;
    if (s.view==='existing') return key==='demolition' || key==='boundary';
    return s.view==='illustration' || key!=='impact';
  }
  function buildLayers() {
    for (const [key,label] of Object.entries(layerLabels)) {
      const button=document.createElement('button');
      button.className='layer';
      button.dataset.layer=key;
      button.setAttribute('role','switch');
      const symbol=key==='grade'?'+':key==='impact'?icon('tree'):key==='photos'?icon('camera'):'';
      button.innerHTML='<span aria-hidden="true" class="sample '+key+'">'+symbol+'</span><span>'+
        label+(key==='impact'?'<small id="treeCount"></small>':'')+'</span><i class="toggle"></i>';
      byId('layers').append(button);
    }
  }
  function sync() {
    document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===s.view));
    document.querySelectorAll('[data-voltage]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.voltage===s.voltage));
    byId('description').textContent=modes[s.view];
    byId('option').hidden=s.view!=='illustration';
    byId('mobileNote').hidden=s.view==='illustration';
    byId('mobileNote').textContent=s.view==='parameters' ?
      (s.grade?'Ground levels · m AOD':'Heights above ground') :
      (s.demolition?'Hatching marks demolition':'Existing campus model');
    byId('gridToggle').setAttribute('aria-pressed',s.grid);
    document.querySelectorAll('[data-layer]').forEach(b=>{
      const key=b.dataset.layer;
      b.hidden=!enabled(key);
      b.setAttribute('aria-checked',!!s[key]);
    });
    byId('treeCount').textContent=s.voltage===33?'75 removed · 56 retained':'79 removed · 52 retained';
    byId('treeCount').hidden=!s.impact;
    if (s.view==='parameters' && !s.zones)
      byId('description').textContent='Heights above proposed ground, in metres. Enable Development zones to see the limits.';
    if (s.view==='existing' && !s.demolition)
      byId('description').textContent='Solid outlines show the existing model. Enable Demolition outlines to compare with DM-0000.';
    if (s.grade && s.view!=='existing')
      byId('description').textContent='Platforms and existing edge labels in metres above Ordnance Datum (AOD).';
    hideTip();
    requestDraw();
    send('plan');
  }
  function resetLayers(restore=true) {
    for (const key of Object.keys(layerLabels)) s[key]=Atlas.defaults[key];
    if (restore && fitMode==='photos') fit('site');
    s.demolition=s.view==='existing';
    s.zones=s.view==='parameters';
    s.grid=false;
    clearDetail();
    sync();
  }
  function changeView(view) {
    if (s.view===view) return;
    stored[s.view]=Object.fromEntries(Object.keys(layerLabels).map(k=>[k,s[k]]));
    s.view=view;
    const {grid,photos}=s;
    resetLayers(false);
    Object.assign(s,stored[view]||{},{grid,photos});
    sync();
    collapse();
    // The same location and scale are used across scenarios.
    layout=dimensions();
    requestDraw();
  }
  function collapse() {
    byId('showLayers').setAttribute('aria-expanded','false');
    panel.classList.remove('expanded');
  }
  function clearDetail() {
    s.selected=null;
    byId('detail').hidden=true;
    byId('inspect').hidden=false;
    requestDraw();
  }
  function select(el,focus=false) {
    collapse();
    hideTip();
    if (!el) { clearDetail(); return; }
    s.selected=el.id;
    const detail=byId('detail');
    byId('detailBody').innerHTML=Evidence.describe(data,el,s);
    detail.hidden=false;
    detail.scrollTop=0;
    byId('inspect').hidden=true;
    if (focus) {
      const [l,b,r,t]=el.bounds;
      const {innerW,innerH}=layout;
      const padding=Math.min(65,innerW*.14,innerH*.14);
      const fit=Atlas.fit(innerW,innerH,[l-4,b-4,r+4,t+4],padding);
      fit.z=Math.min(6,fit.z);
      if (media.matches && !landscape.matches)
        fit.y-=Math.max(0,(detail.clientHeight-120)/2)/fit.z;
      else if (innerW<720) fit.x+=Math.min(130,innerW*.16)/fit.z;
      move(fit.x,fit.y,fit.z);
      byId('closeDetail').focus({preventScroll:true});
    }
    requestDraw();
  }
  function hideTip() {
    byId('tooltip').hidden=true;
    plan.style.cursor='';
  }
  function hover(event) {
    if (!frame || event.pointerType!=='mouse') return;
    const [x,y]=local(event);
    coordinates(...Atlas.world(frame.v,x,y));
    const el=Atlas.identify(frame,x,y,4);
    if (!el || s.selected===el.id) {hideTip();return;}
    const tip=byId('tooltip');
    tip.textContent=el.name+(el.relativeM!==undefined?' · +'+el.relativeM+' m':'');
    tip.hidden=false;
    tip.style.left=Math.max(5,Math.min(x+15,layout.w-tip.offsetWidth-10))+'px';
    tip.style.top=Math.max(5,y-tip.offsetHeight-10)+'px';
    plan.style.cursor='pointer';
  }

  function featureList() {
    const list=byId('featureButtons');
    list.replaceChildren();
    // Include all enabled features even when the map has been panned away.
    const temp=document.createElement('canvas');
    const visible=Atlas.draw(temp,data,s,{x:0,y:-80,z:1},{w:400,h:360}).hit;
    for (const [group,title] of Object.entries(groups)) {
      const els=visible.filter(e=>e.layer===group);
      if (!els.length) continue;
      const heading=document.createElement('h3');
      heading.textContent=title;list.append(heading);
      for (const el of els) {
        const button=document.createElement('button');
        button.textContent=el.name+(el.existingAOD?' · '+el.existingAOD.toFixed(2)+' m':'')+
          (el.relativeM?' · +'+el.relativeM+' m':'');
        button.insertAdjacentHTML('beforeend',icon('arrow'));
        button.onclick=()=>{byId('inspectList').close();select(el,true);};
        list.append(button);
      }
    }
  }
  function showDialog(name) {
    document.querySelectorAll('dialog[open]').forEach(el=>el.close());
    if (name==='inspectList') featureList();
    hideTip();
    byId(name).showModal();
    byId(name).scrollTop=0;
  }

  function anchor() {
    const p=[...pointers.values()];
    if (!p.length) return;
    const [x,y]=p[0], [u,v]=p[1]||p[0];
    gesture={start:{...camera},x:(x+u)/2,y:(y+v)/2,d:Math.hypot(u-x,v-y)};
    if (p.length>1) moved=true;
  }
  function bind() {
    if (linked) {
      const back=byId('backToScene');
      document.body.classList.add('linked');
      back.hidden=false;
      back.onclick=()=>send('close');
      byId('linkedHelp').hidden=false;
      byId('seeLocation').hidden=query.has('stills');
      byId('seeLocation').onclick=()=>send('location',s.selected);
      window.addEventListener('message',event=>{
        const msg=event.data;
        if((event.origin!==viewerOrigin && !(diskFrame && event.origin==='null')) || event.source!==parent ||
           msg?.channel!=='tvpdc-viewer' || !Object.hasOwn(modes,msg.view) ||
           ![33,132].includes(msg.voltage)) return;
        byId('seeLocation').hidden=msg.stills;
        back.lastChild.textContent=msg.stills?' Back to views':' Back to 3D';
        if (s.voltage!==msg.voltage) {
          s.voltage=msg.voltage;
          clearDetail();
        }
        changeView(msg.view);
        sync();
        align();
      });
    }
    document.querySelectorAll('[data-dialog]').forEach(b=>b.onclick=()=>showDialog(b.dataset.dialog));
    document.querySelectorAll('dialog').forEach(d=>{
      d.querySelector('.dismiss').onclick=()=>d.close();
      d.onclick=event=>{if(event.target===d) d.close();};
    });
    document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>changeView(b.dataset.view));
    document.querySelectorAll('[data-voltage]').forEach(b=>b.onclick=()=>{
      s.voltage=+b.dataset.voltage;
      clearDetail();
      sync();
    });
    byId('layers').onclick=e=>{
      const layer=e.target.closest('[data-layer]')?.dataset.layer;
      if (!layer) return;
      s[layer]=!s[layer];
      clearDetail();
      sync();
      if (layer==='impact' && s.impact && media.matches) collapse();
      if (layer==='photos') {
        if (s.photos) fit('photos');
        else if (fitMode==='photos') fit('site');
      }
    };
    byId('reset').onclick=resetLayers;
    byId('showLayers').onclick=()=>{
      const open=panel.classList.toggle('expanded');
      byId('showLayers').setAttribute('aria-expanded',open);
      clearDetail();
    };
    byId('closeDetail').onclick=()=>{clearDetail(); plan.focus({preventScroll:true});};
    byId('gridToggle').onclick=()=>{s.grid=!s.grid;sync();};
    byId('fit').onclick=()=>fit('site');
    byId('region').onclick=()=>fit('area');
    byId('in').onclick=()=>zoom(1.4);
    byId('out').onclick=()=>zoom(1/1.4);
    plan.addEventListener('wheel',e=>{
      e.preventDefault();
      const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?layout.h:1);
      zoom(Math.exp(-Atlas.constrain(delta,-250,250)*.0025),...local(e));
    },{passive:false});
    plan.onpointerdown=e=>{
      if (e.button!==0) return;
      if (!pointers.size) moved=false;
      pointers.set(e.pointerId,local(e));
      plan.setPointerCapture(e.pointerId);
      hideTip();
      plan.classList.add('dragging');
      anchor();
    };
    plan.onpointermove=e=>{
      if (!pointers.has(e.pointerId)) { if (!pointers.size) hover(e); return; }
      pointers.set(e.pointerId,local(e));
      const p=[...pointers.values()];
      const [x,y]=p[0], [u,v]=p[1]||p[0];
      const px=(x+u)/2, py=(y+v)/2;
      const {start,x:gx,y:gy,d}=gesture;
      if (!moved && Math.hypot(px-gx,py-gy)<4) return;
      moved=true;
      const z=Atlas.constrain(start.z*(d>0?Math.hypot(u-x,v-y)/d:1),fitted('area').z,18);
      move(start.x+(gx-layout.cx)/start.z-(px-layout.cx)/z,
           start.y-(gy-layout.cy)/start.z+(py-layout.cy)/z,z);
    };
    plan.onpointerleave=hideTip;
    plan.onpointerup=plan.onpointercancel=plan.onlostpointercapture=e=>{
      if (!pointers.delete(e.pointerId)) return;
      if (pointers.size) { anchor(); return; }
      plan.classList.remove('dragging');
      if (e.type==='pointerup' && !moved) {
        if (panel.classList.contains('expanded')) collapse();
        else select(Atlas.identify(frame,...local(e),e.pointerType==='mouse'?4:8));
      }
    };
    plan.onkeydown=e=>{
      const amount=(e.shiftKey?160:55)/camera.z;
      switch (e.key) {
        case 'ArrowLeft': move(camera.x-amount,camera.y);break;
        case 'ArrowRight': move(camera.x+amount,camera.y);break;
        case 'ArrowUp': move(camera.x,camera.y+amount);break;
        case 'ArrowDown': move(camera.x,camera.y-amount);break;
        case 'Home': fit('site');break;
        case 'End': fit('area');break;
        case '+': case '=': zoom(1.4);break;
        case '-': case '_': zoom(1/1.4);break;
        case 'Enter': showDialog('inspectList');break;
        default: return;
      }
      e.preventDefault();
    };
    window.addEventListener('keydown',e=>{
      if (e.key==='Escape' && !document.querySelector('dialog[open]')) {
        e.preventDefault();
        if (s.selected || panel.classList.contains('expanded')) {clearDetail();collapse();}
        else if (linked) send('close');
      }
    });
    new ResizeObserver(align).observe(stage);
  }
  try {
    initDownload();
    data=await Atlas.load();
    byId('citations').innerHTML=Evidence.overview(data.info);
    buildLayers();
    bind();
    if (query.get('kv')==='132') s.voltage=132;
    if (Object.hasOwn(modes,query.get('plan'))) changeView(query.get('plan'));
    sync();
    align();
    byId('loading').hidden=true;
    requestAnimationFrame(()=>{
      document.documentElement.dataset.ready='true';
      send('ready');
    });
  } catch (err) {
    console.error(err);
    send('error');
    byId('loading').textContent='The map could not load. Check your connection or use the standalone TVPDC-map.html in a current browser.';
  }
})();
