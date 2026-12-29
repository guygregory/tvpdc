// The same-origin map is loaded on first use. Only scenario IDs and stable
// feature keys cross this boundary. Camera positions come from our own index.
import { packaged } from './resources.js';
const plans=['illustration','parameters','existing'];
const voltages=[33,132];
const $=id=>document.getElementById(id);

export class SiteMap {
    constructor({pause,resume,stills}) {
        this.dialog=$('mapDialog');
        // Keep the iframe detached until first use. Otherwise Firefox can
        // restore the previous map document on a plain 3D page reload.
        this.frame=$('mapTemplate').content.firstElementChild.cloneNode(true);
        this.pause=pause;
        this.resume=resume;
        this.stills=stills;
        const query=new URLSearchParams(location.search);
        this.view=plans.includes(query.get('plan'))?query.get('plan'):'illustration';
        this.voltage=query.get('kv')==='132'?132:33;
        this.loaded=false;
        $('mapExit').onclick=()=>this.close();
        this.dialog.addEventListener('cancel',e=>{e.preventDefault();this.close();});
        window.addEventListener('message',e=>this.receive(e));
        window.addEventListener('popstate',()=>{
            if(history.state?.map || new URL(location.href).searchParams.get('mode')==='map'){
                this.open(this.view,this.voltage,false);
            }else if(this.active)this.finish();
        });
    }
    get active(){return this.dialog.open;}
    write(push=false) {
        if(location.protocol==='file:'){
            if(push)history.pushState({map:true},'',location.href);
            return;
        }
        const url=new URL(location.href);
        if(this.active)url.searchParams.set('mode','map');
        else url.searchParams.delete('mode');
        if(this.view!=='illustration')url.searchParams.set('plan',this.view);
        else url.searchParams.delete('plan');
        if(this.voltage!==33)url.searchParams.set('kv',this.voltage);
        else url.searchParams.delete('kv');
        if(push)history.pushState({map:true},'',url);
        else if(url.href!==location.href)history.replaceState(history.state,'',url);
    }
    open(view=this.view,voltage=this.voltage,push=true) {
        if(this.active)return;
        this.view=view;
        this.voltage=voltage;
        this.pause();
        if(!this.frame.isConnected)$('mapTemplate').replaceWith(this.frame);
        this.dialog.showModal();
        if(this.loaded){
            this.write(push);
            this.sync();
            this.frame.focus();
            return;
        }
        const url=new URL('./map/index.html',location.href);
        url.searchParams.set('linked','1');
        url.searchParams.set('v','2');
        url.searchParams.set('plan',view);
        url.searchParams.set('kv',voltage);
        if(this.stills())url.searchParams.set('stills','1');
        $('mapWaiting').hidden=false;
        $('mapStatus').textContent='Loading the site plan…';
        // Let the child finish its first navigation before pushing our own
        // entry. Otherwise WebKit can send Back to the child's about:blank
        // and Firefox can restore that blank document on the next open.
        this.pushOnReady=push;
        if(packaged){
            // The local map uses srcdoc, which inherits the viewer's origin.
            this.frame.dataset.plan=url.search;
            this.frame.srcdoc=JSON.parse(document.getElementById('viewerMap').textContent);
        }else this.frame.contentWindow.location.replace(url.href);
        this.timer=setTimeout(()=>this.error(),15000);
    }
    error() {
        clearTimeout(this.timer);
        this.loaded=false;
        $('mapWaiting').hidden=false;
        $('mapStatus').textContent='The site plan is taking longer than expected. Check your connection and try again.';
    }
    sync() {
        if(!this.loaded || !this.active)return;
        this.frame.contentWindow.postMessage({
            channel:'tvpdc-viewer',view:this.view,voltage:this.voltage,stills:this.stills()
        },packaged && location.protocol==='file:'?'*':location.origin);
    }
    receive({origin,source,data}) {
        if(!this.active || source!==this.frame.contentWindow ||
            (origin!==location.origin && !(packaged && location.protocol==='file:' && origin==='null')) ||
            data?.channel!=='tvpdc-map' || !plans.includes(data.view) ||
            !voltages.includes(data.voltage))return;
        this.view=data.view;
        this.voltage=data.voltage;
        if(data.type==='plan' && this.loaded)this.write();
        if(data.type==='error')this.error();
        if(data.type==='ready'){
            clearTimeout(this.timer);
            this.write(this.pushOnReady);
            this.pushOnReady=false;
            this.loaded=true;
            $('mapWaiting').hidden=true;
            this.sync();
            this.frame.focus();
        }
        if(data.type==='close')this.close();
        if(data.type==='location' && typeof data.id==='string' &&
           /^[a-z0-9-]+$/.test(data.id) && !this.stills())this.close(data.id);
    }
    close(id) {
        if(!this.active)return;
        this.pending=id;
        if(this.loaded && history.state?.map)history.back();
        else this.finish();
    }
    finish() {
        clearTimeout(this.timer);
        this.dialog.close();
        const id=this.pending;
        this.pending=null;
        this.write();
        this.resume(id);
    }
}
