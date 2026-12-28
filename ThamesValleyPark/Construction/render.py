"""Open the packed .blend, check the cut and render stills in one Cycles session.

Use --frames with positive film frames, or -1 through -6 for bookmarks.
"""
import sys,math,argparse
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from views import AERIALS,CUTS,PRESETS,at,shot
from wheels import BODY,HUBS,RADIUS

p=argparse.ArgumentParser()
p.add_argument('--file',type=Path,default=HERE.parent/'Thames_Valley_Park.blend')
p.add_argument('--winter',action='store_true')
p.add_argument('--width',type=int,default=1920)
p.add_argument('--samples',type=int,default=32)
p.add_argument('--frames',nargs='+',type=int)
p.add_argument('--title',choices=('landscape','portrait','wide'),help='Render the Building 1 title from bookmark 2')
p.add_argument('--dest',type=Path,default=HERE.parent/'Renders')
p.add_argument('--gate',type=int,choices=(1,2,3))
p.add_argument('--study',type=int)
p.add_argument('--motion',action='store_true')
p.add_argument('--quick',action='store_true')
p.add_argument('--skip',action='store_true')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if args.title:
    if args.frames or args.study or args.gate or args.motion or args.quick:
        p.error('--title is a dedicated still render')
    args.frames=[-2]
bpy.ops.wm.open_mainfile(filepath=str(args.file.resolve()),load_ui=False)
scene=bpy.context.scene
if args.winter:scene['Summer foliage']=0.
meta=[*bpy.data.sounds,*(im for im in bpy.data.images if im.source=='FILE')]
for f in meta:
    print(f.name,'packed',f.packed_file.size if f.packed_file else 0,flush=True)
    assert f.packed_file and f.filepath.startswith('//')
assert scene.render.fps==24 and scene.frame_end==1080 and scene.frame_start==1
assert len(scene.timeline_markers)==len(CUTS)
assert len(scene.sequence_editor.strips)==1
cars=sorted([ob for ob in scene.objects if ob.get('Driving')==BODY],key=lambda ob:ob.name)
assert len(cars)==2
for car in cars:
    assert sorted(o['Hub'] for o in car.children)==list(range(4))
    for wheel in car.children:
        assert (wheel.location-Vector(HUBS[wheel['Hub']])).length<.0001
        assert wheel.animation_data and wheel.data!=car.data
# Check the saved actions themselves, independent of the motion generator.
def hubs(car):
    return {w['Hub']:(w.matrix_world.copy(),w.rotation_euler.y*(1 if w.location.y>0 else -1))
            for w in car.children}
for f in (1,32,83,121,145,186,331,526,765,1080):
    scene.frame_set(f)
    before=[hubs(car) for car in cars]
    scene.frame_set(f+1)
    for car,prev in zip(cars,before):
        for k,(matrix,angle) in hubs(car).items():
            travel=(matrix.translation-prev[k][0].translation).length
            assert abs((angle-prev[k][1])*RADIUS-travel)<.002,(car.name,k,f)
            if f in (121,145):assert angle==prev[k][1]
scene.frame_set(1)
opening=[hubs(car) for car in cars]
scene.frame_set(1081)
for car,start in zip(cars,reversed(opening)):
    for k,(matrix,_) in hubs(car).items():
        assert np.allclose(matrix,start[k][0],atol=.0003)
scene.frame_set(1)
bookmarks=sorted([ob for ob in scene.objects if 'Bookmark' in ob],key=lambda o:o['Bookmark'])
assert len(bookmarks)==6
for ob,(_,_,(eye,aim,lens)) in zip(bookmarks,PRESETS):
    assert (ob.location-Vector(eye)).length<.001,ob.name
    assert (Vector(ob['Target'])-Vector(aim)).length<.001,ob.name
    assert abs(ob.data.lens-lens)<.001,ob.name
    direction=ob.rotation_euler.to_matrix()@Vector((0.,0.,-1.))
    assert direction.dot((Vector(aim)-ob.location).normalized())>.99999,ob.name
# The 6.03 m gateway face is a single, uninterrupted quad on each side.
casing=next(o for o in scene.objects if o.get('section')=='SG-1 / Black casing')
skin=[f for f in casing.data.polygons if casing.data.materials[f.material_index].name=='Monument panel']
assert len(skin)==6 and len([f for f in skin if f.area>9.9])==2
assert all(len(f.vertices)==4 for f in skin)
def entrance_points(section,i=1):
    origin=Vector(at(i,(0,0,0)))
    along=(Vector(at(i,(10,0,0)))-origin).normalized()
    inward=(Vector(at(i,(0,10,0)))-origin).normalized()
    mesh=next(o for o in scene.objects if o.get('pack')=='office'+str(i) and o.get('section')==section)
    points=[mesh.matrix_world@v.co-origin for v in mesh.data.vertices]
    return np.array([(v.dot(along),v.dot(inward),v.z) for v in points])
