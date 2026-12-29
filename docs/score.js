import { DURATION,wrap } from './motion.js';
import { asset } from './resources.js';

export const soundtrack=layout=>layout==='existing'?
    './assets/synergy-in-motion-003352.mp3':'./assets/thames-valley-blueprint.mp3';

// A single clock for the camera cut and the exact 45-second music loop.
// Unlock audio on Play, before waiting for the music file or its decoder.
export class Score {
    constructor(changed) {
        this.changed=changed;
        this.muted=false;
        this.playing=false;
        this.epoch=0;
        this.generation=0;
        this.cues=new Map();
    }
    async prepare(ctx){
        if(this.buffer)return;
        const cue=this.cue;
        if(!this.cues.has(cue)){
            const pending=fetch(asset(cue))
                .then(r=>{if(!r.ok)throw Error('Music unavailable');return r.arrayBuffer();})
                .then(bytes=>ctx.decodeAudioData(bytes))
                .catch(error=>{this.cues.delete(cue);throw error;});
            this.cues.set(cue,pending);
        }
        // A previous download can finish after switching campuses.
        const buffer=await this.cues.get(cue);
        if(this.cue===cue)this.buffer=buffer;
    }
    get seconds(){
        if(this.frozen!==undefined)return this.frozen;
        if(this.playing && this.source && this.context.state==='running')
            return Math.max(0,this.context.currentTime-this.offset);
        if(this.epoch===null)return 0;
        return (performance.now()-this.epoch)/1000;
    }
    start(layout){
        if(this.playing)this.stop();
        const cue=soundtrack(layout);
        if(this.cue!==cue){this.cue=cue;this.buffer=null;}
        this.playing=true;
        // Briefly hold the lake overview while the browser opens its audio
        // output, so a normal first play starts at the beginning of the cue.
        this.epoch=this.muted?performance.now():null;
        this.frozen=document.hidden?0:undefined;
        if(!this.muted && !document.hidden)this.connect();
    }
    async connect(){
        const id=++this.generation;
        const unavailable=()=>{
            if(!this.playing || id!==this.generation)return;
            this.generation++;
            this.epoch??=performance.now();
            this.muted=true;
            this.changed('Music unavailable. The tour will continue silently.');
        };
        // Slow audio must not leave the tour looking frozen. Start moving
        // after a short grace period and join the cue at the matching time.
        const startSilent=setTimeout(()=>{
            if(this.playing && id===this.generation)this.epoch??=performance.now();
        },750);
        // A blocked resume() can stay pending indefinitely. Let the
        // speaker button retry from the current position.
        const timeout=setTimeout(unavailable,10000);
        try{
            const ctx=this.context??=new AudioContext();
            // A busy renderer can delay delivery and decoding of the cue
            // well after the device is ready. Only time out the device.
            const resumed=ctx.resume().then(()=>clearTimeout(timeout));
            await Promise.all([resumed,this.prepare(ctx)]);
            if(id!==this.generation || !this.playing || this.frozen!==undefined)return;
            const now=ctx.currentTime;
            // Both supplied tracks have a small tail of encoder padding.
            const duration=Math.min(DURATION,this.buffer.duration);
            const elapsed=this.seconds;
            this.epoch??=performance.now();
            this.offset=now-elapsed;
            const gain=this.gain=ctx.createGain();
            const node=this.source=ctx.createBufferSource();
            node.buffer=this.buffer;
            node.loop=true;
            // Only compensate if a decoder returns slightly fewer samples.
            node.loopStart=0;
            node.loopEnd=duration;
            node.playbackRate.value=duration/DURATION;
            gain.gain.setValueAtTime(0,now);
            gain.gain.linearRampToValueAtTime(this.muted?0:.802,now+.11);
            node.connect(gain).connect(ctx.destination);
            node.start(now,wrap(elapsed,DURATION)*duration/DURATION);
            this.changed();
        }catch{unavailable();}
        finally{clearTimeout(startSilent);clearTimeout(timeout);}
    }
    toggle(){
        this.muted=!this.muted;
        if(this.gain)this.gain.gain.setTargetAtTime(this.muted?0:.802,this.context.currentTime,.023);
        else if(this.muted){
            this.generation++;
            this.epoch??=performance.now();
        }
        else if(!this.muted && this.playing)this.connect();
        this.changed();
    }
    hidden(value){
        if(!this.playing)return;
        if(value && this.frozen===undefined) {
            this.frozen=this.seconds;
            this.disconnect(.03);
        }else if(!value && this.frozen!==undefined) {
            if(this.epoch!==null)this.epoch=performance.now()-1000*this.frozen;
            this.frozen=undefined;
            if(!this.muted)this.connect();
        }
    }
    disconnect(fade) {
        this.generation++;
        const source=this.source,gain=this.gain;
        this.source=null;
        this.gain=null;
        if(!source)return;
        const now=this.context.currentTime;
        gain.gain.cancelScheduledValues(now);
        gain.gain.setValueAtTime(gain.gain.value,now);
        gain.gain.linearRampToValueAtTime(0,now+fade);
        source.onended=()=>{source.disconnect();gain.disconnect();};
        source.stop(now+fade+.01);
    }
    stop(){
        this.playing=false;
        this.frozen=undefined;
        this.disconnect(.18);
    }
}
