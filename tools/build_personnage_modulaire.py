"""Génère le mannequin et ses costumes dans un autre fichier que le boulanger.
Blender -b --factory-startup --python-exit-code 1 -P tools/build_personnage_modulaire.py -- final
"""
import bpy, bmesh, json, sys, math
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi

project=Path(__file__).resolve().parents[1]
final=sys.argv[-1]=='final'
presets=json.loads(Path(__file__).with_name('personnages.json').read_text())
out=project/'assets/models/previews' if final else Path('/private/tmp')
bpy.ops.wm.open_mainfile(filepath=str(project/'assets/blender/boulanger_studio.blend'),load_ui=False)
sc=bpy.context.scene
source=bpy.data.collections["Boulanger • Valcorne"]
studio=bpy.data.collections["Studio"]
sc.collection.children.unlink(source)
views=bpy.data.collections.new("Angles • profil et dos")
sc.collection.children.link(views)
for name in ('Profil','Dos'):
    o=bpy.data.objects[name]
    studio.objects.unlink(o)
    views.objects.link(o)
extra=bpy.data.collections.new('Exemples • à la place des angles')
sc.collection.children.link(extra)
excluded=bpy.data.collections.new("Détails sans contour")
excluded.use_fake_user=True
bpy.context.view_layer.freestyle_settings.linesets[0].collection=excluded
for o in bpy.data.collections['Ombres'].objects:
    excluded.objects.link(o)
U=.0019
def xyz(p):
    x,d,y=p
    return Vector((x,-d,1005-y))*U
def color(code):
    return tuple(((v/255+0.055)/1.055)**2.4 for v in bytes.fromhex(code))
def collection(name,parent):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c
def new(name,data,c):
    o=bpy.data.objects.new(name,data)
    c.objects.link(o)
    return o
def geo(name,m,vs,fs):
    me=bpy.data.meshes.new(name)
    me.from_pydata([xyz(v) for v in vs],[],fs)
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    me.update()
    me.materials.append(m)
    return me
def plate(name,m,pts,depth=4,peak=None):
    n=len(pts)
    fs=[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)]+[list(range(n,2*n))]
    fs+=([[i,(i+1)%n,2*n] for i in range(n)] if peak else [list(range(n))])
    return geo(name,m,pts+[(x,y-depth,z) for x,y,z in pts]+([peak] if peak else []),fs)
def strand(name,m,path,radii,axis=(0,1,0),n=10):
    pts=list(map(Vector,path))
    vs=[]
    fs=[list(range(n))]
    v=Vector(axis)
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=tangent.cross(v).normalized()
        v=u.cross(tangent).normalized()
        r=radii[i] if isinstance(radii,list) else radii
        w,l=r if isinstance(r,tuple) else (r,r)
        for k in range(n):
            angle=2*pi*k/n
            vs.append(p+u*(sin(angle)*w)+v*(cos(angle)*l))
            if i:
                a=(i-1)*n+k
                b=(i-1)*n+(k+1)%n
                fs.append([a,b,b+n,a+n])
    fs.append(list(range(len(vs)-n,len(vs))))
    return geo(name,m,vs,fs)

def driver(target,prop,ctrl,key,expr='v',index=None):
    fc=target.driver_add(prop) if index is None else target.driver_add(prop,index)
    d=fc.driver
    var=d.variables.new()
    var.name="v"
    var.type="SINGLE_PROP"
    var.targets[0].id=ctrl
    var.targets[0].data_path='["'+key+'"]'
    d.expression=expr

