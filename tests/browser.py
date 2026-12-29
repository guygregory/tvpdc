"""Browser checks for the private viewer, using an ephemeral local server.

    python tests/browser.py
    python tests/browser.py --loop

The optional loop test checks one cycle of the running viewer, with audio.
It does not generate a video or invoke Blender.
"""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import threading
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

@contextmanager
def server(url):
    if url:
        yield url.rstrip('/')+'/'
        return
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT/'docs'))) as http:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        try:yield 'http://127.0.0.1:%s/'%http.server_port
        finally:http.shutdown()

def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--url')
    args.add_argument('--engine',choices=['chromium','firefox','webkit'],default='chromium')
    args.add_argument('--loop',action='store_true')
    args.add_argument('--graphics',choices=['high','balanced','portable'],default='portable')
    options=args.parse_args()
    with server(options.url) as url,sync_playwright() as driver:
        errors=[]
        if options.engine=='chromium':
            browser=driver.chromium.launch(headless=True,executable_path=shutil.which('chromium'),
                args=['--enable-unsafe-swiftshader','--disable-dev-shm-usage','--disable-background-timer-throttling'])
        else:
            kind=getattr(driver,options.engine)
            browser=kind.launch(executable_path=kind.executable_path,headless=True)
        page=browser.new_page(viewport=dict(width=1050,height=720),reduced_motion='reduce')
        tracks=set()
        downloads=[]
        page.on('request',lambda r:tracks.add(r.url) if r.url.endswith('.mp3') else None)
        page.on('response',lambda r:downloads.append(r) if r.url.endswith('.mp3') else None)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('response',lambda r:errors.append(str(r.status)+' '+r.url)
                if not r.ok and r.url.startswith(url) and not 300<=r.status<400 else None)
        requests=[]
        page.on('request',lambda r:requests.append(r.url))
        page.route("https://api.open-meteo.com/**",lambda r:r.fulfill(status=503,body="Unavailable"))
        page.set_default_timeout(150000 if options.graphics!='portable' else 60000)
        # A WebGL frame on a headless software GPU can outlast Playwright's
        # five-second assertion window, particularly after changing layout.
        if options.graphics!='portable':expect.set_options(timeout=30000)
        # Observe Web Audio through the public browser API. The viewer
        # should make a single gapless source per play, after a user gesture.
        page.add_init_script("""{
            const original=AudioBufferSourceNode.prototype.start;
            const resume=AudioContext.prototype.resume;
            window.music=[];
            window.unlocks=[];
            window.starts=[];
            window.audioTimes=[];
            AudioBufferSourceNode.prototype.start=function(...args) {
                window.music.push(this);
                window.starts.push(args[1]);
                window.audioTimes.push(args[0]);
                return original.apply(this,args);
            };
            AudioContext.prototype.resume=function() {
                window.unlocks.push(navigator.userActivation.isActive);
                return resume.apply(this,arguments);
            };
        }""")
        target=url+'?graphics='+options.graphics
        page.goto(target)
        get=page.locator
        click=lambda s:get(s).click()
        def check_view(key):
            # A key press can finish before Playwright receives the updated
            # history entry, especially while WebGL is drawing a large scene.
            expect(page).to_have_url(re.compile('#'+re.escape(key)+'$'))
        def check_poster(path,size=None):
            page.wait_for_function('''name=>{
                const image=document.querySelector('#poster');
                return image.complete && image.naturalWidth>0 && new URL(image.currentSrc).pathname.endsWith('/assets/'+name);
            }''',arg=path)
            if size:
                actual=get('#poster').evaluate('(img)=>[img.naturalWidth,img.naturalHeight]')
                assert actual==list(size),(path,actual,size)
        expect(get('#openMap')).to_be_visible(timeout=180000)
        expect(get('#world')).to_be_visible()
        expect(get('#sceneLabel')).to_have_text('Illustrative · 33 kV · Vertical fins')
        expect(get('#intro')).to_be_hidden()
        expect(get('#cinematic')).to_have_attribute('aria-pressed','false')
        check_view('campus')
        assert not tracks and not any('/map/index' in u or '/map/data/' in u for u in requests)
        assert not any(u.endswith(('.mp4','.mov')) for u in requests)
        assert page.evaluate("music.length===0 && unlocks.length===0")
        road=page.evaluate((ROOT/'tests'/'roads.js').read_text())
        assert road['band']<18 and road['grain']>4,('Asphalt striping or missing texture',road)
        expect(get('#viewer a[href*="openstreetmap.org"]')).to_have_count(0)
        if options.graphics!='portable':
            delta=page.evaluate((ROOT/'tests'/'sky.js').read_text())
            assert delta<10,('Sky seam over Building 1',delta)
        click('#about')
        credit=get('#guide a[href="https://www.openstreetmap.org/copyright"]')
        expect(credit).to_be_in_viewport()
        expect(credit).to_have_text('OpenStreetMap contributors')
        songs=get('#guide a[href$=".mp3"]')
        expect(songs).to_have_text(['Thames Valley Blueprint','Synergy in Motion'])
        song_url,original_url=songs.evaluate_all('links=>links.map(a=>a.href)')
        assert song_url==url+'assets/thames-valley-blueprint.mp3'
        assert original_url==url+'assets/synergy-in-motion-003352.mp3'
        click('#dismiss')
        assert page.evaluate('music.length')==0
        assert page.evaluate("document.querySelectorAll('[id]').length === new Set(Array.from(document.querySelectorAll('[id]'),el=>el.id)).size")
        click('#explore')
        study_names=['Overview','Frontage','Corner','Entrance','Cooling','Power','Generators','Site plan','Approach']
        study_keys=['campus','frontage','corner','lobby','cooling','power','generators','site','approach']
        expect(get('[data-view] span')).to_have_text(study_names)
        for n,key in enumerate(study_keys,1):
            page.keyboard.press(str(n))
            check_view(key)
            expect(get('[data-view][aria-pressed=true]')).to_have_text(study_names[n-1])
        click('#before')
        expect(get('#sceneLabel')).to_have_text('Existing campus')
        page.keyboard.press('Home')
        click('#explore')
        names=['Overview','Campus','Lake','Building 2','Building 3','Building 4','Building 5']
        keys=['campus','wide','fountain']+[f'building-{n}' for n in range(2,6)]
        expect(get('[data-view] span')).to_have_text(names)
        expect(get('[data-view="campus"]')).to_have_attribute('aria-pressed','true')
        for n,(name,key) in enumerate(zip(names,keys),1):
            if n>1:click('#explore')
            button=get(f'[data-view="{key}"]')
            expect(button).to_have_attribute('title',f'{name} ({n})')
            assert button.locator('img').evaluate('e=>e.complete && e.naturalWidth>=240')
            button.click()
            expect(get('[data-view][aria-pressed=true]')).to_have_text(name)
            expect(get('#explorer')).to_be_hidden()
            check_view(key)
            assert page.evaluate('music.length===0')
        page.keyboard.press('3')
        check_view('fountain')
        page.keyboard.press('Home')
        expect(get('[data-view="campus"]')).to_have_attribute('aria-pressed','true')
        expect(get('#gate,#gatePanel,#watch')).to_have_count(0)
        page.keyboard.press('g')
        check_view('campus')
        click('#proposal')
        # Observe the actual projection without exposing the scene as a page global.
        page.evaluate('''async ()=>{
            const {Navigation}=await import('./navigation.js');
            const update=Navigation.prototype.update;
            window.framesDrawn=0;
            Navigation.prototype.update=function(...args){
                update.apply(this,args);
                window.framesDrawn++;
                window.navigationUnderTest=this;
                window.pose=[...this.position.toArray(),...this.aim.toArray(),this.camera.fov];
            };
            // A pending frame from Home can run before Playwright clicks.
            // Only compare frames drawn after the zoom has been applied.
            document.getElementById('near').addEventListener('click',()=>{
                window.pose=undefined;
            },{once:true});
        }''')
        click('#near')
        page.wait_for_function('window.pose!==undefined')
        original=page.evaluate('pose')
        for selector in ['#before','#proposal']:
            previous=page.evaluate('framesDrawn')
            click(selector)
            page.wait_for_function('n=>framesDrawn>n',arg=previous)
            assert page.evaluate('pose')==original
        # Place a free camera safely above the old offices but inside the
        # proposed hall. Rejection must leave its pose and the plan alone.
        click('#before')
        page.evaluate("""()=>{
            const n=window.navigationUnderTest;
            n.place([[0,-70,25],[5,-38,13],31]);
        }""")
        page.wait_for_function('pose[1]===25')
        obstructed=page.evaluate('pose')
        click('#proposal')
        expect(get('#clearance')).to_be_visible()
        click('#clearance [value=cancel]')
        expect(get('#sceneLabel')).to_have_text('Existing campus')
        assert page.evaluate('pose')==obstructed
        click('#proposal')
        click('#clearance [value=overview]')
        expect(get('#sceneLabel')).to_contain_text('33 kV')
        page.wait_for_function('pose[1]>60')
        original=page.evaluate('pose')
        print('Same-camera changes, obstruction cancellation and common overview passed',flush=True)
        click('#openMap')
        frame=page.frame_locator('#mapFrame')
        expect(get('#mapWaiting')).to_be_hidden(timeout=30000)
        expect(frame.locator('[data-voltage="33"]')).to_have_attribute('aria-pressed','true')
        expect(frame.locator('#download')).to_have_count(0)
        # The linked comparison keeps each retained symbol's original
        # index, which also determines the drawn crown radius.
        comparison=frame.locator('#plan').evaluate('''async ()=>{
            const {lookup:f}=await Atlas.load();
            const a=f['kv33-trees'].points,b=f['kv132-trees'].points;
            const fixed=b.filter(([x,y,i])=>a[i]?.[0]===x && a[i]?.[1]===y);
            const ctx=document.createElement('canvas').getContext('2d');
            const road=f['kv132-service'].path;
            const displaced=a.filter(([x,y])=>ctx.isPointInPath(road,x,y));
            return [a.length,b.length,fixed.length,displaced.length,
                b.some(([x,y])=>ctx.isPointInPath(road,x,y))];
        }''')
        assert comparison==[96,92,89,7,False],comparison
        frame.locator('[data-voltage="132"]').click()
        page.wait_for_function("location.search.includes('kv=132')")
        before=page.evaluate('framesDrawn')
        page.evaluate("postMessage({channel:'tvpdc-map',type:'close',view:'existing',voltage:33},location.origin)")
        expect(get('#mapDialog')).to_be_visible()
        frame.locator('#backToScene').click()
        expect(get('#mapDialog')).to_be_hidden()
        page.wait_for_function('n=>framesDrawn>n',arg=before)
        returned=page.evaluate('pose')
        assert returned==original,(original,returned)
        expect(get('#sceneLabel')).to_have_text('Illustrative · 132 kV · Vertical fins')
        click('#compare')
        click('[data-facade="louvres"]')
        expect(get('#sceneLabel')).to_contain_text('Horizontal louvres')
        expect(get('[data-view="frontage"] img')).to_have_attribute(
            'src',re.compile(r'^\./assets/study/thumb-kv132-louvres-1\.webp\?v=\d+$'))
        click('[data-layout="parameters"]')
        expect(get('#sceneLabel')).to_have_text('Submitted parameters')
        expect(get('[data-view="frontage"] img')).to_have_attribute(
            'src',re.compile(r'^\./assets/study/thumb-parameters-1\.webp\?v=\d+$'))
        expect(get('#treatments')).to_be_hidden()
        click('#openMap')
        expect(frame.locator('[data-view="parameters"]')).to_have_attribute('aria-pressed','true')
        frame.locator('#inspect').click()
        frame.locator('#featureButtons button').filter(has_text='Data halls').first.click()
        expect(frame.locator('#detail')).to_be_visible()
        frame.locator('#seeLocation').click()
        page.wait_for_function("location.hash==='#location-parameters-halls'")
        expect(get('#locationName')).to_contain_text('Data halls')
        expect(get('#sceneLabel')).to_have_text('Submitted parameters')
        page.wait_for_function('prior=>pose.some((n,i)=>n!==prior[i])',arg=original)
        assert 'mode=map' not in page.url and 'kv=132' in page.url and 'plan=parameters' in page.url
        page.keyboard.press('p')
        expect(frame.locator('#detail')).to_be_visible()
        frame.locator('#closeDetail').click()
        frame.locator('[data-view="illustration"]').click()
        expect(frame.locator('[data-voltage="132"]')).to_have_attribute('aria-pressed','true')
        frame.locator('[data-layer="photos"]').click()
        frame.locator('#inspect').click()
        frame.locator('#featureButtons button').filter(has_text='VP2 ·').first.click()
        frame.locator('#seeLocation').click()
        page.wait_for_function("location.hash==='#location-photos-vp2'")
        page.wait_for_function("Math.abs(pose[0]+425)<.001 && Math.abs(pose[2]+407)<.001")
        expect(get('#locationNote')).to_contain_text('Approximate direction')
        click('#openMap')
        page.go_back()
        expect(get('#mapDialog')).to_be_hidden()
        page.keyboard.press('Home')
        print('Linked map, location jumps, plan state, input validation and camera return passed',flush=True)
        click('#mode')
        click('[data-light=night]')
        expect(get('#mode')).to_have_attribute('data-setting','night')
        click('#cinematic')
        expect(get('#cinematic')).to_have_attribute('aria-pressed','true')
        expect(get('#mode')).to_have_attribute('data-setting','day')
        page.wait_for_function('music.length===1 && music[0].context.state==="running"')
        assert page.evaluate('music[0].loop')
        info=page.evaluate('''()=>{const n=music[0]; return {
            start:n.loopStart,end:n.loopEnd,rate:n.playbackRate.value,
            duration:n.buffer.duration,t:n.context.currentTime,channels:n.buffer.numberOfChannels
        }}''')
        assert tracks=={song_url}
        # Verify the downloaded cue against the audio supplied with the model.
        assert len(downloads)==1 and downloads[0].body()==(ROOT/'docs/assets/thames-valley-blueprint.mp3').read_bytes()
        assert info['start']==0 and info['end']==45 and info['rate']==1,info
        assert 45<=info['duration']<45.1 and info['channels']==2
        if options.loop:
            page.wait_for_function('t=>music[0].context.currentTime>t+45.4',arg=info['t'],timeout=95000)
            assert page.evaluate('music.length===1')
            width=page.locator('#filmLine b').evaluate('e=>new DOMMatrix(getComputedStyle(e).transform).a')
            assert 0<=width<.35,width
            print('Passed a complete camera and audio loop',flush=True)
        page.keyboard.press('m')
        expect(get('#sound')).to_have_attribute('aria-label','Play music (M)')
        page.mouse.click(360,280)
        expect(get('#mode')).to_have_attribute('data-setting','night')
        expect(get('#cinematic')).to_have_attribute('aria-pressed','false')
        click('#orbit')
        expect(get('#orbit')).to_have_attribute('aria-pressed','true')
        page.mouse.wheel(0,130)
        expect(get('#orbit')).to_have_attribute('aria-pressed','false')
        page.keyboard.press('o')
        page.mouse.move(360,280)
        page.mouse.wheel(0,-130)
        expect(get('#orbit')).to_have_attribute('aria-pressed','false')
        with page.expect_download() as picture:click('#photo')
        assert picture.value.suggested_filename.endswith('.png')
        assert picture.value.path().stat().st_size>15000
        print('Desktop, audio, preset, weather, camera and snapshot checks passed',flush=True)
        page.set_viewport_size(dict(width=390,height=844))
        page.goto(target+'&weather=mist&mode=map&plan=existing&kv=132#building-5')
        expect(get('#mapDialog')).to_be_visible(timeout=120000)
        expect(get('#mapWaiting')).to_be_hidden(timeout=30000)
        expect(frame.locator('[data-view="existing"]')).to_have_attribute('aria-pressed','true')
        frame.locator('#backToScene').click()
        expect(get('#mapDialog')).to_be_hidden()
        expect(get('#mode')).to_have_attribute('data-setting','mist')
        expect(get('[data-view="building-5"]')).to_have_attribute('aria-pressed','true')
        assert not page.evaluate("music.length")
        for w,h in [(390,844),(320,568),(844,390),(667,285),(568,270),(1024,768)]:
            page.set_viewport_size(dict(width=w,height=h))
            for selector in ['#title','#mode','#about','#cinematic','#photo','#explore','#compare','#openMap','#north','#home']:
                box=get(selector).bounding_box()
                assert box and box['x']>=-1 and box['x']+box['width']<=w+1,(w,h,selector,box)
                assert box['y']>=-1 and box['y']+box['height']<=h+1,(w,h,selector,box)
                assert get(selector).evaluate('''el=>{
                    const r=el.getBoundingClientRect();
                    return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
                }'''),(w,h,selector)
        page.set_viewport_size(dict(width=390,height=844))
        click('#title')
        expect(get('[data-view="campus"]')).to_have_attribute('aria-pressed','true')
        click('#explore')
        page.keyboard.press('Escape')
        expect(get('#explore')).to_be_focused()
        click('#compare')
        click('[data-layout="kv33"]')
        click('#openMap')
        expect(frame.locator('[data-voltage="33"]')).to_have_attribute('aria-pressed','true')
        frame.locator('#inspect').click()
        frame.locator('#featureButtons button').first.click()
        jump=frame.locator('#seeLocation')
        assert jump.evaluate('e=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight')
        frame.locator('#closeDetail').click()
        frame.locator('#plan').focus()
        page.keyboard.press('Escape')
        expect(get('#mapDialog')).to_be_hidden()
        print('Mobile controls, narrow landscape, plan deep link and Escape passed',flush=True)
        click('#before')
        for key in keys:
            page.evaluate("key=>location.hash=key",key)
            expect(get(f'[data-view="{key}"]')).to_have_attribute('aria-pressed','true')
        # The camera index may load after the map opens on a shared link.
        # Closing it must restore the linked viewpoint, even on first load.
        page.goto(target+'&mode=map&plan=illustration&kv=132#location-photos-vp2')
        expect(get('#mapDialog')).to_be_visible(timeout=120000)
        expect(get('#mapWaiting')).to_be_hidden(timeout=30000)
        # Resolve the new child document from the parent after navigation.
        # A frame handle from the previous document can be stale in Firefox.
        page.wait_for_function("""()=>{
            const doc=document.querySelector('#mapFrame').contentDocument;
            return doc.querySelector('[data-voltage="132"]')?.getAttribute('aria-pressed')==='true';
        }""")
        page.evaluate("document.querySelector('#mapFrame').contentDocument.querySelector('#backToScene').click()")
        expect(get('#mapDialog')).to_be_hidden()
        expect(get('#locationName')).to_contain_text('VP2')
        check_view('location-photos-vp2')
        assert 'mode=map' not in page.url
        print('Shared map link returned to the requested viewpoint',flush=True)
        if options.graphics=='portable':
            # An unavailable audio output can leave resume() pending forever.
            # The camera must still move, and stopping must cancel late audio.
            page.evaluate("()=>{ AudioContext.prototype.resume=()=>new Promise(()=>{}); }")
            click('#cinematic')
            page.wait_for_function("""()=>{
                const line=document.querySelector('#filmLine b');
                const transform=getComputedStyle(line).transform;
                return transform!=='none' && new DOMMatrix(transform).a>.007;
            }""",timeout=7000)
            assert not page.evaluate('music.length')
            page.keyboard.press('Escape')
            expect(get('#cinematic')).to_have_attribute('aria-pressed','false')
            page.evaluate("()=>{ AudioContext.prototype.resume=()=>Promise.reject(new Error('No device')); }")
            click('#cinematic')
            expect(get('#sound')).to_have_attribute('aria-label','Play music (M)')
            expect(get('#toast')).to_contain_text('silently')
            page.keyboard.press('Escape')
            print('Tour continued with suspended and rejected audio output',flush=True)
        # A missing decoder should leave the evidence and the fallback usable.
        page.add_init_script("Object.defineProperty(window,'DecompressionStream',{value:undefined})")
        page.goto(target)
        expect(get('#fallback')).to_be_visible(timeout=30000)
        expect(get('#sceneLabel')).to_contain_text('Stills')
        assert page.evaluate('music.length===0 && unlocks.length===0')
        check_poster('overview.webp')
        page.keyboard.press('3')
        check_poster('study/kv33-fins-2.webp')
        click('#before')
        check_poster('study/existing-2.webp')
        for n,path in enumerate(['study/existing-0.webp','film/2.webp','film/6.webp','view3.webp','view4.webp','view5.webp','view6.webp'],1):
            page.keyboard.press(str(n))
            check_poster(path)
            check_view(keys[n-1])
            expect(get('[data-view][aria-pressed=true]')).to_have_text(names[n-1])
        expect(get('#poster')).to_have_css('object-fit','contain')
        click('#openMap')
        expect(get('#mapWaiting')).to_be_hidden(timeout=30000)
        frame.locator('#inspect').click()
        frame.locator('#featureButtons button').first.click()
        expect(frame.locator('#seeLocation')).to_be_hidden()
        frame.locator('#backToScene').click()
        expect(get('#mapDialog')).to_be_hidden()
        click('#cinematic')
        expect(get('#cinematic')).to_have_attribute('aria-pressed','true')
        check_poster('film/2.webp')
        page.wait_for_function('music.length===1 && music[0].context.state==="running"')
        # A slow device may join after the silent start. Compare actual
        # audio and camera time at a fresh frame, including any offset.
        phase=page.evaluate("""()=>new Promise(resolve=>requestAnimationFrame(()=>{
            const line=document.querySelector('#filmLine b');
            const visual=new DOMMatrix(getComputedStyle(line).transform).a*45;
            const elapsed=music[0].context.currentTime-audioTimes[0]+starts[0];
            resolve([unlocks[0],starts[0],elapsed,visual]);
        }))""")
        assert phase[0] and 0<=phase[1]<10 and abs(phase[2]-phase[3])<.15,phase
        assert tracks=={song_url,original_url}
        assert downloads[-1].url==original_url
        assert downloads[-1].body()==(ROOT/'docs/assets/synergy-in-motion-003352.mp3').read_bytes()
        check_poster('film/5.webp')
        page.keyboard.press('Escape')
        click('#title')
        check_poster('study/existing-0.webp')
        assert not errors,errors
        print('Hash links, stills, map without a decoder and opt-in slideshow passed',flush=True)
        browser.close()

if __name__=='__main__':main()
