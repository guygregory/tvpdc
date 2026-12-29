// The regular site fetches relative URLs. The optional single-file build
// defines this flag at compile time and packages the very same resources.
export const packaged=typeof TVPDC_SINGLE_FILE!=='undefined' && TVPDC_SINGLE_FILE;
const files=packaged?JSON.parse(document.getElementById('viewerFiles').textContent):null;

function entry(path){
    const key=path.replace(/^\.\//,'').split('?')[0];
    const file=files[key];
    if(!file)throw Error('Missing local asset '+key);
    return file;
}

export function unpack(path){
    const file=entry(path);
    const binary=atob(file.data);
    const bytes=new Uint8Array(binary.length);
    for(let i=0;i<bytes.length;i++)bytes[i]=binary.charCodeAt(i);
    delete file.data;
    return bytes.buffer;
}

export function asset(path){
    if(!packaged)return path;
    const file=entry(path);
    if(!file.url){
        file.url=URL.createObjectURL(new Blob([unpack(path)],{type:file.type}));
    }
    return file.url;
}

if(packaged){
    document.getElementById('viewerFiles').remove();
    for(const element of document.querySelectorAll('[data-asset]')){
        element[element.tagName==='IMG'?'src':'href']=asset(element.dataset.asset);
    }
}