def create(label,spec,parent,offset):
    group=collection(label,parent)
    sections={}
    def section(name):
        if name not in sections: sections[name]=collection(label+" • "+name,group)
        return sections[name]
    ctrl=new(label+" | RÉGLAGES",None,group)
    ctrl.empty_display_type='CIRCLE'
    ctrl.empty_display_size=.38
    limits={'tete':(.86,1.12),'largeur_visage':(.84,1.12),'corpulence':(.80,1.18),
        'taille':(.92,1.05),'nez':(.62,1.12),'sourcils':(-.35,.35),'sourire':(-1.,1.),
        'coiffure':(0,3),'tenue':(0,2)}
    for k,value in spec.items():
        if isinstance(value,str): continue
        ctrl[k]=value
        if k in limits:
            a,b=limits[k]
            desc={'tenue':'0 Chemise, 1 Costume, 2 Manteau','coiffure':'0 Court, 1 Mèche, 2 Chignon, 3 Plaqué'}.get(k,k)
            ctrl.id_properties_ui(k).update(min=a,max=b,description=desc,default=value)
    pivots={ctrl:Vector((0,0,0))}
    def pivot(name,p,par):
        o=new(label+" | "+name,None,group)
        o.empty_display_size=.035
        pivots[o]=xyz(p)
        o.location=pivots[o]-pivots[par]
        o.parent=par
        return o
    head=pivot('Tête',(0,0,417),ctrl)
    face=pivot('Visage',(0,0,417),head)
    body=pivot('Corps',(0,0,640),ctrl)
    nose=pivot('Nez',(0,132,325),face)
    for i in range(3):
        driver(head,'scale',ctrl,'tete',index=i)
        driver(nose,'scale',ctrl,'nez',index=i)
    driver(face,'scale',ctrl,'largeur_visage',index=0)
    driver(body,'scale',ctrl,'corpulence',index=0)
    driver(ctrl,'scale',ctrl,'taille',index=2)
    ctrl.location.x=offset*U
    mats={}
    def tint(key,fac=1):
        if (key,fac) not in mats:
            m=bpy.data.materials.new(label+' • '+key+('' if fac==1 else f' {fac:g}'))
            m.use_nodes=True
            col=tuple(min(1,v*fac) for v in color(spec.get(key,key)))+(1,)
            m.diffuse_color=col
            shader=m.node_tree.nodes.get('Principled BSDF')
            shader.inputs['Base Color'].default_value=col
            shader.inputs['Roughness'].default_value=.82
            shader.inputs['Specular IOR Level'].default_value=.03
            mats[key,fac]=m
        return mats[key,fac]
    def add(name,data,par,category,opt=None,hide='v==0',fine=False):
        o=new(label+' • '+name,data,section(category))
        o.parent=par
        o.location=-pivots[par]
        if opt:
            for prop in ['hide_render','hide_viewport']: driver(o,prop,ctrl,opt,hide)
        if fine: excluded.objects.link(o)
        return o
    def tube(name,key,pts,radii,par,cat,opt=None,hide='v==0',axis=(0,1,0),n=10):
        return add(name,strand(name,tint(key),pts,radii,axis,n),par,cat,opt,hide)
    def panel(name,key,pts,par,cat,opt=None,hide='v==0',depth=4,peak=None):
        return add(name,plate(name,tint(key),pts,depth,peak),par,cat,opt,hide)
    def change(me,key,fac=1):
        me.materials.clear()
        me.materials.append(tint(key,fac))
    # Les objets sources restent indépendants. Toutes les variantes ont leur propre palette.
    material_map={'Peau • pêche':('peau',1),'Pommettes':('peau',.94),'Nez':('peau',.92),
      'Terre de Sienne':('peau',.42),'Ocre rose':('peau',.68),'Châtain':('cheveux',1),
      'Chocolat':('cheveux',.57),'Miel':('cheveux',1.25),'Noisette':('iris',1),
      'Velours':('pantalon',1),'Revers':('pantalon',1.20),'Cuir':('cuir',1),
      'Lacets':('cuir',1.45),'Semelle':('cuir',.51),'Chemise de lin':('chemise',1),
      'Tablier de coton':('chemise',1.09),'Fil de lin':('chemise',.55),'Ourlets':('chemise',.77)}
    def painted(obj):
        me=obj.data.copy()
        for i,m in enumerate(list(me.materials)):
            base=m.name.split('.')[0]
            if base in material_map:
                k,mult=material_map[base]
                original=bpy.data.materials[base].diffuse_color[0]
                me.materials[i]=tint(k,round(mult*m.diffuse_color[0]/original,2))
        return me
    for obj in source.all_objects:
        n=obj.name.split('.')[0]
        src=obj.users_collection[0].name[:2]
        opt=None
        hide='v==0'
        par=body
        cat='Chemise'
        if src in ('01','07'):
            if n in ('Pli','Point sellier','Pli à la taille'): continue
            par=face
            cat='Visage'
            if n in ('Nez','Narine','Aile du nez'): par=nose
            if n=='Cou': par=ctrl
            if n in ('Moustache','Mèche de moustache'): opt='moustache'
            if n in ('Ride d’expression','Patte d’oie','Pli du sourire','Pli de la paupière'): opt='rides'
        elif src=='02':
            par=face
            cat='Cheveux'
            if n=='Poivre et sel': opt='tempes'
            elif n not in ('Chevelure','Nuque','Patte'):
                opt='coiffure'
                hide='v!=1'
        elif src=='03':
            if n not in ('Chemise','Col','Bord du col','Pied de col','Encolure'): continue
            if n=='Chemise':
                opt='tenue'
                hide='v!=0'
        elif src=='04':
            if n not in ('Manche','Manche retroussée','Bord du revers','Avant-bras gauche','Main gauche','Doigt gauche','Pouce'): continue
            if n in ('Manche','Manche retroussée','Bord du revers'):
                opt='tenue'
                hide='v!=0'
            else: cat='Bras et mains'
        elif src=='06':
            cat='Pantalon et chaussures'
        else: continue
        me=painted(obj)
        if n=='Chemise':
            for v in me.vertices:
                if v.co.z < U*(1005-620):
                    v.co.x*=.91
                    v.co.y*=.88
        if n=='Patte' and src=='02':
            for v in me.vertices:
                if v.co.z<U*750: v.co.z+=min(U*25,(U*750-v.co.z)*.45)
        if n in ('Col','Bord du col','Pied de col','Encolure'):
            opt='tenue'
            hide='v!=0'
        if n in ('Sourcil','Reflet du sourcil'):
            x=1 if sum(v.co.x for v in me.vertices)>0 else -1
            base_z=U*(1005-248)
            for v in me.vertices:
                v.co.z=base_z+(v.co.z-base_z)*.84
                v.co.x-=x*60*U
                v.co.z-=base_z
            eyebrow=add(n,me,par,cat,fine=src=='07')
            eyebrow.location+=Vector((x*60*U,0,base_z))
            driver(eyebrow,'rotation_euler',ctrl,'sourcils',str(-x)+'*v',1)
            continue
        if n=='Sourire':
            me=strand("Bouche",tint("65342B"),
                      [(x,135-.11*abs(x)-.27*max(0,abs(x)-28),380) for x in (-44,-36,-28,-14,0,14,28,36,44)],
                      [.9,1.9,2.1,2.2,2.2,2.2,2.1,1.9,.9],n=8)
        if n=='Lèvre inférieure':
            for v in me.vertices:
                v.co.x*=.77
                v.co.z+=5*U
        o=add(n,me,par,cat,opt,hide,src=='07')
        if n=='Sourire':
            o.shape_key_add(name="Repos")
            smile=o.shape_key_add(name="Expression")
            smile.slider_min=-1
            for v in smile.data:
                delta=U*(11*(v.co.x/(44*U))**2-3)
                v.co.z+=delta
                v.co.y-=.2*delta
            driver(smile,'value',ctrl,'sourire')
        if cat=='Bras et mains':
            right=add(n.replace("gauche","droit"),me,body,cat)
            right.scale.x=-1

    # Modules communs, pilotés depuis les propriétés de l'objet RÉGLAGES.
    def side(s,coords): return [(x*s,d,z) for x,d,z in coords]
    for s in (-1,1):
        path=[(s*(58+48*cos(a*pi/12)),158-12*cos(a*pi/12)*s*s,293+44*sin(a*pi/12)) for a in range(25)]
        tube('Monture','accessoire',path,4,face,'Lunettes','lunettes')
        tube('Branche','accessoire',side(s,[(105,145,287),(117,105,282),(134,36,279),(135,7,288)]),3,face,'Lunettes','lunettes',axis=(1,0,0))
        tube('Mèche ramassée','cheveux',side(s,[(45,73,125),(91,106,155),(117,79,186),(138,17,210),(121,-85,214)]),[34,33,26,20,8],face,'Cheveux','coiffure','v!=2')
        tube('Cheveux plaqués','cheveux',side(s,[(1,137,175),(30,124,145),(69,90,133),(104,57,141),(121,-18,169)]),[2,21,28,23,5],face,'Cheveux','coiffure','v!=3')
        tube('Pattes','cheveux',side(s,[(118,75,210),(134,42,247),(119,35,275)]),[15,16,5],face,'Cheveux','coiffure','v!=3')
        tube('Boucle d’oreille','F0BF65',side(s,[(137,25,346),(137,30,346),(137,37,346)]),[5,9,4],face,'Cheveux','coiffure','v!=2',(1,0,0))
    tube('Pont','accessoire',[(-13,168,287),(0,170,282),(13,168,287)],4,face,'Lunettes','lunettes')
    tube('Mèche courte','cheveux',[(81,85,154),(57,122,140),(20,131,144),(-38,126,153),(-90,108,178)],[14,20,23,20,2],face,'Cheveux','coiffure','v!=0')
    tube('Frange','cheveux',[(66,106,136),(31,141,139),(-30,148,164),(-93,123,195),(-125,77,222)],[13,27,32,21,1],face,'Cheveux','coiffure','v!=2')
    tube('Chignon','cheveux',[(0,-120,185),(0,-158,179),(0,-181,160),(0,-199,131),(0,-206,108),(0,-206,85)], [44,60,74,63,50,21],face,'Cheveux','coiffure','v!=2')
    tube('Élastique','accent',[(0,-131,181),(0,-146,176)],[51,58],face,'Cheveux','coiffure','v!=2',(1,0,0))
    tube('Tresse','cheveux',[(109,72,225),(124,64,277),(121,69,330),(131,57,382),(108,73,425),(96,106,463),(105,123,508),(96,130,536)], [17,22,25,22,22,21,15,2],face,'Cheveux','coiffure','v!=2')
    for j in range(4):
        x,d,z=[(130,58,367),(116,72,404),(98,87,438),(99,111,471)][j]
        tube('Brin de tresse','cheveux',[(x-10,d,z-18),(x+6,d+10,z),(x+10,d+4,z+20)], [10,17,7],face,'Cheveux','coiffure','v!=2')
    # Chemise simple, costume ou manteau.
    tube('Patte de boutonnage','chemise',[(-5,96,485),(-5,99,500),(-5,101,568),(-5,110,610),(-5,100,626)],[(6,3)]*5,body,'Chemise','tenue','v!=0')
    for z,d in [(500,101),(533,103),(568,104),(602,111)]:
        tube('Bouton','F6EAD7',[(-4,d-4,z),(-4,d+1,z),(-4,d+3,z)],[5,5,4],body,'Chemise','tenue','v!=0',(1,0,0))
    panel('Poche','chemise',[(37,96,511),(87,81,510),(87,79,558),(65,91,570),(37,96,559)],body,'Chemise','tenue','v!=0',7,(65,97,539))
    tube('Passepoil','pantalon',[(37,98,513),(66,93,513),(87,83,512)],1.8,body,'Chemise','tenue','v!=0')
    # Ceinture et boucle
    tube('Ceinture','cuir',[(0,3,618),(0,3,624),(0,3,644),(0,3,647)],[(123,107),(125,109),(125,109),(123,107)],body,'Pantalon et chaussures','tenue','v!=0',n=20)
    panel('Boucle','B29362',[(-23,116,622),(23,116,622),(23,116,644),(-23,116,644)],body,'Pantalon et chaussures','tenue','v!=0',depth=8)
    panel('Cuir de ceinture','cuir',[(-17,117,626),(17,117,626),(17,117,640),(-17,117,640)],body,'Pantalon et chaussures','tenue','v!=0')
    for k in [1,2]:
        end=720 if k==1 else 804
        bottom=143 if k==1 else 160
        cat='Costume' if k==1 else 'Manteau'
        def jacket(name,key,pts,radii,**kw):
            return tube(name,key,pts,radii,body,cat,'tenue',f'v!={k}',**kw)
        def flap(name,key,pts,depth=6,peak=None):
            return panel(name,key,pts,body,cat,'tenue',f'v!={k}',depth,peak)
        jacket('Veste','veste',[(0,0,431),(0,1,462),(0,3,511),(0,4,600),(0,3,650),(0,3,end-4),(0,3,end)],
               [(68,66),(134,87),(139,103),(126,106),(135,110),(bottom,119),(bottom-2,117)],n=16)
        flap('Plastron','chemise',[(-63,86,436),(63,86,436),(0,124,578)],12,(0,118,483))
        if k==1:
            jacket('Col chemise','chemise',[(0,0,410),(0,0,436),(0,0,446)],[(62,66),(74,81),(73,84)])
            for s in (-1,1):
                flap('Pointe de col','chemise',side(s,[(1,127,460),(49,94,426),(58,100,446),(34,126,480)]),7,(s*33,129,459))
        for s in (-1,1):
            jacket('Manche de veste','veste',side(s,[(93,0,487),(118,0,493),(145,5,522),(197,20,591),(209,22,604),(243,32,652),(246,32,657)]),[37,48,46,43,42,39,39])
            jacket('Poignet','chemise',side(s,[(245,32,655),(251,33,664)]),[36,36])
            flap('Revers','veste',side(s,[(64,94,434),(94,83,454),(75,96,470),(98,92,481),(0,133,586),(42,118,480)]),10,(61*s,129,493))
            flap('Rabat','veste',side(s,[(66,113,636),(117,79,628),(119,83,650),(68,116,661)]))
            jacket('Couture','accessoire',side(s,[(64,99,436),(44,122,480),(0,134,586)]),1.9)
        for z in range(594,end-30,44):
            jacket('Bouton','accessoire',[(2,112,z),(2,123,z)],[8,7],axis=(1,0,0))
        if k==1:
            flap('Cravate','accent',[(-12,126,477),(12,126,477),(23,132,540),(0,134,574),(-23,132,540)])
            flap('Nœud de cravate','accent',[(-20,127,461),(20,127,461),(12,131,483),(-12,131,483)],9,(0,136,471))
            flap('Pochette','accent',[(75,102,519),(87,101,506),(94,96,510),(101,93,504),(111,86,518)])
            jacket('Poche','veste',[(73,105,524),(95,97,524),(111,87,524)],5)
        else:
            jacket('Écharpe','accent',[(0,14,424),(0,14,434),(0,14,451),(0,14,473),(0,14,488)],[(73,86),(87,109),(94,127),(85,132),(66,124)],n=16)
            for z,d in [(450,143),(473,148)]:
                jacket('Liseré','E8B368',[(-76,86,z-12),(-53,d-25,z-5),(0,d,z),(53,d-25,z-5),(76,86,z-12)],2.3)
            jacket('Pan','accent',[(-38,125,474),(-16,136,504),(-29,138,566),(-35,144,596)],[(23,10),(24,10),(23,8),(23,7)])
            for z in (552,566,580):
                jacket('Rayure','E8B368',[(-49,147,z-2),(-33,152,z),(-9,148,z+2)],2.3)
    return group,ctrl

