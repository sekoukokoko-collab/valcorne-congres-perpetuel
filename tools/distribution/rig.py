"""Une armature et quatre actions réutilisées par tous les acteurs."""
import bpy
import math
from math import pi,cos,sin,atan2,acos,hypot
from mathutils import Matrix,Vector
from build_personnage_modulaire import U,xyz,sc,new
from casting import cast

clips={'Idle':(1,48),'Walk':(50,24),'Run':(75,16),'Talk':(92,48)}

def skeleton():
    data=bpy.data.armatures.new('Valcorne')
    rig=new('Squelette',data,sc.collection)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(name,p,q,parent=None):
        b=data.edit_bones.new(name)
        b.head=xyz(p)
        b.tail=xyz(q)
        if parent: b.parent=data.edit_bones[parent]
    bone('Root',(0,0,1005),(0,0,925))
    bone('Hips',(0,0,693),(0,0,622),'Root')
    bone('Spine',(0,0,622),(0,0,536),'Hips')
    bone('Chest',(0,0,536),(0,0,444),'Spine')
    bone('Neck',(0,0,444),(0,0,410),'Chest')
    bone('Head',(0,0,410),(0,0,145),'Neck')
    bone('Jaw',(0,50,365),(0,134,392),'Head')
    bone('Carry',(0,25,500),(0,208,599),'Chest')
    for s,suf in [(1,'.L'),(-1,'.R')]:
        shoulder=(s*109,0,481)
        elbow=(s*186,19,583)
        wrist=(s*245,33,660)
        bone('UpperArm'+suf,shoulder,elbow,'Chest')
        bone('Forearm'+suf,elbow,wrist,'UpperArm'+suf)
        bone('Hand'+suf,wrist,(s*267,40,716),'Forearm'+suf)
        bone('Thigh'+suf,(s*70,0,690),(s*70,0,820),'Hips')
        bone('Shin'+suf,(s*70,0,820),(s*70,0,950),'Thigh'+suf)
        bone('Foot'+suf,(s*70,0,950),(s*78,108,986),'Shin'+suf)
    bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type='STICK'
    rig.show_in_front=True
    return rig

def blend(a,b,t):
    t=min(1.,max(0.,t))
    return [(a,1-t),(b,t)]
def weight(zone,x,z,side):
    if zone=='tete': return [('Head',1.)]
    if zone=='levre': return [('Jaw',1.)]
    if zone=='cou': return blend('Head','Chest',(z-397)/49)
    if zone=='bassin': return [('Hips',1.)]
    if zone=='portage': return [('Carry',1.)]
    if zone in ['main.L','main.R']: return [('Hand'+zone[-2:],1.)]
    if zone=='main': return [('Hand'+side,1.)]
    if zone=='bras':
        if z>625: return blend('Forearm'+side,'Hand'+side,(z-640)/34)
        if z<520: return blend('Chest','UpperArm'+side,(abs(x)-60)/46)
        return blend('UpperArm'+side,'Forearm'+side,(z-547)/66)
    if zone=='jambe':
        if z<765: return blend('Hips','Thigh'+side,(z-680)/68)
        if z<890: return blend('Thigh'+side,'Shin'+side,(z-780)/74)
        return blend('Shin'+side,'Foot'+side,(z-916)/44)
    if zone=='jupe' and z>692:
        follow=.89*min(1.,(z-692)/110)
        bias=min(1.,max(0.,.5+x/126))
        return [('Hips',1-follow),('Thigh.L',follow*bias),('Thigh.R',follow*(1-bias))]
    if z<545: return blend('Chest','Spine',(z-485)/60)
    return blend('Spine','Hips',(z-559)/82)

def bind(rig,objects):
    for ob,pieces in objects:
        ob.parent=rig
        groups={b.name:ob.vertex_groups.new(name=b.name) for b in rig.data.bones}
        buckets={}
        for start,end,zone,cx in pieces:
            side='.L' if cx>0 else '.R'
            for i in range(start,end):
                v=ob.data.vertices[i].co
                weights=weight(zone,v.x/U,1005-v.z/U,side)
                assert abs(sum(w for _,w in weights)-1)<1e-5
                for name,w in weights:
                    if w>0: buckets.setdefault((name,round(w,6)),[]).append(i)
        for (name,w),inds in buckets.items(): groups[name].add(inds,w,'REPLACE')
        mod=ob.modifiers.new('Valcorne','ARMATURE')
        mod.object=rig

