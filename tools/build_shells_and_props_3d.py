import bpy
import bmesh
import math
import os

BLEND_OUT = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/blender/coquilles_et_props_3d.blend"
SHELLS_GLB_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/shells"
PROPS_GLB_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/props"
PREVIEW_DIR = "/Users/kone/Documents/Jeux vidéo/valcorne-/assets/models/previews"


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


def get_or_create_col(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_only(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_pbr_mat(name, rgba, roughness=0.78, metallic=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_empty(name, col, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.35
    e.location = loc
    link_only(e, col)
    return e


def add_box(name, col, parent, loc, size, mat, bevel=0.015, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts[:])
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    obj.parent = parent
    link_only(obj, col)
    return obj


def add_cyl(name, col, parent, loc, r_bot, r_top, depth, mat, segs=10, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_bot, radius2=r_top, depth=depth)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    obj.parent = parent
    link_only(obj, col)
    return obj


# ==============================================================================
# 3 COQUILLES VIDES 3D (échelle réelle en mètres pour persos ~1.65m)
# ==============================================================================
def build_room_shell_3d(name, col_name, w, d, num_windows=1):
    col = get_or_create_col(col_name)
    root = create_empty(name, col)

    m_floor = make_pbr_mat(f"{name}_Floor", (0.78, 0.75, 0.70, 1.0), roughness=0.82)
    m_wall = make_pbr_mat(f"{name}_Wall", (0.87, 0.86, 0.83, 1.0), roughness=0.85)
    m_cap = make_pbr_mat(f"{name}_WallCap", (0.30, 0.31, 0.34, 1.0), roughness=0.75)
    m_trim = make_pbr_mat(f"{name}_Trim", (0.62, 0.58, 0.52, 1.0), roughness=0.75)
    m_glass = make_pbr_mat(f"{name}_Glass", (0.55, 0.68, 0.76, 1.0), roughness=0.20)
    m_mat = make_pbr_mat(f"{name}_Threshold", (0.52, 0.41, 0.30, 1.0), roughness=0.85)

    wall_t = 0.28
    wall_h = 3.0

    # Sol
    add_box(f"{name}_Floor", col, root, (0, 0, -0.08), (w, d, 0.16), m_floor, bevel=0.01)

    # Mur Nord + plinthe + chapeau
    add_box(f"{name}_WallN", col, root, (0, d / 2 - wall_t / 2, wall_h / 2), (w, wall_t, wall_h), m_wall, bevel=0.01)
    add_box(f"{name}_PlintheN", col, root, (0, d / 2 - wall_t - 0.02, 0.11), (w - 2 * wall_t, 0.05, 0.22), m_trim, bevel=0.008)
    add_box(f"{name}_CapN", col, root, (0, d / 2 - wall_t / 2, wall_h + 0.04), (w + 0.06, wall_t + 0.06, 0.08), m_cap, bevel=0.01)

    # Murs Est & Ouest
    for side, s in [("W", -1), ("E", 1)]:
        add_box(f"{name}_Wall{side}", col, root, (s * (w / 2 - wall_t / 2), 0, wall_h / 2), (wall_t, d, wall_h), m_wall, bevel=0.01)
        add_box(f"{name}_Plinthe{side}", col, root, (s * (w / 2 - wall_t - 0.02), 0, 0.11), (0.05, d - 2 * wall_t, 0.22), m_trim, bevel=0.008)
        add_box(f"{name}_Cap{side}", col, root, (s * (w / 2 - wall_t / 2), 0, wall_h + 0.04), (wall_t + 0.06, d + 0.06, 0.08), m_cap, bevel=0.01)

    # Muret bas Sud (coupe maquette 3D) avec passage de porte central
    door_w = 1.4
    seg_w = (w - door_w) / 2.0
    low_h = 0.45
    for side, s in [("SL", -1), ("SR", 1)]:
        cx = s * (door_w / 2.0 + seg_w / 2.0)
        add_box(f"{name}_Wall{side}", col, root, (cx, -d / 2 + wall_t / 2, low_h / 2), (seg_w, wall_t, low_h), m_cap, bevel=0.01)
    add_box(f"{name}_Paillasson", col, root, (0, -d / 2 + 0.35, 0.02), (1.15, 0.55, 0.04), m_mat, bevel=0.008)

    # Fenêtre(s) mur nord
    win_xs = [0.0] if num_windows == 1 else [-w * 0.25, w * 0.25]
    for idx, wx in enumerate(win_xs):
        wy = d / 2 - wall_t - 0.02
        add_box(f"{name}_WinFrame_{idx}", col, root, (wx, wy, 1.75), (1.55, 0.09, 1.25), m_trim, bevel=0.012)
        add_box(f"{name}_WinGlass_{idx}", col, root, (wx, wy - 0.02, 1.75), (1.35, 0.04, 1.05), m_glass, bevel=0.004)
        add_box(f"{name}_WinBarV_{idx}", col, root, (wx, wy - 0.04, 1.75), (0.07, 0.04, 1.08), m_trim, bevel=0.004)
        add_box(f"{name}_WinBarH_{idx}", col, root, (wx, wy - 0.04, 1.75), (1.38, 0.04, 0.07), m_trim, bevel=0.004)
        add_box(f"{name}_WinSill_{idx}", col, root, (wx, wy - 0.07, 1.12), (1.68, 0.16, 0.07), m_trim, bevel=0.008)

    return root


def build_alley_shell_3d():
    name = "Coquille_C_Ruelle_6x3"
    col = get_or_create_col("Shell_C_Ruelle")
    root = create_empty(name, col)

    m_asphalt = make_pbr_mat("Alley3D_Asphalt", (0.38, 0.39, 0.42, 1.0), roughness=0.88)
    m_curb = make_pbr_mat("Alley3D_Curb", (0.64, 0.63, 0.60, 1.0), roughness=0.84)
    m_brick = make_pbr_mat("Alley3D_Brick", (0.68, 0.61, 0.55, 1.0), roughness=0.86)
    m_cap = make_pbr_mat("Alley3D_Cap", (0.28, 0.29, 0.32, 1.0), roughness=0.78)
    m_pipe = make_pbr_mat("Alley3D_Pipe", (0.32, 0.34, 0.38, 1.0), roughness=0.45, metallic=0.4)
    m_door = make_pbr_mat("Alley3D_Door", (0.32, 0.38, 0.36, 1.0), roughness=0.65)
    m_brass = make_pbr_mat("Alley3D_Brass", (0.82, 0.68, 0.25, 1.0), roughness=0.35, metallic=0.65)

    w, d, wall_t, wall_h = 10.0, 4.5, 0.32, 4.0
    add_box("Alley_Road", col, root, (0, 0, -0.08), (w, d, 0.16), m_asphalt, bevel=0.01)
    add_box("Alley_WalkN", col, root, (0, d / 2 - 0.65, 0.06), (w, 0.90, 0.14), m_curb, bevel=0.015)
    add_box("Alley_WalkS", col, root, (0, -d / 2 + 0.38, 0.06), (w, 0.76, 0.14), m_curb, bevel=0.015)

    add_box("Alley_WallN", col, root, (0, d / 2 - wall_t / 2, wall_h / 2), (w, wall_t, wall_h), m_brick, bevel=0.01)
    add_box("Alley_CapN", col, root, (0, d / 2 - wall_t / 2, wall_h + 0.05), (w + 0.08, wall_t + 0.08, 0.10), m_cap, bevel=0.01)
    add_box("Alley_WallW", col, root, (-w / 2 + wall_t / 2, 0, wall_h / 2), (wall_t, d, wall_h), m_brick, bevel=0.01)
    add_box("Alley_CapW", col, root, (-w / 2 + wall_t / 2, 0, wall_h + 0.05), (wall_t + 0.08, d + 0.08, 0.10), m_cap, bevel=0.01)

    # Porte de service + poignée + gouttière
    add_box("Alley_DoorFrame", col, root, (-1.8, d / 2 - wall_t - 0.02, 1.15), (1.28, 0.10, 2.22), m_cap, bevel=0.012)
    add_box("Alley_Door", col, root, (-1.8, d / 2 - wall_t - 0.05, 1.12), (1.10, 0.08, 2.10), m_door, bevel=0.01)
    add_box("Alley_Handle", col, root, (-1.42, d / 2 - wall_t - 0.11, 1.05), (0.14, 0.05, 0.05), m_brass, bevel=0.008)
    add_cyl("Alley_Pipe", col, root, (2.4, d / 2 - wall_t - 0.08, wall_h / 2), 0.08, 0.08, wall_h, m_pipe, segs=8)
    return root


# ==============================================================================
# 11 PROPS 3D LOW-POLY FACETTÉS (échelle réelle en mètres)
# ==============================================================================
def build_prop_lit_3d():
    col = get_or_create_col("Prop_Lit")
    root = create_empty("Prop_Lit", col)
    m_wood = make_pbr_mat("Lit3D_Wood", (0.50, 0.34, 0.21, 1.0))
    m_sheet = make_pbr_mat("Lit3D_Sheet", (0.90, 0.88, 0.84, 1.0), roughness=0.85)
    m_blanket = make_pbr_mat("Lit3D_Blanket", (0.40, 0.54, 0.64, 1.0), roughness=0.88)

    add_box("Lit_Frame", col, root, (0, 0, 0.28), (2.05, 1.05, 0.24), m_wood, bevel=0.02)
    add_box("Lit_Headboard", col, root, (-0.98, 0, 0.58), (0.12, 1.08, 0.96), m_wood, bevel=0.02)
    add_box("Lit_Footboard", col, root, (0.98, 0, 0.40), (0.10, 1.08, 0.60), m_wood, bevel=0.02)
    for lx in (-0.94, 0.94):
        for ly in (-0.46, 0.46):
            add_box(f"Lit_Leg_{lx}_{ly}", col, root, (lx, ly, 0.10), (0.10, 0.10, 0.20), m_wood, bevel=0.01)
    add_box("Lit_Mattress", col, root, (0, 0, 0.46), (1.88, 0.96, 0.20), m_sheet, bevel=0.03)
    add_box("Lit_Blanket", col, root, (0.28, 0, 0.51), (1.32, 0.99, 0.18), m_blanket, bevel=0.035)
    add_box("Lit_Pillow", col, root, (-0.64, 0, 0.61), (0.42, 0.72, 0.16), m_sheet, bevel=0.04)
    return root


def build_prop_bureau_3d():
    col = get_or_create_col("Prop_Bureau")
    root = create_empty("Prop_Bureau", col)
    m_wood = make_pbr_mat("Bur3D_Wood", (0.48, 0.32, 0.19, 1.0))
    m_dark = make_pbr_mat("Bur3D_Dark", (0.36, 0.23, 0.14, 1.0))
    m_paper = make_pbr_mat("Bur3D_Paper", (0.92, 0.90, 0.84, 1.0))
    m_brass = make_pbr_mat("Bur3D_Brass", (0.84, 0.68, 0.25, 1.0), roughness=0.35, metallic=0.65)

    add_box("Bur_Top", col, root, (0, 0, 0.76), (1.65, 0.82, 0.08), m_wood, bevel=0.015)
    add_box("Bur_PedL", col, root, (-0.54, 0, 0.37), (0.46, 0.72, 0.72), m_dark, bevel=0.015)
    add_box("Bur_PedR", col, root, (0.54, 0, 0.37), (0.46, 0.72, 0.72), m_dark, bevel=0.015)
    add_box("Bur_Back", col, root, (0, 0.31, 0.44), (1.50, 0.06, 0.56), m_dark, bevel=0.01)
    for sx in (-0.54, 0.54):
        for dz in (0.22, 0.42, 0.60):
            add_box(f"Bur_Drw_{sx}_{dz}", col, root, (sx, -0.365, dz), (0.40, 0.03, 0.15), m_wood, bevel=0.006)
            add_box(f"Bur_Hdl_{sx}_{dz}", col, root, (sx, -0.39, dz), (0.14, 0.03, 0.035), m_brass, bevel=0.006)
    add_box("Bur_Papers", col, root, (-0.34, -0.05, 0.82), (0.34, 0.26, 0.045), m_paper, bevel=0.005, rot=(0, 0, 0.14))
    add_box("Bur_Ledger", col, root, (0.38, 0.06, 0.83), (0.30, 0.24, 0.065), m_dark, bevel=0.008, rot=(0, 0, -0.10))
    return root


def build_prop_chaise_3d():
    col = get_or_create_col("Prop_Chaise")
    root = create_empty("Prop_Chaise", col)
    m_wood = make_pbr_mat("Ch3D_Wood", (0.52, 0.35, 0.21, 1.0))
    m_pad = make_pbr_mat("Ch3D_Pad", (0.58, 0.22, 0.20, 1.0), roughness=0.85)

    add_box("Ch_Seat", col, root, (0, 0, 0.45), (0.50, 0.48, 0.065), m_wood, bevel=0.012)
    add_box("Ch_Pad", col, root, (0, 0, 0.50), (0.44, 0.42, 0.05), m_pad, bevel=0.015)
    add_box("Ch_Back", col, root, (0, 0.21, 0.74), (0.48, 0.06, 0.48), m_wood, bevel=0.012)
    for lx in (-0.20, 0.20):
        for ly in (-0.19, 0.19):
            add_box(f"Ch_Leg_{lx}_{ly}", col, root, (lx, ly, 0.22), (0.065, 0.065, 0.44), m_wood, bevel=0.008)
    return root


def build_prop_pile_cartons_3d():
    col = get_or_create_col("Prop_PileCartons")
    root = create_empty("Prop_PileCartons", col)
    m_card = make_pbr_mat("Box3D_Card", (0.68, 0.53, 0.35, 1.0), roughness=0.88)
    m_tape = make_pbr_mat("Box3D_Tape", (0.83, 0.75, 0.58, 1.0), roughness=0.65)

    add_box("Box_1", col, root, (-0.16, 0.05, 0.23), (0.52, 0.46, 0.44), m_card, bevel=0.014, rot=(0, 0, 0.08))
    add_box("Box_1_Tape", col, root, (-0.16, 0.05, 0.455), (0.53, 0.08, 0.015), m_tape, bevel=0.003, rot=(0, 0, 0.08))
    add_box("Box_2", col, root, (0.28, -0.10, 0.19), (0.42, 0.38, 0.36), m_card, bevel=0.014, rot=(0, 0, -0.18))
    add_box("Box_3", col, root, (-0.10, 0.02, 0.62), (0.42, 0.38, 0.34), m_card, bevel=0.014, rot=(0, 0, -0.14))
    add_box("Box_3_Tape", col, root, (-0.10, 0.02, 0.795), (0.43, 0.07, 0.015), m_tape, bevel=0.003, rot=(0, 0, -0.14))
    return root


def build_prop_lampe_3d():
    col = get_or_create_col("Prop_Lampe")
    root = create_empty("Prop_Lampe", col)
    m_brass = make_pbr_mat("Lamp3D_Brass", (0.72, 0.58, 0.26, 1.0), roughness=0.35, metallic=0.65)
    m_shade = make_pbr_mat("Lamp3D_Shade", (0.94, 0.84, 0.58, 1.0), roughness=0.82)

    add_cyl("Lamp_Base", col, root, (0, 0, 0.04), 0.24, 0.20, 0.08, m_brass, segs=12)
    add_cyl("Lamp_Pole", col, root, (0, 0, 0.78), 0.032, 0.028, 1.44, m_brass, segs=8)
    add_cyl("Lamp_Shade", col, root, (0, 0, 1.48), 0.30, 0.20, 0.38, m_shade, segs=12)
    return root


def build_prop_armoire_3d():
    col = get_or_create_col("Prop_Armoire")
    root = create_empty("Prop_Armoire", col)
    m_wood = make_pbr_mat("Arm3D_Wood", (0.44, 0.29, 0.18, 1.0))
    m_trim = make_pbr_mat("Arm3D_Trim", (0.33, 0.22, 0.14, 1.0))
    m_knob = make_pbr_mat("Arm3D_Knob", (0.85, 0.70, 0.26, 1.0), roughness=0.35, metallic=0.65)

    add_box("Arm_Body", col, root, (0, 0, 0.96), (1.06, 0.58, 1.88), m_wood, bevel=0.018)
    add_box("Arm_Cornice", col, root, (0, 0, 1.94), (1.16, 0.66, 0.11), m_trim, bevel=0.016)
    add_box("Arm_Plinth", col, root, (0, 0, 0.06), (1.10, 0.62, 0.12), m_trim, bevel=0.012)
    add_box("Arm_Split", col, root, (0, -0.295, 0.98), (0.03, 0.02, 1.66), m_trim, bevel=0.004)
    add_box("Arm_KnobL", col, root, (-0.09, -0.315, 0.98), (0.045, 0.045, 0.11), m_knob, bevel=0.008)
    add_box("Arm_KnobR", col, root, (0.09, -0.315, 0.98), (0.045, 0.045, 0.11), m_knob, bevel=0.008)
    return root


def build_prop_poubelle_3d():
    col = get_or_create_col("Prop_Poubelle")
    root = create_empty("Prop_Poubelle", col)
    m_metal = make_pbr_mat("Bin3D_Metal", (0.46, 0.49, 0.53, 1.0), roughness=0.48, metallic=0.45)
    m_dark = make_pbr_mat("Bin3D_Dark", (0.28, 0.30, 0.34, 1.0), roughness=0.45, metallic=0.5)

    add_cyl("Bin_Body", col, root, (0, 0, 0.39), 0.22, 0.26, 0.78, m_metal, segs=12)
    add_cyl("Bin_Lid", col, root, (0, 0, 0.81), 0.29, 0.27, 0.09, m_dark, segs=12)
    add_box("Bin_Handle", col, root, (0, 0, 0.88), (0.16, 0.045, 0.07), m_dark, bevel=0.008)
    return root


def build_prop_bouche_egout_3d():
    col = get_or_create_col("Prop_BoucheEgout")
    root = create_empty("Prop_BoucheEgout", col)
    m_iron = make_pbr_mat("Man3D_Iron", (0.36, 0.38, 0.41, 1.0), roughness=0.55, metallic=0.55)
    m_ring = make_pbr_mat("Man3D_Ring", (0.24, 0.26, 0.29, 1.0), roughness=0.55, metallic=0.55)

    add_cyl("Man_Outer", col, root, (0, 0, 0.025), 0.42, 0.40, 0.05, m_ring, segs=14)
    add_cyl("Man_Inner", col, root, (0, 0, 0.042), 0.34, 0.34, 0.03, m_iron, segs=14)
    add_box("Man_Bar1", col, root, (0, 0, 0.062), (0.52, 0.055, 0.02), m_ring, bevel=0.004)
    add_box("Man_Bar2", col, root, (0, 0, 0.062), (0.055, 0.52, 0.02), m_ring, bevel=0.004)
    return root


def build_prop_kiosque_3d():
    col = get_or_create_col("Prop_Kiosque")
    root = create_empty("Prop_Kiosque", col)
    m_green = make_pbr_mat("Kio3D_Green", (0.20, 0.40, 0.30, 1.0), roughness=0.65)
    m_cream = make_pbr_mat("Kio3D_Cream", (0.87, 0.84, 0.76, 1.0), roughness=0.80)
    m_red = make_pbr_mat("Kio3D_Red", (0.72, 0.22, 0.20, 1.0), roughness=0.75)
    m_dark = make_pbr_mat("Kio3D_Dark", (0.16, 0.18, 0.20, 1.0), roughness=0.55)
    m_paper = make_pbr_mat("Kio3D_Paper", (0.91, 0.89, 0.83, 1.0), roughness=0.85)

    add_box("Kio_Base", col, root, (0, 0, 1.05), (3.0, 1.65, 2.10), m_green, bevel=0.025)
    add_box("Kio_Window", col, root, (0, -0.80, 1.48), (2.35, 0.14, 0.92), m_dark, bevel=0.015)
    add_box("Kio_Counter", col, root, (0, -0.96, 0.96), (2.60, 0.40, 0.10), m_cream, bevel=0.015)
    for sx in (-0.75, 0.0, 0.75):
        add_box(f"Kio_Stack_{sx}", col, root, (sx, -1.00, 1.08), (0.44, 0.30, 0.14), m_paper, bevel=0.01)
    add_box("Kio_Roof", col, root, (0, 0, 2.26), (3.32, 1.98, 0.32), m_green, bevel=0.03)
    add_box("Kio_RoofCap", col, root, (0, 0, 2.50), (2.85, 1.50, 0.18), m_dark, bevel=0.025)
    for idx in range(7):
        ax = -1.14 + idx * 0.38
        mat = m_red if idx % 2 == 0 else m_cream
        add_box(f"Kio_Awning_{idx}", col, root, (ax, -1.10, 2.02), (0.37, 0.62, 0.09), mat, bevel=0.01, rot=(0.35, 0, 0))
    return root


def build_prop_banc_3d():
    col = get_or_create_col("Prop_Banc")
    root = create_empty("Prop_Banc", col)
    m_wood = make_pbr_mat("Bnc3D_Wood", (0.56, 0.37, 0.22, 1.0))
    m_iron = make_pbr_mat("Bnc3D_Iron", (0.20, 0.22, 0.25, 1.0), roughness=0.45, metallic=0.6)

    add_box("Bnc_Seat", col, root, (0, -0.05, 0.44), (1.88, 0.48, 0.075), m_wood, bevel=0.014)
    add_box("Bnc_Back", col, root, (0, 0.22, 0.76), (1.88, 0.075, 0.38), m_wood, bevel=0.014, rot=(-0.14, 0, 0))
    for sx in (-0.76, 0.76):
        add_box(f"Bnc_Leg_{sx}", col, root, (sx, 0, 0.26), (0.085, 0.52, 0.52), m_iron, bevel=0.012)
        add_box(f"Bnc_Arm_{sx}", col, root, (sx, 0.02, 0.62), (0.085, 0.48, 0.065), m_iron, bevel=0.01)
    return root


def build_prop_tv80_3d():
    col = get_or_create_col("Prop_TV80")
    root = create_empty("Prop_TV80", col)
    m_case = make_pbr_mat("TV3D_Case", (0.38, 0.30, 0.24, 1.0))
    m_screen = make_pbr_mat("TV3D_Screen", (0.36, 0.52, 0.55, 1.0), roughness=0.22)
    m_dark = make_pbr_mat("TV3D_Dark", (0.16, 0.17, 0.19, 1.0), roughness=0.45)
    m_dial = make_pbr_mat("TV3D_Dial", (0.82, 0.80, 0.74, 1.0), roughness=0.35, metallic=0.3)

    add_box("TV_Body", col, root, (0, 0, 0.42), (0.76, 0.54, 0.60), m_case, bevel=0.024)
    add_box("TV_Screen", col, root, (-0.07, -0.275, 0.44), (0.50, 0.04, 0.42), m_screen, bevel=0.012)
    add_box("TV_Panel", col, root, (0.26, -0.275, 0.44), (0.12, 0.03, 0.42), m_dark, bevel=0.008)
    add_cyl("TV_Dial1", col, root, (0.26, -0.30, 0.54), 0.035, 0.035, 0.04, m_dial, segs=10, rot=(math.radians(90), 0, 0))
    add_cyl("TV_Dial2", col, root, (0.26, -0.30, 0.42), 0.035, 0.035, 0.04, m_dial, segs=10, rot=(math.radians(90), 0, 0))
    add_cyl("TV_AntL", col, root, (-0.14, 0, 0.88), 0.014, 0.010, 0.44, m_dark, segs=6, rot=(0, math.radians(-28), 0))
    add_cyl("TV_AntR", col, root, (0.14, 0, 0.88), 0.014, 0.010, 0.44, m_dark, segs=6, rot=(0, math.radians(28), 0))
    for lx in (-0.28, 0.28):
        for ly in (-0.18, 0.18):
            add_box(f"TV_Foot_{lx}_{ly}", col, root, (lx, ly, 0.06), (0.075, 0.075, 0.12), m_dark, bevel=0.01)
    return root


def export_collection_glb(col_name, filepath):
    bpy.ops.object.select_all(action='DESELECT')
    col = bpy.data.collections[col_name]
    for o in col.objects:
        o.select_set(True)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
    )
    return filepath


def setup_studio_preview():
    scene = bpy.context.scene
    available_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in available_engines else 'BLENDER_EEVEE'
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 810
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'

    world = bpy.data.worlds.get("StudioWorld") or bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    for n in world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[0].default_value = (0.86, 0.88, 0.91, 1.0)
            n.inputs[1].default_value = 0.85

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 38.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = (0.5, -24.0, 15.5)
    cam_obj.rotation_euler = (math.radians(56.0), 0.0, 0.0)
    scene.camera = cam_obj

    key_data = bpy.data.lights.new("KeySun", type='SUN')
    key_data.energy = 2.6
    key = bpy.data.objects.new("KeySun", key_data)
    key.rotation_euler = (math.radians(48), math.radians(15), math.radians(-35))
    scene.collection.objects.link(key)

    fill_data = bpy.data.lights.new("FillSun", type='SUN')
    fill_data.energy = 0.9
    fill = bpy.data.objects.new("FillSun", fill_data)
    fill.rotation_euler = (math.radians(60), math.radians(-20), math.radians(125))
    scene.collection.objects.link(fill)


def build_and_export_all():
    clear_scene_safely()

    shells = [
        ("Shell_A_Studio", "coquille_a_studio_4x4.glb", build_room_shell_3d("Coquille_A_Studio_4x4", "Shell_A_Studio", 6.0, 6.0, num_windows=1)),
        ("Shell_B_Piece", "coquille_b_piece_6x4.glb", build_room_shell_3d("Coquille_B_Piece_6x4", "Shell_B_Piece", 9.0, 6.0, num_windows=2)),
        ("Shell_C_Ruelle", "coquille_c_ruelle_6x3.glb", build_alley_shell_3d()),
    ]

    props = [
        ("Prop_Lit", "prop_lit.glb", build_prop_lit_3d()),
        ("Prop_Bureau", "prop_bureau.glb", build_prop_bureau_3d()),
        ("Prop_Chaise", "prop_chaise.glb", build_prop_chaise_3d()),
        ("Prop_PileCartons", "prop_pile_cartons.glb", build_prop_pile_cartons_3d()),
        ("Prop_Lampe", "prop_lampe.glb", build_prop_lampe_3d()),
        ("Prop_Armoire", "prop_armoire.glb", build_prop_armoire_3d()),
        ("Prop_Poubelle", "prop_poubelle.glb", build_prop_poubelle_3d()),
        ("Prop_BoucheEgout", "prop_bouche_egout.glb", build_prop_bouche_egout_3d()),
        ("Prop_Kiosque", "prop_kiosque.glb", build_prop_kiosque_3d()),
        ("Prop_Banc", "prop_banc.glb", build_prop_banc_3d()),
        ("Prop_TV80", "prop_tv_annees80.glb", build_prop_tv80_3d()),
    ]

    exported_shells = []
    for col_name, fname, root in shells:
        root.location = (0, 0, 0)
        bpy.context.view_layer.update()
        exported_shells.append(export_collection_glb(col_name, os.path.join(SHELLS_GLB_DIR, fname)))

    exported_props = []
    for col_name, fname, root in props:
        root.location = (0, 0, 0)
        bpy.context.view_layer.update()
        exported_props.append(export_collection_glb(col_name, os.path.join(PROPS_GLB_DIR, fname)))

    # Disposition propre dans le .blend + rendu de vérification 3D
    shells[0][2].location = (-9.0, 4.5, 0.0)
    shells[1][2].location = (0.0, 4.5, 0.0)
    shells[2][2].location = (11.0, 4.5, 0.0)

    for idx, (_, _, root) in enumerate(props):
        row = idx // 6
        col_i = idx % 6
        root.location = ((col_i - 2.5) * 3.4, -3.5 - row * 3.4, 0.0)

    setup_studio_preview()
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    preview_path = os.path.join(PREVIEW_DIR, "coquilles_et_props_3d.png")
    bpy.context.scene.render.filepath = preview_path
    bpy.ops.render.render(write_still=True)

    os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    return {"shells_glb": exported_shells, "props_glb": exported_props, "preview": preview_path}


if __name__ == "__main__":
    build_and_export_all()
