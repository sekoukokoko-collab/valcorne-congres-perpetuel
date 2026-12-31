import bpy
import math
import os
import sys

TOOLS_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/tools"
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import importlib
import setup_pixel_art
importlib.reload(setup_pixel_art)
from setup_pixel_art import create_pixel_toon_material, setup_pixel_art_scene, render_spritesheet

BLEND_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/blender/personnages_cles.blend"
SPRITES_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/sprites/characters"


def clear_scene_safely():
    """Vide la scène courante sans appeler read_factory_settings (préserve l'add-on MCP)."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)


def get_or_create_collection(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_to_col(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_mat(name, rgba, shadow=0.62, hi=1.16):
    return create_pixel_toon_material(name, base_color=rgba, shadow_factor=shadow, highlight_factor=hi)


def add_box(name, col, parent, loc, scale, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    obj.parent = parent
    link_to_col(obj, col)
    return obj


def add_cyl(name, col, parent, loc, radius, depth, mat, verts=10, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    obj.parent = parent
    link_to_col(obj, col)
    return obj


def add_ico(name, col, parent, loc, radius, mat, subdiv=2, scale=(1, 1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=radius, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    obj.parent = parent
    link_to_col(obj, col)
    return obj


def create_empty(name, col, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.12
    e.location = loc
    if parent:
        e.parent = parent
    link_to_col(e, col)
    return e


def build_rig_skeleton(char_name, col, hip_x=0.105, shoulder_x=0.235, shoulder_z=0.56, hip_z=0.28):
    """Crée la hiérarchie animable (Root -> BodyBob -> Torso/Head/Hips/Shoulders)."""
    root = create_empty(char_name, col, None, (0, 0, 0))
    bob = create_empty(f"{char_name}_BodyBob", col, root, (0, 0, 0))
    hip_l = create_empty(f"{char_name}_Hip_L", col, root, (-hip_x, 0.0, hip_z))
    hip_r = create_empty(f"{char_name}_Hip_R", col, root, (hip_x, 0.0, hip_z))
    sh_l = create_empty(f"{char_name}_Shoulder_L", col, bob, (-shoulder_x, 0.0, shoulder_z))
    sh_r = create_empty(f"{char_name}_Shoulder_R", col, bob, (shoulder_x, 0.0, shoulder_z))
    return {
        "root": root,
        "bob": bob,
        "hip_l": hip_l,
        "hip_r": hip_r,
        "sh_l": sh_l,
        "sh_r": sh_r,
    }


def animate_walk_cycle(rig, leg_deg=26.0, arm_deg=22.0, bob_z=0.024):
    """
    Cycle de marche 4 frames (frames 1..4) :
    1: Neutre | 2: Pas gauche | 3: Neutre | 4: Pas droit
    """
    leg_rad = math.radians(leg_deg)
    arm_rad = math.radians(arm_deg)

    keyframes = [
        (1, 0.0, 0.0, 0.0),
        (2, leg_rad, -arm_rad, bob_z),
        (3, 0.0, 0.0, 0.0),
        (4, -leg_rad, arm_rad, bob_z),
    ]

    for f, l_rot, a_rot, bz in keyframes:
        rig["hip_l"].rotation_euler = (l_rot, 0.0, 0.0)
        rig["hip_l"].keyframe_insert(data_path="rotation_euler", frame=f)

        rig["hip_r"].rotation_euler = (-l_rot, 0.0, 0.0)
        rig["hip_r"].keyframe_insert(data_path="rotation_euler", frame=f)

        rig["sh_l"].rotation_euler = (a_rot, 0.0, 0.0)
        rig["sh_l"].keyframe_insert(data_path="rotation_euler", frame=f)

        rig["sh_r"].rotation_euler = (-a_rot, 0.0, 0.0)
        rig["sh_r"].keyframe_insert(data_path="rotation_euler", frame=f)

        rig["bob"].location = (0.0, 0.0, bz)
        rig["bob"].keyframe_insert(data_path="location", frame=f)


def add_standard_legs(prefix, col, rig, pants_mat, shoe_mat, leg_w=0.14, leg_d=0.15, hip_z=0.28):
    # Jambe L & R relatives aux hanches (z=0 au pivot hanche)
    for side, hip in [("L", rig["hip_l"]), ("R", rig["hip_r"])]:
        add_box(f"{prefix}_Leg_{side}", col, hip, (0.0, 0.0, -0.11), (leg_w, leg_d, 0.22), pants_mat)
        add_box(f"{prefix}_Shoe_{side}", col, hip, (0.0, -0.025, -0.235), (leg_w + 0.015, leg_d + 0.05, 0.09), shoe_mat)


def add_standard_arms(prefix, col, rig, sleeve_mat, skin_mat, cuff_mat=None, arm_w=0.11, arm_len=0.25, flare_deg=14.0):
    for side, sign, sh in [("L", -1, rig["sh_l"]), ("R", 1, rig["sh_r"])]:
        ang = math.radians(flare_deg * sign)
        add_box(f"{prefix}_Arm_{side}", col, sh, (sign * 0.03, 0.0, -0.12), (arm_w, arm_w, arm_len), sleeve_mat, rot=(0, -ang, 0))
        if cuff_mat:
            add_box(f"{prefix}_Cuff_{side}", col, sh, (sign * 0.05, 0.0, -0.23), (arm_w + 0.01, arm_w + 0.01, 0.035), cuff_mat, rot=(0, -ang, 0))
        add_box(f"{prefix}_Hand_{side}", col, sh, (sign * 0.06, -0.005, -0.275), (0.09, 0.09, 0.085), skin_mat)


def add_head_and_face(prefix, col, bob, skin_mat, eye_mat, brow_mat, head_z=0.86, head_r=0.235, smile=False):
    # Tête chibi facettée
    add_ico(f"{prefix}_Head", col, bob, (0.0, 0.0, head_z), head_r, skin_mat, subdiv=2, scale=(1.04, 0.96, 1.0))
    # Oreilles
    add_box(f"{prefix}_Ear_L", col, bob, (-head_r * 1.03, 0.0, head_z - 0.01), (0.06, 0.07, 0.10), skin_mat)
    add_box(f"{prefix}_Ear_R", col, bob, (head_r * 1.03, 0.0, head_z - 0.01), (0.06, 0.07, 0.10), skin_mat)
    # Nez discret et bouche fine (pour éviter la surcharge Freestyle sur le visage)
    add_box(f"{prefix}_Eye_L", col, bob, (-0.082, -head_r * 0.92, head_z + 0.015), (0.048, 0.028, 0.038), eye_mat)
    add_box(f"{prefix}_Eye_R", col, bob, (0.082, -head_r * 0.92, head_z + 0.015), (0.048, 0.028, 0.038), eye_mat)
    # Sourcils
    add_box(f"{prefix}_Brow_L", col, bob, (-0.085, -head_r * 0.94, head_z + 0.058), (0.075, 0.025, 0.022), brow_mat)
    add_box(f"{prefix}_Brow_R", col, bob, (0.085, -head_r * 0.94, head_z + 0.058), (0.075, 0.025, 0.022), brow_mat)
    # Bouche discrète
    mouth_w = 0.07 if smile else 0.06
    add_box(f"{prefix}_Mouth", col, bob, (0.0, -head_r * 0.92, head_z - 0.085), (mouth_w, 0.02, 0.016), brow_mat)


# ==============================================================================
# 1. LE GÉNÉRAL
# ==============================================================================
def build_general():
    col = get_or_create_collection("Col_General")
    m_skin = make_mat("Gen_Skin", (0.86, 0.68, 0.56, 1.0))
    m_olive = make_mat("Gen_Olive", (0.36, 0.44, 0.25, 1.0))
    m_red = make_mat("Gen_Red", (0.72, 0.17, 0.15, 1.0))
    m_gold = make_mat("Gen_Gold", (0.88, 0.70, 0.22, 1.0))
    m_belt = make_mat("Gen_Belt", (0.20, 0.16, 0.14, 1.0))
    m_boot = make_mat("Gen_Boot", (0.16, 0.16, 0.18, 1.0))
    m_hair = make_mat("Gen_Hair", (0.76, 0.77, 0.79, 1.0))
    m_eye = make_mat("Gen_Eye", (0.12, 0.11, 0.12, 1.0))
    m_blue = make_mat("Gen_MedalBlue", (0.22, 0.42, 0.72, 1.0))

    rig = build_rig_skeleton("General", col, hip_x=0.125, shoulder_x=0.285, shoulder_z=0.55, hip_z=0.27)
    bob = rig["bob"]

    add_standard_legs("Gen", col, rig, m_olive, m_boot, leg_w=0.16, leg_d=0.17, hip_z=0.27)
    # Bandes rouges latérales pantalon
    for side, sign, hip in [("L", -1, rig["hip_l"]), ("R", 1, rig["hip_r"])]:
        add_box(f"Gen_Stripe_{side}", col, hip, (sign * 0.082, 0.0, -0.10), (0.02, 0.045, 0.20), m_red)

    # Torse large
    add_box("Gen_Torso", col, bob, (0.0, 0.0, 0.46), (0.48, 0.30, 0.36), m_olive)
    add_box("Gen_Belt", col, bob, (0.0, 0.0, 0.35), (0.50, 0.32, 0.065), m_belt)
    add_box("Gen_Buckle", col, bob, (0.0, -0.165, 0.35), (0.09, 0.03, 0.07), m_gold)
    add_box("Gen_Collar", col, bob, (0.0, 0.0, 0.64), (0.30, 0.24, 0.06), m_red)

    # Épaulettes dorées massives
    for side, sign in [("L", -1), ("R", 1)]:
        add_box(f"Gen_Epaulette_{side}", col, bob, (sign * 0.26, 0.0, 0.635), (0.16, 0.16, 0.065), m_gold, rot=(0, sign * 0.22, 0))
        add_box(f"Gen_Fringe_{side}", col, bob, (sign * 0.33, 0.0, 0.595), (0.055, 0.15, 0.08), m_gold)

    # Médailles sur le torse
    for idx, (mx, mz, mat) in enumerate([
        (-0.14, 0.52, m_gold),
        (0.06, 0.53, m_red),
        (0.12, 0.53, m_blue),
        (0.18, 0.53, m_gold),
        (0.09, 0.44, m_gold),
        (0.16, 0.44, m_red),
    ]):
        add_box(f"Gen_Medal_{idx}", col, bob, (mx, -0.162, mz), (0.05, 0.03, 0.065), mat)

    add_standard_arms("Gen", col, rig, m_olive, m_skin, cuff_mat=m_red, arm_w=0.125, arm_len=0.25, flare_deg=15.0)
    add_head_and_face("Gen", col, bob, m_skin, m_eye, m_hair, head_z=0.83, head_r=0.23)

    # Grosse moustache grise bien visible
    add_box("Gen_Mustache_L", col, bob, (-0.085, -0.25, 0.775), (0.16, 0.065, 0.065), m_hair, rot=(0, 0.16, -0.10))
    add_box("Gen_Mustache_R", col, bob, (0.085, -0.25, 0.775), (0.16, 0.065, 0.065), m_hair, rot=(0, -0.16, 0.10))
    # Cheveux gris sur les côtés
    add_box("Gen_HairBack", col, bob, (0.0, 0.06, 0.85), (0.46, 0.36, 0.18), m_hair)

    # Casquette militaire imposante (légèrement relevée pour dégager le visage)
    add_cyl("Gen_CapBand", col, bob, (0.0, 0.0, 1.01), 0.24, 0.09, m_olive, verts=12)
    add_cyl("Gen_CapRed", col, bob, (0.0, 0.0, 0.98), 0.245, 0.035, m_red, verts=12)
    add_cyl("Gen_CapCrown", col, bob, (0.0, 0.02, 1.09), 0.31, 0.12, m_olive, verts=12, rot=(-0.12, 0, 0), scale=(1.08, 1.0, 1.0))
    add_box("Gen_CapVisor", col, bob, (0.0, -0.24, 0.975), (0.32, 0.14, 0.032), m_boot, rot=(0.20, 0, 0))
    add_box("Gen_CapGold", col, bob, (0.0, -0.255, 1.06), (0.11, 0.04, 0.09), m_gold)

    animate_walk_cycle(rig, leg_deg=22.0, arm_deg=18.0, bob_z=0.02)
    return rig["root"]


# ==============================================================================
# 2. LE MINISTRE DES FINANCES
# ==============================================================================
def build_ministre():
    col = get_or_create_collection("Col_Ministre")
    m_skin = make_mat("Min_Skin", (0.87, 0.70, 0.58, 1.0))
    m_suit = make_mat("Min_Suit", (0.24, 0.24, 0.27, 1.0))
    m_shirt = make_mat("Min_Shirt", (0.90, 0.90, 0.92, 1.0))
    m_tie = make_mat("Min_Tie", (0.55, 0.14, 0.20, 1.0))
    m_shoe = make_mat("Min_Shoe", (0.13, 0.13, 0.15, 1.0))
    m_hair = make_mat("Min_Hair", (0.28, 0.28, 0.31, 1.0))
    m_silver = make_mat("Min_Silver", (0.72, 0.73, 0.75, 1.0))
    m_case = make_mat("Min_Case", (0.48, 0.29, 0.17, 1.0))
    m_brass = make_mat("Min_Brass", (0.82, 0.66, 0.26, 1.0))
    m_eye = make_mat("Min_Eye", (0.12, 0.12, 0.14, 1.0))

    rig = build_rig_skeleton("Ministre", col, hip_x=0.105, shoulder_x=0.225, shoulder_z=0.56, hip_z=0.28)
    bob = rig["bob"]

    add_standard_legs("Min", col, rig, m_suit, m_shoe, leg_w=0.135, leg_d=0.145)
    # Costume cintré
    add_box("Min_Torso", col, bob, (0.0, 0.0, 0.46), (0.38, 0.24, 0.36), m_suit)
    add_box("Min_ShirtV", col, bob, (0.0, -0.122, 0.58), (0.12, 0.03, 0.13), m_shirt)
    add_box("Min_Tie", col, bob, (0.0, -0.136, 0.555), (0.045, 0.025, 0.15), m_tie)
    add_box("Min_PocketSq", col, bob, (0.105, -0.126, 0.55), (0.055, 0.02, 0.03), m_tie)

    add_standard_arms("Min", col, rig, m_suit, m_skin, cuff_mat=m_shirt, arm_w=0.105, arm_len=0.25, flare_deg=14.0)

    # Mallette en cuir dans la main droite (côté +X, comme sur la planche)
    add_box("Min_Briefcase", col, rig["sh_r"], (0.08, -0.02, -0.40), (0.10, 0.22, 0.20), m_case)
    add_box("Min_CaseHandle", col, rig["sh_r"], (0.08, -0.02, -0.29), (0.04, 0.09, 0.04), m_case)
    add_box("Min_CaseClasp", col, rig["sh_r"], (0.132, -0.02, -0.34), (0.02, 0.05, 0.03), m_brass)

    add_head_and_face("Min", col, bob, m_skin, m_eye, m_hair, head_z=0.86, head_r=0.23, smile=True)

    # Cheveux gris-anthracite coiffés en arrière + tempes argentées
    add_ico("Min_HairTop", col, bob, (0.0, 0.025, 0.94), 0.245, m_hair, subdiv=2, scale=(1.04, 1.02, 0.88))
    add_box("Min_Temple_L", col, bob, (-0.225, -0.04, 0.89), (0.05, 0.13, 0.07), m_silver)
    add_box("Min_Temple_R", col, bob, (0.225, -0.04, 0.89), (0.05, 0.13, 0.07), m_silver)

    animate_walk_cycle(rig)
    return rig["root"]


# ==============================================================================
# 3. LE DIRECTEUR
# ==============================================================================
def build_directeur():
    col = get_or_create_collection("Col_Directeur")
    m_skin = make_mat("Dir_Skin", (0.87, 0.71, 0.59, 1.0))
    m_suit = make_mat("Dir_Suit", (0.39, 0.29, 0.21, 1.0))
    m_vest = make_mat("Dir_Vest", (0.33, 0.24, 0.17, 1.0))
    m_shirt = make_mat("Dir_Shirt", (0.90, 0.89, 0.87, 1.0))
    m_tie = make_mat("Dir_Tie", (0.22, 0.16, 0.12, 1.0))
    m_shoe = make_mat("Dir_Shoe", (0.22, 0.16, 0.12, 1.0))
    m_hair = make_mat("Dir_Hair", (0.27, 0.19, 0.14, 1.0))
    m_glass = make_mat("Dir_Glass", (0.14, 0.12, 0.12, 1.0))
    m_dossier = make_mat("Dir_Dossier", (0.78, 0.70, 0.52, 1.0))
    m_pages = make_mat("Dir_Pages", (0.92, 0.90, 0.84, 1.0))

    rig = build_rig_skeleton("Directeur", col, hip_x=0.105, shoulder_x=0.225, shoulder_z=0.56, hip_z=0.28)
    bob = rig["bob"]

    add_standard_legs("Dir", col, rig, m_suit, m_shoe, leg_w=0.135, leg_d=0.145)
    # Costume trois-pièces marron années 80
    add_box("Dir_Torso", col, bob, (0.0, 0.0, 0.46), (0.38, 0.24, 0.36), m_suit)
    add_box("Dir_Vest", col, bob, (0.0, -0.118, 0.48), (0.18, 0.03, 0.22), m_vest)
    add_box("Dir_Shirt", col, bob, (0.0, -0.124, 0.59), (0.11, 0.025, 0.10), m_shirt)
    add_box("Dir_Tie", col, bob, (0.0, -0.136, 0.56), (0.04, 0.02, 0.13), m_tie)

    add_standard_arms("Dir", col, rig, m_suit, m_skin, cuff_mat=m_shirt, arm_w=0.105, arm_len=0.25, flare_deg=14.0)

    # Dossier sous le bras (+X)
    add_box("Dir_Dossier", col, bob, (0.21, -0.02, 0.42), (0.075, 0.21, 0.24), m_dossier, rot=(0, 0.14, 0))
    add_box("Dir_DossierPages", col, bob, (0.21, -0.125, 0.42), (0.055, 0.025, 0.22), m_pages, rot=(0, 0.14, 0))

    add_head_and_face("Dir", col, bob, m_skin, m_glass, m_hair, head_z=0.86, head_r=0.23)

    # Lunettes rectangulaires bien nettes
    add_box("Dir_Glass_L", col, bob, (-0.095, -0.235, 0.875), (0.125, 0.03, 0.075), m_glass)
    add_box("Dir_Glass_R", col, bob, (0.095, -0.235, 0.875), (0.125, 0.03, 0.075), m_glass)
    add_box("Dir_Glass_Bridge", col, bob, (0.0, -0.24, 0.885), (0.07, 0.03, 0.025), m_glass)
    # Cheveux bruns bien rangés
    add_ico("Dir_HairTop", col, bob, (0.0, 0.02, 0.94), 0.245, m_hair, subdiv=2, scale=(1.04, 1.02, 0.88))

    animate_walk_cycle(rig)
    return rig["root"]


# ==============================================================================
# 4. LE BOULANGER (PATRON DU CAFÉ)
# ==============================================================================
def build_boulanger():
    col = get_or_create_collection("Col_Boulanger")
    m_skin = make_mat("Boul_Skin", (0.89, 0.71, 0.59, 1.0))
    m_shirt = make_mat("Boul_Shirt", (0.82, 0.77, 0.66, 1.0))
    m_apron = make_mat("Boul_Apron", (0.88, 0.84, 0.74, 1.0))
    m_pants = make_mat("Boul_Pants", (0.37, 0.29, 0.21, 1.0))
    m_shoe = make_mat("Boul_Shoe", (0.28, 0.20, 0.14, 1.0))
    m_hair = make_mat("Boul_Hair", (0.43, 0.28, 0.18, 1.0))
    m_mug = make_mat("Boul_Mug", (0.86, 0.83, 0.76, 1.0))
    m_coffee = make_mat("Boul_Coffee", (0.20, 0.12, 0.08, 1.0))
    m_eye = make_mat("Boul_Eye", (0.14, 0.11, 0.10, 1.0))

    rig = build_rig_skeleton("Boulanger", col, hip_x=0.105, shoulder_x=0.23, shoulder_z=0.56, hip_z=0.28)
    bob = rig["bob"]

    add_standard_legs("Boul", col, rig, m_pants, m_shoe, leg_w=0.14, leg_d=0.15)
    # Chemise + tablier crème
    add_box("Boul_Torso", col, bob, (0.0, 0.0, 0.47), (0.39, 0.25, 0.35), m_shirt)
    add_box("Boul_ApronFront", col, bob, (0.0, -0.115, 0.40), (0.36, 0.06, 0.42), m_apron)
    add_box("Boul_ApronPocket", col, bob, (0.0, -0.15, 0.32), (0.24, 0.03, 0.12), m_apron)
    add_box("Boul_ApronBow", col, bob, (0.0, 0.14, 0.37), (0.16, 0.05, 0.07), m_apron)

    # Bras (manches retroussées : haut chemise, avant-bras peau)
    for side, sign, sh in [("L", -1, rig["sh_l"]), ("R", 1, rig["sh_r"])]:
        ang = math.radians(15.0 * sign)
        add_box(f"Boul_Sleeve_{side}", col, sh, (sign * 0.025, 0.0, -0.07), (0.12, 0.12, 0.14), m_shirt, rot=(0, -ang, 0))
        add_box(f"Boul_Forearm_{side}", col, sh, (sign * 0.05, 0.0, -0.18), (0.095, 0.095, 0.13), m_skin, rot=(0, -ang, 0))
        add_box(f"Boul_Hand_{side}", col, sh, (sign * 0.06, -0.01, -0.265), (0.09, 0.09, 0.085), m_skin)

    # Tasse de café tenue devant le torse
    add_cyl("Boul_Mug", col, bob, (-0.06, -0.21, 0.46), 0.065, 0.12, m_mug, verts=10)
    add_cyl("Boul_Coffee", col, bob, (-0.06, -0.21, 0.515), 0.052, 0.02, m_coffee, verts=10)

    add_head_and_face("Boul", col, bob, m_skin, m_eye, m_hair, head_z=0.86, head_r=0.235, smile=True)

    # Moustache chaleureuse marron
    add_box("Boul_Mustache", col, bob, (0.0, -0.245, 0.785), (0.20, 0.06, 0.06), m_hair)
    # Cheveux bruns chaleureux
    add_ico("Boul_HairTop", col, bob, (0.0, 0.02, 0.945), 0.255, m_hair, subdiv=2, scale=(1.06, 1.03, 0.90))

    animate_walk_cycle(rig)
    return rig["root"]


# ==============================================================================
# 5. LE VIGILE DES ARCHIVES
# ==============================================================================
def build_vigile():
    col = get_or_create_collection("Col_Vigile")
    m_skin = make_mat("Vig_Skin", (0.86, 0.70, 0.58, 1.0))
    m_shirt = make_mat("Vig_Shirt", (0.64, 0.76, 0.85, 1.0))
    m_navy = make_mat("Vig_Navy", (0.19, 0.23, 0.32, 1.0))
    m_belt = make_mat("Vig_Belt", (0.13, 0.14, 0.17, 1.0))
    m_gold = make_mat("Vig_Gold", (0.86, 0.69, 0.24, 1.0))
    m_hair = make_mat("Vig_Hair", (0.29, 0.24, 0.20, 1.0))
    m_paper = make_mat("Vig_Paper", (0.83, 0.81, 0.75, 1.0))
    m_eye = make_mat("Vig_Eye", (0.12, 0.12, 0.14, 1.0))

    rig = build_rig_skeleton("Vigile", col, hip_x=0.105, shoulder_x=0.225, shoulder_z=0.56, hip_z=0.28)
    bob = rig["bob"]

    add_standard_legs("Vig", col, rig, m_navy, m_belt, leg_w=0.135, leg_d=0.145)
    # Chemise bleu pâle + ceinture + badge
    add_box("Vig_Torso", col, bob, (0.0, 0.0, 0.47), (0.37, 0.23, 0.34), m_shirt)
    add_box("Vig_Belt", col, bob, (0.0, 0.0, 0.31), (0.39, 0.25, 0.055), m_belt)
    add_box("Vig_Badge", col, bob, (0.10, -0.122, 0.54), (0.055, 0.025, 0.065), m_gold)
    # Trousseau de clés (Passe-Partout) à la ceinture côté -X
    add_box("Vig_Keys", col, bob, (-0.16, -0.13, 0.25), (0.065, 0.04, 0.11), m_gold)

    # Bras manches courtes
    for side, sign, sh in [("L", -1, rig["sh_l"]), ("R", 1, rig["sh_r"])]:
        ang = math.radians(14.0 * sign)
        add_box(f"Vig_Sleeve_{side}", col, sh, (sign * 0.025, 0.0, -0.06), (0.12, 0.12, 0.13), m_shirt, rot=(0, -ang, 0))
        add_box(f"Vig_ArmSkin_{side}", col, sh, (sign * 0.05, 0.0, -0.175), (0.095, 0.095, 0.14), m_skin, rot=(0, -ang, 0))
        add_box(f"Vig_Hand_{side}", col, sh, (sign * 0.06, -0.005, -0.265), (0.09, 0.09, 0.085), m_skin)

    # Journal plié sous le bras (+X)
    add_box("Vig_Newspaper", col, bob, (0.21, -0.03, 0.40), (0.085, 0.22, 0.20), m_paper, rot=(0, 0.12, 0))

    add_head_and_face("Vig", col, bob, m_skin, m_eye, m_hair, head_z=0.85, head_r=0.23)
    add_box("Vig_HairBack", col, bob, (0.0, 0.06, 0.87), (0.44, 0.34, 0.18), m_hair)

    # Casquette de vigile bleu marine + badge doré
    add_cyl("Vig_CapBand", col, bob, (0.0, 0.0, 0.99), 0.235, 0.08, m_navy, verts=12)
    add_cyl("Vig_CapCrown", col, bob, (0.0, 0.015, 1.07), 0.29, 0.11, m_navy, verts=12, rot=(-0.10, 0, 0))
    add_box("Vig_CapVisor", col, bob, (0.0, -0.24, 0.955), (0.31, 0.15, 0.032), m_belt, rot=(0.24, 0, 0))
    add_box("Vig_CapBadge", col, bob, (0.0, -0.245, 1.04), (0.08, 0.035, 0.085), m_gold)

    animate_walk_cycle(rig)
    return rig["root"]


# ==============================================================================
# 6. LE GARDIEN DU TEMPS (LE VEILLEUR / ARCHIVISTE ZÉRO)
# ==============================================================================
def build_gardien():
    col = get_or_create_collection("Col_Gardien")
    m_skin = make_mat("Gar_Skin", (0.85, 0.70, 0.59, 1.0))
    m_coat = make_mat("Gar_Coat", (0.43, 0.48, 0.50, 1.0))
    m_vest = make_mat("Gar_Vest", (0.47, 0.43, 0.37, 1.0))
    m_pants = make_mat("Gar_Pants", (0.24, 0.23, 0.23, 1.0))
    m_shirt = make_mat("Gar_Shirt", (0.86, 0.84, 0.78, 1.0))
    m_tie = make_mat("Gar_Tie", (0.18, 0.18, 0.19, 1.0))
    m_hair = make_mat("Gar_Hair", (0.36, 0.37, 0.39, 1.0))
    m_silver = make_mat("Gar_Silver", (0.72, 0.73, 0.75, 1.0))
    m_book = make_mat("Gar_Book", (0.48, 0.33, 0.21, 1.0))
    m_pages = make_mat("Gar_Pages", (0.88, 0.84, 0.73, 1.0))
    m_eye = make_mat("Gar_Eye", (0.13, 0.12, 0.12, 1.0))

    rig = build_rig_skeleton("Gardien", col, hip_x=0.105, shoulder_x=0.23, shoulder_z=0.56, hip_z=0.28)
    bob = rig["bob"]

    add_standard_legs("Gar", col, rig, m_pants, m_tie, leg_w=0.135, leg_d=0.145)
    # Manteau long gris ardoise ouvert sur gilet
    add_box("Gar_Torso", col, bob, (0.0, 0.0, 0.46), (0.40, 0.25, 0.36), m_coat)
    add_box("Gar_CoatSkirt_L", col, bob, (-0.13, 0.02, 0.22), (0.16, 0.24, 0.22), m_coat)
    add_box("Gar_CoatSkirt_R", col, bob, (0.13, 0.02, 0.22), (0.16, 0.24, 0.22), m_coat)
    add_box("Gar_CoatBack", col, bob, (0.0, 0.11, 0.22), (0.40, 0.06, 0.24), m_coat)
    add_box("Gar_Vest", col, bob, (0.0, -0.12, 0.47), (0.18, 0.03, 0.24), m_vest)
    add_box("Gar_Shirt", col, bob, (0.0, -0.125, 0.59), (0.11, 0.025, 0.09), m_shirt)
    add_box("Gar_Tie", col, bob, (0.0, -0.138, 0.56), (0.04, 0.02, 0.13), m_tie)

    add_standard_arms("Gar", col, rig, m_coat, m_skin, cuff_mat=m_shirt, arm_w=0.11, arm_len=0.25, flare_deg=14.0)

    # Épais registre sous le bras (+X)
    add_box("Gar_Register", col, bob, (0.22, -0.02, 0.40), (0.095, 0.22, 0.25), m_book, rot=(0, 0.14, 0))
    add_box("Gar_RegPages", col, bob, (0.22, -0.13, 0.40), (0.072, 0.03, 0.23), m_pages, rot=(0, 0.14, 0))

    add_head_and_face("Gar", col, bob, m_skin, m_eye, m_hair, head_z=0.86, head_r=0.23)
    # Cheveux gris coiffés en mèches + tempes argentées
    add_ico("Gar_HairTop", col, bob, (0.0, 0.025, 0.945), 0.245, m_hair, subdiv=2, scale=(1.05, 1.03, 0.89))
    add_box("Gar_Silver_L", col, bob, (-0.225, -0.04, 0.89), (0.05, 0.13, 0.07), m_silver)
    add_box("Gar_Silver_R", col, bob, (0.225, -0.04, 0.89), (0.05, 0.13, 0.07), m_silver)

    animate_walk_cycle(rig)
    return rig["root"]


def set_only_collection_visible(target_col_name):
    for col in bpy.data.collections:
        hide = (col.name != target_col_name)
        col.hide_render = hide
        col.hide_viewport = hide


def build_and_export_all():
    clear_scene_safely()
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 4

    specs = [
        ("General", "Col_General", "general", (0.0, 0.0, 0.62), 1.32),
        ("Ministre", "Col_Ministre", "ministre", (0.0, 0.0, 0.58), 1.24),
        ("Directeur", "Col_Directeur", "directeur", (0.0, 0.0, 0.58), 1.24),
        ("Boulanger", "Col_Boulanger", "boulanger", (0.0, 0.0, 0.58), 1.24),
        ("Vigile", "Col_Vigile", "vigile", (0.0, 0.0, 0.61), 1.30),
        ("Gardien", "Col_Gardien", "gardien", (0.0, 0.0, 0.58), 1.24),
    ]

    build_general()
    build_ministre()
    build_directeur()
    build_boulanger()
    build_vigile()
    build_gardien()

    os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)

    exported = []
    for obj_name, col_name, prefix, cam_target, ortho_scale in specs:
        set_only_collection_visible(col_name)
        setup_pixel_art_scene(
            tiles_w=1,
            tiles_h=1,
            ppu=64,
            cam_target=cam_target,
            tilt_deg=58.0,
            enable_outline=True,
            line_thickness=1.1,
        )
        bpy.data.cameras["PixelCam"].ortho_scale = ortho_scale
        # render_spritesheet appelle setup_pixel_art_scene en interne -> on patch ortho_scale juste après via un helper léger
        sheet = render_spritesheet_with_ortho(obj_name, prefix, cam_target, ortho_scale)
        exported.append(sheet)

    # Rendre toutes les collections visibles et disposer les persos en ligne dans le .blend pour inspection facile
    for idx, (obj_name, col_name, _, _, _) in enumerate(specs):
        col = bpy.data.collections[col_name]
        col.hide_render = False
        col.hide_viewport = False
        bpy.data.objects[obj_name].location = ((idx - 2.5) * 1.4, 0.0, 0.0)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    return exported


def render_spritesheet_with_ortho(target_obj_name, prefix, cam_target, ortho_scale):
    """Enveloppe render_spritesheet tout en respectant un ortho_scale ajusté aux chapeaux."""
    orig_setup = setup_pixel_art.setup_pixel_art_scene

    def _patched_setup(*args, **kwargs):
        orig_setup(*args, **kwargs)
        bpy.data.cameras["PixelCam"].ortho_scale = ortho_scale

    setup_pixel_art.setup_pixel_art_scene = _patched_setup
    try:
        return render_spritesheet(
            target_obj_name,
            prefix=prefix,
            frame_start=1,
            frame_end=4,
            tiles_w=1,
            tiles_h=1,
            ppu=64,
            cam_target=cam_target,
            out_dir=SPRITES_OUT,
            tilt_deg=58.0,
            line_thickness=1.1,
        )
    finally:
        setup_pixel_art.setup_pixel_art_scene = orig_setup


if __name__ == "__main__":
    build_and_export_all()
