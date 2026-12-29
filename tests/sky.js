// Compare the same sky rays with the GPU's 2x2 derivative groups shifted
// by one pixel. At the longitude seam an implicit mip selection used to
// replace a pair of columns with the average colour of the sky atlas.
async () => {
    const {Scene,WebGLRenderer}=await import('./vendor/engine.js');
    const {Navigation}=await import('./navigation.js');
    const {World,download}=await import('./world.js');
    const {Lighting,loadMaps}=await import('./lighting.js');
    const {atmosphere}=await import('./weather.js');
    const {manifest}=await import('./scene.js');
    const noop=()=>{};
    const [plan,maps,district]=await Promise.all([manifest(),loadMaps(noop),download('reading',noop)]);
    const r=new WebGLRenderer({antialias:true}),gl=r.getContext(),scene=new Scene();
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

    // Isolate the skyline over the lake. On multisampled displays a
    // neighbour in the texture atlas used to draw long lines in the sky.
    const landscape=new World([[district.find(d=>d.name==='horizon'),
        {name:'lamps',rows:0,values:[]}]],plan,light,1);
    scene.remove(light.sky);
    scene.add(landscape.root);
    r.setClearColor(0xff00ff);
    r.setScissorTest(false);
    const width=1470,height=930,strip=140;
    nav.resize(width,height);
    const eye=plan.study.views[0][2][0],a=142*Math.PI/180;
    nav.place([eye,[eye[0]+1000*Math.sin(a),eye[1]+1000*Math.cos(a),eye[2]],29.5]);
    nav.camera.setViewOffset(width,height,0,height/2-40,width,strip);
    r.setSize(width,strip,false);
    r.render(scene,nav.camera);
    const pixels=new Uint8Array(width*strip*4);
    gl.readPixels(0,0,width,strip,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    let gaps=0,coverage=0;
    for(let x=0;x<width;x++){
        let visible=false,blank=0;
        for(let y=strip-1;y>=0;y--){
            if(pixels[(width*y+x)*4+1]>0){
                visible=true;
                gaps+=blank;
                blank=0;
            }else if(visible)blank++;
        }
        if(visible)coverage++;
    }
    if(coverage<width*.99 || gaps>width*.03)throw Error('Skyline columns '+coverage+', internal gaps '+gaps);
    nav.controls.dispose();
    r.dispose();
    r.forceContextLoss();
    return peak;
}
