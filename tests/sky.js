// Compare the same sky rays with the GPU's 2x2 derivative groups shifted
// by one pixel. At the longitude seam an implicit mip selection used to
// replace a pair of columns with the average colour of the sky atlas.
async () => {
    const {Scene,WebGLRenderer}=await import('./vendor/engine.js');
    const {Navigation}=await import('./navigation.js');
    const {Lighting,loadMaps}=await import('./lighting.js');
    const {atmosphere}=await import('./weather.js');
    const {manifest}=await import('./scene.js');
    const noop=()=>{};
    const [plan,maps]=await Promise.all([manifest(),loadMaps(noop)]);
    const r=new WebGLRenderer(),gl=r.getContext(),scene=new Scene();
    const light=new Lighting(r,plan,maps,1);
    scene.add(light.sky);
    light.set(atmosphere('day'));
    const nav=new Navigation(r.domElement,plan,{},noop,noop);
    const w=588,h=1012,rows=260;
    nav.resize(w,h);
    r.setSize(w,h,false);
    r.setScissor(0,h-rows,w,rows);
    r.setScissorTest(true);
    function sky(offset){
        nav.camera.setViewOffset(w,h,offset,0,w,h);
        r.render(scene,nav.camera);
        const pixels=new Uint8Array(w*rows*4);
        gl.readPixels(0,h-rows,w,rows,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
        if(gl.getError()!==gl.NO_ERROR||pixels[2]<50)throw Error('Sky render failed');
        return pixels;
    }
    let peak=0;
    for(const time of [16+2/3,17.75,18.5]){
        nav.update(0,time);
        const a=sky(0),b=sky(1);
        for(let j=0;j<rows;j++)for(let i=1;i<w;i++){
            const k=4*(j*w+i);
            for(let c=k;c<k+3;c++)peak=Math.max(peak,Math.abs(a[c]-b[c-4]));
        }
    }
    nav.controls.dispose();
    r.dispose();
    r.forceContextLoss();
    return peak;
}
