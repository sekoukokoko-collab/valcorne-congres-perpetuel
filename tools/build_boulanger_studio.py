"""Blender -b --factory-startup -P tools/build_boulanger_studio.py -- [draft|final]
Modèle indépendant et planche orthographique du boulanger de Valcorne.
Repère de dessin en unités de la planche frontale, profondeur vers le spectateur.
"""
from pathlib import Path
import math, sys, random
import bpy, bmesh
from math import cos, sin, pi
from mathutils import Vector, Matrix

base = Path(__file__).resolve().parents[1]
out = base/'assets/models/previews/boulanger'
out.mkdir(parents=True, exist_ok=True)
final = sys.argv[-1]=='final'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
random.seed(81)
unit = .0019
def pos(p):
    x,d,v=p
    return Vector((x,-d,1005-v))*unit
def collection(name,parent):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c
actor=collection("Boulanger • Valcorne",sc.collection)
studio=collection("Studio",sc.collection)
part=collection("01 • Portrait",actor)
def rgb(code):
    return tuple(((v/255+0.055)/1.055)**2.4 for v in bytes.fromhex(code))
def mat(name,code,gloss=.02):
    color=rgb(code)
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    if not m.use_nodes: m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=.85 if gloss<.1 else .36
    p.inputs['Specular IOR Level'].default_value=gloss
    return m
skin=mat("Peau • pêche","F6BE90")
blush=mat("Pommettes","F8AD83")
nose=mat("Nez","F5A27C")
tan=mat("Ocre rose","DC906A")
lid=mat("Terre de Sienne","AD5942")
mouth=mat("Sourire","642F24")
ink=mat("Cils","361E19")
hair=mat("Châtain","79492F")
hair2=mat("Miel","8D5938")
hshadow=mat("Chocolat","543221")
hazel=mat("Noisette","6F3C20")
grey=mat("Tempes","A4836C")
white=mat("Ivoire","FFF7E9")
black=mat("Pupille","261817",.01)
shine=mat("Étincelle","FFFFFF")
shine.node_tree.nodes.get("Principled BSDF").inputs["Emission Color"].default_value=(1,1,1,1)
shine.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value=1
linen=mat("Chemise de lin","EFDBB7")
cream=mat("Tablier de coton","FFEFD2")
seam=mat("Fil de lin","B59571")
ochre=mat("Ourlets","D6BB90")
pants=mat("Velours","76553D")
cuff=mat("Revers","89674B")
boot=mat("Cuir","70432C",.08)
sole=mat("Semelle","41281E")
lace=mat("Lacets","A06B43")
cup=mat("Grès émaillé","FFF2D7",.25)
coffee=mat("Café","492316",.32)
metal=mat("Laiton","DBA453",.25)

def make(name,vs,fs,m,tri=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata([pos(v) for v in vs],[],fs)
    bm=bmesh.new()
    bm.from_mesh(data)
    if tri:
        bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    data.update()
    obj=bpy.data.objects.new(name,data)
    data.materials.append(m)
    part.objects.link(obj)
    return obj

def loft(name,m,rows,tri=False,closed=True,cap=True):
    n=len(rows[0])
    fs=[]
    for j in range(len(rows)-1):
        for i in range(n if closed else n-1):
            a=j*n+i
            b=j*n+(i+1)%n
            fs.append([a,b,b+n,a+n])
    if closed and cap:
        fs.extend([list(range(n)),list(range(n*(len(rows)-1),n*len(rows)))])
    return make(name,sum(rows,[]),fs,m,tri)
def power(x,q):
    return math.copysign(abs(x)**q,x)
def ring(z,x,d,w,l,n,q=1,tilt=0,phase=0):
    return [(x+w*power(sin(a),q),d+l*power(cos(a),q),z+tilt*sin(a))
            for a in [(i+phase)*2*pi/n for i in range(n)]]
def stack(name,m,levels,n=12,q=1,tri=False):
    return loft(name,m,[ring(*r[:5],n,q,*r[5:]) for r in levels],tri)
def ball(name,m,x,d,z,rx,ry,rz,n=12):
    rows=[]
    for t in [-1.42,-.97,-.5,0,.5,.97,1.42]:
        rows.append(ring(z+rz*sin(t),x,d,rx*cos(t),ry*cos(t),n))
    return loft(name,m,rows)
def tube(name,m,path,radii,n=8,axis=(0,1,0),q=1,tri=False):
    pts=list(map(Vector,path))
    rows=[]
    prev=Vector(axis)
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=tangent.cross(prev).normalized()
        v=u.cross(tangent).normalized()
        prev=v
        r=radii[i] if isinstance(radii,list) else radii
        w,l=r if isinstance(r,tuple) else (r,r)
        rows.append([p+u*(power(sin(a*2*pi/n),q)*w)+v*(power(cos(a*2*pi/n),q)*l) for a in range(n)])
    return loft(name,m,rows,tri)
def panel(name,m,points,thick=2,peak=None,normal=(0,1,0)):
    pts=list(map(Vector,points))
    n=len(pts)
    back=[p-Vector(normal)*thick for p in pts]
    faces=[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)]
    faces.append(list(range(n,2*n)))
    if peak:
        faces.extend([[i,(i+1)%n,2*n] for i in range(n)])
    else: faces.append(list(range(n)))
    return make(name,pts+back+([peak] if peak else []),faces,m)
