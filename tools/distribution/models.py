"""Assemblage des maillages et accessoires. Repère de dessin du boulanger."""
from math import sin,cos,pi
import bpy
from mathutils import Vector
import build_personnage_modulaire as mod
from casting import cast
from build_personnage_modulaire import xyz,U,color,strand,plate,geo

GOLD='EDB849'
INK='282329'
PAPER='F8E7C3'
LEATHER='713E2A'
SILVER='CECFCE'
FACE={'Visage','Cheveux','Lunettes'}
CARRIERS={'claire_moreau','epicier'}
CAP={'general','correcteur','vigile','leo_marchand'}

def unpack(k,receive):
    spec=cast[k]
    if spec:
        grp,ctrl=mod.create(k,spec,mod.extra,0)
    else:
        grp=mod.source
        mod.sc.collection.children.link(grp)
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    for obj in list(grp.all_objects):
        if obj.type!='MESH' or obj.hide_render: continue
        n=obj.name.split(' • ')[-1].split('.')[0]
        if spec:
            cat=next((c.name.split(' • ')[-1] for c in obj.users_collection if c.name.startswith(k+' • ')),None)
        else:
            cat={'01':'Visage','02':'Cheveux','03':'Tablier','04':'Bras','05':'Cafe','06':'Pantalon','07':'Traits'}[obj.users_collection[0].name[:2]]
        fine=obj.name in mod.excluded.objects or cat=='Traits'
        copy=obj.evaluated_get(deps)
        me=copy.to_mesh()
        points=[copy.matrix_world@v.co for v in me.vertices]
        xs=sum(v.x for v in points)
        z=1005-sum(v.z for v in points)/len(points)/U
        zone='torse'
        if cat in FACE or (cat=='Traits' and z<405): zone='tete'
        if n=='Cou': zone='cou'
        if n in ('Sourire','Lèvre inférieure'): zone='levre'
        if n in ('Pantalon','Jambe','Revers','Soulier','Semelle','Trépointe','Lacet','Couture pantalon','Poche arrière','Poche • galon'):
            if cat in ('Pantalon','Pantalon et chaussures'):
                zone='bassin' if n in ('Pantalon','Poche arrière','Poche • galon') else 'jambe'
        if cat=='Tablier' and z>610: zone='jupe'
        if n in ('Tablier','Veste','Ourlet de côté','Ourlet','Pli'): zone='jupe'
        if k in ('archiviste','directeur','ministre','medecin','gardien','general','correcteur','etudiant','voyageuse','claire_moreau') and n=='Jambe':
            # Sous la basque du costume, réduire le volume caché des cuisses.
            for v in points:
                height=1005-v.z/U
                v.y*=.67+.33*min(1,max(0,(height-730)/94))
        if n=='galon': zone='bassin'
        if k=='claire_moreau' and n=='Veste':
            for v in points:
                if v.z<(1005-825)*U: v.z+=60*U
        if n in ('Manche','Manche retroussée','Bord du revers','Manche de veste','Poignet') or cat in ('Bras','Bras et mains'):
            zone='bras'
        if k=='boulanger' and ((zone=='bras' and xs<0) or cat=='Cafe'): zone='portage'
        if n.startswith(('Main ','Doigt ','Pouce')) and zone=='bras': zone='main'
        if k in CARRIERS and zone in ('bras','main') and not n.startswith('Manche') and n!='Bord du revers': continue
        if k in CARRIERS and zone=='bras':
            zone='portage'
            if k=='claire_moreau':
                if n=='Poignet': continue
                for v in points:
                    t=max(0,1005-v.z/U-580)
                    v.z+=t*.65*U
                    v.x-=math_sign(v.x)*t*.39*U
        if k=='claire_moreau' and n=='Bouton' and z>695: continue
        if k=='general' and n=='Revers' and zone=='jambe': continue
        if n in ('Ceinture','Boucle','Cuir de ceinture'): zone='bassin'
        if k in CAP and cat=='Cheveux' and n!='Patte' and n!='Poivre et sel':
            if n=='Mèche courte': continue
            for v in points:
                v.z=min(v.z,U*(1005-162))
                if v.z>U*760:
                    v.x*=.91
                    v.y*=.91
        if k=='correcteur' and zone in ('tete','levre') and n not in ('Visage','Oreille','Conque','Chevelure','Nuque','Patte'): continue
        if k in ('claire_moreau','etudiant') and n=='Mèche courte': continue
        if k in ('general','correcteur','archiviste','directeur','gardien','etudiant','medecin') and n in ('Pochette','Poche'): continue
        if k in ('general','correcteur','etudiant') and n in ('Plastron','Col chemise','Pointe de col','Cravate','Nœud de cravate','Bouton','Couture','Rabat','Revers') and cat=='Costume': continue
        if k in ('archiviste','medecin') and n in ('Cravate','Nœud de cravate'): continue
        if k in ('claire_moreau',) and n in ('Écharpe','Liseré','Pan','Rayure'): continue
        if k in ('vigile','leo_marchand') and n in ('Manche retroussée','Bord du revers'): continue
        if k in ('directeur',) and n=='Monture':
            for v in points:
                a=(abs(v.x)/U-56)/47
                b=(v.z/U-712)/44
                v.x=(1 if v.x>0 else -1)*(56+47*math_sign(a)*abs(a)**.53)*U
                v.z=U*(712+33*math_sign(b)*abs(b)**.57)
        if k in ('general','gardien','vigile','medecin','ministre','directeur') and n in ('Cils','Pupille','Blanc de l’œil','Iris brun','Éclat','Paupière'):
            f=.59 if k in ('general','vigile','gardien') else .78
            center=(1005-(417+(292-417)*spec['tete']))*U
            for v in points: v.z=center+(v.z-center)*f
        if k=='general' and n in ('Moustache','Mèche de moustache'):
            for v in points:
                v.x*=1.24
                v.z+=U*(5-8*sin(abs(v.x)/U*.031))
        if k in ('claire_moreau','gardien','medecin','correcteur') and n=='Veste':
            for v in points:
                if v.z<(1005-695)*U:
                    v.z-=U*100
                    v.x*=1.08
                    v.y*=1.11
        if k=='general' and n=='Jambe':
            for v in points:
                if v.z<146*U: v.x=(math_sign(v.x)*87*U+v.x)*.5; v.y*=.68
        def col(index):
            m=me.materials[index]
            if not spec: return tuple(m.diffuse_color[:3])
            if n=='Poivre et sel': return color('ABA79F')
            if k=='general' and n in ('Moustache','Mèche de moustache'): return color('DBD6C8' if n=='Moustache' else 'AAA69D')
            if k=='correcteur' and (zone=='tete' or zone=='main'): return color('16171C')
            if n in ('Pupille','Cils','Iris brun','Éclat','Blanc de l’œil'): return tuple(m.diffuse_color[:3])
            if n=='Bouton' and k in ('leo_marchand','vigile'): return color('27334A')
            return tuple(m.diffuse_color[:3])
        colors=[col(i) for i in range(len(me.materials))]
        receive(me,points,zone,colors,fine,copy.matrix_world.to_3x3().determinant()<0)
        copy.to_mesh_clear()
    if not spec: mod.sc.collection.children.unlink(grp)
    else:
        for obj in list(grp.all_objects): bpy.data.objects.remove(obj,do_unlink=True)
        for sub in list(grp.children): bpy.data.collections.remove(sub)
        bpy.data.collections.remove(grp)

