/* Shared north-up cartography for the screen map and the printed review.
 * Coordinates stay in local metres east and north until the canvas transform.
 */
'use strict';
const Atlas = (() => {
  const degrees = Math.PI / 180;
  const font = 'Manrope, Arial, sans-serif';
  const siteBounds = [-169, -240, 171, 66];
  const photoBounds = [-485,-473,255,468];
  const areaBounds = [-4700, -1300, 1300, 2700];
  const defaults = {
    view: 'illustration', voltage: 33, boundary: true, green: true, roads: true,
    demolition: false, zones: false, grade: false, constraints: false, impact: false,
    photos: false, grid: false, selected: null,
  };
  const ink = '#183c40';
  const colours = {
    halls: ['#176863','#114e4b','#ffffff'],
    admin: ['#8ed0b8','#327966','#133d39'],
    electrical: ['#80b6c2','#346b78','#123b46'],
    generators: ['#b8ccdb','#557189','#223f54'],
    flues: ['#6989a3','#394f6b','#ffffff'],
    fuel: ['#a5cbd4','#547f8b','#204854'],
    sub: ['#efbc6a','#995710','#51300c'],
    tanks: ['#90a7b8','#4e6e88','#142c38'],
    pressure: ['#edc382','#995710','#533916'],
    lodge: ['#d9af73','#8a5e30','#533916'],
  };
  const constrain = (x, low, high) => Math.max(low, Math.min(high, x));
  const point = (v,x,y) => [v.cx+(x-v.x)*v.z, v.cy-(y-v.y)*v.z];
  const world = (v,x,y) => [v.x+(x-v.cx)/v.z, v.y-(y-v.cy)/v.z];
  const shown = (v, bounds, pad=0) =>
    bounds[2] >= v.left-pad && bounds[0] <= v.right+pad &&
    bounds[3] >= v.bottom-pad && bounds[1] <= v.top+pad;

  function fit(width, height, bounds=siteBounds, padding=20) {
    const [l,b,r,t] = bounds;
    return {x:(l+r)/2, y:(t+b)/2,
      z:Math.min((width-2*padding)/(r-l), (height-2*padding)/(t-b))};
  }

  // Index the context in 200 m groups. Paths are built lazily, only once
  // for each group visible on screen. Preserve winding for polygon holes.
  function indexContext(data) {
    const cells = {};
    function add(kind, coords, width, rings, circle=false) {
      const category = cells[kind] ??= new Map();
      const tile = Math.floor(coords[0]/2000)+','+Math.floor(coords[1]/2000)+','+width;
      let batch = category.get(tile);
      if (!batch) {
        batch = {bounds:[Infinity,Infinity,-Infinity,-Infinity], width:width/10,
                 rings:[], circle, path:null};
        category.set(tile,batch);
      }
      const b=batch.bounds;
      for (let i=0; i+1<coords.length; i+=2) {
        const x=coords[i]/10, y=coords[i+1]/10;
        b[0]=Math.min(b[0],x); b[1]=Math.min(b[1],y);
        b[2]=Math.max(b[2],x); b[3]=Math.max(b[3],y);
      }
      batch.rings.push(...rings);
    }
    for (const [name,polys] of Object.entries(data.polygons))
      for (const poly of polys) add(name,poly[0],0,poly);
    for (const [name,lines] of Object.entries(data.lines))
      for (const [width,line] of lines) add(name,line,width,[line]);
    for (let i=0; i<data.crowns.length; i+=3) {
      const mark = data.crowns.slice(i,i+3);
      add('crown'+((mark[0]+mark[1])&1),mark,0,[mark],true);
    }
    return Object.fromEntries(Object.entries(cells).map(([k,g]) => [k,[...g.values()]]));
  }

  function makeBatch(batch) {
    const path=new Path2D();
    for (const ring of batch.rings) {
      const x=ring[0]/10, y=ring[1]/10;
      if (batch.circle) {
        path.moveTo(x+ring[2]/10,y);
        path.arc(x,y,ring[2]/10,0,Math.PI*2);
      } else {
        path.moveTo(x,y);
        for (let i=2; i<ring.length; i+=2) path.lineTo(ring[i]/10,ring[i+1]/10);
        if (!batch.width) path.closePath();
      }
    }
    batch.rings=null;
    return path;
  }

  function geometry(feature, origin) {
    const path=new Path2D(), points=[];
    const {type,coordinates:c}=feature.geometry;
    const bounds=[Infinity,Infinity,-Infinity,-Infinity];
    function local([x,y]) {
      x-=origin[0]; y-=origin[1];
      bounds[0]=Math.min(bounds[0],x); bounds[1]=Math.min(bounds[1],y);
      bounds[2]=Math.max(bounds[2],x); bounds[3]=Math.max(bounds[3],y);
      return [x,y];
    }
    function line(coords, close=false) {
      path.moveTo(...local(coords[0]));
      for (let i=1;i<coords.length;i++) path.lineTo(...local(coords[i]));
      if (close) path.closePath();
    }
    if (type==='Point') points.push(local(c));
    if (type==='MultiPoint') points.push(...c.map(local));
    if (type==='LineString') line(c);
    if (type==='MultiLineString') for (const l of c) line(l);
    if (type==='Polygon') for (const ring of c) line(ring,true);
    if (type==='MultiPolygon') for (const poly of c) for (const ring of poly) line(ring,true);
    return {id:feature.id,...feature.properties,path,points,type,bounds};
  }

  async function localJSON(path) {
    const response=await fetch(path);
    if (!response.ok) throw Error(path+' · HTTP '+response.status);
    return response.json();
  }

  // Match the linked 3D comparison. The separate drawing review keeps
  // the unmodified geometry and symbol counts of each registered plan.
  function comparePower(f) {
    const ctx=document.createElement('canvas').getContext('2d');
    // Clip the two sheets at the service verge and emergency crossover
    // in the Blender plan's local axes, rotated back to grid north.
    function patch(x,y,w,h) {
      const rect=new Path2D(),inside=new Path2D();
      rect.rect(x,y,w,h);
      inside.addPath(rect,new DOMMatrix().rotate(28.888));
      const outside=new Path2D(inside);
      outside.rect(-500,-500,1000,1000);
      return {inside,outside};
    }
    const verge=patch(54,-118,69,138),gate=patch(57.7,-9,12.3,15);
    const service=f['kv132-service'].path;
    const reference=f['kv33-trees'].points;
    const trees=f['kv132-trees'];
    // Keep each IP-0001 symbol's original radius, including the symbol
    // omitted at the rear of IP-0002. Replace only the turning-head group.
    const fixed=reference.map(([x,y],i)=>[x,y,i]).filter(([x,y])=>!ctx.isPointInPath(service,x,y));
    const added=trees.points.filter(([x,y])=>ctx.isPointInPath(verge.inside,x,y) &&
      !reference.some(([u,v])=>x===u && y===v));
    trees.points=fixed.concat(added);
    trees.comparison=true;

    for (const el of Object.values(f)) {
      if (el.layer!=='kv132' || ['sub','service','trees'].includes(el.key)) continue;
      const base=f['kv33-'+el.key];
      if (['green','crowns','drive'].includes(el.key)) {
        // Use the same clip on the two renders. Otherwise the rasteriser
        // rounds antialiased edges differently along the shared perimeter.
        base.patch=el.patch=el.key==='drive'?gate:verge;
        base.basePath=el.basePath=base.path;
        el.comparison=true;
      } else {
        el.path=base.path;
        el.bounds=base.bounds;
        el.source=base.source;
      }
    }
  }

  async function load() {
    const bundled=window.REVIEW_FILES;
    const geo=bundled ? bundled.overlay : await localJSON('data/site.geojson');
    const bytes=bundled ? Uint8Array.from(atob(bundled.context),c=>c.charCodeAt(0)) :
      new Uint8Array(await (await fetch(document.querySelector('meta[name="viewer-map"]') ?
        'data/context.json':'data/context.json.gz')).arrayBuffer());
    // Some HTTP servers automatically decompress the .gz file.
    const raw=bytes[0]===31 && bytes[1]===139 ?
      await new Response(new Blob([bytes]).stream().pipeThrough(
        new DecompressionStream('gzip'))).json() : JSON.parse(new TextDecoder().decode(bytes));
    const features=geo.features.map(f=>geometry(f,geo.metadata.origin));
    const lookup=Object.fromEntries(features.map(f=>[f.id,f]));
    if (document.querySelector('meta[name="viewer-map"]')) comparePower(lookup);
    await Promise.all([document.fonts.load('750 14px Manrope'), document.fonts.ready]);
    return {info:geo.metadata,features,lookup,base:indexContext(raw)};
  }

  function context(ctx,v,base) {
    const {z}=v;
    ctx.save();
    ctx.fillStyle='#e3e8e5';
    ctx.fillRect(v.left,v.bottom,v.right-v.left,v.top-v.bottom);
    ctx.fillStyle='#f4f3eb';
    ctx.fillRect(-4700,-1300,6000,4000);
    ctx.lineJoin='round';
    ctx.lineCap='round';
    function draw(name,fill,stroke,width=0,extra=0,dash=null) {
      const items=base[name];
      if (!items) return;
      if (fill) ctx.fillStyle=fill;
      if (stroke) ctx.strokeStyle=stroke;
      if (dash) ctx.setLineDash(dash);
      for (const group of items) {
        if (!shown(v,group.bounds,12)) continue;
        const p=group.path ??= makeBatch(group);
        if (fill) ctx.fill(p);
        if (stroke) {
          ctx.lineWidth=width || group.width+extra;
          ctx.stroke(p);
        }
      }
      if (dash) ctx.setLineDash([]);
    }
    draw('park','#e3ebd9');
    draw('wood','#cfdcc7');
    draw('grass','#e4ebda');
    draw('lawn','#e0ebd5');
    draw('water','#b2d8de','#91bcc4',.7/z);
    draw('stream',null,'#a7cfd6');
    draw('paving','#e3e2d9');
    if (z>.32) draw('foot',null,'#fdfbf5');
    for (const name of ['road','major']) draw(name,null,'#d9d9cf',0,1.7/z);
    for (const name of ['road','major']) draw(name,null,'#fffef9');
    draw('deck','#e2dfd4');
    draw('kerb','#cecec4');
    draw('parking','#e2e1d9');
    draw('street','#fffdf6');
    draw('walk','#f8f7ee');
    draw('court','#efebdf');
    if (z>.85) draw('bay',null,'#cdd0c8',Math.max(.11,.7/z));
    draw('row',null,'#a3bb91');
    draw('hedge','#abc69d');
    draw('rail',null,'#bcb9af',Math.max(.46/z,1.95));
    if (z>.52) draw('rail',null,'#f9f7ed',1.08,0,[2.6,3.1]);
    if (z>.2) {
      draw('crown0','#bed2aeaa',z>1?'#a7bf988c':null,.6/z);
      draw('crown1','#a8c599a6',z>1?'#97b5888a':null,.6/z);
    }
    draw('house','#d9dbd4',z>.3?'#c3c9c2':null,.8/z);
    draw('link','#b7bfb8','#939f9a',.7/z);
    ctx.restore();
  }

  function label(ctx,v,coord,text,options={}) {
    const {size=12, weight=700, color=ink, angle=0, halo, bg, dy=0, dx=0,
           pad=6, radius=5, tracking=0, maxWidth=10000, align='center'}=options;
    const [x,y]=point(v,...coord);
    if (x<-240 || x>v.w+240 || y<-120 || y>v.h+120) return;
    ctx.save();
    ctx.translate(x+dx,y+dy);
    ctx.rotate(angle*degrees);
    ctx.textAlign=align;
    ctx.textBaseline='middle';
    ctx.font=weight+' '+size+'px '+font;
    if (tracking) ctx.letterSpacing=tracking+'px';
    const lines=Array.isArray(text)?text:[text];
    const width=Math.min(maxWidth,Math.max(...lines.map(s=>ctx.measureText(s).width)));
    const step=size*1.27;
    const height=step*lines.length;
    if (v.print) {
      const cosine=Math.abs(Math.cos(angle*degrees)), sine=Math.abs(Math.sin(angle*degrees));
      const halfW=(cosine*width+sine*height)*.5+3, halfH=(sine*width+cosine*height)*.5+3;
      const x0=x+dx+(align==='left'?width*.5:align==='right'?-width*.5:0);
      if (x0<halfW || x0>v.w-halfW || y+dy<halfH || y+dy>v.h-halfH) {
        ctx.restore();
        return;
      }
    }
    if (bg) {
      ctx.fillStyle=bg;
      ctx.beginPath();
      const offset=align==='center' ? -width/2 : align==='right' ? -width : 0;
      ctx.roundRect(offset-pad,-height/2-pad*.77,width+pad*2,height+pad*1.54,radius);
      ctx.fill();
    }
    lines.forEach((s,i)=>{
      const y0=(i-(lines.length-1)/2)*step;
      if (halo) {
        ctx.strokeStyle=halo;
        ctx.lineJoin='round';
        ctx.lineWidth=3.4;
        ctx.strokeText(s,0,y0,maxWidth);
      }
      ctx.fillStyle=color;
      ctx.fillText(s,0,y0,maxWidth);
    });
    ctx.restore();
  }

  function surroundingLabels(ctx,v,s) {
    const z=v.z;
    const options={size:constrain(10+z,10,13),weight:600,color:'#63746b',halo:'#f7f8f1ee',tracking:.5};
    const place=(xy,name,angle=0,other={})=>label(ctx,v,xy,name,{...options,angle,...other});
    if (z>.58) {
      if (z<1.2) place([-628,293],'River Thames',-40,{color:'#356d83'});
      place([-102,55],'Campus lake',-20,{color:'#397081',halo:'#c5e2e7'});
      place([-165,71],'Thames Valley Park Drive',-36,{size:constrain(7+2.8*z,10,13)});
      place(z>1.45?[85,-227]:[5,-244],'Great Western Main Line',-12.3,{tracking:.8});
      if (z>1.2) place([170,133],'Campus Park Drive',-65);
    } else {
      if (z>=.34 || !s.boundary) place([-315,145],'Thames Valley Park',0,{size:12});
      place([0,-310],'Great Western Main Line',-14,{size:10});
      if (z>.1) place([-651,270],'River Thames',-41,{color:'#356d83'});
      place([-790,-1015],'Palmer Park');
      place([-3300,-706],'Reading',0,{size:16,weight:800});
      place([-3200,1080],'Caversham');
      place([746,1460],'Sonning');
    }
    if (z<.43 && s.boundary) {
      label(ctx,v,[0,50],'Application site',{size:12,dy:-20,bg:ink,color:'white',pad:8});
    }
  }

  function draw(canvas,data,settings,camera,viewport) {
    const s={...defaults,...settings};
    const {w,h,ratio=1,cx=w/2,cy=h/2}=viewport;
    const {z}=camera;
    const v={...camera,w,h,cx,cy,print:viewport.print,left:camera.x-cx/z,right:camera.x+(w-cx)/z,
             top:camera.y+cy/z,bottom:camera.y-(h-cy)/z};
    if (canvas.width!==Math.round(w*ratio)) canvas.width=Math.round(w*ratio);
    if (canvas.height!==Math.round(h*ratio)) canvas.height=Math.round(h*ratio);
    const ctx=canvas.getContext('2d',{alpha:false});
    ctx.setTransform(ratio,0,0,ratio,0,0);
    const f=data.lookup;
    const hit=[];
    const existing=s.view==='existing', pp=s.view==='parameters';
    const option=pp?'parameters':'kv'+s.voltage;
    const current=k=>f[option+'-'+k];
    const visibleSite=shown(v,[-176,-234,176,55],25);
    const check=element=>{if (element && !hit.includes(element)) hit.push(element);};

    function paint(path,fill,stroke,width,dash,clip) {
      if (clip) {ctx.save();ctx.clip(clip,'evenodd');}
      if (fill) {
        ctx.fillStyle=fill;
        ctx.fill(path,'evenodd');
      }
      if (stroke) {
        ctx.setLineDash(dash.map(n=>n/z));
        ctx.strokeStyle=stroke;
        ctx.lineWidth=width/z;
        ctx.stroke(path);
        ctx.setLineDash([]);
      }
      if (clip) ctx.restore();
    }
    function area(el,fill,stroke,width=1,dash=[],interactive=true) {
      if (!el) return;
      if (el.patch) paint(el.basePath,fill,stroke,width,dash,el.patch.outside);
      paint(el.path,fill,stroke,width,dash,el.patch?.inside);
      if (interactive) check(el);
    }
    function hatch(el,colour,spacing,reverse=false) {
      ctx.save();
      ctx.clip(el.path,'evenodd');
      const path=new Path2D();
      const d=reverse?-1:1;
      for (let x=-520; x<520; x+=spacing/z) {
        path.moveTo(x-240*d,-270); path.lineTo(x+240*d,210);
      }
      ctx.lineWidth=1/z;
      ctx.strokeStyle=colour;
      ctx.stroke(path);
      ctx.restore();
    }
    function dot(x,y,r,fill,stroke,width=1) {
      ctx.beginPath();
      ctx.arc(x,y,r,0,Math.PI*2);
      ctx.fillStyle=fill;
      ctx.fill();
      if (stroke) {
        ctx.strokeStyle=stroke;
        ctx.lineWidth=width/z;
        ctx.stroke();
      }
    }
    ctx.save();
    ctx.translate(cx-camera.x*z,cy+camera.y*z);
    ctx.scale(z,-z);
    context(ctx,v,data.base);
    ctx.lineJoin='round';
    ctx.lineCap='round';
    const boundary=f['application-boundary'];
    if (!existing && visibleSite) {
      // Mask existing development only inside the red line.
      area(boundary,'#fcfaf3',null,0,[],false);
      if (s.green) {
        area(current('green'),'#d0e4bb','#b0c69e',.65,[3,3]);
        const crowns=current('crowns');
        if (crowns) area(crowns,'#b7ceae','#849f7f',.65,[3,3]);
        const trees=current('trees');
        if (trees && z>.72) {
          for (const [i,[x,y,symbol=i]] of trees.points.entries()) {
            const r=1.6+(symbol%5)*.19;
            dot(x,y,r,'#86b477bb','#578755',.62);
            if (z>1.45) dot(x,y,.44,'#467b49');
          }
          check(trees);
        }
      }
      if (s.roads) {
        for (const k of ['drive','service']) area(current(k),'#a4afae','#718582',.8,[4,3]);
        area(current('parking'),null,'#fcfdf8',constrain(.36*z,.75,2));
      }
    }
    for (const i of [1,2,3,4,5]) {
      const el=f['campus-b'+i];
      if (i>3 || existing)
        area(el, i>3?'#ccd2c9':'#95b7b7',i>3?'#8d9e96':'#235c63',i>3?.9:1.75);
    }
    if (visibleSite && !existing) {
      for (const k of ['green','drive','service','parking']) {
        if ((k==='green'?s.green:s.roads) && current(k)) check(current(k));
      }
      for (const key of Object.keys(colours)) {
        const el=current(key);
        if (!el) continue;
        const [fill,stroke]=colours[key];
        area(el,fill,'#fffdf7',2.25,[],false);
        area(el,null,stroke,1.1,[4,3]);
      }
      if (s.zones) {
        for (const k of ['main','sub']) {
          const el=f['zones-'+k];
          area(el,'#7a63a819','#604788',2,[7,4]);
          hatch(el,'#5f46893a',10);
        }
        area(f['zones-band'],'#ffb75ba8',null);
        area(f['zones-front'],null,'#ca5912',2.9,[9,2]);
      }
      if (s.constraints) {
        area(f['constraints-gas'],null,'#b44685aa',Math.min(z*.5,1.1));
        for (const k of ['fence','walls']) {
          const el=pp?f['constraints-'+k]:current(k);
          area(el,null,k==='fence'?'#304b68':'#007b9e',k==='fence'?1.7:3,[6,3]);
        }
      }
    }
    if (s.grade && visibleSite && !existing) {
      for (const k of ['main','sub']) {
        const el=f['grade-'+k];
        area(el,'#3c988e21','#00625c',2,[7,3]);
        hatch(el,'#ffffff63',9,true);
      }
      for (const el of data.features.filter(e=>e.layer==='edge')) check(el);
    }
    if (s.demolition && visibleSite) {
      for (const k of ['b1','b2','b3','link1','link2']) {
        const dem=f['demolition-'+k];
        area(dem,existing?'#f3a88e8e':'#ed937b55','#a23e2e',1.75,[5,3]);
        hatch(dem,'#a44d3d9e',8,true);
        if (!existing && k.startsWith('b')) area(f['campus-'+k],null,'#12434fd9',1.15);
      }
    }
    if (s.boundary && visibleSite) {
      area(boundary,null,'#fffef9ef',4.3,[],false);
      area(boundary,null,'#c74736',2.15,[8,4]);
    }
    if (s.grid) {
      const step=z<.21?500:z<.61?200:z<1?100:50;
      ctx.lineWidth=.75/z;
      ctx.strokeStyle='#274d5a43';
      ctx.beginPath();
      for (let x=Math.ceil(v.left/step)*step; x<v.right; x+=step) {
        ctx.moveTo(x,v.bottom); ctx.lineTo(x,v.top);
      }
      for (let y=Math.ceil(v.bottom/step)*step;y<v.top;y+=step) {
        ctx.moveTo(v.left,y); ctx.lineTo(v.right,y);
      }
      ctx.stroke();
    }
    if (visibleSite && !existing && s.roads)
      for (const k of ['main','second']) check(f['access-'+k]);
    const targets=[];
    const impacts=data.features.filter(e=>e.layer==='impact');
    if (s.impact && !existing && !pp && visibleSite) {
      for (const el of impacts) {
        check(el);
        const [x,y]=el.points[0];
        const col=s.voltage===33?'#24613d':'#aa341e';
        // True stem anchor. T36 and T37 are close, so place status badges
        // at the ends of leader lines and keep both independently selectable.
        dot(x,y,Math.min(1.1,3.5/z),col,'#fff',1);
      }
    }
    const photos=s.photos ? data.features.filter(el=>el.layer==='photos') : [];
    for (const el of photos) check(el);
    const selected=hit.find(el=>el.id===s.selected);
    if (selected && selected.layer!=='photos') {
      if (selected.points.length) {
        for (const [x,y] of selected.points)
          dot(x,y,10/z,'#ffffff19','#ef712e',2.5);
      } else {
        area(selected,null,'#fffef5',5,[],false);
        area(selected,null,'#dc591e',2.6,[6,3],false);
      }
    }
    ctx.restore();
    surroundingLabels(ctx,v,s);
    if (s.grid) {
      const step=z<.21?500:z<.61?200:z<1?100:50;
      const [e,n]=data.info.origin;
      const opt={size:10,weight:650,color:'#4a5b66',halo:'#fffffa'};
      for (let x=Math.ceil(v.left/step)*step; x<v.right; x+=step)
        label(ctx,v,[x,v.top],(x+e)+' E',{...opt,dy:13});
      for (let y=Math.ceil(v.bottom/step)*step;y<v.top;y+=step)
        label(ctx,v,[v.right,y],(y+n)+' N',{...opt,dx:-30});
    }
    if (z>.53) {
      for (const [n,x,y] of [[1,-63,-81],[2,10,-69],[3,67,-26],[4,116,61],[5,113,132]]) {
        if ((n<=3 && (existing || s.demolition)) || n>3) {
          const dem = n<=3 && s.demolition;
          const opts = dem || n<=3 ? {bg:dem?'#893f32':'#245962',color:'#fff',pad:7}
            : {color:'#50665e',halo:'#f1f4ed',weight:650};
          label(ctx,v,[x,y],z>=1.65?'Building '+n:'B'+n,{...opts,size:constrain(z*6.5,10,13)});
        }
      }
    }
    if (visibleSite && !existing && z>.55) {
      const small=z<1.33;
      if (!s.grade && !s.demolition) {
        const block=(k,coord,title,angle,min,along,maxSize=13)=>{
          if (z<min) return;
          const el=current(k), text=pp?'+'+el.relativeM+' m':title;
          const size=constrain(z*(k==='halls'?8:5.8),k==='halls'?12:10,maxSize);
          label(ctx,v,coord,text,{angle,size,weight:800,color:colours[k][2],maxWidth:along*z});
        };
        block('halls',[-10,-77],'Data halls',-28.9,.55,113,18);
        block('admin',[-20,-43],small?'Offices':'Administration',-28.9,.84,76);
        block('electrical',[7,-110],'Electrical',-28.9,.84,106);
        block('generators',[28,-147],'Generators',-28.9,.89,105);
        for (const coord of [[-77,-142],[79.5,-55]]) block('fuel',coord,'Fuel cells',61.1,1.02,68);
        if (pp) {
          block('flues',[34,-157.7],'',-28.9,1.39,112,11);
          block('tanks',[95,-103.6],'',-28.9,2.4,17,10.5);
          block('tanks',[-38.8,-178],'',-28.9,3.2,10,10.5);
          block('lodge',[-115,-54],'',5.8,2.15,16,10.5);
          block('pressure',[-121.5,-73.1],'',61.1,6,5.4,10);
        }
      }
      if (!s.grade && !(s.demolition && pp)) {
        const subText=pp?'+7.5 m':s.voltage+' kV';
        const centre=s.voltage===33 && !pp?[107,-41]:[103,-33.5];
        label(ctx,v,centre,subText,{angle:-28.9,color:colours.sub[2],
              size:constrain(z*6,10,14),weight:800,maxWidth:(pp||s.voltage===132?33:28)*z});
      }
      if (s.grade) {
        for (const [xy,k] of [[[-10,-77],'main'],[[103,-33],'sub']]) {
          const el=f['grade-'+k];
          label(ctx,v,xy,small?'+'+el.groundAOD+' m':[el.name,'+'+el.groundAOD.toFixed(2)+' m AOD'],
            {size:small?10:12,bg:'#155e58',color:'white',pad:7});
        }
        if (z>=1.08) for (const el of data.features.filter(e=>e.layer==='edge')) {
          label(ctx,v,el.points[0],'+'+el.existingAOD.toFixed(2),
            {size:z<1.5?10:11,weight:800,color:'#743920',bg:'#fff6e8f3',pad:3});
        }
      }
      if (s.roads) {
        for (const [k,angle,txt] of [['main',.7,'Main access'],['second',1.11,'Secondary access']]) {
          const coord=f['access-'+k].points[0];
          const [x,y]=point(v,...coord);
          ctx.save();
          ctx.translate(x,y);
          ctx.rotate(angle);
          ctx.fillStyle=ink;
          ctx.strokeStyle='white';
          ctx.lineWidth=1.5;
          ctx.beginPath();ctx.moveTo(11,0);ctx.lineTo(-8,-7);ctx.lineTo(-4,0);
          ctx.lineTo(-8,7);ctx.closePath();ctx.fill();ctx.stroke();ctx.restore();
          if (z>1.07 && !s.eastDetail) {
            const offset=k==='main'&&z>1.6&&x>105?{dx:-16,dy:-11,align:'right'}:{dy:-25};
            label(ctx,v,coord,txt,{...offset,color:ink,halo:'#fffefa',weight:800,size:11.5});
          }
        }
      }
      if (s.impact && !pp && z>.79) {
        const colour=s.voltage===33?'#24613d':'#a63723';
        for (const [i,el] of impacts.entries()) {
          const [x,y]=point(v,...el.points[0]);
          const dx=[15,29,18,25][i];
          const dy=[14,Math.max(12,20-z*7),-19,-2][i];
          const u=x+dx, t=y+dy;
          ctx.save();
          ctx.lineWidth=2.7;ctx.strokeStyle='#fffef8';
          ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,t);ctx.stroke();
          ctx.lineWidth=1.2;ctx.strokeStyle=colour;ctx.stroke();
          ctx.restore();
          const text=(s.voltage===132?'× ':'')+el.key.toUpperCase();
          label(ctx,v,el.points[0],text,{dx,dy,size:10,weight:800,
            color:'white',bg:el===selected?'#b34c0e':colour,pad:3});
          targets.push({u,t,el});
        }
      }
    }
    // Arrows indicate published compass directions, never a line of sight.
    // Keep neighbouring labels apart without moving their camera positions.
    for (const el of photos) {
      const [x,y]=point(v,...el.points[0]);
      const offset=el.viewpoint===10?[18,16]:el.viewpoint===11?[-19,-4]:[-16,-18];
      const [u,t]=[x+offset[0],y+offset[1]];
      const color=el===selected?'#b34c0e':'#233d66';
      ctx.save();
      ctx.lineWidth=1.6;ctx.strokeStyle=color;
      ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,t);ctx.stroke();
      ctx.translate(x,y);
      ctx.rotate((el.direction==='South'?180:el.direction==='South East'?135:0)*degrees);
      ctx.fillStyle=color;
      ctx.strokeStyle='#fffefa';ctx.lineWidth=1.6;
      ctx.beginPath();ctx.moveTo(0,-10);ctx.lineTo(6,5);ctx.lineTo(0,3);
      ctx.lineTo(-6,5);ctx.closePath();ctx.fill();ctx.stroke();
      ctx.restore();
      label(ctx,v,el.points[0],'VP'+el.viewpoint,{size:10.5,weight:800,bg:color,
            color:'white',pad:5,dx:offset[0],dy:offset[1]});
      targets.push({u,t,el});
    }
    return {v,hit,ctx,targets};
  }

  function identify(result,x,y,radius=6) {
    if (!result) return null;
    const {ctx,v,hit}=result;
    for (const {u,t,el} of result.targets) {
      if (Math.abs(x-u)<18 && Math.abs(y-t)<11) return el;
    }
    const [a,b]=world(v,x,y);
    let closest=null, dist=radius+6;
    for (const el of hit) for (const [u,w] of el.points) {
      const d=Math.hypot(u-a,w-b)*v.z;
      if (d<dist) { closest=el; dist=d; }
    }
    if (closest) return closest;
    ctx.save();
    ctx.resetTransform();
    ctx.lineWidth=radius*2/v.z;
    let inside=null, edge=null;
    for (let i=hit.length-1;i>=0;i--) {
      const el=hit[i];
      if (el.points.length) continue;
      const path=el.patch && !ctx.isPointInPath(el.patch.inside,a,b)?el.basePath:el.path;
      if (ctx.isPointInStroke(path,a,b)) { edge=el; break; }
      // Large transparent layers should leave their underlying elements selectable.
      if (el.key==='boundary') continue;
      if (el.type.includes('Polygon') && ctx.isPointInPath(path,a,b,'evenodd')) {
        if (el.layer==='zones' || el.layer==='grade') { inside ??= el; continue; }
        inside=el;break;
      }
    }
    ctx.restore();
    return edge || inside;
  }
  return {defaults, colours, fit, point, world, load, draw, identify, siteBounds, areaBounds, photoBounds, constrain};
})();