def line(name,m,pts,r=1.5):
    return tube(name,m,pts,r,6)
def both(seq,s):
    return [(s*x,y,z) for x,y,z in seq]
# Menton, joues, creux des yeux, front. L'arrière du crâne rejoint la nuque.
face=[
(119,62,69,2,-68),(157,104,108,5,-100),(206,119,134,8,-118),
(249,125,138,6,-126),(281,125,135,2,-128),(308,124,134,0,-118),
(332,122,140,1,-107),(360,115,137,6,-92),(388,102,132,14,-63),
(410,73,129,31,-24),(429,32,115,65,21),(432,23,105,73,42)]
rat=[0,.265,.53,.76,.918,1.]
dep=[1,.98,.90,.745,.50,0]
def surf(x,z):
    for a,b in zip(face,face[1:]):
        if z<=b[0]: break
    f=(z-a[0])/(b[0]-a[0])
    _,w,d,side,_=[i+(j-i)*f for i,j in zip(a,b)]
    k=min(1,abs(x)/w)
    for i in range(5):
        if k<=rat[i+1]: break
    t=(k-rat[i])/(rat[i+1]-rat[i])
    return side+(d-side)*(dep[i]*(1-t)+dep[i+1]*t)
rows=[]
for z,w,d,side,back in face:
    arc=[(w*x,side+(d-side)*f,z) for x,f in zip(rat,dep)]
    rows.append(arc+[(w*cos(i*pi/8),side+(back-side)*sin(i*pi/8),z) for i in range(1,8)]+both(arc[:0:-1],-1))
loft("Visage",skin,rows)
def mask(name,m,s,coords,off=1,h=0):
    pts=[(x*s,surf(x,z)+off,z) for x,z in coords]
    x=sum(x for x,z in coords)/len(coords)
    z=sum(z for x,z in coords)/len(coords)
    return panel(name,m,pts,off+2,(s*x,surf(x,z)+off+h,z))