# The double-height top panes reach each roof without an intermediate rail.
for i,depth,eave,apex in [(1,4.05,16.78,18.09),(4,1.40,16.61,17.93),(5,5.90,18.90,19.31)]:
    x,y,z=entrance_points('Atrium / Glazed screen',i).T
    panes=z[np.isclose(y,depth,atol=.001)]
    assert abs(panes.max()-apex)<.002
    x,y,z=entrance_points('Atrium / Mullions and suspension rods',i).T
    # Find the two highest horizontal bars on the face of the curtain wall.
    edges=np.unique(z[np.isclose(y,depth-.028,rtol=0,atol=.0005)].round(4))
    below,sill=edges[-4:].reshape(2,2).mean(axis=1)
    assert abs(apex-sill-2*(sill-below))<.002
    assert np.any(np.isclose(panes,sill,atol=.001))
    assert not np.any((panes>sill+.001)&(panes<eave))
# Check the clear span and both pairs of rail ends in Building 1 coordinates.
xyz=entrance_points('Entrance / Raised lettering')
assert xyz[np.abs(xyz[:,0])<5.28,1].max()<3.11  # glass is at 4.05 m
for side in (-1,1):
    ends=xyz[np.isclose(xyz[:,0],side*5.304,atol=.001)]
    for level in (12.911,13.289):
        rail=ends[(np.abs(ends[:,2]-level)<.04)&np.isclose(np.abs(ends[:,1]-3.05),.052,atol=.001)]
        assert len(rail)==4 and np.allclose(rail.mean(axis=0),[side*5.304,3.05,level],atol=.001)
# The landing beneath the suspended canopy must be open. The circular
# revolving door sits within the recess with its front tangent at y=4.05 m.
for section in ('Atrium / Glazed screen','Atrium / Mullions and suspension rods',
                'Entrance / Doors and lobbies','Entrance / Pulls, decals and threshold'):
    x,y,z=entrance_points(section).T
    assert not np.any((np.abs(x)<2.84)&(y<4.01)&(z>.15)&(z<3.55)),section
x,y,z=entrance_points('Entrance / Doors and lobbies').T
rim=np.isclose(z,2.55,atol=.001)&np.isclose(np.hypot(x,y-5.77),1.72,atol=.001)
assert rim.sum()>=28 and abs(y[rim].min()-4.05)<.001
# A pair of matte panelled returns flanks each recessed entrance. Count the
# inward faces only, so the backs and edges of panels cannot inflate coverage.
silver=bpy.data.materials['Matte silver']
assert silver.roughness>.55
for i,depth,height,bays in [(1,4.05,15.41,2),(4,1.40,15.98,1),(5,5.90,15.98,3)]:
    axis=(Vector(at(i,(1,0,0)))-Vector(at(i,(0,0,0)))).normalized()
    areas=[]
    for letter,side in [('L',-1),('R',1)]:
        def reveal(part):
            name='02 Atrium reveal '+letter+' / '+part
            return next(o for o in scene.objects if o.get('pack')=='office'+str(i) and o.get('section')==name)
        wall=reveal('Upper floor and colonnade').data
        glass=reveal('Window glass').data
        area=sum(p.area for p in wall.polygons if wall.materials[p.material_index]==silver and p.normal.dot(axis)*side<-.999)
        assert .57<area/(depth*height)<.80,(i,letter,area)
        assert len(glass.polygons)==4*bays
        assert all(p.normal.dot(axis)*side<-.999 for p in glass.polygons)
        areas.append(area)
    assert abs(areas[0]-areas[1])<.002
grove=next(o for o in scene.objects if o.get('pack')=='filmGrove')
for k in range(len(CUTS)):
    for j in [0,20,60,109,119]:
        f=k*120+1+j
        scene.frame_set(f)
        ob=scene.camera
        assert grove.hide_render==grove.hide_viewport==(CUTS[k][2] not in AERIALS)
        eye,target,lens=shot(CUTS[k],j/120)
        assert (ob.location-Vector(eye)).length<.018,(f,ob.name,ob.location,eye)
        expected=(Vector(target)-Vector(eye)).normalized()
        direction=ob.rotation_euler.to_matrix()@Vector((0.,0.,-1.))
        assert expected.dot(direction)>.99999
        assert abs(ob.data.lens-lens)<.002,(f,ob.name,ob.data.lens,lens)
