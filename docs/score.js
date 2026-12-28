import { DURATION,wrap } from './motion.js';

// A single clock for the camera cut and the exact 45-second music loop.
// Unlock audio on Play, before waiting for the music file or its decoder.
export class Score {
    constructor(changed) {
        this.changed=changed;
        this.muted=false;
        this.playing=false;
        this.epoch=0;
        this.generation=0;
    }
    preload(){
        if(!this.download){
            this.download=fetch('./assets/synergy-in-motion-003352.mp3')
                .then(r=>{if(!r.ok)throw Error('Music unavailable');return r.arrayBuffer();})
                .then(async bytes=>{
                    // Decode during loading without opening a device or
                    // starting audio. Older browsers can decode on Play.
                    if(typeof OfflineAudioContext!=='undefined'){
                        try{
                            const decoder=new OfflineAudioContext(2,1,48000);
                            this.buffer=await decoder.decodeAudioData(bytes.slice(0));
                            return null;
                        }catch{}
                    }
                    return bytes;
                })
                .catch(()=>{this.download=null;return null;});
        }
        return this.download;
    }
    async prepare(ctx){
        if(this.buffer)return;
        const bytes=await this.preload();
        if(this.buffer)return;
        if(!bytes)throw Error('Music unavailable');
        this.buffer=await ctx.decodeAudioData(bytes.slice(0));
    }
    get seconds(){
        if(this.frozen!==undefined)return this.frozen;
        if(this.playing && this.source && this.context.state==='running')
            return Math.max(0,this.context.currentTime-this.offset);
        if(this.epoch===null)return 0;
        return (performance.now()-this.epoch)/1000;
    }
    start(){
        if(this.playing)this.stop();
        this.playing=true;
        // Hold the first frame while the browser opens its audio output.
        // A slow decoder must not consume the roundabout shot or first notes.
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
        // A blocked resume() can stay pending indefinitely. Keep the tour
        // usable and let the speaker button retry from the current position.
        const timeout=setTimeout(unavailable,10000);
        try{
            const ctx=this.context??=new AudioContext();
            await Promise.all([ctx.resume(),this.prepare(ctx)]);
            if(id!==this.generation || !this.playing || this.frozen!==undefined)return;
            const now=ctx.currentTime;
            // The supplied MP3 includes a short tail of encoder padding.
            // Play its first 45 seconds at native speed, like the film mix.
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
        finally{clearTimeout(timeout);}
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