stack("Cou",skin,[(355,0,0,66,63),(421,0,0,60,55),(471,0,0,54,54),(504,0,0,59,52)])
for s in (-1,1):
    ear=[(109,16,289),(134,22,272),(146,19,277),(157,14,289),(159,10,313),(145,11,342),(124,21,356),(107,22,351)]
    ball("Oreille",skin,130*s,3,313,28,25,42,10)
    panel("Conque",skin,both(ear,s),9,(132*s,36,310))
    panel("Creux de l’oreille",tan,both([(156,15,295),(156,-7,288),(155,-15,302),(156,-9,322),(152,9,332),(159,2,315)],s),9,(161*s,0,305),(s,0,0))
    panel("Pavillon",tan,both([(119,34,304),(135,35,288),(146,31,297),(143,30,315),(128,34,338),(125,34,322)],s),10,(134*s,38,309))
    line("Hélix",blush,both([(135,38,332),(145,34,314),(148,30,295),(137,36,286),(123,38,299)],s),[1,3,4,4,1])
    mask("Joue",blush,s,[(42,333),(74,318),(90,318),(102,329),(97,343),(75,352),(60,351)],.8,2.1)
    mask("Pli de la paupière",tan,s,[(36,311),(57,317),(81,310),(65,321),(55,322)],1.8)
    for k in (0,1):
        mask("Patte d’oie",tan,s,[(87,299+k*2),(100,291+15*k),(94,297+8*k)],2)
    mask("Arcade",tan,s,[(29,254),(77,249),(86,269),(50,266),(32,277),(20,287)],.6)
    mask("Sourcil",hshadow,s,[(26,250),(32,234),(54,233),(78,238),(92,255),(98,267),(95,269),(75,260),(52,255),(29,255)],5,8)
    mask("Reflet du sourcil",hair,s,[(31,249),(35,239),(56,237),(74,242),(85,252),(60,246)],10,4)
    mask("Paupière",lid,s,[(34,279),(40,270),(54,267),(68,270),(50,270),(41,273)],3)
    eye=[(34,292),(40,284),(51,279),(63,280),(74,286),(81,296),(77,303),(67,307),(46,307),(36,304)]
    mask("Blanc de l’œil",white,s,eye,2.1,2.5)
    # Iris légèrement bombé, tronqué par les paupières.
    def iris(name,m,cx,z,r,off,zmin,zmax):
        coords=[(cx+r*cos(i*pi/10),min(zmax,max(zmin,z+r*sin(i*pi/10)))) for i in range(20)]
        mask(name,m,s,coords,off,1.5)
    iris("Iris brun",hazel,54,292,14,5,279,306)
    iris("Pupille",black,54,288,11,7,279,300)
    ball("Éclat",shine,s*54+5,surf(s*54+5,287)+10,287,3.2,2,3.2,10)
    path=[(33,291),(39,282),(48,278),(58,277),(69,280),(79,288),(82,296),(81,300)]
    line("Cils",ink,[(s*x,surf(x,z)+8,z) for x,z in path],[.6,2.8,4,4.4,4,3.6,2,.4])
    line("Pli du sourire",tan,[(s*x,surf(x,z)+3,z) for x,z in [(64,344),(77,350),(85,359)]],[.5,2,.4])
for z,w in [(201,35),(216,54)]:
    path=[(x,surf(x,z)+2,z+b) for x,b in [(-w,1),(-w*.54,-1),(0,1.5),(w*.66,-1),(w,1)]]
    line("Ride d’expression",tan,path,[.2,1.4,1.7,1.2,.2])
line("Sourire",mouth,[(x,surf(x,z)+5,z) for x,z in [(-70,371),(-52,378),(-22,382),(0,383),(22,382),(52,378),(70,371)]],[1,2.5,3,3,3,2.5,1])
mask("Lèvre inférieure",tan,1,[(-24,393),(-17,390),(19,390),(24,393),(15,398),(-16,398)],2)
for s in (-1,1):
    tube("Moustache",hshadow,both([(-3,144,361),(12,149,359),(29,147,360),(45,140,364),(62,134,368),(72,130,366),(82,128,356)],s),
         [(12,13),(20,19),(21,19),(17,18),(11,12),(7,8),(.6,.6)],9,tri=True)
    for k in range(2):
        line("Mèche de moustache",hair,both([(10+15*k,166-2*k,352),(24+17*k,166-5*k,361),(35+18*k,161-8*k,368),(47+14*k,154-9*k,370)],s),[.3,2.4,2,.2])
stack("Nez",nose,[(276,0,127,11,8),(290,0,130,15,12),(310,0,141,21,17),(329,0,149,31,22),(339,0,150,29,20),(348,0,149,19,14),(351,0,146,11,8)],10,.8)
for s in (-1,1):
    ball("Aile du nez",nose,24*s,144,334,10,11,11,8)
    line("Narine",lid,both([(17,160,346),(24,157,342),(30,155,341)],s),[.3,2,.3])

# Chevelure. Implantation irrégulière et mèches en saillie sur tout le tour.
part=collection("02 • Coiffure",actor)
hairrows=[]
for z,x,d,w,l,amp in [(80,-13,-13,4,5,0),(101,-10,-14,75,84,7),(131,-3,-9,114,124,9),(153,0,-6,133,146,6)]:
    hairrows.append([(x0,d0,v+random.uniform(-amp,amp)) for x0,d0,v in ring(z,x,d,w,l,16)])
