/* Source pages refer to PDF page numbers, which can differ from printed folios. */
'use strict';
const Evidence = (() => {
  const icon=name=>'<svg aria-hidden="true"><use href="#i-'+name+'"/></svg>';
  const external=(url,label,css='')=>'<a class="'+css+'" href="'+url+
    '" target="_blank" rel="noopener noreferrer">'+label+icon('arrow')+'</a>';
  const source=(info,key,page=1,label)=>{
    const row=info.sources[key];
    return external(row.url+'#page='+page,label || row.label+' · p. '+page);
  };
  const cite=(info,key,title)=>external(info.sources[key].url,
    info.sources[key].label+' &nbsp; '+title,'source-link');

  function overview(info) {
    const plans=[
      ['EX-0000','Location and grid'], ['EX-0001','Existing site'], ['DM-0000','Demolition'],
      ['IP-0000','Illustrative proposal'],['IP-0001','33 kV example'],['IP-0002','132 kV example'],
      ['IP-0100','Illustrative ground floor'], ['PP-0001','Ground levels'],
      ['PP-0002','Building heights'],['PP-0003','Development zones'],['PP-0300','Sections'],
    ];
    const reports=['PS','TA','TR','TREES','DAS2','DAS3','DAS4','LVA','LVA7','SPRING','SUMMER'];
    return '<p><strong>Evidence snapshot · 28 December 2026</strong></p>'+
      '<p>'+external(info.url,'Wokingham application 262274')+
      ' is an outline submission with all matters except access reserved. This independent study is unaffiliated with the applicant and planning authority. Check the register for later revisions and decisions.</p>'+
      '<h3>Primary evidence · architectural drawings</h3>'+
      '<p>The submitted plans establish the mapped geometry. The IP series illustrates a possible layout. The PP series describes the proposed parameters. The dashed site boundary is approximate and requires a measured survey.</p>'+
      '<details><summary>Open individual plans and revisions</summary>'+
      plans.map(([key,title])=>cite(info,key,title)).join('')+'</details>'+
      '<h3>Secondary evidence · rendered views</h3>'+
      '<p>The two façade studies in the Design and Access Statement correspond to different views on the consultation website. The renders inform appearance, screening and the treatment of planting. No dimensions, heights or locations are taken from them.</p>'+
      '<div class="links">'+source(info,'DAS2',14,'Vertical fins · PDF p. 14')+
      external('https://www.tvpdc.co.uk/','Website home')+'</div>'+
      '<div class="links">'+source(info,'DAS2',16,'Horizontal louvres · PDF p. 16')+
      external('https://www.tvpdc.co.uk/our-proposals','Proposals gallery')+'</div>'+
      '<p>The vertical study shows closely spaced blades and a darker roof screen. The horizontal study uses pale bands and a curved glazed entrance corner. Neither represents a confirmed finish.</p>'+
      '<h3>Photographic viewpoints</h3>'+
      '<p>The summer layer uses the four August comparison sheets. The April baseline panoramas have separate camera locations and lens heights. The final summer sheet’s heading says VP10. The captions and landscape appraisal identify the Shepherds Avenue view as VP11.</p>'+
      '<div class="links">'+source(info,'LVA',15,'Appraisal · p. 15')+source(info,'SUMMER',1,'Summer comparisons')+source(info,'SPRING',1,'Spring panoramas')+'</div>'+
      '<h3>Checks and unresolved details</h3>'+
      '<p>The '+source(info,'TR',2,'transport response received on 18 December')+
      ' reports an expected preference for the 132 kV option (§1.5). The response does not confirm a final choice. The initial 33 kV view is a comparison setting.</p>'+
      '<p>PP-0002 gives heights above proposed ground. The planning statement describes an approximate 30.5 m maximum on PDF p. 12 but uses “&gt;” before heights in its table on p. 15. This study reports the drawing labels without assigning a legal maximum or minimum.</p>'+
      '<p>The revised tree report cites earlier R2-02 layouts. Its removal counts require checking against R2-03. Active charging figures differ between the statement, transport assessment and highways comments.</p>'+
      '<details><summary>Open supporting documents</summary>'+
      reports.map(k=>external(info.sources[k].url,info.sources[k].label,'source-link')).join('')+'</details>'+
      '<details><summary>How the plans were aligned</summary>'+
      '<p>British National Grid, EPSG:27700, in metres. The model origin is E 474700, N 174200 at 42 m Ordnance Datum. EX-0000 supplies 14 grid lines. Each other plan uses 10 common red-line segment centres, with 150 further centres checked independently of that fit.</p>'+
      '<p>The largest discrepancy between aligned drawing samples is under 0.05 m. That tests matching linework on related sheets. The independent model comparison gives centre differences of 0.56, 0.42 and 2.02 m for Buildings 1, 2 and 3 respectively. No survey accuracy is implied. Do not scale these maps.</p></details>'+
      '<h3>Map credits</h3><small>Map data © '+external('https://www.openstreetmap.org/copyright','OpenStreetMap contributors')+
      ' under '+external('https://opendatacommons.org/licenses/odbl/1-0/','ODbL 1.0')+
      '. Contains Environment Agency information © Environment Agency and/or database right under the '+
      external('https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/','Open Government Licence v3.0')+
      '. Canopy marks in the context map are indicative LiDAR returns. Manrope © The Manrope Project Authors, SIL Open Font License 1.1. Planning documents and consultation images belong to their respective rights holders.</small>';
  }

  const descriptions={
    halls:'The illustrative ground floor shows four hall bays. The concept has three storeys with cooling equipment screened at roof level.',
    admin:'The offices face the estate road. The rendered studies explore vertical fins and horizontal louvres. Final glazing, finishes and screening remain open.',
    electrical:'The electrical zone lies behind the halls. Its footprint differs between the parameter and illustrative plans.',
    fuel:'The examples show fuel cell compounds on both sides of the main building. The planning statement describes double-stacked solid oxide fuel cells.',
    generators:'The backup generators occupy the rear strip. The height plan distinguishes the generators from their taller flues.',
    flues:'The height plan assigns a separate label to the rear flue zone. The plan does not establish the final shape or number of stacks.',
    tanks:'These areas correspond to ancillary plant and tanks. The symbols indicate locations only.',
    lodge:'The entrance lodge is identified in the parameter plan. Its base lies outside both platforms with a stated proposed level.',
    pressure:'The pressure reducing station lies near the western edge, outside the two areas with stated proposed ground levels.',
    green:'The landscape zone includes retained and enhanced areas. The drawings do not guarantee how much screening planting will provide at opening or at maturity.',
    crowns:'The muted green canopy areas trace symbols for existing trees on this illustration. Check proposed removals in the separate tree assessment. The size and extent of the symbols cannot establish actual screening.',
    trees:'The green symbols come from the illustrative plan. They indicate planting intent. Use the revised tree report for retention and removal figures.',
    drive:'The example has a drive around the main building. The design statement describes an 8 m one-way perimeter road and a 10 m central access road.',
    service:'The eastern route serves the substation and emergency access. Its alignment and turning space change between the examples.',
    parking:'Both examples show 72 car spaces, including 8 accessible spaces. The transport assessment lists 36 cycle spaces. Initial active EV provision is unresolved. The statement gives 7 spaces, the transport assessment describes 2 accessible plus 10 others and the highways comments cite 18.',
    fence:'The fence follows the secure perimeter. The illustrative plans and parameter plan supply separate alignments. Its appearance remains open.',
    walls:'The plans show indicative retaining wall positions. The wall varies with the existing ground and the proposed platform. A constant wall height would misrepresent the proposals.',
    gas:'The hatching marks the planning exclusion zone along the west and south edges. This schematic is unsuitable for locating buried services.',
    boundary:'The planning statement gives approximately 5.4 ha. The registered red line is consistent with that figure. The architects describe the underlying Land Registry image as approximate and call for a measured survey.',
  };

  function describe(data,el,s) {
    const {info}=data;
    const {layer,key}=el;
    const refs=[], extra=[];
    let tag='', name=el.name, body=descriptions[key]||'', table='';
    function ref(k,p=1,caption) {
      const html=source(info,k,p,caption);
      if (!refs.includes(html)) refs.push(html);
    }
    if (el.source!=='MODEL') ref(el.source,el.page);
    if (el.comparison) {
      ref('IP-0001');
      extra.push('For comparison, the viewer keeps the 33 kV layout and planting outside the eastern substation and its access road.');
    }
    if (layer==='photos') {
      tag='Summer viewpoint · 25 August 2026';
      body='Camera at E '+el.easting+', N '+el.northing+' facing '+el.direction.toLowerCase()+
        '. The sheet records a 50 mm lens at '+el.lensHeightM+' m above ground, a '+
        el.horizontalFovDeg+'° cylindrical panorama and a Type '+el.viewType+' visualisation at '+el.time+'.';
      extra.push('Use the existing and proposed images for visual context. The arrow indicates direction only.');
      if (el.note) extra.push(el.note);
      ref('LVA',15,'Appraisal · p. 15');
      if (el.springPage) {
        extra.push('The spring baseline uses a different camera position and a 1.70 m lens height.');
        ref('SPRING',el.springPage,'Spring baseline · p. '+el.springPage);
      }
    } else if (layer==='application') {
      tag='Application · approximate boundary';ref('PS',8);
    } else if (layer==='demolition' || layer==='campus') {
      tag=layer==='campus'?'Existing campus model':'Demolition plan · approximate';
      if (layer==='campus') ref('EX-0001');
      if (key.startsWith('link')) {
        body='DM-0000 marks this connecting structure for demolition along with the three office buildings.';
      } else {
        const n=Number(key.slice(1));
        if (n<=3) {
          const diff=info.modelComparison[n-1];
          body='DM-0000 marks Building '+n+' for demolition. The centres of the mapped demolition outline and existing model differ by about '+diff.offsetM.toFixed(2)+' m. Their intersection covers '+(diff.overlap*100).toFixed(1)+'% of their combined outline.';
          extra.push('The original model stays in place. The difference may reflect how the two outlines were defined.');
          ref('DM-0000');
        } else {
          body='Outside the application boundary. This building remains in the existing context model and is not highlighted for demolition on DM-0000.';
          ref('DM-0000');
        }
      }
    } else if (layer==='zones') {
      tag='Submitted development zone';
      body=key==='main'?'The data centre development area is the submitted zone for the main development. An illustrative footprint occupies only part of it.':
        key==='sub'?'The parameter plan shows a single substation development area. The footprint and access in each illustrative option differ.':
        'PP-0003 labels the fixed building frontage with a permitted deviation of ±2 m. The orange strip shows the band drawn on the sheet.';
    } else if (layer==='grade') {
      tag='Proposed ground level';
      body='PP-0001 gives +'+el.groundAOD.toFixed(2)+' m AOD for this platform. That is +'+el.groundLocal.toFixed(2)+' m above the local model origin. AOD means above Ordnance Datum.';
      ref('PS',15);
    } else if (layer==='edge') {
      tag='Existing ground · indicative location';
      name='+'+el.existingAOD.toFixed(2)+' m AOD';
      body='The value is printed on PP-0001. The map uses the centre of the label because the drawing gives no precise survey mark for this spot.';
    } else if (layer==='access') {
      tag='Access · outline application';
      body=key==='main'?'The north-west entrance provides the main access from the estate road. The submission also describes removal of an adjacent road island.':
        'The secondary eastern entrance serves emergency and operational access, including access to the substation.';
      ref('PS',13);
    } else if (layer==='impact') {
      tag='Tree report · '+s.voltage+' kV';
      body='The revised assessment lists this tree as retained for 33 kV and removed for 132 kV. Four individual trees and Group 1, a hornbeam group, differ between the options.';
      extra.push('Approximate stem position from the report grid. The report cites the earlier R2-02 plans. Its conclusions need checking against R2-03.');
      ref('TREES',24,'Tables 2 and 3 · p. 24');ref('TREES',87,'132 kV plan · p. 87');
    } else if (layer==='constraints') {
      tag='Planning constraint · indicative';
    } else if (layer==='parameters') {
      tag='Submitted parameter · stated label';
      if (key==='sub') body='The height plan assigns one value to the substation zone. It does not select a voltage.';
      if (el.relativeM!==undefined) {
        const cells=[[el.relativeM+' m','Above grade'],
          [el.groundAOD===null?'Open':el.groundAOD+' m','Ground AOD'],
          [el.topAOD===null?'Open':el.topAOD+' m','Top AOD']];
        table='<div class="measurements">'+cells.map(([n,title])=>'<div><strong>'+n+'</strong><span>'+title+'</span></div>').join('')+'</div>';
        if (el.topAOD!==null) extra.push('The top elevation is calculated from the proposed ground and stated height. It corresponds to local Z +'+el.topLocal+' m.');
        else extra.push('The ground datum needs confirmation before a top elevation can be calculated.');
        ref('PP-0001');
      }
    } else {
      tag='Illustrative plan · '+s.voltage+' kV';
      if (key==='sub') {
        const small=s.voltage===33;
        body=small?'The smaller example sits east of the fuel cells. The transport response describes a reversing manoeuvre for an occasional large delivery. The 132 kV layout includes a turning area.':
          'The larger example occupies more of the eastern landscape area. A separate service road and turning area are shown.';
        extra.push((small?'75 individual trees removed and 56 retained.':'79 individual trees removed and 52 retained.')+' These figures come from the revised tree report, which cites earlier R2-02 layouts.');
        extra.push('The December transport response reports an expected preference for 132 kV. The choice remains unconfirmed.');
        ref('TREES',24);
        ref('TR',2);
        ref('TR',small?9:18);
      }
      if (data.lookup['parameters-'+key]?.relativeM!==undefined) {
        extra.push('See Parameters for the separate height zone. The illustrative outline is approximate.');
        ref('PP-0002');
      }
    }
    if (key==='boundary' || key==='pressure') ref('PS',key==='boundary'?8:15);
    if (key==='halls') {ref('IP-0100');ref('PP-0300');}
    if (key==='admin') {ref('DAS2',14,'Vertical fins · p. 14');ref('DAS2',16,'Horizontal louvres · p. 16');}
    if (key==='fuel') ref('PS',12);
    if (key==='green' || key==='walls' || key==='fence') ref('DAS4',2);
    if (key==='trees' || key==='crowns') ref('TREES',24);
    if (key==='drive') ref('DAS4',10);
    if (key==='service') ref('PS',13);
    if (key==='parking') {ref('PS',16);ref('TA',37);ref('TR',17,'Highways comments · p. 17');}
    return '<div class="eyebrow">'+tag+'</div><h2>'+name+'</h2>'+table+
      [body,...extra].filter(Boolean).map(p=>'<p>'+p+'</p>').join('')+
      '<div class="links">'+refs.join('')+'</div>';
  }
  return {overview,describe,icon};
})();
