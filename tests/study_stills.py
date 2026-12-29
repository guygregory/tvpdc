"""Capture fallback stills from the real browser viewer. No video or scene edits.

Runs against a loopback-only static server. Use --only to limit the set of
layouts or --views for selected cameras, zero-based. The first nine views
are shared. Existing adds its six original bookmarks and four additional
tour frames. The default output is .work/study-stills. Pass --out docs/assets
for the site assets.
"""
import argparse
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser import server, ROOT

LAYOUTS=('kv33-fins','kv33-louvres','kv132-fins','kv132-louvres','parameters','existing')
HARNESS='<!doctype html><style>body{margin:0}canvas{display:block;width:100vw;height:100vh}</style><canvas></canvas>'
INIT="""async () => {
    const {init,manifest}=await import('./scene.js');
    const {atmosphere}=await import('./weather.js');
    const {studyViews,originalViews,stillPath}=await import('./site-views.js');
    const {stops}=await import('./visit.js');
    const plan=await manifest();
    const no=()=>{};
    const canvas=document.querySelector('canvas');
    const api=await init(canvas,plan,{progress:no,ask:no,manual:no,failure:e=>{throw e}});
    api.climate(atmosphere('day'));
    let current;
    const now=performance.now();
    const legacy=originalViews.map(([key],i)=>{
        if(i<2)return [key,i===0?'Five buildings':'On the water',i===0?0:.5];
        return [key,null,i];
    });
    for(const [n,title] of stops){
        const path='film/'+n+'.webp';
        if(!legacy.some(([key])=>stillPath(key,'existing')===path))
            legacy.push([null,title,.5,path]);
    }
    window.capture=(layout,index)=>{
        const [id,finish='fins']=layout.split('-');
        if(layout!==current){
            api.scenario(id,finish);
            current=layout;
        }
        const original=index>=studyViews.length;
        const [key,shot,position,path]=original?legacy[index-studyViews.length]:studyViews[index];
        if(!original)api.nav.go(plan.study.views[index][2],true);
        else if(shot)api.nav.goShot(shot,position,true);
        else api.nav.go(plan.views[position][2],true);
        api.render(0,now,'explore',0,true);
        const images={[path||stillPath(key,id,finish)]:canvas.toDataURL('image/webp',.84)};
        if(!key)return images;
        const thumb=document.createElement('canvas');
        thumb.width=240;
        thumb.height=143;
        const ctx=thumb.getContext('2d');
        ctx.imageSmoothingQuality='high';
        ctx.drawImage(canvas,0,0,thumb.width,thumb.height);
        images[stillPath(key,id,finish,true)]=thumb.toDataURL('image/webp',.81);
        return images;
    };
    if(studyViews.length!==plan.study.views.length)throw Error('Study camera count');
    return [api.tier,studyViews.length,legacy.length];
}"""

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'.work'/'study-stills')
    parser.add_argument('--graphics',choices=('high','balanced','portable'),default='balanced')
    parser.add_argument('--only',choices=LAYOUTS,nargs='+',default=LAYOUTS)
    parser.add_argument('--views',nargs='+',type=int)
    opts=parser.parse_args()
    with server(None) as url,sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',
                    args=['--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':1280,'height':760})
        page.route('**/study-stills.html*',lambda route:route.fulfill(status=200,content_type='text/html',body=HARNESS))
        page.goto(url+'study-stills.html?graphics='+opts.graphics)
        tier,count,legacy=page.evaluate(INIT)
        assert tier==('portable','balanced','high').index(opts.graphics)
        if opts.views and any(i<0 or i>=count+(legacy if 'existing' in opts.only else 0) for i in opts.views):
            parser.error('View index is out of range for these layouts.')
        for layout in opts.only:
            total=count+(legacy if layout=='existing' else 0)
            for i in opts.views or range(total):
                if i>=total:continue
                for path,uri in page.evaluate('args=>capture(...args)',[layout,i]).items():
                    assert uri.startswith('data:image/webp;base64,')
                    out=opts.out/path
                    out.parent.mkdir(parents=True,exist_ok=True)
                    data=base64.b64decode(uri.split(',')[1])
                    assert len(data)>1000,path
                    out.write_bytes(data)
                    print(out,len(data),flush=True)
        browser.close()

if __name__=='__main__':main()