outer=[(4,144,176),(54,142,157),(94,127,178),(132,84,216),(147,24,254),(141,-63,299),(109,-88,338),(61,-91,367),(0,-88,383),(-61,-91,367),(-109,-88,338),(-141,-63,299),(-147,24,254),(-132,84,216),(-94,127,178),(-54,137,166)]
mid=[]
for i,(x,d,z) in enumerate(outer):
    a=i*pi/8
    mid.append((.5*x+sin(a)*84,.5*d+cos(a)*82-9+random.uniform(-5,5),(z+153)*.5+random.uniform(-8,8)))
hairrows.append(mid)
hairrows.append(outer)
hairrows.append([(x*.8,d*.76,z+(23 if d<0 else -5)) for x,d,z in outer])
hairrows.append([(x*.55,d*.43,z-23) for x,d,z in outer])
loft("Chevelure",hair,hairrows,True)
def lock(name,m,path,rs,axis=(0,1,0)):
    tube(name,m,path,rs,6,axis,tri=True)
for s in (-1,1):
    lock("Patte",hshadow,both([(111,73,203),(124,64,244),(121,53,278),(118,50,316)],s),[(19,22),(22,26),(14,20),(6,9)],(s,0,0))
    lock("Poivre et sel",grey,both([(117,89,215),(134,65,231),(141,19,242),(145,-48,246)],s),[(6,8),(20,20),(16,17),(.5,.5)],(s,0,0))
    lock("Mèche de côté",hair,both([(92,96,156),(125,72,177),(134,39,202),(163,9,214)],s),[(20,18),(36,24),(24,24),(1,1)],(s,0,0))
    lock("Épi",hair2,both([(84,44,139),(101,22,124),(125,-4,109)],s),[27,21,1],(0,0,1))
    lock("Nuque",hair,both([(92,-59,238),(96,-82,279),(86,-81,330),(69,-56,383)],s),[25,27,24,1])
    lock("Nuque",hair,both([(25,-89,275),(32,-89,336),(40,-79,393)],s),[33,27,1])
    panel("Mèche de nuque",hair,both([(55,-114,175),(84,-107,193),(107,-98,209),(88,-124,253 if s>0 else 231),(71,-121,214)],s),14,(86*s,-130,215),(0,-1,0))
lock("Épi du sommet",hair2,[(34,-29,135),(51,-42,109),(39,-46,78)],[37,19,.4])
lock("Mèche centrale",hair2,[(24,93,123),(-13,128,125),(-46,145,143),(-62,126,195)],[(30,18),(36,24),(26,21),(1,1)])
lock("Frange",hair,[(3,114,116),(-48,126,126),(-95,109,153),(-140,69,154)],[22,32,24,.5])
lock("Raie",hair2,[(46,88,121),(61,124,136),(89,121,152),(126,87,174)],[20,23,16,.6])
# Chemise, col ouvert, tablier enveloppant.
part=collection("03 • Lin et coutures",actor)
stack("Chemise",linen,[(416,0,0,58,58),(435,0,0,82,73),(456,0,1,122,82),(503,0,4,127,91),(571,0,9,116,88),(611,0,9,123,98),(639,0,8,113,88)],12,.78,True)
panel("Encolure",skin,[(-50,72,430),(0,103,488),(50,72,430),(39,68,414),(-36,68,414)],25,(0,104,444))
stack("Pied de col",cream,[(406,0,-4,61,57),(411,0,-4,66,61),(435,0,0,78,74),(440,0,0,78,74)],14,.84)
for s in (-1,1):
    collar=both([(1,98,487),(28,99,452),(54,89,484),(75,69,437),(54,65,412),(24,87,444)],s)
    panel("Col",linen,collar,9,(39*s,104,448))
    line("Bord du col",seam,collar[:4],1.6)
    for k in range(2):
        line("Pli à la taille",ochre,both([(9,-86,622-8*k),(52,-85,612-8*k),(89,-63,598-8*k)],s),[.2,3,.1])
    tube("Bretelle",cream,both([(75,102,536),(76,89,480),(74,74,449),(68,47,434),(67,18,430)],s),[(12,5)]*5,8,q=.38)
    line("Piqûre",seam,both([(85,104,522),(85,90,480),(84,74,449),(78,45,437)],s),1.2)
