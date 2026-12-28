// A long crack in the road tile used to remain visible after downsampling,
// appearing as a dark line every 5.7 metres. Measure the shade along both
// axes of the actual atlas loaded by the player, excluding its wrap padding.
async () => {
    const {tiles}=await import('./shaders.js');
    const {manifest}=await import('./scene.js');
    const {materials}=await manifest();
    const road=materials.find(([name])=>name==='Asphalt')[5];
    const cell=tiles.indexOf(road)-1;
    if(cell<0)throw Error('Missing road texture');
    const img=new Image();
    img.src=performance.getEntriesByType('resource').find(r=>r.name.includes('/assets/surfaces.webp')).name;
    await img.decode();
    const canvas=document.createElement('canvas'),n=124;
    canvas.width=canvas.height=n;
    const ctx=canvas.getContext('2d');
    ctx.imageSmoothingQuality='high';
    ctx.drawImage(img,cell%3*512+8,Math.floor(cell/3)*512+8,496,496,0,0,n,n);
    const pixels=ctx.getImageData(0,0,n,n).data;
    const rows=new Float64Array(n),columns=new Float64Array(n);
    let mean=0,squares=0;
    for(let y=0;y<n;y++)for(let x=0;x<n;x++){
        const shade=pixels[4*(y*n+x)];
        rows[y]+=shade/n;
        columns[x]+=shade/n;
        mean+=shade/(n*n);
        squares+=shade*shade/(n*n);
    }
    return {band:mean-Math.min(...rows,...columns),grain:Math.sqrt(squares-mean*mean)};
}