def math_sign(a): return 1 if a>=0 else -1

def detail(k,receive):
    p=cast[k]
    if not p: return
    hair,skin,jacket,trim,shirt=[p[x] for x in ('cheveux','peau','veste','accent','chemise')]
    W=p['corpulence']
    def put(me,c,zone):
        receive(me,[v.co.copy() for v in me.vertices],zone,[color(c)],False,False)
        bpy.data.meshes.remove(me)
    def tube(c,pts,r,zone='torse',axis=(0,1,0),n=9):
        put(strand('volume',None,pts,r,axis,n),c,zone)
    def panel(c,pts,d=4,zone='torse',peak=None):
        put(plate('coupe',None,pts,d,peak),c,zone)
    def disc(c,x,y,z,r,zone='torse',depth=4,n=12):
        tube(c,[(x,y-depth,z),(x,y,z),(x,y+2,z)],[r,r,r*.75],zone,(1,0,0),n)
    def box(c,x,d,z,w,h,depth=6,zone='torse',angle=0):
        points=[(x+i*w/2*cos(angle)-j*h/2*sin(angle),d,z+i*w/2*sin(angle)+j*h/2*cos(angle)) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        panel(c,points,depth,zone)
    def lathe(c,levels,zone='tete',n=16):
        vs=[]; fs=[list(range(n))]
        for j,row in enumerate(levels):
            z,rx,ry,cy,*slope=row
            for i in range(n):
                t=i*2*pi/n
                vs.append((rx*sin(t),cy+ry*cos(t),z+(slope[0] if slope else 0)*cos(t)))
                a=(j-1)*n+i; b=(j-1)*n+(i+1)%n
                if j: fs.append([a,b,b+n,a+n])
        fs.append(list(range(len(vs)-n,len(vs))))
        put(geo('coupe',None,vs,fs),c,zone)
    def strap(c,pts,r,zone='torse'):
        tube(c,pts,[(r,3)]*len(pts),zone,n=8)
    def book(x,z,zone='main.L',c=LEATHER,angle=-.17,y=98):
        box(c,x,y,z,59,142,90,zone,angle)
        box(PAPER,x,y+2,z,45,138,4,zone,angle)
        for i in range(-1,2): box('B59668',x+i*10,y+3,z,1.3,136,2,zone,angle)
        box(c,x+25,y+5,z,12,149,5,zone,angle)
        box(GOLD,x+25,y+6,z,14,18,3,zone,angle)
    def badge(x,d,z,r,zone='torse'):
        panel(GOLD,[(x+i*r,d,z+j*r) for i,j in [(-1,-1),(0,-.8),(1,-1),(.85,.46),(0,1),(-.85,.46)]],5,zone,(x,d+6,z))
        disc('FDE0A0',x,d+7,z-2,r*.43,zone)
    if k in ('general','vigile','leo_marchand'):
        g=k=='general'
        base='696D39' if g else jacket
        lathe(INK,[(151,141,145,0),(204,148,151,0,-13),(226,147,153,0,-17)])
        lathe(base,[(207,149,155,0,-12),(166,181,182,0,-57),(139,177,177,0,-57),(119,139,145,0,-56),(113,84,89,0,-33)])
        lathe(trim if g else '44546E',[(143,180,181,0,-57),(149,181,182,0,-57)])
        lathe('23242A',[(211,129,75,120,-2),(220,130,79,120,4),(225,125,75,120,4)])
        badge(0,186,147,25,'tete')
        for s in (-1,1):
            tube(GOLD if g else INK,[(136*s,65,215),(104*s,125,205),(63*s,156,194),(0,167,191)],5,'tete')
            disc(GOLD,132*s,80,209,8,'tete')
            if g:
                for i in range(3):
                    tube(GOLD,[(s*(12+10*i),189,172-6*i),(s*(25+9*i),190,170-8*i),(s*(27+11*i),188,159-12*i)],[2,6,.5],'tete',n=5)
                tube(GOLD,[(s*85,33,439),(s*179,35,464)],[(9,55),(11,51)],'bras')
                for j in range(6):
                    a=(j-2.5)*.49
                    x=s*(144+33*cos(a)); d=36+52*sin(a)
                    tube(GOLD,[(x,d,468),(x+s*14,d*1.16,524)],[7,10],'bras',n=5)
                tube(trim,[(s*253,30,606),(s*259,30,614)],[45,45],'bras')
                tube(INK,[(s*86,4,858),(s*88,4,921),(s*91,3,955)],[(60,69),(56,62),(50,61)],'jambe')
                tube(trim,[(s*137,1,715),(s*139,7,814),(s*135,5,862)],[(6,11)]*3,'jambe')
            else:
                tube(jacket,[(s*70,0,437),(s*118*W,0,453)],[(6,24),(7,28)],'bras')
                tube(shirt,[(s*172*W,11,558),(s*191*W,18,589)],[(47,49),(46,47)],'bras')
                tube(jacket,[(s*189*W,18,586),(s*193*W,18,591)],[(47,49),(46,47)],'bras')
                x=s*64*W
                panel(shirt,[(x-28,109,510),(x+28,109,510),(x+28,109,563),(x,109,573),(x-28,109,563)],30)
                panel(jacket,[(x-30,111,510),(x+30,111,510),(x+30,112,524),(x,114,535),(x-30,112,524)],4)
                disc(GOLD,x,115,524,4)
        if g:
            lathe(base,[(406,73,71,0),(433,86,85,0),(472,98,93,0)],'torse')
            lathe(trim,[(410,76,75,0),(417,79,78,0)],'torse')
            tube(trim,[(0,95,432),(0,111,474),(-90,108,500),(-97,104,647),(-96,108,716)],5,'jupe')
            lathe('392922',[(616,157,120,5),(653,159,123,5)],'bassin')
            box(GOLD,0,134,634,68,41,12,'bassin')
            box(LEATHER,0,136,634,53,28,5,'bassin')
            for z in [516,557,598]: disc(GOLD,-68,113,z,9)
            for i in range(9):
                x=(i%4)*27+12 if i<8 else -112
                z=505+i//4*56 if i<8 else 536
                d=121-abs(x)*.20
                box(['AC3445','4667A0','367651','902B44'][i%4],x,d,z,20,23,14)
                box('F1D58B',x,d+1,z,4,23)
                disc(SILVER if i==1 else GOLD,x,d+3,z+20,11)
        else:
            badge(60,106,485,14)
            if k=='vigile':
                tube(SILVER,[(-80+15*cos(i*pi/8),101,651+17*sin(i*pi/8)) for i in range(17)],2.3,'bassin')
                for i in [-1,0,1]:
                    disc(GOLD,-80+i*7,108,670,8,'bassin')
                    tube(GOLD,[(-80+i*7,108,670),(-80+i*21,108,710)],3,'bassin')
                    box(GOLD,-83+i*20,111,704,10,5,5,'bassin')
                book(212,657,c='CFBEA2')
            else:
                box('69717C',-98,104,659,47,63,38,'bassin')
                box(INK,-98,107,641,33,10,3,'bassin')
                for i in (-1,1): disc(GOLD,-98+i*10,107,673,5,'bassin')
                book(241,738,c='865436',angle=.15)

    if k=='correcteur':
        lathe('53555C',[(223,225,230,0,9),(208,226,229,0,9),(193,150,155,0),(114,139,145,0),(75,127,132,0),(91,90,94,0)])
        lathe('24252C',[(193,157,165,0),(157,155,160,0)])
        lathe('41444C',[(379,155,107,-56,-35),(446,104,75,-40)],'torse')
        lathe('33343B',[(596,139,123,4),(631,139,123,4)],'torse')
        box('85817B',0,134,612,48,30,10)
        panel('B2AB9A',[(-61,113,437),(61,113,437),(0,128,535)])
        panel(INK,[(-10,138,445),(10,138,445),(17,139,526),(0,139,551),(-17,139,526)])
        for s in (-1,1):
            panel('64666B',[(s*75,113,424),(s*109,102,489),(0,141,564),(s*41,137,483)],14)
            box('535357',s*96,113,690,59,68,34,'jupe')
            box('44454A',s*96,117,662,63,22,6,'jupe')
        disc('B2AB9A',68,137,479,11)
    if k in ('archiviste','directeur','gardien','medecin'):
        book(231*W,670,angle=-.2)
        if k in ('gardien','directeur'):
            panel('675341',[(0,141,560),(-64,128,498),(-65,125,695),(0,136,675),(65,125,695),(64,128,498)],19)
            for i in range(4): disc(GOLD if k=='gardien' else INK,0,143,577+i*29,5)
            if k=='gardien':
                tube(GOLD,[(i*4.2,148,615+25*sin(i*pi/16)) for i in range(17)],2.1)
                for i in range(15): disc(GOLD,4.2*i,150,615+25*sin(i*pi/16),2.7,n=6)
        if k=='archiviste':
            for s in (-1,1):
                tube(jacket,[(s*204,20,612),(s*239,30,657)],[(43,44),(42,42)],'bras')
                tube(hair,[(s*69,105,159),(s*54,134,177),(s*41,132,220)],[26,22,1],'tete')
        if k=='medecin':
            for s in (-1,1):
                tube('282932',[(s*54,51,417),(s*78,117,451),(s*79,135,498),(s*72,143,546)],5)
            disc('39383A',72,147,556,20)
            disc(SILVER,72,152,556,14)
            tube(SILVER,[(-72,143,526),(-98,145,537),(-94,145,587),(-70,147,599),(-42,144,588),(-43,142,540),(-72,143,526)],3)
    if k=='ministre':
        tube(LEATHER,[(237,42,780),(237,42,720),(280,42,720),(280,42,780)],9,'main.L')
        box('543125',260,71,850,98,159,173,'main.L')
        box('8F5737',260,75,850,81,140,9,'main.L')
        box(GOLD,260,79,781,24,12,8,'main.L')
        for s in (-1,1): box(LEATHER,260+30*s,80,850,6,136,6,'main.L')
    if k in ('claire_moreau','epicier'):
        if k=='claire_moreau':
            for j in range(-4,5):
                a=j*.33
                x=126*sin(a); d=134*cos(a)
                tube(hair,[(x,d,185+abs(j)*11),(x*1.04,d*.95,146+abs(j)*9),(x*.89,d*.43,111+abs(j)*9),(x*.71,-48,143),(x*.83,-109,245),(x*.97,-103,352),(x*.96,-80,423+9*(j%3))],
                     [7,17,18,19,15,13,6],'tete',axis=(1,0,0))
            for s in (-1,1): disc(GOLD,s*126,38,356,10,'tete')
            lathe('702639',[(608,120,121,3),(633,122,122,3)],'torse')
            strap('782437',[(22,134,611),(35,135,684),(58,135,750)],11,'jupe')
            for j in range(2):
                box(LEATHER,40+j*64,189,599,68,92,16,'portage',.21)
                box(PAPER,40+j*64,193,594,58,79,6,'portage',.21)
            tube('E6B942',[(-112,229,515),(24,226,599)],5,'portage')
            tube(INK,[(30,226,602),(13,226,593)],[1,5],'portage')
        else:
            tube(hair,[(-91,86,325),(-85,103,377),(-46,126,403),(0,129,412),(46,126,403),(85,103,377),(91,86,325)],[6,14,16,15,16,14,6],'tete')
            panel(jacket,[(-103,85,458),(-79,109,449),(0,129,550),(79,109,449),(103,85,458),(118,90,612),(0,134,650),(-118,90,612)],14,(0,139,577))
            panel('827059',[(-121,123,607),(121,123,607),(133,122,783),(0,149,800),(-133,122,783)],23,'jupe')
            box('764928',0,213,608,225,80,65,'portage')
            for j in range(3):
                box('C18B57',0,218,573+j*32,224,24,9,'portage')
                for s in (-1,1): disc(LEATHER,s*99,221,573+j*32,3,'portage')
            for j in range(-3,4):
                disc('C77639' if j%2 else 'DCA255',j*28,193,559+5*(j%2),17,'portage',29)
        for s in (-1,1):
            palm=(s*117,198,598)
            if k=='claire_moreau' and s<0: palm=(-57,207,553)
            x,d,z=palm
            sleeve=jacket if k=='claire_moreau' else skin
            tube(sleeve,[(s*193*W,18,586),(s*198*W,64,619),(s*164*W,136,612),(x+s*14,d-15,z)],[35,35,32,25],'portage')
            tube(skin,[(x+s*18,d-12,z),palm,(x-s*12,d+13,z)],[(23,28),(25,32),(17,25)],'portage',(0,0,1))
            for j in range(4):
                tube(skin,[(x+s*5,d+9,z-15+j*11),(x-s*13,d+24,z-15+j*11),(x-s*27,d+23,z-15+j*11)],[8,7,5],'portage')
            tube(skin,[(x+s*5,d-8,z-12),(x-s*18,d,z-28),(x-s*23,d+8,z-20)],[10,10,6],'portage')
    if k=='voyageuse':
        strap('AA9264',[(107,69,446),(67,150,521),(0,163,590),(-77,152,666),(-151,94,711)],13)
        box('776042',-147,132,731,100,113,84,'jupe',.25)
        box('B3996C',-147,136,706,105,62,7,'jupe',.25)
        box('654D32',-149,141,729,17,35,5,'jupe',.25)
        box(PAPER,-209,78,684,46,74,7,'main.R',.24)
        for i in range(4): box(LEATHER,-207,80,675+i*7,26,2,2,'main.R',.24)
    if k=='etudiant':
        for s in (-1,1):
            box('814C2B',s*61,131,565,6,254,21)
            for i in range(4): disc(GOLD,s*70,133,511+51*i,4)
        for j in range(10):
            a=j*2*pi/10
            x=105*sin(a); d=108*cos(a)
            tube(hair,[(x*.9,d*.9,214),(x,d,174+8*sin(j)),(x*.82,d*.82,133+9*sin(j)),(x*.58,d*.55,115+8*sin(j))], [26,45,43,12],'tete',axis=(1,0,0))
        box('59432F',0,-93,571,214,220,86)
        for s in (-1,1): strap('634D35',[(s*93,-141,535),(s*102,-53,453),(s*108,21,433),(s*109,98,488),(s*117,108,592),(s*127,63,643)],16)
        panel(shirt,[(-48,123,441),(48,123,441),(61,126,692),(-61,126,692)],12)
        for c,z in [('496363',526),('A95539',544),('4A4138',562)]: box(c,0,129,z,100,16)
        for s in (-1,1): box('966139',s*83,131,540,41,34,14)
        book(198,674,angle=-.08)