line("Patte",seam,[(1,97,486),(-6,101,494),(-6,104,529)],1.5)
ball("Bouton de nacre",cream,5,101,501,5,3,5,10)
stack("Ceinture",cream,[(618,0,7,120,99),(623,0,7,124,101),(641,0,7,123,101),(646,0,7,119,99)],16,.78)
# Lisières latérales découpées sur le ventre.
apron=[(514,86,110,16,2),(557,96,117,25,3),(591,104,124,44,5),(627,123,128,101,5),(648,124,130,109,2),(677,130,131,117,7),(763,138,127,118,15),(824,142,125,118,20)]
def drape(row,t):
    v,w,d,l,hem=row
    return (w*sin(t*pi/2),d-l*(1-cos(t*pi/2)),v+hem*cos(t*pi/2))
aprows=[[drape(row,i/6) for i in range(-6,7)] for row in apron]
cloth=loft("Tablier",cream,aprows,True,False)
mod=cloth.modifiers.new("Épaisseur de la toile","SOLIDIFY")
mod.thickness=2*unit
mod.offset=0
for s in (-1,1):
    line("Ourlet de côté",ochre,[drape(r,s) for r in apron],1.8)
for row in [aprows[0],aprows[-1]]:
    line("Ourlet",ochre,row,1.8)
for s in (-1,1):
    panel("Renfort",linen,both([(59,110,518),(72,108,535),(84,103,521)],s),3)
    line("Pli",linen,both([(106,74,662),(101,88,706),(114,68,739)],s),[.2,4,.2])
# Poches rapportées et accessoires
def pocket(title,rows):
    loft(title,cream,rows,True,False)
    for r in (rows[0],rows[-1]):
        line("Passepoil",ochre,r,1.5)
    for i in (0,-1):
        line("Bord de poche",ochre,[row[i] for row in rows],1.2)
    for a,b in zip(rows[0],rows[0][1:]):
        p=Vector(a)+Vector((0,1,8))
        v=Vector(b)-Vector(a)
        for k in range(3):
            line("Point sellier",seam,[p+v*k/3,p+v*(k+.64)/3],.65)
pocket("Poche à carnet", [[(i*30,depth-3.1*i*i,z-a*abs(i)) for i in range(-3,4)]
        for z,depth,a in [(696,146,3),(755,142,1),(785,134,8)]])
panel("Carnet • couverture",boot,[(44,127,691),(61,121,652),(92,101,663),(82,109,687)],14)
panel("Carnet • tranche",metal,[(48,127,691),(62,122,656),(88,105,665),(79,112,688)],2)
line("Signet",lace,[(69,121,657),(56,128,690)],1.5)
pocket("Poche de poitrine",[[(x,d,z-(6 if x!=56 and z>600 else 0)) for x,d in [(34,123+k),(56,121+k),(78,109+k)]] for z,k in [(554,0),(589,5),(613,2)]])
tube("Stylo",hshadow,[(49,114,535),(51,114,564)],5)
line("Agrafe",metal,[(49,118,537),(55,124,540),(56,128,571)],2)
for s in (-1,1):
    tube("Boucle du nœud",cream,both([(4,-95,630),(27,-102,643),(49,-104,661),(39,-104,675),(23,-106,660),(7,-105,636)],s),[(6,5),(6,6),(8,6),(7,6),(6,5),(4,5)],8,q=.35)
    tube("Pan de ruban",cream,both([(3,-96,631),(11,-98,657),(21,-100,696),(26,-101,720)],s),[(6,3),(8,3),(9,3),(9,3)],8,q=.36)
ball("Nœud",cream,0,-99,634,13,16,14,8)

