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
from setup_pixel_art import create_pixel_toon_material, setup_pixel_art_scene

BLEND_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/blender/coquilles_et_props.blend"
SHELLS_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/sprites/shells"
PROPS_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/sprites/props"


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


def make_mat(name, rgba, shadow=0.65, hi=1.15):
    return create_pixel_toon_material(name, base_color=rgba, shadow_factor=shadow, highlight_factor=hi)


def create_empty(name, col, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    e.location = loc
    link_to_col(e, col)
    return e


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


def add_cyl(name, col, parent, loc, radius, depth, mat, verts=12, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    obj.parent = parent
    link_to_col(obj, col)
    return obj


# ==============================================================================
# COQUILLES VIDES (teintes neutres pour Modulate dans Godot)
# ==============================================================================
def build_room_shell(name, col_name, width_tiles, depth_tiles, num_windows=1):
    col = get_or_create_collection(col_name)
    root = create_empty(name, col)

    # Matériaux neutres clairs -> faciles à teinter via Modulate dans Godot
    m_floor = make_mat(f"{name}_Floor", (0.82, 0.80, 0.76, 1.0))
    m_wall = make_mat(f"{name}_Wall", (0.88, 0.87, 0.84, 1.0))
    m_wall_top = make_mat(f"{name}_WallTop", (0.34, 0.34, 0.36, 1.0))
    m_trim = make_mat(f"{name}_Trim", (0.66, 0.63, 0.58, 1.0))
    m_glass = make_mat(f"{name}_Glass", (0.58, 0.68, 0.74, 1.0))
    m_door_mat = make_mat(f"{name}_Threshold", (0.54, 0.44, 0.34, 1.0))

    w = float(width_tiles)
    d = float(depth_tiles)
    wall_t = 0.22
    wall_h = 1.55

    # Sol
    add_box(f"{name}_Sol", col, root, (0.0, 0.0, -0.05), (w, d, 0.10), m_floor)

    # Mur Nord (fond)
    add_box(f"{name}_MurNord", col, root, (0.0, d / 2.0 - wall_t / 2.0, wall_h / 2.0), (w, wall_t, wall_h), m_wall)
    add_box(f"{name}_PlintheNord", col, root, (0.0, d / 2.0 - wall_t - 0.02, 0.09), (w - 2 * wall_t, 0.05, 0.18), m_trim)
    add_box(f"{name}_CapNord", col, root, (0.0, d / 2.0 - wall_t / 2.0, wall_h + 0.03), (w + 0.04, wall_t + 0.04, 0.06), m_wall_top)

    # Mur Ouest & Est (légèrement plus bas vers l'avant pour une bonne visibilité RPG)
    for side, sign in [("Ouest", -1), ("Est", 1)]:
        add_box(f"{name}_Mur{side}", col, root, (sign * (w / 2.0 - wall_t / 2.0), 0.0, wall_h / 2.0), (wall_t, d, wall_h), m_wall)
        add_box(f"{name}_Cap{side}", col, root, (sign * (w / 2.0 - wall_t / 2.0), 0.0, wall_h + 0.03), (wall_t + 0.04, d + 0.04, 0.06), m_wall_top)

    # Muret bas Sud avec ouverture de porte au centre
    door_w = 1.0
    side_len = (w - door_w) / 2.0
    low_h = 0.32
    for side, sign in [("SudL", -1), ("SudR", 1)]:
        cx = sign * (door_w / 2.0 + side_len / 2.0)
        add_box(f"{name}_Mur{side}", col, root, (cx, -d / 2.0 + wall_t / 2.0, low_h / 2.0), (side_len, wall_t, low_h), m_wall_top)
    # Seuil / paillasson discret à l'entrée
    add_box(f"{name}_Seuil", col, root, (0.0, -d / 2.0 + 0.20, 0.015), (0.86, 0.36, 0.03), m_door_mat)

    # Fenêtre(s) sur le mur nord
    win_xs = [0.0] if num_windows == 1 else [-w * 0.25, w * 0.25]
    for idx, wx in enumerate(win_xs):
        wy = d / 2.0 - wall_t - 0.015
        add_box(f"{name}_WinFrame_{idx}", col, root, (wx, wy, 0.96), (0.96, 0.06, 0.68), m_trim)
        add_box(f"{name}_WinGlass_{idx}", col, root, (wx, wy - 0.015, 0.96), (0.82, 0.04, 0.54), m_glass)
        add_box(f"{name}_WinBarV_{idx}", col, root, (wx, wy - 0.025, 0.96), (0.05, 0.04, 0.56), m_trim)
        add_box(f"{name}_WinBarH_{idx}", col, root, (wx, wy - 0.025, 0.96), (0.84, 0.04, 0.05), m_trim)

    return root


def build_alley_shell():
    """Coquille C : Ruelle / Impasse 6x3 tuiles entre deux immeubles."""
    name = "Coquille_C_Ruelle_6x3"
    col = get_or_create_collection("Col_Coquille_C")
    root = create_empty(name, col)

    m_asphalt = make_mat("Alley_Asphalt", (0.48, 0.49, 0.52, 1.0))
    m_curb = make_mat("Alley_Curb", (0.68, 0.67, 0.64, 1.0))
    m_brick = make_mat("Alley_Brick", (0.72, 0.66, 0.60, 1.0))
    m_wall_top = make_mat("Alley_WallTop", (0.32, 0.33, 0.36, 1.0))
    m_pipe = make_mat("Alley_Pipe", (0.38, 0.40, 0.43, 1.0))
    m_door = make_mat("Alley_ServiceDoor", (0.36, 0.40, 0.38, 1.0))

    w, d = 6.0, 3.0
    wall_t = 0.25
    wall_h = 1.75

    # Chaussée de ruelle
    add_box("Alley_Ground", col, root, (0.0, 0.0, -0.05), (w, d, 0.10), m_asphalt)
    # Bordures de trottoir nord et sud
    add_box("Alley_SidewalkN", col, root, (0.0, d / 2.0 - 0.45, 0.03), (w, 0.55, 0.08), m_curb)
    add_box("Alley_SidewalkS", col, root, (0.0, -d / 2.0 + 0.22, 0.03), (w, 0.44, 0.08), m_curb)

    # Mur de façade d'immeuble au fond (Nord)
    add_box("Alley_BackWall", col, root, (0.0, d / 2.0 - wall_t / 2.0, wall_h / 2.0), (w, wall_t, wall_h), m_brick)
    add_box("Alley_BackCap", col, root, (0.0, d / 2.0 - wall_t / 2.0, wall_h + 0.03), (w + 0.04, wall_t + 0.04, 0.06), m_wall_top)

    # Mur d'impasse à gauche (Ouest) — laisse l'Est ouvert pour déboucher sur la rue
    add_box("Alley_EndWall", col, root, (-w / 2.0 + wall_t / 2.0, 0.0, wall_h / 2.0), (wall_t, d, wall_h), m_brick)
    add_box("Alley_EndCap", col, root, (-w / 2.0 + wall_t / 2.0, 0.0, wall_h + 0.03), (wall_t + 0.04, d + 0.04, 0.06), m_wall_top)

    # Porte de service discrète + tuyau de gouttière
    add_box("Alley_ServiceDoor", col, root, (-1.1, d / 2.0 - wall_t - 0.02, 0.65), (0.85, 0.07, 1.22), m_door)
    add_cyl("Alley_DrainPipe", col, root, (1.6, d / 2.0 - wall_t - 0.06, wall_h / 2.0), 0.065, wall_h, m_pipe, verts=8)
    return root


# ==============================================================================
# KIT DE 11 PROPS INDIVIDUELS
# ==============================================================================
def build_prop_lit():
    col = get_or_create_collection("Col_Prop_Lit")
    root = create_empty("Prop_Lit", col)
    m_wood = make_mat("PropLit_Wood", (0.52, 0.36, 0.23, 1.0))
    m_sheet = make_mat("PropLit_Sheet", (0.88, 0.86, 0.82, 1.0))
    m_blanket = make_mat("PropLit_Blanket", (0.44, 0.56, 0.64, 1.0))

    add_box("Lit_Frame", col, root, (0.0, 0.0, 0.20), (1.72, 0.84, 0.24), m_wood)
    add_box("Lit_Headboard", col, root, (-0.82, 0.0, 0.44), (0.10, 0.86, 0.64), m_wood)
    add_box("Lit_Footboard", col, root, (0.82, 0.0, 0.30), (0.08, 0.86, 0.38), m_wood)
    add_box("Lit_Mattress", col, root, (0.0, 0.0, 0.35), (1.56, 0.76, 0.16), m_sheet)
    add_box("Lit_Blanket", col, root, (0.24, 0.0, 0.39), (1.08, 0.78, 0.14), m_blanket)
    add_box("Lit_Pillow", col, root, (-0.54, 0.0, 0.46), (0.34, 0.58, 0.12), m_sheet)
    return root


def build_prop_bureau():
    col = get_or_create_collection("Col_Prop_Bureau")
    root = create_empty("Prop_Bureau", col)
    m_wood = make_mat("PropBur_Wood", (0.50, 0.34, 0.21, 1.0))
    m_dark = make_mat("PropBur_Dark", (0.38, 0.25, 0.15, 1.0))
    m_paper = make_mat("PropBur_Paper", (0.91, 0.89, 0.83, 1.0))
    m_brass = make_mat("PropBur_Brass", (0.82, 0.68, 0.26, 1.0))

    add_box("Bur_Top", col, root, (0.0, 0.0, 0.66), (1.62, 0.78, 0.08), m_wood)
    add_box("Bur_DrawerBoxL", col, root, (-0.54, 0.0, 0.33), (0.44, 0.70, 0.58), m_dark)
    add_box("Bur_DrawerBoxR", col, root, (0.54, 0.0, 0.33), (0.44, 0.70, 0.58), m_dark)
    add_box("Bur_Back", col, root, (0.0, 0.30, 0.38), (1.50, 0.06, 0.48), m_dark)
    for sx in (-0.54, 0.54):
        for dz in (0.20, 0.44):
            add_box(f"Bur_Handle_{sx}_{dz}", col, root, (sx, -0.36, dz), (0.14, 0.04, 0.04), m_brass)
    add_box("Bur_Papers", col, root, (-0.32, -0.05, 0.72), (0.32, 0.26, 0.04), m_paper, rot=(0, 0, 0.15))
    add_box("Bur_Book", col, root, (0.38, 0.06, 0.73), (0.28, 0.22, 0.06), m_dark, rot=(0, 0, -0.10))
    return root


def build_prop_chaise():
    col = get_or_create_collection("Col_Prop_Chaise")
    root = create_empty("Prop_Chaise", col)
    m_wood = make_mat("PropCh_Wood", (0.54, 0.37, 0.23, 1.0))
    m_pad = make_mat("PropCh_Pad", (0.58, 0.24, 0.22, 1.0))

    add_box("Ch_Seat", col, root, (0.0, 0.0, 0.36), (0.48, 0.46, 0.07), m_wood)
    add_box("Ch_Pad", col, root, (0.0, 0.0, 0.41), (0.42, 0.40, 0.05), m_pad)
    add_box("Ch_Back", col, root, (0.0, 0.20, 0.64), (0.48, 0.07, 0.50), m_wood)
    for lx in (-0.19, 0.19):
        for ly in (-0.18, 0.18):
            add_box(f"Ch_Leg_{lx}_{ly}", col, root, (lx, ly, 0.17), (0.07, 0.07, 0.34), m_wood)
    return root


def build_prop_pile_cartons():
    col = get_or_create_collection("Col_Prop_Cartons")
    root = create_empty("Prop_PileCartons", col)
    m_card = make_mat("PropBox_Card", (0.68, 0.53, 0.35, 1.0))
    m_tape = make_mat("PropBox_Tape", (0.82, 0.74, 0.56, 1.0))

    add_box("Box_1", col, root, (-0.12, 0.05, 0.20), (0.46, 0.42, 0.38), m_card, rot=(0, 0, 0.08))
    add_box("Box_1_Tape", col, root, (-0.12, 0.05, 0.395), (0.47, 0.08, 0.02), m_tape, rot=(0, 0, 0.08))
    add_box("Box_2", col, root, (0.20, -0.10, 0.16), (0.36, 0.34, 0.30), m_card, rot=(0, 0, -0.18))
    add_box("Box_3", col, root, (-0.06, 0.02, 0.54), (0.38, 0.34, 0.30), m_card, rot=(0, 0, -0.12))
    add_box("Box_3_Tape", col, root, (-0.06, 0.02, 0.695), (0.39, 0.07, 0.02), m_tape, rot=(0, 0, -0.12))
    return root


def build_prop_lampe():
    col = get_or_create_collection("Col_Prop_Lampe")
    root = create_empty("Prop_Lampe", col)
    m_brass = make_mat("PropLamp_Brass", (0.68, 0.56, 0.28, 1.0))
    m_shade = make_mat("PropLamp_Shade", (0.92, 0.82, 0.56, 1.0))

    add_cyl("Lamp_Base", col, root, (0.0, 0.0, 0.04), 0.18, 0.07, m_brass, verts=10)
    add_cyl("Lamp_Pole", col, root, (0.0, 0.0, 0.45), 0.035, 0.80, m_brass, verts=8)
    add_cyl("Lamp_Shade", col, root, (0.0, 0.0, 0.88), 0.22, 0.28, m_shade, verts=10)
    return root


def build_prop_armoire():
    col = get_or_create_collection("Col_Prop_Armoire")
    root = create_empty("Prop_Armoire", col)
    m_wood = make_mat("PropArm_Wood", (0.44, 0.30, 0.19, 1.0))
    m_trim = make_mat("PropArm_Trim", (0.34, 0.23, 0.15, 1.0))
    m_knob = make_mat("PropArm_Knob", (0.84, 0.69, 0.28, 1.0))

    add_box("Arm_Body", col, root, (0.0, 0.0, 0.72), (0.82, 0.52, 1.38), m_wood)
    add_box("Arm_Cornice", col, root, (0.0, 0.0, 1.43), (0.88, 0.58, 0.09), m_trim)
    add_box("Arm_DoorLine", col, root, (0.0, -0.265, 0.72), (0.03, 0.02, 1.24), m_trim)
    add_box("Arm_KnobL", col, root, (-0.07, -0.28, 0.72), (0.04, 0.04, 0.08), m_knob)
    add_box("Arm_KnobR", col, root, (0.07, -0.28, 0.72), (0.04, 0.04, 0.08), m_knob)
    return root


def build_prop_poubelle():
    col = get_or_create_collection("Col_Prop_Poubelle")
    root = create_empty("Prop_Poubelle", col)
    m_metal = make_mat("PropBin_Metal", (0.46, 0.49, 0.52, 1.0))
    m_dark = make_mat("PropBin_Dark", (0.30, 0.32, 0.35, 1.0))

    add_cyl("Bin_Body", col, root, (0.0, 0.0, 0.34), 0.22, 0.66, m_metal, verts=10)
    add_cyl("Bin_Lid", col, root, (0.0, 0.0, 0.69), 0.25, 0.08, m_dark, verts=10)
    add_box("Bin_Handle", col, root, (0.0, 0.0, 0.76), (0.14, 0.04, 0.06), m_dark)
    return root


def build_prop_bouche_egout():
    col = get_or_create_collection("Col_Prop_Egout")
    root = create_empty("Prop_BoucheEgout", col)
    m_iron = make_mat("PropMan_Iron", (0.36, 0.38, 0.41, 1.0))
    m_ring = make_mat("PropMan_Ring", (0.26, 0.28, 0.30, 1.0))

    add_cyl("Man_Outer", col, root, (0.0, 0.0, 0.02), 0.36, 0.04, m_ring, verts=14)
    add_cyl("Man_Inner", col, root, (0.0, 0.0, 0.035), 0.30, 0.03, m_iron, verts=14)
    add_box("Man_Cross1", col, root, (0.0, 0.0, 0.055), (0.46, 0.05, 0.02), m_ring)
    add_box("Man_Cross2", col, root, (0.0, 0.0, 0.055), (0.05, 0.46, 0.02), m_ring)
    return root


def build_prop_kiosque():
    col = get_or_create_collection("Col_Prop_Kiosque")
    root = create_empty("Prop_Kiosque", col)
    m_green = make_mat("PropKio_Green", (0.22, 0.42, 0.32, 1.0))
    m_cream = make_mat("PropKio_Cream", (0.86, 0.83, 0.75, 1.0))
    m_red = make_mat("PropKio_Red", (0.72, 0.24, 0.22, 1.0))
    m_dark = make_mat("PropKio_Dark", (0.18, 0.20, 0.22, 1.0))
    m_paper = make_mat("PropKio_Paper", (0.90, 0.88, 0.82, 1.0))

    # Corps du kiosque à journaux
    add_box("Kio_Base", col, root, (0.0, 0.0, 0.50), (2.20, 1.20, 0.98), m_green)
    add_box("Kio_WindowBack", col, root, (0.0, -0.56, 0.92), (1.70, 0.10, 0.55), m_dark)
    add_box("Kio_Counter", col, root, (0.0, -0.68, 0.62), (1.92, 0.28, 0.08), m_cream)
    # Piles de journaux sur le comptoir
    add_box("Kio_Stack1", col, root, (-0.52, -0.70, 0.70), (0.34, 0.22, 0.10), m_paper)
    add_box("Kio_Stack2", col, root, (0.0, -0.70, 0.70), (0.34, 0.22, 0.10), m_paper)
    add_box("Kio_Stack3", col, root, (0.52, -0.70, 0.70), (0.34, 0.22, 0.10), m_paper)
    # Toit + auvent rayé rouge/crème
    add_box("Kio_Roof", col, root, (0.0, 0.0, 1.32), (2.42, 1.44, 0.24), m_green)
    add_box("Kio_RoofTop", col, root, (0.0, 0.0, 1.48), (2.10, 1.12, 0.12), m_dark)
    for idx in range(7):
        ax = -0.90 + idx * 0.30
        mat = m_red if idx % 2 == 0 else m_cream
        add_box(f"Kio_Awning_{idx}", col, root, (ax, -0.82, 1.18), (0.29, 0.42, 0.08), mat, rot=(0.35, 0, 0))
    return root


def build_prop_banc():
    col = get_or_create_collection("Col_Prop_Banc")
    root = create_empty("Prop_Banc", col)
    m_wood = make_mat("PropBnc_Wood", (0.58, 0.39, 0.24, 1.0))
    m_iron = make_mat("PropBnc_Iron", (0.22, 0.24, 0.26, 1.0))

    add_box("Bnc_Seat", col, root, (0.0, -0.04, 0.34), (1.56, 0.42, 0.07), m_wood)
    add_box("Bnc_Back", col, root, (0.0, 0.18, 0.60), (1.56, 0.07, 0.34), m_wood, rot=(-0.12, 0, 0))
    for sx in (-0.64, 0.64):
        add_box(f"Bnc_Leg_{sx}", col, root, (sx, 0.0, 0.22), (0.08, 0.46, 0.42), m_iron)
        add_box(f"Bnc_Arm_{sx}", col, root, (sx, 0.02, 0.48), (0.08, 0.44, 0.06), m_iron)
    return root


def build_prop_tv80():
    col = get_or_create_collection("Col_Prop_TV80")
    root = create_empty("Prop_TV80", col)
    m_case = make_mat("PropTV_Case", (0.38, 0.31, 0.26, 1.0))
    m_screen = make_mat("PropTV_Screen", (0.42, 0.56, 0.58, 1.0))
    m_dark = make_mat("PropTV_Dark", (0.18, 0.18, 0.20, 1.0))
    m_dial = make_mat("PropTV_Dial", (0.80, 0.78, 0.72, 1.0))

    # Meuble TV cathodique années 80 + antenne en V
    add_box("TV_Body", col, root, (0.0, 0.0, 0.34), (0.64, 0.48, 0.52), m_case)
    add_box("TV_Screen", col, root, (-0.06, -0.245, 0.36), (0.42, 0.04, 0.36), m_screen)
    add_box("TV_Panel", col, root, (0.22, -0.245, 0.36), (0.10, 0.03, 0.36), m_dark)
    add_cyl("TV_Dial1", col, root, (0.22, -0.265, 0.44), 0.03, 0.03, m_dial, verts=8, rot=(math.radians(90), 0, 0))
    add_cyl("TV_Dial2", col, root, (0.22, -0.265, 0.34), 0.03, 0.03, m_dial, verts=8, rot=(math.radians(90), 0, 0))
    add_cyl("TV_AntL", col, root, (-0.12, 0.0, 0.74), 0.014, 0.38, m_dark, verts=6, rot=(0, math.radians(-28), 0))
    add_cyl("TV_AntR", col, root, (0.12, 0.0, 0.74), 0.014, 0.38, m_dark, verts=6, rot=(0, math.radians(28), 0))
    for lx in (-0.24, 0.24):
        for ly in (-0.16, 0.16):
            add_box(f"TV_Foot_{lx}_{ly}", col, root, (lx, ly, 0.04), (0.07, 0.07, 0.08), m_dark)
    return root


def set_only_collection_visible(target_col_name):
    for col in bpy.data.collections:
        hide = (col.name != target_col_name)
        col.hide_render = hide
        col.hide_viewport = hide


def render_single_asset(col_name, out_file, tiles_w, tiles_h, cam_target, ortho_scale, line_thickness=1.2):
    set_only_collection_visible(col_name)
    setup_pixel_art_scene(
        tiles_w=tiles_w,
        tiles_h=tiles_h,
        ppu=64,
        cam_target=cam_target,
        tilt_deg=58.0,
        enable_outline=True,
        line_thickness=line_thickness,
    )
    bpy.data.cameras["PixelCam"].ortho_scale = ortho_scale
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    bpy.context.scene.render.filepath = out_file
    bpy.ops.render.render(write_still=True)
    return out_file


def build_and_export_all():
    clear_scene_safely()

    # 1. Build 3 shells
    build_room_shell("Coquille_A_Studio_4x4", "Col_Coquille_A", 4, 4, num_windows=1)
    build_room_shell("Coquille_B_Piece_6x4", "Col_Coquille_B", 6, 4, num_windows=2)
    build_alley_shell()

    # 2. Build 11 props
    build_prop_lit()
    build_prop_bureau()
    build_prop_chaise()
    build_prop_pile_cartons()
    build_prop_lampe()
    build_prop_armoire()
    build_prop_poubelle()
    build_prop_bouche_egout()
    build_prop_kiosque()
    build_prop_banc()
    build_prop_tv80()

    os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)

    shell_specs = [
        ("Col_Coquille_A", os.path.join(SHELLS_OUT, "coquille_a_studio_4x4.png"), 4, 4, (0.0, 0.25, 0.45), 4.6, 1.3),
        ("Col_Coquille_B", os.path.join(SHELLS_OUT, "coquille_b_piece_6x4.png"), 6, 4, (0.0, 0.25, 0.45), 6.5, 1.3),
        ("Col_Coquille_C", os.path.join(SHELLS_OUT, "coquille_c_ruelle_6x3.png"), 6, 3, (0.0, 0.35, 0.58), 7.6, 1.3),
    ]

    prop_specs = [
        ("Col_Prop_Lit", os.path.join(PROPS_OUT, "prop_lit.png"), 2, 1, (0.0, 0.0, 0.34), 2.55, 1.1),
        ("Col_Prop_Bureau", os.path.join(PROPS_OUT, "prop_bureau.png"), 2, 1, (0.0, 0.0, 0.38), 2.0, 1.1),
        ("Col_Prop_Chaise", os.path.join(PROPS_OUT, "prop_chaise.png"), 1, 1, (0.0, 0.0, 0.42), 1.05, 1.1),
        ("Col_Prop_Cartons", os.path.join(PROPS_OUT, "prop_pile_cartons.png"), 1, 1, (0.0, 0.0, 0.36), 1.05, 1.1),
        ("Col_Prop_Lampe", os.path.join(PROPS_OUT, "prop_lampe.png"), 1, 1, (0.0, 0.0, 0.54), 1.18, 1.1),
        ("Col_Prop_Armoire", os.path.join(PROPS_OUT, "prop_armoire.png"), 1, 2, (0.0, 0.0, 0.74), 1.95, 1.1),
        ("Col_Prop_Poubelle", os.path.join(PROPS_OUT, "prop_poubelle.png"), 1, 1, (0.0, 0.0, 0.40), 1.05, 1.1),
        ("Col_Prop_Egout", os.path.join(PROPS_OUT, "prop_bouche_egout.png"), 1, 1, (0.0, 0.0, 0.04), 1.0, 1.1),
        ("Col_Prop_Kiosque", os.path.join(PROPS_OUT, "prop_kiosque.png"), 3, 2, (0.0, -0.05, 0.80), 3.75, 1.2),
        ("Col_Prop_Banc", os.path.join(PROPS_OUT, "prop_banc.png"), 2, 1, (0.0, 0.0, 0.36), 1.95, 1.1),
        ("Col_Prop_TV80", os.path.join(PROPS_OUT, "prop_tv_annees80.png"), 1, 1, (0.0, 0.0, 0.45), 1.15, 1.1),
    ]

    exported_shells = [render_single_asset(*s) for s in shell_specs]
    exported_props = [render_single_asset(*p) for p in prop_specs]

    # Disposer proprement tous les objets dans le .blend pour inspection facile
    for col in bpy.data.collections:
        col.hide_render = False
        col.hide_viewport = False
    bpy.data.objects["Coquille_A_Studio_4x4"].location = (-7.0, 4.0, 0.0)
    bpy.data.objects["Coquille_B_Piece_6x4"].location = (0.0, 4.0, 0.0)
    bpy.data.objects["Coquille_C_Ruelle_6x3"].location = (8.0, 4.0, 0.0)

    prop_roots = [
        "Prop_Lit", "Prop_Bureau", "Prop_Chaise", "Prop_PileCartons",
        "Prop_Lampe", "Prop_Armoire", "Prop_Poubelle", "Prop_BoucheEgout",
        "Prop_Kiosque", "Prop_Banc", "Prop_TV80",
    ]
    for idx, pname in enumerate(prop_roots):
        bpy.data.objects[pname].location = ((idx - 5) * 2.4, -3.5, 0.0)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    return {"shells": exported_shells, "props": exported_props}


if __name__ == "__main__":
    build_and_export_all()
