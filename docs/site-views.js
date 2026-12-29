// The first nine match study_views.py. All layouts share these positions.
// The original visit remains available from the existing campus.
export const studyViews=[
    ['campus','Overview'],['frontage','Frontage'],['corner','Corner'],
    ['lobby','Entrance'],['cooling','Cooling'],['power','Power'],
    ['generators','Generators'],['site','Site plan'],['approach','Approach']
];
export const originalViews=[
    ['wide','Campus'],['fountain','Lake'],['building-2','Building 2'],
    ['building-3','Building 3'],['building-4','Building 4'],['building-5','Building 5']
];
export const findView=(list,id)=>list.findIndex(entry=>entry[0]===id);
export const studySlides=['campus','frontage','corner','cooling','generators','approach'];
export function stillPath(id,layout,facade,thumb=false){
    const old=findView(originalViews,id);
    if(old>=0){
        if(thumb)return old<2?'thumb-'+['campus','fountain'][old]+'.webp':'thumb'+(old+1)+'.webp';
        return old<2?'film/'+[2,6][old]+'.webp':'view'+(old+1)+'.webp';
    }
    const i=findView(studyViews,id);
    const style=layout.startsWith('kv')?layout+'-'+facade:layout;
    if(thumb)return 'study/thumb-'+style+'-'+i+'.webp';
    if(i===0&&style==='kv33-fins')return 'overview.webp';
    return 'study/'+style+'-'+i+'.webp';
}
