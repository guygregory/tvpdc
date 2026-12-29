'use strict';
async function compose(mark,visuals) {
  const data=await Atlas.load();
  const {info,lookup}=data;
  const get=id=>document.getElementById(id);
  const sheets=[...document.querySelectorAll('section')];
  const pad=n=>String(n).padStart(2,'0');
  sheets.forEach((sheet,i)=>{
    sheet.insertAdjacentHTML('afterbegin','<header><div class="identity">'+mark+
      'Thames Valley Park Data Centre</div><div class="tag">'+sheet.dataset.topic+
      '<b>Wokingham 262274</b></div></header>');
    sheet.insertAdjacentHTML('beforeend','<footer><span>Independent site study &nbsp; · &nbsp; 28 December 2026 &nbsp; · &nbsp; Private review</span>'+
      (i<6?'<span>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> &nbsp; · &nbsp; Environment Agency</span>':'<span>Proposed development &nbsp; · &nbsp; Outline application</span>')+
      '<b>'+pad(i+1)+' &nbsp; / &nbsp; '+pad(sheets.length)+'</b></footer>');
  });
  const signed=x=>(x>0?'+':'−')+Math.abs(x).toFixed(2);
  get('offsets').innerHTML=info.modelComparison.map(row=>
    '<tr><td>Building '+row.building+'</td><td>'+signed(row.eastM)+'</td><td>'+signed(row.northM)+
    '</td><td>'+row.offsetM.toFixed(2)+'</td><td>'+(100*row.overlap).toFixed(1)+'%</td></tr>').join('');
  const items=[['halls','Halls and roof plant'],['admin','Offices'],['electrical','Electrical'],
    ['fuel','Fuel cells'],['generators','Generators'],['flues','Flues'],['tanks','Plant and tanks'],
    ['sub','Substation'],['lodge','Security lodge'],['pressure','Pressure station']];
  get('levels').innerHTML=items.map(([id,name])=>{
    const el=lookup['parameters-'+id];
    return '<tr><td><i style="background:'+Atlas.colours[id][0]+'"></i>'+name+'</td>'+
      [el.relativeM,el.groundAOD,el.topAOD].map(x=>'<td>'+(x===null?'—':x.toFixed(1))+'</td>').join('')+'</tr>';
  }).join('');
  get('cameras').innerHTML=['Park picnic area','Thames Path','Hilltop Road','Shepherds Avenue'].map((name,i)=>{
    const el=lookup['photos-vp'+[1,2,10,11][i]];
    return '<tr><td><a data-ref="SUMMER:'+el.page+'">VP'+el.viewpoint+' · '+name+'</a></td>'+
      '<td>'+el.easting+'</td><td>'+el.northing+'</td><td>'+el.viewType+'</td></tr>';
  }).join('');
  get('residuals').innerHTML=Object.entries(info.alignment).filter(([,row])=>row.withheld).sort()
    .map(([id,row])=>'<tr><td><a data-ref="'+id+'">'+id+'</a></td><td>'+info.sources[id].revision+
      '</td><td>'+row.rmsM.toFixed(3)+' m</td><td>'+row.maxM.toFixed(3)+' m</td></tr>').join('');
  for (const link of document.querySelectorAll('a[data-ref]')) {
    const [key,page]=link.dataset.ref.split(':');
    link.href=key==='SITE' ? info.url : info.sources[key].url+(page?'#page='+page:'');
  }
  for (const link of document.querySelectorAll('a[data-visual]')) link.href=visuals[link.dataset.visual];

  // Original, diagrammatic façade details. Do not infer physical dimensions
  // from perspective pictures or insert source imagery in the review.
  for (const option of ['vertical','horizontal']) {
    const fins=option==='vertical';
    const screen=fins?'#475965':'#cbd4d7';
    const roof=fins?'#334554':'#a8b9c3';
    const base=fins?'#52616b':'#83959e';
    let svg='<svg viewBox="0 0 500 182" role="img" aria-label="'+option+' screening concept">'+
      '<defs><linearGradient id="'+option+'"><stop stop-color="#536f7d"/><stop offset=".58" stop-color="#9ab5c1"/><stop offset="1" stop-color="#577481"/></linearGradient></defs>'+
      '<path fill="#dee9e6" d="M0 139h500v43H0z"/>'+
      '<path fill="#c3d6cb" d="M0 142v-17l16-6 25 6 24-13 25 10 31-8 90 19 131-12 58 10 43-20 27 13 30-10v28Z"/>'+
      '<path fill="#b8cdc6" d="M25 155l49-13h389l25 13z"/>'+
      '<rect x="68" y="22" width="370" height="121" fill="'+roof+'"/>'+
      '<rect x="68" y="50" width="370" height="79" fill="'+screen+'"/>'+
      '<rect x="68" y="129" width="370" height="16" fill="#374b55"/>'+
      '<rect x="391" y="118" width="35" height="27" fill="#243b44"/>';
    if (fins) {
      for (let x=69;x<438;x+=5) svg+='<path stroke="#81939c" stroke-width="1" d="M'+x+' 24v93"/>';
    } else {
      for (let y=23;y<118;y+=3) svg+='<path stroke="#839aa8" d="M68 '+y+'h370"/>';
    }
    svg+='<path d="M75 63h295v82H75z" fill="#233d46" opacity=".48"/>'+
      '<rect x="77" y="77" width="278" height="70" fill="'+base+'"/>'+
      '<rect x="93" y="123" width="126" height="24" fill="#465f68"/>'+
      '<path d="M218 147v-26h58v26" fill="#243d45"/>'+
      '<path d="M232 147v-22h30v22" fill="#779198"/>'+
      '<rect x="56" y="56" width="310" height="67" rx="'+(fins?1:9)+'" fill="url(#'+option+')"/>'+
      '<path d="M89 56h61l-36 67H56zm108 0h16l-37 67h-16z" fill="#fff" opacity=".1"/>';
    for (let x=60;x<364;x+=12) svg+='<path stroke="#254650" stroke-width="1" d="M'+x+' 59v60"/>';
    for (const y of [57,88,120]) svg+='<path stroke="'+(fins?'#afbec5':'#f4f5ef')+'" stroke-width="'+(fins?3:7)+'" d="M58 '+y+'h306"/>';
    if (fins) for (let x=57;x<=365;x+=8) svg+='<path stroke="#d4dcda" stroke-width="2.2" d="M'+x+' 56v66"/>';
    svg+='<path stroke="#e5ece8" stroke-width="3" d="M90 122v25m120-25v25m94-25v25m41-25v25"/>'+
      '<path stroke="#7c9992" d="M25 148h450"/>'+
      '<path stroke="#a3bdb6" stroke-width="1.3" d="M83 151h106m55 4h97m13-4h64"/>'+
      '<path fill="#87ae93" d="M40 144c-16-1-16-17-6-19 3-17 20-10 18 0 14 6 6 19-12 19m412 0c-9-6-6-19 4-19 3-14 17-11 16 3 13 6 3 19-20 16"/>'+
      '<path stroke="#577765" stroke-width="2" d="M42 130v19m418-17v17"/></svg>';
    get(option).innerHTML=svg;
  }
  await document.fonts.ready;
  const subBox=[49,-91,158,20];
  const schedule=[
    ['opening',{},[-185,-264,183,72]],
    ['existing',{view:'existing',demolition:true},[-179,-243,181,166]],
    ['parameters',{view:'parameters',zones:true},[-183,-255,179,76]],
    ['smallSub',{impact:true,eastDetail:true,voltage:33},subBox],
    ['largeSub',{impact:true,eastDetail:true,voltage:132},subBox],
    ['grading',{view:'parameters',grade:true,constraints:true},[-192,-244,183,73]],
    ['photographs',{photos:true},Atlas.photoBounds],
  ];
  for (const [id,state,bounds] of schedule) {
    const canvas=get(id),w=canvas.clientWidth,h=canvas.clientHeight;
    const camera=Atlas.fit(w,h,bounds,10);
    const {ctx}=Atlas.draw(canvas,data,state,camera,{w,h,ratio:2.5,print:true});
    const metres=[1,2,5,10,20,25,50,100,200,250,500].filter(m=>m*camera.z<83).pop();
    const len=camera.z*metres;
    ctx.save();ctx.translate(13,h-12);ctx.fillStyle='#fffffaf2';
    ctx.beginPath();ctx.roundRect(-6,-25,len+12,30,5);ctx.fill();
    ctx.strokeStyle='#153934';ctx.lineWidth=1.5;
    ctx.beginPath();ctx.moveTo(0,-5);ctx.lineTo(0,0);ctx.lineTo(len,0);ctx.lineTo(len,-5);ctx.stroke();
    ctx.fillStyle='#153934';ctx.font='800 10px Manrope';ctx.textAlign='center';
    ctx.fillText(metres+' m',len/2,-9);
    ctx.restore();
    ctx.save();ctx.translate(w-21,19);
    ctx.fillStyle='#fffffaf2';
    ctx.beginPath();ctx.roundRect(-13,-12,26,42,7);ctx.fill();
    ctx.fillStyle='#153934';ctx.font='800 11px Manrope';ctx.textAlign='center';ctx.fillText('N',0,0);
    ctx.beginPath();ctx.moveTo(0,5);ctx.lineTo(-7,25);ctx.lineTo(0,21);ctx.lineTo(7,25);ctx.closePath();ctx.fill();
    ctx.fillStyle='white';ctx.beginPath();ctx.moveTo(.8,10);ctx.lineTo(.8,20);ctx.lineTo(5,23);ctx.closePath();ctx.fill();
    ctx.restore();
  }
  return sheets.map(sheet=>{
    const body=sheet.children[2],footer=sheet.lastElementChild;
    return {title:sheet.querySelector('h1').textContent,
      overflow:[...sheet.querySelectorAll('div,aside,table,figure')].filter(el=>el.scrollWidth>el.clientWidth+2 ||
        el.scrollHeight>el.clientHeight+2).map(el=>[el.className,el.id,el.scrollHeight-el.clientHeight]),
      gap:Math.round(footer.getBoundingClientRect().top-body.getBoundingClientRect().bottom)};
  });
}
