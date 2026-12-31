"""Génération Blender de la distribution. Voir tools/Distribution.md."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path(__file__).parent/'distribution'))
import bpy
import build_personnage_modulaire as mod
from build_personnage_modulaire import sc,project,U,collection,new,studio,views,extra,excluded
from casting import cast
from models import unpack,detail

mode=sys.argv[-1]
final=mode=='final'
work=project/'assets/models' if final else Path('/private/tmp/valcorne-troupe')
preview=work/'previews'
models=work/'characters'
for d in (preview,models): d.mkdir(parents=True,exist_ok=True)
views.hide_render=views.hide_viewport=True
bpy.data.collections['Ombres'].hide_render=True
bpy.data.collections['Ombres'].hide_viewport=True
bpy.context.preferences.filepaths.save_version=0
paint=bpy.data.materials.new('Pigments • Valcorne')
paint.use_nodes=True
shader=paint.node_tree.nodes.get('Principled BSDF')
shader.inputs['Roughness'].default_value=.84
shader.inputs['Specular IOR Level'].default_value=.02
attr=paint.node_tree.nodes.new('ShaderNodeVertexColor')
attr.layer_name='Pigment'
paint.node_tree.links.new(attr.outputs['Color'],shader.inputs['Base Color'])
def assemble(k,cl):
    batches=[([],[],[],[]) for _ in range(2)]
    def receive(me,points,zone,colors,fine,mirror):
        vs,fs,cols,pieces=batches[int(fine)]
        start=len(vs)
        vs.extend(points)
        center=sum(p.x for p in points)/len(points)
        pieces.append((start,len(vs),zone,center))
        for poly in me.polygons:
            ids=[start+i for i in poly.vertices]
            fs.append(ids[::-1] if mirror else ids)
            cols.append(colors[poly.material_index])
    unpack(k,receive)
    detail(k,receive)
    result=[]
    for fine,(vs,fs,cols,pieces) in enumerate(batches):
        if not fs: continue
        me=bpy.data.meshes.new(k+('_traits' if fine else '_volumes'))
        me.from_pydata(vs,[],fs)
        me.update()
        me.materials.append(paint)
        rgba=me.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='CORNER')
        rgba.data.foreach_set('color',[v for face,c in zip(fs,cols) for _ in face for v in (*c,1.)])
        o=new(me.name,me,cl)
        if fine: excluded.objects.link(o)
        result.append((o,pieces))
    return result

def render_plate(ids,name):
    for k,(cl,root,objects) in actors.items():
        cl.hide_render=k not in ids
        if k in ids:
            root.location=((ids.index(k)%len(ids)-(len(ids)-1)*.5)*728*U,0,0)
    sc.camera.location=(0,-12,480*U)
    sc.camera.data.ortho_scale=len(ids)*728*U
    sc.render.resolution_x=len(ids)*(740 if final else 408)
    sc.render.resolution_y=1080 if final else 608
    sc.render.resolution_percentage=100
    sc.cycles.samples=6 if final else 3
    sc.render.filepath=str(preview/(name+'.png'))
    bpy.ops.render.render(write_still=True)

actors={}
for i,k in enumerate(cast):
    if mode=='test' and k not in ('archiviste','boulanger'): continue
    cl=collection(k,sc.collection)
    objects=assemble(k,cl)
    root=new('Repère '+k,None,cl)
    for o,_ in objects: o.parent=root
    actors[k]=(cl,root,objects)
    print(k,sum(len(p.vertices)-2 for o,_ in objects for p in o.data.polygons),flush=True)
seq=list(cast)
if mode in ('draft','final','look'):
    render_plate(seq[:4],'valcorne_1')
    render_plate(seq[4:8],'valcorne_2')
    render_plate(seq[8:11],'valcorne_3')
    render_plate(seq[11:14],'valcorne_4')

if mode in ('test','rig','final'):
    import rig
    for o in list(views.objects): bpy.data.objects.remove(o,do_unlink=True)
    for cl,root,objs in actors.values():
        cl.hide_render=False
        bpy.data.objects.remove(root,do_unlink=True)
    master=rig.skeleton()
    acts=rig.actions(master)
    sc.frame_set(1)
    for i,(k,(cl,root,objects)) in enumerate(actors.items()):
        arm=new('Rig_'+k,master.data,cl)
        rig.bind(arm,objects)
        rig.tracks(arm,acts)
        for obj in [arm]+[a for a,_ in objects]:
            obj.select_set(False)
        actors[k]=(cl,arm,objects)
    bpy.data.objects.remove(master,do_unlink=True)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    for k,(cl,arm,objects) in actors.items():
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active=arm
        arm.select_set(True)
        for ob,_ in objects: ob.select_set(True)
        print('GLB',k,flush=True)
        bpy.ops.export_scene.gltf(filepath=str(models/(k+'.glb')),export_format='GLB',use_selection=True,
            export_animations=True,export_skins=True,export_animation_mode='NLA_TRACKS',
            export_frame_range=False,export_force_sampling=True,export_anim_slide_to_zero=True,
            export_yup=True,export_extras=False,export_cameras=False,export_lights=False)
    for i,(k,(cl,arm,objects)) in enumerate(actors.items()):
        arm.location=((i%5-2)*1.48,0,(2-i//5)*2.1)
    sc.camera.location=(0,-12,3.04)
    sc.camera.data.ortho_scale=7.65
    sc.render.resolution_x=3000
    sc.render.resolution_y=2490
    sc.render.resolution_percentage=100
    sc.cycles.samples=6
    sc.render.filepath='//../models/previews/distribution.png'
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='VERTEX'
    sc.frame_set(1)
    sc.timeline_markers.new('Fin',frame=140)
    if (project/'tools/Distribution.md').exists():
        txt=bpy.data.texts.new('Distribution • Guide')
        txt.write((project/'tools/Distribution.md').read_text())
    bpy.ops.wm.save_as_mainfile(filepath=str((project/'assets/blender' if final else work)/'distribution.blend'))

