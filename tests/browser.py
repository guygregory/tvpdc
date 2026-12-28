"""Browser smoke test for the public Pages files. No server dependencies.

    python tests/browser.py
    python tests/browser.py --url https://tvp.guygregory.com/ --loop

The optional loop test checks one cycle of the running viewer, with audio.
It does not generate a video or invoke Blender.
"""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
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
    args.add_argument('--loop',action='store_true')
    args.add_argument('--graphics',choices=['high','balanced','portable'],default='portable')
    options=args.parse_args()
    with server(options.url) as url,sync_playwright() as driver:
        errors=[]
        browser=driver.chromium.launch(headless=True,executable_path=shutil.which('chromium'),
            args=['--enable-unsafe-swiftshader','--disable-dev-shm-usage','--disable-background-timer-throttling'])
        page=browser.new_page(viewport=dict(width=1050,height=720),reduced_motion='reduce')
        tracks=set()
        downloads=[]
        page.on('request',lambda r:tracks.add(r.url) if r.url.endswith('.mp3') else None)
        page.on('response',lambda r:downloads.append(r) if r.url.endswith('.mp3') else None)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('response',lambda r:errors.append(str(r.status)+' '+r.url)
                if not r.ok and r.url.startswith(url) and not 300<=r.status<400 else None)
        page.set_default_timeout(60000)
        # Observe Web Audio through the public browser API. The viewer
        # should make a single gapless source per play, after a user gesture.
        page.add_init_script("""{
            const original=AudioBufferSourceNode.prototype.start;
            const resume=AudioContext.prototype.resume;
            window.music=[];
            window.unlocks=[];
            window.starts=[];
            AudioBufferSourceNode.prototype.start=function(...args) {
                window.music.push(this);
                window.starts.push(args[1]);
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
        def check_poster(path,size=None):
            page.wait_for_function('''name=>{
                const image=document.querySelector('#poster');
                return image.complete && image.naturalWidth>0 && new URL(image.currentSrc).pathname.endsWith('/assets/'+name);
            }''',arg=path)
            if size:
                actual=get('#poster').evaluate('(img)=>[img.naturalWidth,img.naturalHeight]')
                assert actual==list(size),(path,actual,size)
        expect(get('#start')).to_be_visible(timeout=60000)
        expect(get('#explore')).to_contain_text('Explore in 3D')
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
        song=get('#guide a[href$=".mp3"]')
        expect(song).to_have_text('Synergy in Motion')
        song_url=song.evaluate('a=>a.href')
        assert song_url==url+'assets/synergy-in-motion-003352.mp3'
        click('#dismiss')
        assert page.evaluate('music.length')==0
        assert page.evaluate("document.querySelectorAll('[id]').length === new Set(Array.from(document.querySelectorAll('[id]'),el=>el.id)).size")
        click('#explore')
        names=['Entrance','Building 1','Building 5','Fountain','Barriers','Campus']
        keys=[s.lower().replace(' ','-') for s in names]
        expect(get('[data-view] span')).to_have_text(names)
        expect(get('[data-view="entrance"]')).to_have_attribute('aria-pressed','true')
        for n,(name,key) in enumerate(zip(names,keys),1):
            button=get(f'[data-view="{key}"]')
            expect(button).to_have_attribute('title',f'{name} ({n})')
            assert button.locator('img').evaluate('e=>e.complete && e.naturalWidth===320')
            button.click()
            expect(get('[data-view][aria-pressed=true]')).to_have_text(name)
            assert page.url.endswith('#'+key)
            assert get('#gatePanel').is_visible()==(key=='barriers')
            assert page.evaluate('music.length===0')
        page.keyboard.press('4')
        assert page.url.endswith('#fountain')
        click('#overview')
        expect(get('[data-view="campus"]')).to_have_attribute('aria-pressed','true')
        click('#about')
        click('#watch')
        expect(get('[data-view="barriers"]')).to_have_attribute('aria-pressed','true')
        expect(get('#gateName')).to_have_text('Rear car park')
        expect(get('#gatePanel')).to_be_visible()
        click('#reverse')
        expect(get('#gateName')).to_have_text('From the approach')
        click('#reverse')
        expect(get('#gateName')).to_have_text('From the woodland')
        click('#closeGate')
        click('#gate')
        expect(get('[data-view="barriers"]')).to_have_attribute('aria-pressed','true')
        page.keyboard.press('Home')
        click('#mode')
        click('[data-light=night]')
        expect(get('#mode')).to_have_attribute('data-setting','night')
        click('#cinematic')
        expect(get('#cinematic')).to_have_attribute('aria-pressed','true')
        # A short landscape phone needs the camera tools above the roofs.
        for width,height in [(844,285),(667,285),(568,270)]:
            page.set_viewport_size(dict(width=width,height=height))
            assert page.evaluate('''()=>{
                const rect=s=>document.querySelector(s).getBoundingClientRect();
                const tools=rect('.tools');
                return rect('#title').right<tools.left && tools.right<rect('.actions').left &&
                    tools.bottom<innerHeight*.2;
            }'''),(width,height)
        page.set_viewport_size(dict(width=1050,height=720))
        page.wait_for_function('music.length===1 && music[0].context.state==="running"')
        assert page.evaluate('music[0].loop')
        info=page.evaluate('''()=>{const n=music[0]; return {
            start:n.loopStart,end:n.loopEnd,rate:n.playbackRate.value,
            duration:n.buffer.duration,t:n.context.currentTime,channels:n.buffer.numberOfChannels
        }}''')
        assert tracks=={song_url}
        # Both takes have identical sizes and durations. Check the actual cue.
        assert len(downloads)==1 and downloads[0].body()==(ROOT/'docs/assets/synergy-in-motion-003352.mp3').read_bytes()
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
        page.keyboard.press('g')
        expect(get('#mode')).to_have_attribute('data-setting','day')
        page.keyboard.press('Escape')
        expect(get('#mode')).to_have_attribute('data-setting','night')
        with page.expect_download() as picture:click('#photo')
        assert picture.value.suggested_filename.endswith('.png')
        assert picture.value.path().stat().st_size>15000
        print('Desktop, audio, preset, weather, camera and snapshot checks passed',flush=True)
        page.set_viewport_size(dict(width=390,height=844))
        page.goto(target+'&weather=mist#lodge')
        expect(get('#gateName')).to_have_text('From the approach',timeout=60000)
        expect(get('#mode')).to_have_attribute('data-setting','mist')
        for width,height in [(390,844),(320,568),(844,390)]:
            page.set_viewport_size(dict(width=width,height=height))
            for button in ['#reverse','#closeGate','#cinematic','#photo']:
                box=get(button).bounding_box()
                assert box and box['x']>=0 and box['x']+box['width']<=width+1
        page.keyboard.press('Escape')
        click('#title')
        assert page.evaluate('music.length')==0
        # The welcome still is Building 1. A deliberate click unlocks the
        # score and starts the rise by the roadside sign.
        page.emulate_media(reduced_motion='no-preference')
        page.goto(target)
        expect(get('#begin')).to_be_visible(timeout=60000)
        check_poster('view2.webp',(3840,2560))
        for width,height,file,size in [
            (390,844,'view2-tall.webp',(1920,4032)),
            (1024,768,'view2-tall.webp',(1920,4032)),
            (1280,360,'view2-wide.webp',(4224,1536)),
            (844,390,'view2.webp',(3840,2560))
        ]:
            page.set_viewport_size(dict(width=width,height=height))
            check_poster(file,size)
            for selector in ['#intro-title','#begin','#explore','#musicNote']:
                box=get(selector).bounding_box()
                assert box and box['x']>=0 and box['x']+box['width']<=width+1
                assert box['y']>=0 and box['y']+box['height']<=height+1
        expect(get('#musicNote')).to_be_visible()
        expect(get('#cinematic')).to_have_attribute('aria-pressed','false')
        assert page.evaluate('music.length===0 && unlocks.length===0')
        click('#begin')
        expect(get('#cinematic')).to_have_attribute('aria-pressed','true')
        expect(get('#intro')).to_be_hidden()
        expect(get('#sound')).to_have_attribute('aria-label','Mute music (M)')
        page.wait_for_function('music.length===1 && music[0].context.state==="running"')
        assert page.evaluate('unlocks[0] && music[0].loop && starts[0]===0')
        page.wait_for_function("new DOMMatrix(getComputedStyle(document.querySelector('#filmLine b')).transform).a>.012")
        page.keyboard.press('Escape')
        expect(get('#cinematic')).to_have_attribute('aria-pressed','false')
        click('#title')
        expect(get('#begin')).to_be_visible()
        check_poster('view2.webp',(3840,2560))
        page.goto(target+'#building-5')
        expect(get('[data-view="building-5"]')).to_have_attribute('aria-pressed','true',timeout=60000)
        for i in (2,3,4):
            page.goto(target+f'#building-{i}')
            expect(get('[data-view][aria-pressed=true]')).to_have_count(0)
        for key in ('fountain','barriers','campus'):
            page.goto(target+'#'+key)
            expect(get(f'[data-view="{key}"]')).to_have_attribute('aria-pressed','true')
        expect(get('#cinematic')).to_have_attribute('aria-pressed','false')
        print('Building 1 welcome, user-initiated music and direct entry passed',flush=True)
        # Simulate a device with neither WebGL nor a gzip stream decoder.
        page.set_viewport_size(dict(width=390,height=844))
        page.add_init_script("Object.defineProperty(window,'DecompressionStream',{value:undefined})")
        page.emulate_media(reduced_motion='reduce')
        page.goto(target)
        expect(get('#explore')).to_contain_text('Still views',timeout=30000)
        click('#explore')
        expect(get('#fallback')).to_be_visible()
        for n,path in enumerate(['view1.webp','view2-tall.webp','view6.webp','film/6.webp','view-barriers.webp','film/2.webp'],1):
            page.keyboard.press(str(n))
            check_poster(path)
            assert page.url.endswith('#'+keys[n-1])
            expect(get('[data-view][aria-pressed=true]')).to_have_text(names[n-1])
        page.keyboard.press('2')
        check_poster('view2-tall.webp',(1920,4032))
        page.set_viewport_size(dict(width=1024,height=768))
        expect(get('#poster')).to_have_css('object-fit','cover')
        page.keyboard.press('5')
        check_poster('view-barriers.webp')
        page.keyboard.press('0')
        check_poster('film/2.webp')
        expect(get('#poster')).to_have_css('object-fit','contain')
        page.set_viewport_size(dict(width=390,height=844))
        page.emulate_media(reduced_motion='no-preference')
        page.goto(target)
        expect(get('#begin')).to_have_text('Play slideshow',timeout=30000)
        check_poster('view2-tall.webp',(1920,4032))
        assert page.evaluate('music.length===0 && unlocks.length===0')
        click('#begin')
        expect(get('#cinematic')).to_have_attribute('aria-pressed','true')
        check_poster('film/1.webp')
        page.wait_for_function('music.length===1 && music[0].context.state==="running"')
        assert page.evaluate('unlocks[0] && starts[0]===0')
        check_poster('film/2.webp')
        page.keyboard.press('Escape')
        click('#title')
        check_poster('view2-tall.webp',(1920,4032))
        assert not errors,errors
        print('Narrow layouts, hash links and fallback passed',flush=True)
        browser.close()
if __name__=='__main__':main()
