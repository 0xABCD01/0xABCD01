#!/usr/bin/env python3
"""
Headless Blender (bpy) 3D Soft Studio Hex-Bug companion renderer.

Builds a rounded-hexagon 3D Hex-Bug character (matte-satin periwinkle body,
glossy blinking eyes, Berry Coral blush cheeks & springy antennae, right paw
holding a 3D Berry Coral magnifying glass, floating Mint check badge, and
soft studio pedestal) and renders seamless light + dark looping GIFs:
  - assets/mascot-3d-light.gif  (240x220, 16 fps, 36 frames, < 1.5 MB)
  - assets/mascot-3d-dark.gif   (240x220, 16 fps, 36 frames, < 1.5 MB)

Invoke via:
  blender -b --python assets/render_mascot_3d.py -- --mode both
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent

try:
    import bpy
    import bmesh
    from mathutils import Euler, Vector
except ImportError:
    bpy = None  # Running under system/pyenv python3 for --encode-gifs mode

THEMES = {
    "light": {
        "outer_bg": (255, 255, 255),
        "canvas": (246, 247, 252),
        "border": (221, 227, 244),
        "spotlight": (220, 228, 255),
        "body": "#8FA5FF",
        "belly": "#DCE4FF",
        "foot": "#6A82EB",
        "antenna_stem": "#232946",
        "accent": "#C43658",
        "blush": "#D96682",
        "eye": "#1D223B",
        "mint_fill": "#D7F5EA",
        "mint_ink": "#1D7A5E",
        "pedestal": "#EEF1FA",
        "pedestal_rim": "#D5DDF2",
        "key_energy": 125.0,
        "fill_energy": 68.0,
        "rim_energy": 95.0,
        "world_strength": 0.78,
        "world_color": "#F6F7FC",
    },
    "dark": {
        "outer_bg": (13, 17, 23),
        "canvas": (20, 23, 38),
        "border": (45, 51, 84),
        "spotlight": (43, 52, 94),
        "body": "#9BB0FF",
        "belly": "#C7D4FF",
        "foot": "#748CEB",
        "antenna_stem": "#C7D4FF",
        "accent": "#FF6B8B",
        "blush": "#FF7A98",
        "eye": "#181C30",
        "mint_fill": "#18352E",
        "mint_ink": "#6EE7B7",
        "pedestal": "#252B47",
        "pedestal_rim": "#3B446E",
        "key_energy": 145.0,
        "fill_energy": 58.0,
        "rim_energy": 140.0,
        "world_strength": 0.48,
        "world_color": "#262E52",
    },
}


def hex_to_linear_rgba(hex_str: str, alpha: float = 1.0):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def s2l(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (s2l(r), s2l(g), s2l(b), alpha)


def make_material(
    name: str,
    hex_color: str,
    *,
    roughness: float = 0.36,
    coat: float = 0.0,
    coat_roughness: float = 0.18,
    sheen: float = 0.0,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgba = hex_to_linear_rgba(hex_color, alpha)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if "Sheen Weight" in bsdf.inputs and sheen > 0:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if emission_strength > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def set_smooth(obj):
    if obj.type == "MESH" and obj.data.polygons:
        for p in obj.data.polygons:
            p.use_smooth = True


def add_subsurf(obj, levels: int = 2):
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels


def create_rounded_hex_body(name: str, mat):
    """Create a plump rounded-hexagon mochi pillow facing -Y (front camera)."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    r_x = 0.88
    r_z = 0.78
    angles = [math.radians(a) for a in (0, 56, 124, 180, 236, 304)]

    rings = [
        (-0.56, 0.42),
        (-0.44, 0.80),
        (-0.22, 0.98),
        (0.00, 1.02),
        (0.22, 0.98),
        (0.44, 0.80),
        (0.56, 0.42),
    ]
    ring_verts = []
    for y_pos, sc in rings:
        verts = []
        for ang in angles:
            x = math.cos(ang) * r_x * sc
            z = math.sin(ang) * r_z * sc
            verts.append(bm.verts.new((x, y_pos, z)))
        ring_verts.append(verts)

    n = len(angles)
    for r_idx in range(len(ring_verts) - 1):
        v0 = ring_verts[r_idx]
        v1 = ring_verts[r_idx + 1]
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new((v0[k], v0[kn], v1[kn], v1[k]))

    bm.faces.new(list(reversed(ring_verts[0])))
    bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    set_smooth(obj)
    add_subsurf(obj, levels=3)
    obj.data.materials.append(mat)
    return obj