if __name__=="__main__":
    base,ctrl=create("Base",presets["Base"],sc.collection,0)
    for o in views.objects: o.instance_collection=base
    variants=[create(name,p,extra,670*i) for i,(name,p) in enumerate(presets.items()) if name!='Base']
    # Le fichier reste autonome. Le modèle d'origine est absent des scènes livrées.
    for obj in list(source.all_objects):
        if obj.name in excluded.objects: excluded.objects.unlink(obj)
    bpy.data.collections.remove(source)
    sc.render.resolution_x=2508
    sc.render.resolution_y=1224
    sc.render.resolution_percentage=100 if final else 60
    sc.cycles.samples=9 if final else 4
    bpy.context.preferences.filepaths.save_version=0
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
        elif area.type=='PROPERTIES':
            area.spaces.active.context='OBJECT'
    bpy.ops.object.select_all(action='DESELECT')
    ctrl.select_set(True)
    bpy.context.view_layer.objects.active=ctrl
    def show_examples(enabled):
        views.hide_viewport=views.hide_render=enabled
        extra.hide_viewport=extra.hide_render=not enabled
        sc.render.filepath=str(out/('personnages_variantes.png' if enabled else 'personnage_base.png'))
        bpy.context.view_layer.update()
    show_examples(False)
    def verify():
        objs=list(base.all_objects)
        for k in ('coiffure','tenue','lunettes','moustache','rides','tempes'):
            vals=[0,1,2,3] if k=='coiffure' else [0,1,2] if k=='tenue' else [False,True]
            state=[]
            for val in vals:
                ctrl[k]=val
                ctrl.update_tag()
                bpy.context.view_layer.update()
                state.append(tuple(o.name for o in objs if not o.hide_render))
            assert len(set(state))==len(vals),k
            ctrl[k]=presets['Base'][k]
        ctrl.update_tag()
        bpy.context.view_layer.update()
        for obj in bpy.data.objects:
            if obj.animation_data:
                assert all(d.driver.is_valid for d in obj.animation_data.drivers),obj.name
        assert abs(bpy.data.objects['Base | Corps'].scale.x-.94)<.001
        for group,c in [(base,ctrl)]+variants:
            print(group.name, sum(len(p.vertices)-2 for o in group.all_objects if o.type=='MESH' and not o.hide_render for p in o.data.polygons),'triangles',flush=True)
    verify()
    if final:
        note=bpy.data.texts.new("Valcorne — Mode d’emploi")
        note.write(Path(__file__).with_name('Personnage-modulaire.md').read_text())
        bpy.ops.wm.save_as_mainfile(filepath=str(project/'assets/blender/personnage_modulaire.blend'))
    for mode in [True,False]:
        show_examples(mode)
        bpy.ops.render.render(write_still=True)
