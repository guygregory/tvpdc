// Make an offline, single-file copy of the viewer. Only named resources
// from the static site can be included. This build never publishes files.
import {build} from 'esbuild';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {dirname,extname,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {studyViews,stillPath} from '../docs/site-views.js';

const root=fileURLToPath(new URL('../docs/',import.meta.url));
const out=process.argv[2]?resolve(process.argv[2]):resolve(root,'../.work/TVPDC-viewer.html');
if(out.startsWith(root) || extname(out)!=='.html')throw Error('Choose an .html file outside docs');
const read=name=>readFileSync(resolve(root,name));
const source=name=>read(name).toString('utf8');
const json=value=>JSON.stringify(value).replaceAll('<','\\u003c');
const data=(name,type)=>'data:'+type+';base64,'+read(name).toString('base64');
const favicon=data('mark.svg','image/svg+xml');
const font=data('map/fonts/manrope-latin.woff2','font/woff2');

const files={};
function add(path,type){
    files[path]={type,data:read(path).toString('base64')};
}
add('decode.js','text/javascript');
add('portable.wasm','application/wasm');
add('assets/campus.json','application/json');
add('map/locations.json','application/json');
for(const [id] of studyViews){
    for(const layout of ['existing','parameters','kv33','kv132']){
        for(const finish of ['fins','louvres']){
            for(const thumb of [true,false]){
                const path='assets/'+stillPath(id,layout,finish,thumb);
                if(!files[path])add(path,'image/webp');
            }
        }
    }
}
for(const key of ['campus','landscape','reading','proposal'])add('assets/'+key+'.bin','application/octet-stream');
for(const key of ['sky','surfaces','leaf','grounds','woodland','ice','horizon',
    'grounds-kv33','grounds-kv132','grounds-parameters',
    'thumb-campus','thumb-fountain',...[3,4,5,6].flatMap(i=>['thumb'+i,'view'+i]),
    ...[2,5,6,7,8,9].map(i=>'film/'+i)])add('assets/'+key+'.webp','image/webp');
add('assets/synergy-in-motion-003352.mp3','audio/mpeg');
add('assets/thames-valley-blueprint.mp3','audio/mpeg');

// Keep the map's plain context so it also works with the stills fallback
// in a browser without DecompressionStream. Its document opens on demand.
const mapData={overlay:JSON.parse(source('map/data/site.geojson')),
    context:read('map/data/context.json').toString('base64')};
const map=source('map/index.html')
    .replace('../mark.svg',favicon)
    .replace('fonts/manrope-latin.woff2',font)
    .replace('</head>',()=>'<script>window.REVIEW_FILES='+json(mapData)+'</script></head>');
const css=source('style.css').replace('./map/fonts/manrope-latin.woff2',font);
const bundle=await build({entryPoints:[resolve(root,'app.js')],bundle:true,
    write:false,format:'iife',target:'es2022',minify:true,legalComments:'inline',
    define:{TVPDC_SINGLE_FILE:'true'}});
const notices=[source('vendor/three-LICENSE.txt'),source('map/fonts/OFL.txt')].join('\n\n');
const scripts='<script type="application/json" id="licences">'+json(notices)+'</script>\n'+
    '<script type="application/json" id="viewerFiles">'+json(files)+'</script>\n'+
    '<script type="application/json" id="viewerMap">'+json(map)+'</script>\n'+
    '<script>'+bundle.outputFiles[0].text+'</script>';
const html=source('index.html')
    .replace(/<link rel="icon"[\s\S]+?<\/head>/,()=>
        '<link rel="icon" href="'+favicon+'">\n<style>'+css+'</style>\n</head>')
    .replace('src="./mark.svg"','src="'+favicon+'"')
    .replace(/<noscript>[\s\S]*?<\/noscript>/,()=>
        '<noscript><style>#loading{display:none}</style>'+
        '<img src="'+data('assets/overview.webp','image/webp')+'" style="width:100%;height:auto" '+
        'alt="Illustrative view of the proposed data centre across the lake in Reading">'+
        '<p>Turn on JavaScript to explore the campus and planning map.</p></noscript>')
    .replace(/(?:src|href)="\.\/(assets\/[^"?]+)(?:\?[^"]*)?"/g,(_,path)=>{
        if(!files[path])throw Error('Unexpected resource '+path);
        return 'data-asset="'+path+'"';
    })
    .replace(/<script type="module" src="\.\/app\.js[^"]*"><\/script>/,()=>scripts);
if(!html.includes('id="viewerFiles"') || html.includes('<script type="module"') ||
   html.includes('TVPDC-review.pdf') || html.includes('proposal/archive/'))
    throw Error('Review index.html and the offline packaging rules');
mkdirSync(dirname(out),{recursive:true});
writeFileSync(out,html);
console.log(out, (Buffer.byteLength(html)/1e6).toFixed(2)+' MB');