part=collection("04 • Bras et mains",actor)
for s in (-1,1):
    bent=s<0
    arm=both([(83,0,490),(105,0,488),(125,1,503),(154,4,540),(173,10,558),(179,13,572),(194,21,591)],s)
    tube("Manche",linen,arm,[(33,42),(40,47),(43,46),(42,45),(47,47),(45,42),(40,38)],10,tri=True)
    roll=both([(165,8,552),(167,8,557),(178,12,571),(189,16,583),(191,17,590),(195,19,595)],s)
    tube("Manche retroussée",cream,roll,[(47,49),(52,54),(51,53),(54,53),(52,51),(46,48)],10,tri=True)
    tube("Bord du revers",ochre,roll[3:5],[54,53],10)
tube("Avant-bras gauche",skin,[(188,18,586),(202,20,605),(221,24,631),(240,29,654),(253,33,677)],[(33,34),(35,35),(33,33),(28,29),(24,26)],10)
tube("Main gauche",skin,[(243,32,656),(258,34,675),(265,39,685),(274,40,699)],[(23,25),(25,32),(23,37),(20,38)],10,q=.72)
tube("Pouce",skin,[(244,49,670),(234,60,682),(231,68,699),(229,68,712),(229,66,716)],[14,14,12,10,6])
for j in range(4):
    d=65-17*j
    v=[738,744,741,732][j]
    tube("Doigt gauche",skin,[(269,d,690),(278,d,707),(277,d,v-11),(271,d,v-3),(267,d,v)],[(13,10),(13,9),(12,9),(10,8),(6,6)],8,q=.72)
tube("Avant-bras droit",skin,[(-190,10,588),(-202,30,607),(-199,58,620),(-182,97,625),(-153,153,617),(-121,193,609),(-114,215,608)],[(34,33),(34,35),(35,35),(34,35),(30,31),(25,25),(25,25)],10,(0,0,1))
tube("Paume droite",skin,[(-120,193,608),(-112,210,608),(-106,227,608),(-97,244,608)],[(25,27),(29,30),(30,33),(23,31)],10,(0,0,1))
# Céramique creuse avec anse et café
part=collection("05 • Pause café",actor)
cx,cy=-11,237
loft("Tasse",cup,[ring(z,cx,cy,r,r,16) for z,r in [(655,25),(653,31),(641,39),(569,41),(565,40),(564,37),(567,35),(633,34),(646,28)]])
stack("Arabica",coffee,[(572,cx,cy,36,36),(568,cx,cy,36,36)],16)
tube("Anse",cup,[(-46,cy,579),(-71,cy,577),(-86,cy,584),(-90,cy,602),(-85,cy,622),(-72,cy,631),(-45,cy,639)],[7,6,6,6,6,6,7])
pivot=pos((cx,cy,605))
for o in part.objects:
    if o.name!="Arabica":
        o.data.transform(Matrix.Translation(pivot) @ Matrix.Rotation(.095,4,'X') @ Matrix.Translation(-pivot))
    else:
        o.location.y=-4*unit
part=actor.children["04 • Bras et mains"]
for j in range(4):
    z=591+15*j
    x=-63-2*j
    tube("Doigt droit",skin,[(-110,243,z),(-96,255,z),(x-8,254,z),(x,249,z),(x,237,z),(x-10,230,z)],[(10,11),(9,12),(8,11),(8,9),(7,8),(6,6)],8,(0,1,1),q=.64)
