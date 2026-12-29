'use strict';
async function report() {
  const get = id => document.getElementById(id);
  async function local(path) {
    const response=await fetch(path);
    if (!response.ok) throw Error(path);
    return response;
  }
  if (!window.REVIEW_FILES) {
    const bytes=new Uint8Array(await (await local('../review/data/context.json.gz')).arrayBuffer());
    const blocks=[];
    for(let i=0;i<bytes.length;i+=16384) blocks.push(String.fromCharCode(...bytes.subarray(i,i+16384)));
    window.REVIEW_FILES={context:btoa(blocks.join('')),overlay:await (await local('../review/data/site.geojson')).json()};
  }
  const audit=window.AUDIT || await (await local('registration.json')).json();
  const data=await Atlas.load(), f=data.lookup;
  const fixed=(x,digits=2)=>x.toFixed(digits);
  const row=(cells,highlight=false)=>'<tr'+(highlight?' class="hot"':'')+'>'+cells.map(x=>'<td>'+x+'</td>').join('')+'</tr>';
  const link=(key,caption,page='')=>'<a href="'+data.info.sources[key].url+page+'">'+caption+'</a>';
  for (const a of document.querySelectorAll('[data-ref]')) a.href=data.info.sources[a.dataset.ref].url;
  const mark='<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#125e55"/><path d="M6 16V9h6v7M16 16V6h5v10m4 0v-6M5 21q5-3 11 0t11 0M5 25q5-3 11 0t11 0" fill="none" stroke="#fcfff2" stroke-width="1.7"/></svg>';
  document.querySelectorAll('section').forEach((section,i)=>{
    section.insertAdjacentHTML('afterbegin','<header><span class="identity">'+mark+'Thames Valley Park Data Centre</span><b>'+section.dataset.title+'</b></header>');
    section.insertAdjacentHTML('beforeend','<footer><span>Independent study &nbsp; · &nbsp; <a href="'+data.info.url+'">Wokingham 262274</a> &nbsp; · &nbsp; 29 December 2026</span>'+
      '<span>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> &nbsp; · &nbsp; Contains <a href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/">Environment Agency information © Environment Agency</a></span>'+
      '<b>0'+(i+1)+' / 04</b></footer>');
  });
  get('comparison').innerHTML=audit.buildings.map((b,i)=>{
    const info=data.info.modelComparison[i];
    return row(['B'+b.number,fixed((info?.overlap??b.overlap)*100,1)+'%',fixed(info?.offsetM??b.offsetM),fixed(b.ifMovedM)],i===2);
  }).join('');
  const sides=audit.buildings[2].roof.edges;
  get('sides').innerHTML=['NW','SW'].map((s,i)=>{
    const item=sides[s];
    return row([i?'South-west':'North-west',item.crossings[1][1],fixed(Math.abs(item.medianM),1)+' m '+(item.medianM>0?'outside':'inside')]);
  }).join('');
  get('gates').innerHTML=audit.access.map((a,i)=>row([i?'B · Secondary':'A · Main',...a.bng.map(n=>'≈ '+Math.round(n)),fixed(a.roadDistanceM)+' m'])).join('');
  const topo=audit.topography;
  get('matchInfo').innerHTML='The '+link('TREES','tree report’s topographic base, p. 85','#page=85')+
    ' has its own grid labels. Across '+topo.matches.length+' matched lines, the existing site plan sits about '+
    fixed(topo.medianVectorM[0])+' m east and '+fixed(topo.medianVectorM[1])+' m north of this base.';
  const levels={halls:'Halls, plant & flues',admin:'Offices & electrical',fuel:'Fuel cells',generators:'Generators',tanks:'Tanks',sub:'Substation',lodge:'Lodge & gas station'};
  get('levels').innerHTML=Object.entries(levels).map(([k,label])=>{
    const item=f['parameters-'+k];
    return row([label,...['groundAOD','relativeM','topAOD','topLocal'].map(name=>item[name]===null?'—':fixed(item[name],1))],k==='halls'||k==='sub');
  }).join('');
  const {main,sub}=audit.terrainBandsAOD;
  get('bands').textContent='The middle 80% of existing model terrain samples span '+fixed(main[1],1)+'–'+fixed(main[3],1)+' m beneath the main platform and '+
    fixed(sub[1],1)+'–'+fixed(sub[3],1)+' m beneath the substation. Both will need changes in ground level.';
  get('maxLevel').textContent=fixed(Math.max(...audit.labelChecks.map(x=>Math.abs(x.level-x.terrain))))+' m';

  const model='#133d39', red='#b43924';
  const print=matchMedia('print');
  let voltage=33, office=3;
  function frame(target,bounds,settings) {
    const el=get(target),w=el.clientWidth,h=el.clientHeight;
    const camera=Atlas.fit(w,h,bounds,target==='ties'?27:10);
    const ratio=print.matches?2.3:Math.min(2,devicePixelRatio);
    if(settings) return Atlas.draw(el,data,settings,camera,{w,h,ratio,print:true});
    el.width=Math.round(w*ratio);el.height=Math.round(h*ratio);
    const ctx=el.getContext('2d'); ctx.scale(ratio,ratio);
    return {ctx,v:{...camera,cx:w/2,cy:h/2,w,h}};
  }
  function tag(ctx,x,y,text,back=model) {
    ctx.save();ctx.fillStyle=back;ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='800 11px Manrope';
    const width=ctx.measureText(text).width+15;
    ctx.beginPath();ctx.roundRect(x-width/2,y-11,width,22,5);ctx.fill();
    ctx.fillStyle='white';ctx.fillText(text,x,y+.3);ctx.restore();
  }
  function scale(ctx,v) {
    const m=[1,2,5,10,20,25,50,100].filter(n=>n*v.z<74).pop(), len=m*v.z;
    ctx.save();ctx.translate(17,v.h-16);ctx.fillStyle='#fffff9f4';ctx.beginPath();ctx.roundRect(-8,-23,len+16,31,5);ctx.fill();
    ctx.strokeStyle=model;ctx.lineWidth=1.6;ctx.beginPath();ctx.moveTo(0,-5);ctx.lineTo(0,0);ctx.lineTo(len,0);ctx.lineTo(len,-5);ctx.stroke();
    ctx.font='800 10px Manrope';ctx.fillStyle=model;ctx.textAlign='center';ctx.fillText(m+' m',len/2,-9);ctx.restore();
    tag(ctx,v.w-29,v.h-22,'N ↑');
  }
  function site() {
    const k=print.matches?33:voltage, dem=print.matches||get('dem').checked;
    const {ctx,v}=frame('site',[-175,-248,186,168],{view:k?'illustration':'existing',voltage:k||33,demolition:dem});
    scale(ctx,v);
    get('siteCaption').textContent=(k?'Illustrative '+k+' kV layout.':'Existing campus.')+
      (dem?' Hatching identifies the three buildings and two links marked for demolition.':' Demolition outlines hidden.')+' The site covers about 5.4 hectares. North is up throughout.';
  }
  function roof() {
    const n=print.matches?3:office, b=audit.buildings[n-1];
    const [l,bottom,r,t]=b.roof.bounds;
    const {ctx,v}=frame('roof',b.roof.bounds);
    const [x,y]=Atlas.point(v,l,t),z=v.z;
    ctx.fillStyle='#f2f5f4';ctx.fillRect(0,0,v.w,v.h);
    if(print.matches||get('surface').checked) {
      const colours=['#f2f5f4','#e6edea','#d3e1e1','#b6cfd8','#94b8c9','#789eb3'];
      b.roof.cells.forEach((line,j)=>line.forEach((k,i)=>{
        ctx.fillStyle=colours[k];ctx.fillRect(x+i*z,y+j*z,z+.6,z+.6);
      }));
    }
    ctx.save();ctx.translate(v.cx-v.x*z,v.cy+v.y*z);ctx.scale(z,-z);ctx.lineJoin='round';
    const path=new Path2D();
    for (const [i,p] of b.block.entries()) i?path.lineTo(...p):path.moveTo(...p);
    const trace=n===4?path:f['demolition-b'+n].path;
    ctx.strokeStyle=model;ctx.lineWidth=2.3/z;ctx.stroke(f['campus-b'+n].path);
    ctx.setLineDash([7/z,4/z]);ctx.strokeStyle=red;ctx.lineWidth=2.1/z;ctx.stroke(trace);
    const shifted=!print.matches&&get('hypothesis').checked;
    if(shifted) {
      ctx.translate(...audit.sensitivityShiftM);
      ctx.strokeStyle='#945a12';ctx.setLineDash([2/z,2/z]);ctx.stroke(trace);
    }
    ctx.restore();
    const [a,c]=Atlas.point(v,...b.modelM), [u,q]=Atlas.point(v,...b.centreM);
    ctx.beginPath();ctx.moveTo(a,c);ctx.lineTo(u,q);ctx.strokeStyle=model;ctx.lineWidth=1.4;ctx.stroke();
    for (const [px,py,colour] of [[a,c,model],[u,q,red]]) {
      ctx.fillStyle=colour;ctx.beginPath();ctx.arc(px,py,3.8,0,2*Math.PI);ctx.fill();
      ctx.strokeStyle='white';ctx.lineWidth=1;ctx.stroke();
    }
    tag(ctx,30,22,'B'+n);
    if (n===3) {
      for (const [side,edge] of Object.entries(sides)) {
        const [px,py]=Atlas.point(v,...edge.mid);
        const dx=side==='NW'?-52:-55, dy=side==='NW'?-44:45;
        ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(px+dx,py+dy);ctx.strokeStyle=model;ctx.lineWidth=1.2;ctx.stroke();
        tag(ctx,px+dx,py+dy,side+' · '+fixed(Math.abs(edge.medianM),1)+' m');
      }
    }
    scale(ctx,v);
    get('roof').setAttribute('aria-label','Building '+n+' model and drawing comparison. '+fixed(b.offsetM)+' m centre difference.');
    get('drawingName').textContent=n===4?'Existing site plan':'Demolition';
    get('extra').innerHTML=shifted?'<i class="extra"></i>Shift test':'';
    get('roofCaption').innerHTML=shifted?'Test only. Moving all drawings 0.38 m east and 1.98 m north gives '+fixed(b.ifMovedOverlap*100,1)+'% overlap at B'+n+' and a '+fixed(b.ifMovedM)+' m centre difference.':
      'Dots show footprint centres. '+(print.matches||get('surface').checked?'Blue cells show elevated features in the <a href="'+audit.surface.wcs+'">Environment Agency 1 m surface model</a>. Darker cells are higher above local terrain.':'The surface layer is hidden.');
  }
  function ties() {
    const {ctx,v}=frame('ties',[-182,-243,190,85],{view:'existing',grid:true});
    for (const [x,y] of topo.matches) {
      ctx.fillStyle='#75438ad1';ctx.beginPath();ctx.arc(...Atlas.point(v,x,y),1.9,0,2*Math.PI);ctx.fill();
    }
    for (const [i,k] of ['main','second'].entries()){
      const [x,y]=Atlas.point(v,...f['access-'+k].points[0]);
      tag(ctx,x,y,i?'B':'A','#193e62');
    }
    scale(ctx,v);
  }
  function redraw() {
    site();roof();ties();
    const {ctx,v}=frame('grade',[-185,-245,183,78],{view:'parameters',grade:true});
    scale(ctx,v);
  }
  for (const id of ['siteOptions','officeOptions']) {
    const group=get(id);
    group.addEventListener('click',e=>{
      if (!e.target.matches('button')) return;
      for (const button of group.querySelectorAll('button')) button.setAttribute('aria-pressed',button===e.target?'true':'false');
      if (id==='siteOptions') {voltage=Number(e.target.dataset.k);site();}
      else {office=Number(e.target.dataset.n);roof();}
    });
  }
  get('dem').onchange=site;
  get('surface').onchange=roof;
  get('hypothesis').onchange=roof;
  window.addEventListener('resize',redraw);
  print.addEventListener('change',redraw);
  await document.fonts.ready;
  redraw();
  document.body.dataset.ready='true';
}
report().catch(error=>{
  const box=document.getElementById('issue');
  box.style.display='block';
  box.textContent='The review data could not be loaded. Open the self-contained TVPDC-alignment.html or serve the proposal directory.';
  console.error(error);
});
