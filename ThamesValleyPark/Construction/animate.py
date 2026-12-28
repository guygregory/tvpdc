"""Create the editable, loopable 45 s camera cut, synchronized with Synergy in Motion.

The camera path has one set of source coordinates for the timeline and for
the browser. Native actions are sampled sparsely for ease of re-timing.
"""
from math import sin,cos,pi,tau
from pathlib import Path
import bpy
from mathutils import Vector,Euler
import numpy as np
import views
from campus_info import READ_ME
from wheels import BODY,WHEEL,HUBS,rolling_path
ROOT=Path(__file__).resolve().parent
FPS=24
END=45*FPS
LAKE=-5.02

def yoke(ob,path,frame):
    ob.keyframe_insert(data_path=path,frame=frame)
def linear(ob):
    act=ob.animation_data.action
    # Blender 4.5 can bind camera and lens in two slots on a single action.
    curves=(f for layer in act.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves) if hasattr(act,'slots') else act.fcurves
    for f in curves:
        for point in f.keyframe_points:point.interpolation='LINEAR'
    act.name=ob.name+' · 45 s'
def aerial_screen(scene):
    # The extra crowns belong to the two aerial cameras. Leave them out
    # of the bookmarks, street-level views and the rest of the edit.
    for ob in scene.objects:
        if ob.get('pack')!='filmGrove':continue
        for start,_,title,*_ in views.CUTS:
            ob.hide_render=ob.hide_viewport=title not in views.AERIALS
            for prop in ('hide_render','hide_viewport'):
                yoke(ob,prop,1+start*FPS)

def make_film(scene,cam):
    aerial_screen(scene)
    for k,(name,desc,view) in enumerate(views.PRESETS):
        ob=cam('View %d · %s'%(k+1,name),*view)
        ob['Caption']=desc
        ob['Bookmark']=k
        if k==1:ob.data.sensor_fit='HORIZONTAL'
        ob.data.display_size=1.1
    cam('Campus overview',*views.OVERVIEW)
    for k,cut in enumerate(views.CUTS):
        start,stop,title,*_=cut
        ob=cam('%02d  /  '%(k+1)+title,*views.shot(cut,0),col='00 | Views and light / Cinematic')
        ob.data.display_size=.677
        ob['Start second']=start
        ob['Duration']=stop-start
        m=scene.timeline_markers.new(title,frame=1+round(start*FPS))
        m.camera=ob
        for f in range(0,round((stop-start)*FPS)+1,4):
            at,aim,lens=views.shot(cut,f/(FPS*(stop-start)))
            frame=1+start*FPS+f
            ob.location=at
            q=(Vector(aim)-Vector(at)).to_track_quat('-Z','Y')
            ob.rotation_euler=q.to_euler('XYZ',ob.rotation_euler)
            ob.data.lens=lens
            yoke(ob,'location',frame)
            yoke(ob,'rotation_euler',frame)
            yoke(ob.data,'lens',frame)
        linear(ob)
        linear(ob.data)
        if k==0:scene.camera=ob
    for k,index in enumerate((132,131,134),1):
        ob=cam('Gate test %d'%k,*views.TEST[index],col='00 | Views and light / Gate study')
        ob.data.display_size=.47
    soundtrack(scene)

def soundtrack(scene):
    scene['Edit']='Synergy in Motion | 24 fps | 1–1080'
    ed=scene.sequence_editor_create()
    strips=ed.strips if hasattr(ed,'strips') else ed.sequences
    wav=str(ROOT.parent/'Assets'/'Audio'/'Synergy-in-Motion.wav')
    strip=strips.new_sound('Synergy in Motion',wav,1,1)
    strip.volume=.802
    strip.show_waveform=True
    scene.render.use_sequencer=True
    scene.render.ffmpeg.audio_codec='AAC'
    scene.render.ffmpeg.audio_bitrate=256
    scene.render.ffmpeg.audio_mixrate=48000
    scene.sync_mode='AUDIO_SYNC'
    assert strip.frame_duration==END,(strip.frame_duration,END)