def create_curve_tube(name: str, points, bevel_depth: float, mat, resolution: int = 10):
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = 6
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for i, pt in enumerate(points):
        bp = spline.bezier_points[i]
        bp.co = Vector(pt)
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    curve_data.resolution_u = resolution

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def create_sphere(name: str, loc, scale, mat, segments: int = 28):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=18, radius=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    set_smooth(obj)
    obj.data.materials.append(mat)
    return obj


def create_capsule(name: str, loc, rot, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = rot
    obj.scale = scale
    set_smooth(obj)
    obj.data.materials.append(mat)
    return obj


def build_scene(mode: str):
    t = THEMES[mode]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Cycles CPU tuned for velvet-smooth, firefly-free soft studio clay rendering
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 56
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = False
    scene.cycles.sample_clamp_direct = 4.0
    scene.cycles.sample_clamp_indirect = 2.0
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4

    scene.render.resolution_x = 240
    scene.render.resolution_y = 220
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0 if mode == "light" else 0.08

    world = bpy.data.worlds.new("SoftStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hex_to_linear_rgba(t["world_color"])
    bg.inputs["Strength"].default_value = t["world_strength"]

    # Velvet-smooth noise-free studio clay & clearcoat vinyl materials
    mat_body = make_material("Body", t["body"], roughness=0.38, coat=0.22, coat_roughness=0.24, sheen=0.35)
    mat_belly = make_material("Belly", t["belly"], roughness=0.48, coat=0.08, sheen=0.25)
    mat_foot = make_material("Foot", t["foot"], roughness=0.38, coat=0.16)
    mat_stem = make_material("AntStem", t["antenna_stem"], roughness=0.34, coat=0.18)
    mat_accent = make_material("BerryCoral", t["accent"], roughness=0.24, coat=0.50, coat_roughness=0.16)
    mat_blush = make_material("Blush", t["blush"], roughness=0.58, sheen=0.30)
    mat_eye = make_material("Eye", t["eye"], roughness=0.06, coat=1.0, coat_roughness=0.04)
    mat_white_glow = make_material("Catchlight", "#FFFFFF", roughness=0.1, emission_strength=1.5)
    # Clean transparent glossy acrylic lens (zero refractive fireflies!)
    mat_lens = make_material("GlassLens", "#DCE4FF", roughness=0.06, coat=0.95, coat_roughness=0.05, alpha=0.34)
    mat_mint_fill = make_material("MintFill", t["mint_fill"], roughness=0.36, coat=0.16)
    mat_mint_ink = make_material("MintInk", t["mint_ink"], roughness=0.26, coat=0.30)
    mat_pedestal = make_material("Pedestal", t["pedestal"], roughness=0.58, coat=0.04)
    mat_pedestal_rim = make_material("PedestalRim", t["pedestal_rim"], roughness=0.48)

    # Studio Pedestal Cushion catching soft Cycles contact shadows
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.28, depth=0.18, location=(0.0, 0.0, -0.96))
    ped = bpy.context.active_object
    ped.name = "Pedestal"
    bev = ped.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.075
    bev.segments = 4
    set_smooth(ped)
    ped.data.materials.append(mat_pedestal)

    bpy.ops.mesh.primitive_torus_add(
        major_segments=64, minor_segments=16, major_radius=1.26, minor_radius=0.026, location=(0.0, 0.0, -0.89)
    )
    ped_rim = bpy.context.active_object
    ped_rim.name = "PedestalRim"
    set_smooth(ped_rim)
    ped_rim.data.materials.append(mat_pedestal_rim)

    # =========================================================
    # HEX-BUG RIG
    # =========================================================
    root = bpy.data.objects.new("HexBugRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = (-0.12, 0.0, -0.02)

    body_wrap = bpy.data.objects.new("HexBugBodyWrap", None)
    bpy.context.collection.objects.link(body_wrap)
    body_wrap.parent = root

    body = create_rounded_hex_body("HexBugBody", mat_body)
    body.parent = body_wrap

    belly = create_sphere("BellyPatch", (0.0, -0.45, -0.36), (0.45, 0.14, 0.22), mat_belly)
    belly.parent = body_wrap

    foot_l = create_capsule("FootL", (-0.34, -0.04, -0.74), (0.0, 0.0, 0.0), (0.19, 0.22, 0.15), mat_foot)
    foot_r = create_capsule("FootR", (0.34, -0.04, -0.74), (0.0, 0.0, 0.0), (0.19, 0.22, 0.15), mat_foot)
    foot_l.parent = body_wrap
    foot_r.parent = body_wrap

    # Eyes (blinkable pivots)
    eye_pivots = []
    for side, sx in (("L", -0.30), ("R", 0.30)):
        ep = bpy.data.objects.new(f"EyePivot{side}", None)
        bpy.context.collection.objects.link(ep)
        ep.location = (sx, -0.51, 0.07)
        ep.parent = body_wrap

        eye = create_sphere(f"Eye{side}", (0.0, 0.0, 0.0), (0.115, 0.075, 0.148), mat_eye)
        eye.parent = ep

        c1 = create_sphere(f"Catch1{side}", (-0.038, -0.066, 0.052), (0.038, 0.022, 0.038), mat_white_glow, segments=16)
        c2 = create_sphere(f"Catch2{side}", (0.038, -0.068, -0.048), (0.018, 0.014, 0.018), mat_white_glow, segments=12)
        c1.parent = ep
        c2.parent = ep
        eye_pivots.append(ep)

    # Soft blush cheeks
    blush_l = create_sphere("BlushL", (-0.50, -0.44, -0.12), (0.142, 0.048, 0.080), mat_blush)
    blush_r = create_sphere("BlushR", (0.50, -0.44, -0.12), (0.142, 0.048, 0.080), mat_blush)
    blush_l.rotation_euler = (0.0, 0.0, math.radians(-24))
    blush_r.rotation_euler = (0.0, 0.0, math.radians(24))
    blush_l.parent = body_wrap
    blush_r.parent = body_wrap

    # Warm gentle smile
    smile = create_curve_tube(
        "Smile",
        [(-0.115, -0.535, -0.115), (0.0, -0.558, -0.175), (0.115, -0.535, -0.115)],
        bevel_depth=0.026,
        mat=mat_eye,
    )
    smile.parent = body_wrap

    # Springy Antennae
    ant_pivots = {}
    for side, sgn in (("L", -1.0), ("R", 1.0)):
        ap = bpy.data.objects.new(f"AntPivot{side}", None)
        bpy.context.collection.objects.link(ap)
        ap.location = (sgn * 0.27, 0.0, 0.65)
        ap.parent = body_wrap

        stem = create_curve_tube(
            f"AntStem{side}",
            [(0.0, 0.0, -0.04), (sgn * 0.13, -0.04, 0.23), (sgn * 0.34, -0.07, 0.42)],
            bevel_depth=0.034,
            mat=mat_stem,
        )
        stem.parent = ap

        bulb = create_sphere(f"AntBulb{side}", (sgn * 0.36, -0.07, 0.44), (0.140, 0.140, 0.140), mat_accent)
        bulb.parent = ap
        ant_pivots[side] = ap

    # Left paw
    arm_l = create_capsule("ArmL", (-0.82, -0.10, -0.15), (0.0, math.radians(28), math.radians(-16)), (0.20, 0.16, 0.13), mat_body)
    arm_l.parent = body_wrap

    # Right paw + 3D Berry Coral Magnifying Glass
    arm_r_pivot = bpy.data.objects.new("ArmRPivot", None)
    bpy.context.collection.objects.link(arm_r_pivot)
    arm_r_pivot.location = (0.74, -0.14, -0.11)
    arm_r_pivot.parent = body_wrap

    arm_r = create_capsule("ArmR", (0.14, -0.04, 0.0), (0.0, math.radians(-18), math.radians(14)), (0.22, 0.16, 0.13), mat_body)
    arm_r.parent = arm_r_pivot

    glass_root = bpy.data.objects.new("GlassRoot", None)
    bpy.context.collection.objects.link(glass_root)
    glass_root.location = (0.33, -0.12, 0.05)
    glass_root.rotation_euler = (math.radians(8), math.radians(-20), math.radians(-14))
    glass_root.parent = arm_r_pivot

    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.065, depth=0.44, location=(0.0, 0.0, -0.12))
    g_handle = bpy.context.active_object
    g_handle.name = "GlassHandle"
    g_bev = g_handle.modifiers.new("Bevel", "BEVEL")
    g_bev.width = 0.03
    g_bev.segments = 3
    set_smooth(g_handle)
    g_handle.data.materials.append(mat_accent)
    g_handle.parent = glass_root

    bpy.ops.mesh.primitive_torus_add(
        major_segments=48,
        minor_segments=18,
        major_radius=0.33,
        minor_radius=0.068,
        location=(0.0, 0.0, 0.39),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    g_rim = bpy.context.active_object
    g_rim.name = "GlassRim"
    set_smooth(g_rim)
    g_rim.data.materials.append(mat_accent)
    g_rim.parent = glass_root

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=40,
        radius=0.30,
        depth=0.03,
        location=(0.0, 0.0, 0.39),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    g_lens = bpy.context.active_object
    g_lens.name = "GlassLens"
    set_smooth(g_lens)
    g_lens.data.materials.append(mat_lens)
    g_lens.parent = glass_root

    # Glossy white highlight arc inside lens
    lens_hi = create_curve_tube(
        "LensHighlight",
        [(-0.17, -0.022, 0.49), (-0.08, -0.022, 0.56), (0.04, -0.022, 0.57)],
        bevel_depth=0.020,
        mat=mat_white_glow,
        resolution=8,
    )
    lens_hi.parent = glass_root

    # =========================================================
    # FLOATING 3D MINT VERIFIED CHECK BADGE (generous clearance above glass!)
    # =========================================================
    badge_pivot = bpy.data.objects.new("MintBadgePivot", None)
    bpy.context.collection.objects.link(badge_pivot)
    badge_pivot.location = (1.14, 0.25, 1.06)

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=40, radius=0.24, depth=0.075, location=(0.0, 0.0, 0.0), rotation=(math.radians(90), 0.0, 0.0)
    )
    badge_disc = bpy.context.active_object
    badge_disc.name = "MintDisc"
    b_bev = badge_disc.modifiers.new("Bevel", "BEVEL")
    b_bev.width = 0.028
    b_bev.segments = 3
    set_smooth(badge_disc)
    badge_disc.data.materials.append(mat_mint_fill)
    badge_disc.parent = badge_pivot

    bpy.ops.mesh.primitive_torus_add(
        major_segments=40,
        minor_segments=14,
        major_radius=0.235,
        minor_radius=0.020,
        location=(0.0, -0.01, 0.0),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    b_ring_obj = bpy.context.active_object
    b_ring_obj.name = "MintRing"
    set_smooth(b_ring_obj)
    b_ring_obj.data.materials.append(mat_mint_ink)
    b_ring_obj.parent = badge_pivot

    check = create_curve_tube(
        "MintCheck",
        [(-0.092, -0.048, 0.00), (-0.022, -0.048, -0.068), (0.102, -0.048, 0.068)],
        bevel_depth=0.026,
        mat=mat_mint_ink,
        resolution=6,
    )
    check.parent = badge_pivot

    # =========================================================
    # 3-POINT SOFT STUDIO LIGHTING
    # =========================================================
    def add_area_light(name: str, loc, target, energy: float, size: float, color_hex: str):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.shape = "DISK"
        ldata.size = size
        ldata.color = hex_to_linear_rgba(color_hex)[:3]
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    add_area_light("KeyLight", (-3.2, -4.2, 3.8), (0.0, 0.0, 0.0), t["key_energy"], 4.8, "#FFF9F6")
    add_area_light("FillLight", (3.8, -3.4, 1.9), (0.0, 0.0, 0.0), t["fill_energy"], 5.4, "#DCE4FF")
    add_area_light("RimLight", (1.6, 3.8, 3.0), (0.0, 0.0, 0.2), t["rim_energy"], 3.6, "#FFDCE6" if mode == "dark" else "#E8EEFF")

    # =========================================================
    # CAMERA (cozy studio framing with clean breathing room on all 4 sides)
    # =========================================================
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 54.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector((0.06, -6.55, 0.72))
    cam_dir = Vector((0.08, 0.0, 0.04)) - cam_obj.location
    cam_obj.rotation_euler = cam_dir.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    return {
        "scene": scene,
        "root": root,
        "body_wrap": body_wrap,
        "eye_pivots": eye_pivots,
        "ant_pivots": ant_pivots,
        "arm_r_pivot": arm_r_pivot,
        "badge_pivot": badge_pivot,
    }


def compose_studio_card(raw_rgba, mode: str):
    """Composite transparent 3D render onto a crisp 24px-rounded Soft Studio card."""
    from PIL import Image, ImageChops, ImageDraw

    t = THEMES[mode]
    w, h = raw_rgba.size
    s = 2
    card_rgba = Image.new("RGBA", (w * s, h * s), t["outer_bg"] + (255,))
    draw = ImageDraw.Draw(card_rgba)
    pad = 4 * s
    rad = 24 * s
    draw.rounded_rectangle([pad, pad, w * s - pad - 1, h * s - pad - 1], radius=rad, fill=t["canvas"] + (255,))

    # Soft inner studio spotlight disc properly alpha-composited inside the rounded card!
    spot_hi = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(spot_hi)
    cx, cy = int(w * s * 0.50), int(h * s * 0.50)
    r_sp = int(76 * s)
    alpha_sp = 90 if mode == "dark" else 130
    sdraw.ellipse([cx - r_sp, cy - r_sp, cx + r_sp, cy + r_sp], fill=t["spotlight"] + (alpha_sp,))
    # Clip spotlight alpha strictly to the rounded card interior
    mask_hi = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(mask_hi).rounded_rectangle([pad, pad, w * s - pad - 1, h * s - pad - 1], radius=rad, fill=255)
    sp_r, sp_g, sp_b, sp_a = spot_hi.split()
    spot_hi = Image.merge("RGBA", (sp_r, sp_g, sp_b, ImageChops.multiply(sp_a, mask_hi)))
    card_rgba = Image.alpha_composite(card_rgba, spot_hi)

    # Crisp 1.5px Soft Studio card border
    bdraw = ImageDraw.Draw(card_rgba)
    bdraw.rounded_rectangle([pad, pad, w * s - pad - 1, h * s - pad - 1], radius=rad, outline=t["border"] + (255,), width=3)

    bg_card = card_rgba.resize((w, h), Image.Resampling.LANCZOS)
    bg_card.alpha_composite(raw_rgba)
    return bg_card.convert("RGB")


def render_frames(mode: str, out_dir: Path, n_frames: int = 36):
    rig = build_scene(mode)
    scene = rig["scene"]
    root = rig["root"]
    body_wrap = rig["body_wrap"]
    eye_pivots = rig["eye_pivots"]
    ant_pivots = rig["ant_pivots"]
    arm_r_pivot = rig["arm_r_pivot"]
    badge_pivot = rig["badge_pivot"]

    mode_dir = out_dir / mode
    mode_dir.mkdir(parents=True, exist_ok=True)

    for idx in range(n_frames):
        u = idx / n_frames
        theta = u * math.tau

        # Playful spring-like bounce (clean resting pose at frame 0!)
        hop = max(0.0, math.sin(theta)) ** 1.4
        bounce_z = 0.14 * hop - 0.015 * math.sin(theta * 2.0)

        sq = 0.045 * hop - 0.025 * math.sin(theta * 2.0)
        body_wrap.scale = (1.0 - sq * 0.65, 1.0 - sq * 0.65, 1.0 + sq)

        # Smooth 3D turntable yaw (±16 deg) + gentle roll so 3D form & specular sheen read clearly
        yaw = math.radians(16.0 * math.sin(theta))
        roll = math.radians(4.2 * math.sin(theta - 0.4))
        pitch = math.radians(-3.5 * hop)
        root.location = (-0.12, 0.0, -0.02 + bounce_z)
        body_wrap.rotation_euler = Euler((pitch, roll, yaw), "XYZ")

        # Lagged antenna follow-through (~100ms phase lag + spring overshoot!)
        ant_lag = math.sin(theta - 0.65)
        ant_bounce = math.sin(theta * 2.0 - 0.85)
        ant_pivots["L"].rotation_euler = Euler(
            (math.radians(-6.0 * hop), math.radians(-11.0 * ant_lag - 5.0 * ant_bounce), 0.0), "XYZ"
        )
        ant_pivots["R"].rotation_euler = Euler(
            (math.radians(-6.0 * hop), math.radians(11.0 * ant_lag + 5.0 * ant_bounce), 0.0), "XYZ"
        )

        # Right paw + Berry Coral magnifying glass lifts slightly with spring lag
        arm_lift = math.sin(theta - 0.35)
        arm_r_pivot.rotation_euler = Euler(
            (math.radians(-8.0 * hop), math.radians(-14.0 * max(0.0, arm_lift)), math.radians(6.0 * arm_lift)),
            "XYZ",
        )

        # Expressive eye blink around frame 18-21 (cleanly open at frame 0!)
        blink_dist = abs(idx - 19.5)
        ey = 0.10 + 0.90 * ((blink_dist / 2.2) ** 2) if blink_dist < 2.2 else 1.0
        for ep in eye_pivots:
            ep.scale = (1.0, 1.0, ey)

        # Floating 3D Mint check badge bobbing out-of-phase
        badge_pivot.location = (1.14, 0.25, 1.06 + 0.075 * math.sin(theta + 1.2))
        badge_pivot.rotation_euler = Euler(
            (0.0, math.radians(6.0 * math.sin(theta + 0.8)), math.radians(14.0 * math.cos(theta))), "XYZ"
        )

        scene.render.filepath = str(mode_dir / f"frame_{idx:03d}.png")
        bpy.ops.render.render(write_still=True)


def encode_gif(mode: str, frames_dir: Path, fps: int = 16):
    from PIL import Image

    frame_ms = int(round(1000.0 / fps))
    pngs = sorted((frames_dir / mode).glob("frame_*.png"))
    if not pngs:
        raise FileNotFoundError(f"No PNG frames found in {frames_dir / mode}")

    rgb_frames = [compose_studio_card(Image.open(p).convert("RGBA"), mode) for p in pngs]
    n_frames = len(rgb_frames)
    step = max(1, n_frames // 8)
    sample_idxs = list(range(0, n_frames, step))[:8]
    w, h = rgb_frames[0].size
    strip = Image.new("RGB", (w, h * len(sample_idxs)))
    for i, sidx in enumerate(sample_idxs):
        strip.paste(rgb_frames[sidx], (0, i * h))
    palette_img = strip.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)

    pal_frames = [f.quantize(palette=palette_img, dither=Image.Dither.NONE) for f in rgb_frames]
    out_path = ASSETS_DIR / f"mascot-3d-{mode}.gif"
    pal_frames[0].save(
        out_path,
        save_all=True,
        append_images=pal_frames[1:],
        duration=frame_ms,
        loop=0,
        optimize=True,
        disposal=0,
    )
    print(f"[mascot-3d-{mode}.gif] {n_frames} frames @ {fps}fps -> {out_path.stat().st_size / 1024:.1f} KB")


def main():
    argv = sys.argv
    extra = argv[argv.index("--") + 1 :] if "--" in argv else argv[1:]
    if "--render-frames" in extra:
        out_dir = Path(extra[extra.index("--render-frames") + 1])
        n_frames = int(extra[extra.index("--frames") + 1]) if "--frames" in extra else 36
        modes = ("light", "dark")
        if "--mode" in extra:
            m = extra[extra.index("--mode") + 1]
            modes = ("light", "dark") if m == "both" else (m,)
        for m in modes:
            render_frames(m, out_dir, n_frames=n_frames)
    elif "--encode-gifs" in extra:
        frames_dir = Path(extra[extra.index("--encode-gifs") + 1])
        for m in ("light", "dark"):
            encode_gif(m, frames_dir)
    else:
        print("Usage: blender -b --python render_mascot_3d.py -- --render-frames <dir>")
        print("       python3 render_mascot_3d.py --encode-gifs <dir>")


if __name__ == "__main__":
    main()