for i,name in enumerate(('Arrival','Departure')):
    ob=next(o for o in scene.objects if o.get('Drive')==name)
    for f,low,high in [(1,0,.001),(103,0,.001),(139,.46,1.4935),(164,1.465,1.5),(210,1.49,1.5),(291,0,.002),(1080,0,.001)]:
        scene.frame_set(f)
        assert low-1e-6<=ob.rotation_euler.x<=high,(f,name,ob.rotation_euler.x)
print(f'Checked {len(scene.objects)} objects. All bookmarks, camera positions, shots and packed files passed.',flush=True)
if args.frames:
    bookmarks.append(bpy.data.objects['Campus overview'])
    args.dest.mkdir(exist_ok=True,parents=True)
    scene.render.resolution_x=args.width;scene.render.resolution_y=round(args.width*9/16)
    scene.render.resolution_percentage=100
    if args.frames==[-1]:
        # Match the 4:3 field of view of the supplied entrance photograph.
        scene.render.resolution_y=round(args.width*3/4)
    scene.render.use_persistent_data=True
    scene.render.threads_mode='FIXED'
    scene.render.threads=4
    scene.cycles.samples=args.samples
    if args.title:
        # Keep the forecourt station and sight line fixed. Extend the
        # sensor vertically for tall screens to expose more sky and lawn.
        # The 48 mm gate gives extra room at the sides on a 32:9 display.
        ratio={'portrait':10/21,'landscape':3/2,'wide':11/4}[args.title]
        scene.render.resolution_y=round(args.width/ratio)
        camera=bookmarks[1].data
        camera.sensor_fit='HORIZONTAL'
        camera.sensor_width=48 if args.title=='wide' else 36
        camera.shift_y=-.18 if args.title=='portrait' else 0.
        scene.render.use_sequencer=False
        scene.render.use_motion_blur=False
        scene.cycles.use_adaptive_sampling=False
        scene.cycles.use_auto_tile=False
        scene.cycles.max_bounces=4
        scene.cycles.diffuse_bounces=1
        scene.cycles.glossy_bounces=2
        scene.cycles.transparent_max_bounces=38
        scene.cycles.use_denoising=True
        scene.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
        scene.cycles.denoising_quality='HIGH'
        scene.cycles.denoising_prefilter='ACCURATE'
    if args.motion:
        scene.render.use_motion_blur=True
        scene.render.motion_blur_shutter=.42
    if args.quick:
        scene.cycles.max_bounces=3
        scene.cycles.diffuse_bounces=1
        scene.cycles.adaptive_threshold=.087
        if not args.gate and not args.winter:
            scene.cycles.transparent_max_bounces=26
    first=min(scene.timeline_markers,key=lambda a:a.frame)
    opening=first.camera
    if args.study:
        from views import TEST
        eye,aim,lens=TEST[args.study]
        camera=first.camera.copy()
        camera.data=first.camera.data.copy()
        camera.animation_data_clear()
        camera.data.animation_data_clear()
        scene.collection.objects.link(camera)
        camera.location=eye
        camera.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        camera.data.lens=lens
        for marker in scene.timeline_markers:marker.camera=camera
        opening=camera
    if args.gate:
        for marker in scene.timeline_markers:
            marker.camera=bpy.data.objects[f'Gate test {args.gate}']
        opening=first.camera
    for f in args.frames:
        file=args.dest/('view%d.png'%(-f) if f<0 else 'take%04d.png'%f)
        if args.title=='portrait':file=args.dest/'view2-tall.png'
        if args.title=='wide':file=args.dest/'view2-wide.png'
        if args.skip and file.is_file() and file.stat().st_size>512:
            with file.open('rb') as image:
                header=image.read(24)
                image.seek(-8,2)
                if (image.read(4)==b'IEND' and int.from_bytes(header[16:20],'big')==args.width
                    and int.from_bytes(header[20:24],'big')==scene.render.resolution_y):continue
        # Render re-evaluates the camera markers when a frame is requested.
        first.camera=bookmarks[-f-1] if f<0 else opening
        scene.frame_set(1 if f<0 else f)
        if f<0:scene.camera=bookmarks[-f-1]
        scene.render.filepath=str(file.resolve())
        print('Render',scene.camera.name,file,flush=True)
        bpy.ops.render.render(write_still=True)