def barriers(scene,poses):
    import json
    from mathutils import Matrix
    specs=json.loads((ROOT/'.work'/'site'/'barriers.json').read_text())
    for i,spec in enumerate(specs):
        def find(part):
            return next(o for o in scene.objects if o.get('pack')=='gate' and
                        o.get('section')==spec['name']+' / '+part)
        ob=find('Lifting arm')
        ob['Drive']=spec['name']
        pivot=Vector(spec['pivot'])
        yaw=spec['heading']
        offset=Matrix.Rotation(-yaw,4,'Z')@Matrix.Translation(ob.location-pivot)
        ob.data.transform(offset)
        ob.location=pivot
        ob.rotation_euler=(0,0,yaw)
        lamp=find('Indicator')
        lamp['Indicator']=spec['name']
        led=lamp.data.materials[0].copy()
        led.name='Gate LED · '+spec['name']
        lamp.data.materials[0]=led
        shader=next(n for n in led.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        last=None
        for f in range(0,END+1,2):
            idx=f/END*900
            a=int(idx);b=a+1
            opened=max((1.-idx+a)*poses[a+j,i+8]+(idx-a)*poses[min(b+j,1800),i+8] for j in (0,900))
            ob.rotation_euler.x=spec['angle']*opened
            yoke(ob,'rotation_euler',1+f)
            green=opened>.991
            if last!=green or f==END:
                for slot in ['Base Color','Emission Color']:
                    io=shader.inputs[slot]
                    if last is not None:yoke(io,'default_value',max(1,f))
                    io.default_value=(.016,.87,.173,1.) if green else (.98,.017,.029,1.)
                    yoke(io,'default_value',1+f)
                last=green
        linear(ob)
        linear(led.node_tree)

def motorists(add,lib,poses):
    # Keep the body and each hub as editable objects with subframe keys.
    # The right hub faces outwards, so its local Y rotation has the other sign.
    for j in (0,1):
        name='Campus Drive · '+('A' if j==0 else 'B')
        path='14 | Cars / On the road'
        vehicle=add(name,lib[BODY].data,path)
        vehicle['Driving']=BODY
        wheels=[]
        for k,hub in enumerate(HUBS):
            label=('Rear' if k<2 else 'Front')+(' right' if k%2==0 else ' left')
            wheel=add(name+' · '+label,lib[WHEEL].data,path)
            wheel['Hub']=k
            wheel.parent=vehicle
            wheel.location=hub
            wheels.append(wheel)
        half=(len(poses)-1)//2
        for i,p in enumerate(poses[j*half:(j+1)*half+1]):
            frame=1+END*i/half
            vehicle.location=p[:3]
            vehicle.rotation_euler=p[3:6]
            yoke(vehicle,'location',frame)
            yoke(vehicle,'rotation_euler',frame)
            for k,wheel in enumerate(wheels):
                steer=p[12+k] if k>=2 else 0.
                right=k%2==0
                wheel.rotation_euler=(0.,-p[10+k] if right else p[10+k],steer+(pi if right else 0.))
                yoke(wheel,'rotation_euler',frame)
        for ob in [vehicle,*wheels]:linear(ob)

def motion(scene,add,lib):
    if BODY in lib:
        poses=rolling_path(np.load(ROOT/'.work'/'site'/'gate-film.npy'))
        assert len(poses)==1801
        barriers(scene,poses)
        motorists(add,lib,poses)
    for ob in list(scene.objects):
        section=ob.get('section','')
        if not section.startswith('Fountain / ') or 'Aerator' in section:continue
        # Rotation centred on the actual aerator, so droplets remain attached.
        origin=Vector((-38.,81.,LAKE))
        offset=ob.location-origin
        for v in ob.data.vertices:v.co+=offset
        ob.location=origin
        ob['Fountain']=True
        k=int(section[-1]) if section[-1].isdigit() else 0
        turns=(8,-7,6,-4)[k] if k else -3 if 'Ripples' in section else 0
        for f in range(0,END+1,3):
            angle=f/END*tau
            ob.rotation_euler.z=angle*turns
            yoke(ob,'rotation_euler',f+1)
            if 'Ripples' in section:
                ob.scale=(1.+.057*sin(angle*28),)*2+(1.,)
            else:
                s=sin((18+4*k)*angle)*.035+.019*sin(37*angle+2*k)
                ob.scale=(1.-s*.27,1.-s*.27,1.+s)
            yoke(ob,'scale',f+1)
        linear(ob)
    for name in ['Pond','Thames']:
        mat=bpy.data.materials.get(name)
        if not mat:continue
        # Independent, periodic, fourth dimensions on the two ripple scales.
        for j,node in enumerate([n for n in mat.node_tree.nodes if n.label=='Cross ripples']):
            slot=node.inputs['W']
            for f in range(0,END+1,6):
                phase=tau*f/END
                slot.default_value=j+.2+.674*sin((3+5*j)*phase)+.327*cos((7+4*j)*phase)
                yoke(slot,'default_value',f+1)
        linear(mat.node_tree)

def presentation(scene):
    scene.frame_set(1)
    for ob in list(scene.objects):ob.select_set(False)
    bpy.context.view_layer.objects.active=None
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active
            space.clip_start=.115
            space.clip_end=14000
            space.overlay.show_overlays=False
            region=space.region_3d
            region.view_distance=245
            region.view_location=(4,14,4)
            region.view_rotation=scene.camera.rotation_euler.to_quaternion()
            if screen.name in ('Layout','Animation','Rendering','Modeling'):
                region.view_perspective='CAMERA'
                region.view_camera_zoom=6.
            space.shading.color_type='MATERIAL'
            space.shading.light='STUDIO'
            space.shading.show_cavity=True
            space.shading.cavity_type='WORLD'
            space.shading.show_specular_highlight=True
            space.shading.show_object_outline=False
            space.shading.background_type='VIEWPORT'
            space.shading.background_color=(.29,.41,.58)
    # Collection order in the Outliner follows the site plan.
    for col in sorted(list(scene.collection.children),key=lambda c:c.name):
        scene.collection.children.unlink(col)
        scene.collection.children.link(col)
    text=bpy.data.texts.new('Start here · Thames Valley Park')
    text.write(READ_ME)
    for area in (a for s in bpy.data.screens for a in s.areas if a.type=='TEXT_EDITOR'):
        area.spaces.active.text=text
