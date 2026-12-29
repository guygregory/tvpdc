// Geometry is decoded off the render thread. Three position deltas and an
// index stream are stored as byte planes to keep repeated elevations small.
function delta(buffer, start, n, width) {
    const bytes = new Uint8Array(buffer, start, width * n * 4);
    const out = new Int32Array(width * n);
    for (let k = 0; k < width; ++k) {
        const plane = 4 * n * k;
        let sum = 0;
        for (let j = 0; j < n; ++j) {
            const i = plane + j;
            const z = bytes[i] | bytes[i+n] << 8 | bytes[i+2*n] << 16 | bytes[i+3*n] << 24;
            sum += (z >>> 1) ^ -(z & 1);
            out[j * width + k] = sum;
        }
    }
    return out;
}

function unpack(buffer, offset, d, transfer) {
    if (d.rows !== undefined) {
        const {rows, width, data, unit, name} = d;
        const q = new Int32Array(buffer, offset + data, rows * width);
        const values = new Float32Array(rows * width);
        for (let j = 0; j < width; ++j) {
            let sum = 0;
            for (let i = 0; i < rows; ++i) {
                sum += q[rows*j + i];
                values[i * width+j] = sum / unit;
            }
        }
        transfer.push(values.buffer);
        return {values, rows, width, name, origin:d.origin, step:d.step};
    }

    const n = d.faces * 3, xyz = delta(buffer, offset+d.xyz, d.vertices, 3);
    const index = delta(buffer, offset+d.index, n, 1);
    const palette = new Uint8Array(buffer, offset+d.mat, d.faces);
    const exposure = d.ao === undefined ? null : new Uint8Array(buffer, offset+d.ao, n);
    const uv = d.uv === undefined ? null : new Uint8Array(buffer, offset+d.uv, 2*n);
    const position = new Float32Array(n * 3);
    const stamp = new Uint8Array(n * 4);
    for (let i = 0; i < n; ++i) {
        const a = index[i] * 3, b = i * 3;
        if (a < 0 || a >= xyz.length) throw new Error('Mesh index out of bounds');
        position[b] = xyz[a] / d.unit;
        position[b+1] = xyz[a+1] / d.unit;
        position[b+2] = xyz[a+2] / d.unit;
        stamp[i*4] = palette[(i/3)|0];
        stamp[i*4+1] = exposure ? exposure[i] : 255;
        if (uv) {
            stamp[i*4+2] = uv[i*2];
            stamp[i*4+3] = uv[i*2+1];
        }
    }
    // Store flat, quantised face normals. In particular the long strips of
    // glazing should keep their reflections at a shallow viewing angle.
    const face=new Int8Array(n*3);
    for(let i=0;i<n*3;i+=9){
        const ax=position[i+3]-position[i], ay=position[i+4]-position[i+1], az=position[i+5]-position[i+2];
        const bx=position[i+6]-position[i], by=position[i+7]-position[i+1], bz=position[i+8]-position[i+2];
        const x=ay*bz-az*by,y=az*bx-ax*bz,z=ax*by-ay*bx;
        const length=127/Math.sqrt(x*x+y*y+z*z+1e-23);
        for(let j=i;j<i+9;j+=3){
            face[j]=Math.round(x*length);
            face[j+1]=Math.round(y*length);
            face[j+2]=Math.round(z*length);
        }
    }
    transfer.push(position.buffer, stamp.buffer,face.buffer);
    return {name:d.name, tile:d.tile,coarse:d.coarse,sizes:d.sizes, position, stamp,face};
}

self.onmessage = async ({data: {name,buffer}}) => {
    try {
        const response = buffer ? new Response(buffer) : await fetch('./assets/' + name + '.bin' + self.location.search);
        if (!response.ok) throw new Error(name + ' not available');
        const stream = response.body.pipeThrough(new DecompressionStream('gzip'));
        const bytes = await new Response(stream).arrayBuffer();
        const size = new DataView(bytes).getUint32(0,true);
        const records = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 4, size)));
        const transfer = [];
        const parts = records.map(d => unpack(bytes, 4 + size, d, transfer));
        self.postMessage({name, parts}, transfer);
    } catch (err) {
        self.postMessage({name, error:String(err)});
    }
};