tube("Pouce droit",skin,[(-119,214,594),(-106,224,580),(-88,231,574),(-70,231,572),(-59,233,576)],[14,14,11,10,6],10)
part=collection("06 • Velours et cuir",actor)
stack("Pantalon",pants,[(627,0,0,110,84),(647,0,0,118,92),(692,0,1,121,96),(729,0,3,118,80),(755,0,2,86,52)],14,.83,True)
for s in (-1,1):
    stack("Jambe",pants,[(672,s*62,1,57,79),(725,s*63,2,57,79),(762,s*67,5,55,68),(817,s*70,9,50,59),(831,s*70,7,50,60,8*s),(846,s*71,3,48,57),(884,s*73,1,46,53,6*s),(902,s*75,1,48,59,-9*s),(924,s*76,0,45,54)],10,.8,True)
    stack("Revers",cuff,[(917,s*76,0,48,57,-6*s),(921,s*76,0,50,59,-6*s),(943,s*77,0,49,58,-6*s),(947,s*77,0,47,56,-6*s)],10,.74)
    line("Couture pantalon",cuff,both([(119,-8,688),(119,-8,749),(118,-8,813),(117,-8,844),(119,-8,916)],s),1.25)
    line("Poche arrière",hshadow,both([(45,-96,685),(73,-88,684),(93,-73,683)],s),4)
    line("Poche • galon",cuff,both([(45,-99,685),(73,-91,684),(93,-76,683)],s),2)
    def shoe(name,m,rows):
        rings=[]
        for z,d,l,w in rows:
            rings.append([(s*(x+.205*y),y,v) for x,y,v in ring(z,77,d,w,l,12,.64)])
        loft(name,m,rings)
    shoe("Soulier",boot,[(933,1,49,40),(949,4,54,43),(960,22,75,47),(970,32,87,52),(985,32,90,54),(993,32,90,55)])
    shoe("Semelle",sole,[(989,32,91,56),(993,32,92,57),(1004,32,92,57),(1005,32,90,56)])
    shoe("Trépointe",lace,[(985,32,90,55),(989,32,91,56)])
    for k in range(3):
        z=951+k*5
        d=63+k*16
        tube("Lacet",sole,both([(56+.2*d,d-11,z+4),(67+.2*d,d,z-1),(80+.2*d,d+1,z-2),(97+.2*d,d-9,z+4)],s),2.6)
# Variations de teinte discrètes par facette, sans texture projetée.
palette={}
def nuance(m,factor):
    if (m,factor) not in palette:
        tint=m.copy()
        col=tuple(v*factor for v in m.diffuse_color[:3])+(1,)
        tint.diffuse_color=col
        tint.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=col
        palette[m,factor]=tint
    return palette[m,factor]
for obj in actor.all_objects:
    m=obj.data.materials[0]
    if m not in (skin,linen,cream,hair,hair2,pants,cuff,boot,hshadow): continue
    if len(obj.data.vertices)<24: continue
    amplitude=.06 if m in (skin,cream,linen) else .11
    for fac in (1-amplitude,1+amplitude):
        obj.data.materials.append(nuance(m,fac))
    for f in obj.data.polygons:
        f.material_index=random.choice([0,0,0,0,1,2])
accents=collection("07 • Traits fins",actor)
for obj in list(actor.all_objects):
    if obj.name.split('.')[0] in {"Arcade","Paupière","Joue","Ride d’expression","Pli de la paupière","Pli du sourire","Patte d’oie","Narine","Lèvre inférieure","Pupille","Iris brun","Éclat","Mèche de moustache","Pavillon","Hélix","Reflet du sourcil","Pli","Point sellier","Pli à la taille"}:
        obj.users_collection[0].objects.unlink(obj)
        accents.objects.link(obj)
# Plateau orthographique. Les profils et le dos sont des instances du même personnage.
part=studio
def link(name,data):
    o=bpy.data.objects.new(name,data)
    studio.objects.link(o)
    return o
def instance(name,x,deg):
    o=link(name,None)
    o.instance_type='COLLECTION'
    o.instance_collection=actor
    o.location.x=x*unit
    o.rotation_euler.z=math.radians(deg)
    return o