def R(axis,a): return Matrix.Rotation(a,3,axis)
def pose(mode,t):
    # Angles des segments dans les axes de la pose de repos.
    phase=2*pi*t
    walk=mode=='Walk'
    run=mode=='Run'
    talk=mode=='Talk'
    gait=walk or run
    wave=sin(phase)
    swing=cos(phase)
    lift=(1-cos(phase*2))*.5
    bend=.15 if run else .035 if walk else .008*wave
    twist=wave*(.095 if run else .064 if walk else .022)
    z=-13+lift*8 if walk else -4+wave*1.6
    if run:
        step=t%.5
        z=-21-5*sin(pi*step/.36)**2 if step<.36 else -21+34*sin(pi*(step-.36)/.14)**2
    m={'Hips':Matrix.Identity(3),'Spine':R('Z',twist*.45)@R('X',bend*.5),
       'Chest':R('Z',twist*.55)@R('X',bend*.5),
       'Neck':R('X',-bend*.42),
       'Head':R('Z',-twist*.7+(.17*wave if talk else .03*wave))@R('X',-bend*.49+(.072*sin(3*phase) if talk else .011*wave)),
       'Carry':R('X',-bend+.014*wave)@R('Z',-twist*.65),
       'Jaw':R('X',(.086*(.5-.5*cos(phase*7))*(.55+.45*cos(phase*2))) if talk else 0)}
    for s,suf in [(1,'.L'),(-1,'.R')]:
        p=(t+(.5 if s<0 else 0))%1.
        # Pied en appui avec vitesse horizontale constante puis retour en l'air.
        duration=.36 if run else .58
        dist=100 if run else 64
        if p<duration:
            f=p/duration
            d=dist*(1-2*f)
            h=0
            toe=0
        else:
            f=(p-duration)/(1-duration)
            d=-dist*cos(pi*f)
            h=(69 if run else 36)*sin(pi*f)**1.5
            toe=(.48 if run else .25)*sin(pi*f)**2
        if not gait: d,h,toe=0,0,0
        # Résolution planaire du genou sur deux segments de 130 unités.
        vertical=260+z-h
        mid=atan2(d,vertical)
        flex=acos(min(1,hypot(vertical,d)/260))
        m['Thigh'+suf]=R('X',-mid-flex)
        m['Shin'+suf]=R('X',2*flex)
        m['Foot'+suf]=R('X',mid-flex+toe)
        a=(.62 if run else .36)*s*swing if gait else .05
        elbow=.91 if run else .23 if walk else .11
        close=.208
        if talk and s<0:
            elbow=.68+.28*wave
            close=.21+.055*swing
            a=-.28-.13*wave
        if talk and s>0:
            a=.03-.19*max(0,-wave)
            elbow=.23+.23*max(0,-wave)
        m['UpperArm'+suf]=R('X',a+.36*elbow)@R('Y',s*close)
        m['Forearm'+suf]=R('Y',-s*close)@R('X',-elbow)@R('Y',s*close)
        m['Hand'+suf]=R('Y',-s*close)@R('X',-a+.64*elbow)@R('Y',s*close)
    return m,Vector((U*4*wave if gait else 0,0,z*U))
def actions(rig):
    sc.render.fps=24
    sc.frame_start=1
    sc.frame_end=140
    ad=rig.animation_data_create()
    actions=[]
    for name,(start,frames) in clips.items():
        act=bpy.data.actions.new(name)
        ad.action=act
        sc.timeline_markers.new(name,frame=start)
        for i in range(frames+1):
            matrices,translation=pose(name,i/frames)
            for b in rig.pose.bones:
                if b.name=='Root': continue
                basis=b.bone.matrix_local.to_3x3()
                b.rotation_mode='QUATERNION'
                b.rotation_quaternion=(basis.transposed()@matrices[b.name]@basis).to_quaternion()
                b.keyframe_insert('rotation_quaternion',frame=1+i,group=b.name)
                if b.name=='Hips':
                    b.location=basis.transposed()@translation
                    b.keyframe_insert('location',frame=1+i,group=b.name)
        ad.action=None
        actions.append(act)
    return actions
def tracks(rig,acts):
    ad=rig.animation_data_create()
    for act in acts:
        track=ad.nla_tracks.new()
        track.name=act.name
        strip=track.strips.new(act.name,clips[act.name][0],act)
        strip.extrapolation='NOTHING'
        assert strip.action_slot is not None, act.name
    return ad