profile=instance("Profil",665,90)
rear=instance("Dos",1340,180)
cam=link("Planche • orthographique",bpy.data.cameras.new("Portrait"))
cam.data.type="ORTHO"
cam.data.ortho_scale=2090*unit
cam.location=(670*unit,-12,463*unit)
cam.rotation_euler=(pi/2,0,0)
sc.camera=cam
sc.render.engine="CYCLES"
sc.cycles.samples=16 if final else 6
sc.cycles.max_bounces=2
sc.cycles.use_denoising=True
sc.render.resolution_x=3344
sc.render.resolution_y=1632
sc.render.resolution_percentage=100 if final else 45
sc.view_settings.view_transform="Standard"
sc.world=bpy.data.worlds.new("Atelier")
if not sc.world.use_nodes: sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(1,.92,.88,1)
bg.inputs[1].default_value=.58
nodes=sc.world.node_tree.nodes
links=sc.world.node_tree.links
mix=nodes.new("ShaderNodeMixRGB")
mix.inputs[1].default_value=(1,.92,.88,1)
mix.inputs[2].default_value=(*(v/.58 for v in rgb("DFE3E9")),1)
links.new(nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"],mix.inputs[0])
links.new(mix.outputs[0],bg.inputs[0])
def sun(name,direction,strength,color,angle):
    lamp=link(name,bpy.data.lights.new(name,"SUN"))
    lamp.data.energy=strength
    lamp.data.angle=math.radians(angle)
    lamp.data.color=color
    lamp.rotation_euler=Vector(direction).to_track_quat('Z','Y').to_euler()
sun("Fenêtre",(.54,-.74,1),2.05,(1,.96,.93),22)
sun("Réflecteur",(-.8,-1,.3),.48,(.84,.93,1),36)
sun("Contre-jour",(-.6,.7,.9),1.45,(1,.88,.75),24)
sc.render.use_freestyle=True
bpy.context.view_layer.use_freestyle=True
fs=bpy.context.view_layer.freestyle_settings
ls=fs.linesets[0] if fs.linesets else fs.linesets.new("Contours")
if ls.linestyle is None: ls.linestyle=bpy.data.linestyles.new("Encre brune")
ls.select_by_collection=True
ls.collection=accents
ls.collection_negation='EXCLUSIVE'
ls.select_crease=False
ls.select_border=False
ls.select_silhouette=True
ls.select_external_contour=True
ls.linestyle.thickness=3.2
ls.linestyle.color=rgb('43271D')
ls.linestyle.alpha=.82
outerline=fs.linesets.new("Silhouette")
outerline.linestyle=bpy.data.linestyles.new("Liseré")
outerline.select_crease=False
outerline.select_border=False
outerline.select_silhouette=False
outerline.select_external_contour=True
outerline.linestyle.thickness=5.7
outerline.linestyle.color=rgb('3F281E')
outerline.linestyle.alpha=.9
# Légère ombre de contact sur le fond du studio, alignée sur les semelles.
ground=bpy.data.materials.new('Ombre de contact')
if not ground.use_nodes: ground.use_nodes=True
tree=ground.node_tree
nodes=tree.nodes
links=tree.links
tex=nodes.new("ShaderNodeTexCoord")
dist=nodes.new("ShaderNodeVectorMath")
dist.operation='DISTANCE'
dist.inputs[1].default_value=(.5,0,.5)
flatten=nodes.new("ShaderNodeVectorMath")
flatten.operation='MULTIPLY'
flatten.inputs[1].default_value=(1,0,1)
links.new(tex.outputs['Generated'],flatten.inputs[0])
links.new(flatten.outputs[0],dist.inputs[0])
fade=nodes.new("ShaderNodeValToRGB")
fade.color_ramp.elements[0].color=(*rgb("9297A3"),1)
fade.color_ramp.elements[1].position=.5
fade.color_ramp.elements[1].color=(*rgb("DFE3E9"),1)
links.new(dist.outputs['Value'],fade.inputs[0])
emit=nodes.new("ShaderNodeEmission")
links.new(fade.outputs[0],emit.inputs[0])
links.new(emit.outputs[0],nodes.get("Material Output").inputs['Surface'])
part=collection("Ombres",studio)
exclude=bpy.data.collections.new("Sans encrage")
ls.collection=exclude
for obj in accents.objects:
    exclude.objects.link(obj)
outerline.select_by_collection=True
outerline.collection=part
outerline.collection_negation='EXCLUSIVE'
for x in [0,695,1340]:
    obj=make("Ombre",[(x+i*246,-240,1004+j*7) for i,j in [(-1,-1),(-1,1),(1,1),(1,-1)]],[[0,1,2,3]],ground)
    exclude.objects.link(obj)
    obj.visible_shadow=False
    obj.visible_diffuse=False

sc.render.image_settings.file_format='PNG'
sc.render.filepath=str(out/'boulanger.png' if final else Path('/private/tmp/valcorne-boulanger.png'))
bpy.context.preferences.filepaths.save_version=0
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
print('TRIANGLES',sum(len(p.vertices)-2 for o in actor.all_objects for p in o.data.polygons),flush=True)
if final:
    bpy.ops.wm.save_as_mainfile(filepath=str(base/'assets/blender/boulanger_studio.blend'))
bpy.ops.render.render(write_still=True)
