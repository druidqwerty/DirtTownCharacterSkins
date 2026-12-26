"""
All 20 unique 3D body-gear assemblies (vests, tool belts with 3D hammers/wrenches/tape measures,
walkie-talkies, blueprint tubes, welding aprons, mining battery belts, climbing harnesses with
carabiners & D-rings, bib overalls, chainsaw chaps, rescue rigs, backpacks with sleeping pads/
canteens/antennas, concrete knee pads, lineman belts, medical packs, framing rigs).

Every piece conforms cleanly to SurfaceEnvelope (fitted separately for summer flannel and winter puffer)
and tags rigid hardware with `skin_mode="rigid_anchor"` so tools/packs/buckles never warp during animation.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import bmesh
from mathutils import Euler, Matrix, Vector

from mesh_parts import (
    AssemblyBuilder,
    SurfaceEnvelope,
    MAT_PRIMARY,
    MAT_SECONDARY,
    MAT_ACCENT,
    MAT_LEATHER,
    MAT_METAL,
    MAT_DARK,
    MAT_GLASS,
    MAT_STRIPE,
    bm_box,
    bm_cylinder,
    bm_sphere,
    bm_tube_along_curve,
    bm_surface_patch,
    bm_shoulder_strap,
)


# =============================================================================
# Reusable High-Detail Gear Sub-Assemblies
# =============================================================================

def _add_vest_shell(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    mat_id: int = MAT_SECONDARY,
    z_bot: float = 0.96,
    z_top: float = 1.33,
    clearance: float = 0.011,
    thickness: float = 0.008,
    pattern: str = "stripe_h",
    quilted: bool = False,
    front_zip: bool = True,
    with_shoulder_straps: bool = True,
    strap_mat: Optional[int] = None,
) -> None:
    """Tailored torso vest hugging SurfaceEnvelope with V-neck, shoulder straps & zipper."""
    bm_v = bm_surface_patch(
        env,
        z_bot=z_bot,
        z_top=z_top,
        t_start=-math.pi,
        t_end=math.pi,
        clearance=clearance,
        nz=14 if quilted else 10,
        nt=28,
        closed_ring=True,
        v_neck_depth=0.145,
        front_gap=0.055 if not front_zip else 0.0,
    )
    if quilted:
        # Sculpt realistic horizontal quilted puffer baffles!
        for v in bm_v.verts:
            baffle = math.sin((v.co.z - z_bot) / 0.055 * math.pi)
            bulge = 0.010 * max(0.0, baffle)
            r = math.hypot(v.co.x, v.co.y)
            if r > 1e-4:
                v.co.x += (v.co.x / r) * bulge
                v.co.y += (v.co.y / r) * bulge

    ab.add_bmesh(
        "vest_body",
        bm_v,
        mat_id,
        "torso_soft",
        solidify=thickness,
        subsurf=1,
        uv_mode="cyl_z",
        uv_weight=3.2,
        pattern=pattern,
    )

    if with_shoulder_straps:
        sm = mat_id if strap_mat is None else strap_mat
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_sh = bm_shoulder_strap(env, side, width=0.068, z_front=1.22, z_back=1.24, clearance=clearance + 0.002, segs=18)
            ab.add_bmesh(
                f"vest_shoulder_{sn}",
                bm_sh,
                sm,
                "torso_soft",
                solidify=thickness * 0.85,
                subsurf=1,
                uv_mode="box",
                uv_weight=0.75,
                pattern=pattern,
            )

    if front_zip:
        # Center vertical zipper strip & metallic pull tab
        pts = []
        for i in range(10):
            z = z_bot + 0.015 + (z_top - 0.14 - z_bot) * i / 9
            y = env.front_y(z, 0.0, clearance + thickness + 0.002)
            pts.append(Vector((0.0, y, z)))
        bm_zip = bm_tube_along_curve(pts, 0.0055, radial_segs=6, flat_aspect=0.45)
        ab.add_bmesh("vest_zipper", bm_zip, MAT_DARK, "torso_soft", uv_mode="box", uv_weight=0.25)
        # Zipper pull
        zp = pts[-1]
        bm_pull = bm_box((0.010, 0.008, 0.018), loc=(zp.x, zp.y - 0.005, zp.z - 0.008))
        ab.add_bmesh("zip_pull", bm_pull, MAT_METAL, "rigid_anchor", anchor=zp[:], bevel=0.002, uv_mode="box", uv_weight=0.1)


def _add_reflective_bands(ab: AssemblyBuilder, env: SurfaceEnvelope, clearance: float = 0.024, x_back: bool = True) -> None:
    """3D raised prismatic reflective tape bands around lower waist, chest & back (zero z-fighting)."""
    for idx, zb in enumerate((1.01, 1.12)):
        bm_b = bm_surface_patch(env, zb, zb + 0.036, -math.pi, math.pi, clearance=clearance + 0.004, nz=3, nt=28, closed_ring=True)
        ab.add_bmesh(f"refl_band_{idx}", bm_b, MAT_STRIPE, "torso_soft", solidify=0.0035, uv_mode="cyl_z", uv_weight=0.55, pattern="stripe_h")
    if x_back:
        # Diagonal X-cross reflective bands on upper back
        for sign, sn in ((+1.0, "A"), (-1.0, "B")):
            pts = []
            for i in range(10):
                t = i / 9.0
                z = 1.08 + t * 0.23
                x = sign * (-0.11 + t * 0.22)
                y = env.back_y(z, x, clearance + 0.007)
                pts.append(Vector((x, y, z)))
            bm_x = bm_tube_along_curve(pts, 0.018, radial_segs=6, flat_aspect=0.16)
            ab.add_bmesh(f"refl_x_{sn}", bm_x, MAT_STRIPE, "torso_soft", uv_mode="box", uv_weight=0.35, pattern="stripe_h")


def _add_belt(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    z_belt: float = 0.965,
    height: float = 0.052,
    mat_id: int = MAT_LEATHER,
    clearance: float = 0.013,
    big_buckle: bool = False,
) -> None:
    """Heavy 3D work belt with metallic buckle, prong & belt keeper loop."""
    bm_b = bm_surface_patch(
        env,
        z_bot=z_belt - height * 0.5,
        z_top=z_belt + height * 0.5,
        t_start=-math.pi,
        t_end=math.pi,
        clearance=clearance,
        nz=3,
        nt=28,
        closed_ring=True,
    )
    ab.add_bmesh("work_belt", bm_b, mat_id, "torso_soft", solidify=0.011, subsurf=1, uv_mode="cyl_z", uv_weight=1.1)
    # Metallic front buckle anchored rigidly at front waist
    yf = env.front_y(z_belt, 0.0, clearance + 0.014)
    anc = (0.0, yf, z_belt)
    bw, bh = (0.088, 0.068) if big_buckle else (0.064, 0.058)
    bm_bk = bm_box((bw, 0.016, bh), loc=(0.0, yf - 0.006, z_belt))
    ab.add_bmesh("belt_buckle", bm_bk, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.004, subsurf=1, uv_mode="planar_y", uv_weight=0.35, pattern="badge")
    bm_in = bm_box((bw * 0.65, 0.012, bh * 0.60), loc=(0.0, yf - 0.008, z_belt))
    ab.add_bmesh("buckle_inlay", bm_in, MAT_DARK, "rigid_anchor", anchor=anc, bevel=0.002, uv_mode="planar_y", uv_weight=0.18)


def _add_walkie_talkie(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    side: float = +1.0,
    z: float = 1.24,
    clearance: float = 0.022,
    long_antenna: bool = False,
) -> None:
    """Detailed 3D Motorola-style industrial walkie-talkie with speaker grille, knobs & whip antenna."""
    x = side * 0.105
    y = env.front_y(z, x, clearance) - 0.014
    anc = (x, y, z)
    bm_body = bm_box((0.050, 0.028, 0.102), loc=(x, y, z), rot=(0.0, side * 0.08, side * 0.22))
    ab.add_bmesh("radio_body", bm_body, MAT_DARK, "rigid_anchor", anchor=anc, bevel=0.005, subsurf=1, uv_mode="box", uv_weight=0.55, pattern="grill")
    # PTT button & channel knobs
    bm_k1 = bm_cylinder(0.006, 0.014, 12, loc=(x + side * 0.010, y, z + 0.056))
    ab.add_bmesh("radio_knob", bm_k1, MAT_ACCENT, "rigid_anchor", anchor=anc, bevel=0.001, uv_mode="box", uv_weight=0.1)
    # Whip antenna
    alen = 0.165 if long_antenna else 0.105
    bm_ant = bm_cylinder(0.004, alen, 10, loc=(x - side * 0.014, y, z + 0.050 + alen * 0.5), r_top=0.002)
    ab.add_bmesh("radio_antenna", bm_ant, MAT_DARK, "rigid_anchor", anchor=anc, uv_mode="cyl_z", uv_weight=0.18)
    # LCD display panel
    bm_lcd = bm_box((0.036, 0.005, 0.024), loc=(x, y - 0.014, z + 0.020), rot=(0.0, side * 0.08, side * 0.22))
    ab.add_bmesh("radio_screen", bm_lcd, MAT_GLASS, "rigid_anchor", anchor=anc, uv_mode="planar_y", uv_weight=0.15)


def _add_pouch(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    name: str,
    theta: float,
    z: float,
    size: Tuple[float, float, float],
    mat_id: int = MAT_LEATHER,
    clearance: float = 0.018,
    flap_mat: Optional[int] = None,
    buckle: bool = True,
) -> Tuple[float, float, float]:
    """3D contoured belt/chest pouch with top flap & buckle oriented along surface normal."""
    pt, nrm = env.torso_point(z, theta, clearance)
    yaw = math.atan2(nrm.y, nrm.x) + math.pi * 0.5
    pos = pt + nrm * (size[1] * 0.52)
    anc = (float(pos.x), float(pos.y), float(pos.z))
    bm_p = bm_box(size, loc=anc, rot=(0.0, 0.0, yaw))
    ab.add_bmesh(f"{name}_body", bm_p, mat_id, "rigid_anchor", anchor=anc, bevel=0.007, subsurf=1, uv_mode="box", uv_weight=0.55)
    # Top overhanging flap
    fl_pos = pt + nrm * (size[1] * 0.62) + Vector((0, 0, size[2] * 0.28))
    bm_fl = bm_box((size[0] * 1.04, size[1] * 1.06, size[2] * 0.44), loc=fl_pos[:], rot=(0.0, 0.0, yaw))
    ab.add_bmesh(f"{name}_flap", bm_fl, mat_id if flap_mat is None else flap_mat, "rigid_anchor", anchor=anc, bevel=0.005, subsurf=1, uv_mode="box", uv_weight=0.35)
    if buckle:
        bk_pos = pt + nrm * (size[1] * 1.12) + Vector((0, 0, size[2] * 0.06))
        bm_bk = bm_box((0.022, 0.010, 0.022), loc=bk_pos[:], rot=(0.0, 0.0, yaw))
        ab.add_bmesh(f"{name}_clip", bm_bk, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.002, uv_mode="box", uv_weight=0.12)
    return anc


def _add_3d_hammer(ab: AssemblyBuilder, env: SurfaceEnvelope, theta: float = 0.25, z: float = 0.94, clearance: float = 0.032) -> None:
    """3D framing claw hammer hanging from steel belt loop."""
    pt, nrm = env.torso_point(z, theta, clearance)
    yaw = math.atan2(nrm.y, nrm.x) + math.pi * 0.5
    pos = pt + nrm * 0.028
    anc = pos[:]
    # Steel hanger loop
    bm_lp = bm_box((0.044, 0.038, 0.032), loc=(pos.x, pos.y, pos.z + 0.016), rot=(0.0, 0.0, yaw))
    ab.add_bmesh("hammer_loop", bm_lp, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.004, uv_mode="box", uv_weight=0.15)
    # Hickory wood handle hanging down
    bm_h = bm_cylinder(0.014, 0.255, 14, loc=(pos.x, pos.y, pos.z - 0.110), rot=(0.05, 0.0, yaw), r_top=0.012)
    ab.add_bmesh("hammer_handle", bm_h, MAT_LEATHER, "rigid_anchor", anchor=anc, bevel=0.003, uv_mode="cyl_z", uv_weight=0.35)
    # Forged steel hammer head & curved claw
    bm_hd = bm_box((0.105, 0.028, 0.030), loc=(pos.x, pos.y, pos.z + 0.018), rot=(0.0, 0.0, yaw))
    ab.add_bmesh("hammer_head", bm_hd, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.004, subsurf=1, uv_mode="box", uv_weight=0.3)
    bm_face = bm_cylinder(0.016, 0.024, 14, loc=(pos.x - math.cos(yaw) * 0.056, pos.y - math.sin(yaw) * 0.056, pos.z + 0.018), rot=(0.0, math.pi * 0.5, yaw))
    ab.add_bmesh("hammer_face", bm_face, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.002, uv_mode="cyl_z", uv_weight=0.15)


def _add_3d_wrench(ab: AssemblyBuilder, env: SurfaceEnvelope, name: str, theta: float, z: float, length: float = 0.20, clearance: float = 0.030) -> None:
    """3D forged chrome open-end combination wrench tucked in belt holster."""
    pt, nrm = env.torso_point(z, theta, clearance)
    yaw = math.atan2(nrm.y, nrm.x) + math.pi * 0.5
    pos = pt + nrm * 0.024
    anc = pos[:]
    # Wrench shaft
    bm_sh = bm_box((0.020, 0.009, length), loc=(pos.x, pos.y, pos.z - length * 0.28), rot=(0.0, 0.12, yaw))
    ab.add_bmesh(f"{name}_shaft", bm_sh, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.002, uv_mode="box", uv_weight=0.25)
    # Open-end U-jaw top
    bm_j = bm_cylinder(0.024, 0.011, 16, loc=(pos.x, pos.y, pos.z + length * 0.22), rot=(math.pi * 0.5, 0.0, yaw))
    ab.add_bmesh(f"{name}_jaw", bm_j, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.002, uv_mode="box", uv_weight=0.2)


def _add_tape_measure(ab: AssemblyBuilder, env: SurfaceEnvelope, theta: float = -0.35, z: float = 0.955, clearance: float = 0.030) -> None:
    """3D yellow/red contractor tape measure clipped to hip belt."""
    pt, nrm = env.torso_point(z, theta, clearance)
    yaw = math.atan2(nrm.y, nrm.x) + math.pi * 0.5
    pos = pt + nrm * 0.028
    anc = pos[:]
    bm_tm = bm_box((0.068, 0.038, 0.068), loc=anc, rot=(0.0, 0.0, yaw))
    ab.add_bmesh("tape_case", bm_tm, MAT_ACCENT, "rigid_anchor", anchor=anc, bevel=0.010, subsurf=1, uv_mode="box", uv_weight=0.35, pattern="badge")
    bm_grip = bm_box((0.072, 0.022, 0.054), loc=anc, rot=(0.0, 0.0, yaw))
    ab.add_bmesh("tape_rubber", bm_grip, MAT_DARK, "rigid_anchor", anchor=anc, bevel=0.005, uv_mode="box", uv_weight=0.2)


def _add_backpack_core(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    mat_body: int = MAT_SECONDARY,
    mat_accent: int = MAT_ACCENT,
    size: Tuple[float, float, float] = (0.31, 0.17, 0.44),
    z_center: float = 1.15,
    clearance: float = 0.014,
    pattern: str = "plain",
    with_sleeping_roll: str = "none",  # "none" | "top" | "bottom"
    with_canteen: bool = False,
    with_antenna: bool = False,
    with_cross: bool = False,
) -> Tuple[float, float, float]:
    """Rich sculpted 3D backpack with shoulder straps, sternum strap, lid, side pockets & gear."""
    yb = env.back_y(z_center, 0.0, clearance) + size[1] * 0.52
    anc = (0.0, yb, z_center)

    # Main rucksack compartment (subdivided beveled rounded volume)
    bm_main = bm_box(size, loc=anc, segs=3)
    # Taper slightly narrower toward top for realistic pack silhouette
    for v in bm_main.verts:
        fz = (v.co.z - (z_center - size[2] * 0.5)) / size[2]
        v.co.x *= 1.0 - 0.10 * fz
        v.co.y += 0.012 * math.sin(fz * math.pi)
    ab.add_bmesh("pack_main", bm_main, mat_body, "rigid_anchor", anchor=anc, bevel=0.024, subsurf=1, uv_mode="box", uv_weight=3.2, pattern=pattern)

    # Top storm lid flap + dual buckle compression straps
    lid_loc = (0.0, yb + 0.008, z_center + size[2] * 0.44)
    bm_lid = bm_box((size[0] * 0.94, size[1] * 1.06, 0.085), loc=lid_loc, rot=(0.12, 0.0, 0.0), segs=2)
    ab.add_bmesh("pack_lid", bm_lid, mat_body, "rigid_anchor", anchor=anc, bevel=0.016, subsurf=1, uv_mode="box", uv_weight=1.1)

    for side, sn in ((+1.0, "L"), (-1.0, "R")):
        # Front compression strap + buckle
        bm_cs = bm_box((0.024, 0.014, size[2] * 0.65), loc=(side * size[0] * 0.28, yb + size[1] * 0.52, z_center + 0.04))
        ab.add_bmesh(f"pack_strap_{sn}", bm_cs, MAT_DARK, "rigid_anchor", anchor=anc, bevel=0.003, uv_mode="box", uv_weight=0.25)
        bm_cb = bm_box((0.032, 0.018, 0.026), loc=(side * size[0] * 0.28, yb + size[1] * 0.54, z_center + 0.02))
        ab.add_bmesh(f"pack_buckle_{sn}", bm_cb, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.003, uv_mode="box", uv_weight=0.12)
        # Side utility pockets
        bm_sp = bm_box((0.056, size[1] * 0.72, size[2] * 0.44), loc=(side * (size[0] * 0.52 + 0.018), yb, z_center - 0.06))
        ab.add_bmesh(f"pack_side_{sn}", bm_sp, mat_accent if with_cross else mat_body, "rigid_anchor", anchor=anc, bevel=0.010, subsurf=1, uv_mode="box", uv_weight=0.6)
        # Padded ergonomic shoulder straps conforming cleanly over SurfaceEnvelope!
        bm_sh = bm_shoulder_strap(env, side, width=0.054, z_front=0.98, z_back=1.02, clearance=clearance + 0.001, segs=20)
        ab.add_bmesh(f"pack_sh_{sn}", bm_sh, MAT_DARK, "torso_soft", solidify=0.010, subsurf=1, uv_mode="box", uv_weight=0.65)

    # Front chest sternum strap connecting shoulder straps
    st_pts = []
    for i in range(9):
        x = -0.105 + 0.210 * i / 8
        y = env.front_y(1.22, x, clearance + 0.014)
        st_pts.append(Vector((x, y, 1.22)))
    ab.add_bmesh("sternum_strap", bm_tube_along_curve(st_pts, 0.012, 8, flat_aspect=0.28), MAT_DARK, "torso_soft", uv_mode="box", uv_weight=0.22)
    bm_sb = bm_box((0.034, 0.014, 0.024), loc=(0.0, env.front_y(1.22, 0.0, clearance + 0.018), 1.22))
    ab.add_bmesh("sternum_buckle", bm_sb, MAT_ACCENT, "rigid_anchor", anchor=(0.0, env.front_y(1.22, 0.0, clearance + 0.016), 1.22), bevel=0.003, uv_mode="box", uv_weight=0.12)

    # Top carry handle loop
    h_pts = [Vector((-0.055, yb, z_center + size[2] * 0.50)), Vector((-0.045, yb, z_center + size[2] * 0.58)), Vector((0.045, yb, z_center + size[2] * 0.58)), Vector((0.055, yb, z_center + size[2] * 0.50))]
    ab.add_bmesh("pack_handle", bm_tube_along_curve(h_pts, 0.009, 8, flat_aspect=0.5), MAT_DARK, "rigid_anchor", anchor=anc, uv_mode="box", uv_weight=0.15)

    # Optional rolled sleeping pad / bag
    if with_sleeping_roll in ("top", "bottom"):
        rz = (z_center + size[2] * 0.56) if with_sleeping_roll == "top" else (z_center - size[2] * 0.55)
        bm_roll = bm_cylinder(0.068, size[0] * 1.18, 26, loc=(0.0, yb + 0.010, rz), rot=(0.0, math.pi * 0.5, 0.0))
        ab.add_bmesh("sleeping_roll", bm_roll, mat_accent, "rigid_anchor", anchor=anc, bevel=0.008, subsurf=1, uv_mode="cyl_z", uv_weight=1.1, pattern="ribbed")
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_rs = bm_cylinder(0.072, 0.018, 22, loc=(side * 0.095, yb + 0.010, rz), rot=(0.0, math.pi * 0.5, 0.0), cap_ends=False)
            ab.add_bmesh(f"roll_strap_{sn}", bm_rs, MAT_DARK, "rigid_anchor", anchor=anc, solidify=0.004, uv_mode="cyl_z", uv_weight=0.15)

    if with_canteen:
        bm_ct = bm_cylinder(0.036, 0.145, 20, loc=(size[0] * 0.56 + 0.045, yb, z_center - 0.03))
        ab.add_bmesh("canteen_body", bm_ct, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.006, uv_mode="cyl_z", uv_weight=0.45)
        bm_cp = bm_cylinder(0.015, 0.022, 14, loc=(size[0] * 0.56 + 0.045, yb, z_center + 0.052))
        ab.add_bmesh("canteen_cap", bm_cp, MAT_DARK, "rigid_anchor", anchor=anc, bevel=0.002, uv_mode="cyl_z", uv_weight=0.1)

    if with_antenna:
        bm_ant = bm_cylinder(0.0045, 0.36, 10, loc=(-size[0] * 0.45, yb + 0.02, z_center + size[2] * 0.52 + 0.14), rot=(0.08, -0.06, 0.0), r_top=0.002)
        ab.add_bmesh("pack_antenna", bm_ant, MAT_DARK, "rigid_anchor", anchor=anc, uv_mode="cyl_z", uv_weight=0.2)

    if with_cross:
        # Raised medical cross patch panel on rear of trauma pack
        bm_cr = bm_box((0.155, 0.016, 0.155), loc=(0.0, yb + size[1] * 0.52 + 0.008, z_center + 0.02))
        ab.add_bmesh("med_cross_panel", bm_cr, MAT_STRIPE, "rigid_anchor", anchor=anc, bevel=0.004, uv_mode="planar_y", uv_weight=0.95, pattern="cross")

    return anc


def _add_apron_bib(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    mat_id: int = MAT_SECONDARY,
    z_bot: float = 0.66,
    z_top: float = 1.29,
    clearance: float = 0.013,
    half_angle: float = 1.15,
    waist_only: bool = False,
) -> None:
    """Heavy full-length or waist-length work apron (welder leather, roughneck oil, concrete rubber)."""
    zt = 0.99 if waist_only else z_top
    bm_ap = bmesh.new()
    nz, nt = 16, 22
    grid = []
    for iz in range(nz):
        fz = iz / (nz - 1)
        z = z_bot + fz * (zt - z_bot)
        # Taper bib narrower at chest top, wider at hips/thighs
        ang_w = half_angle * (0.62 + 0.38 * (1.0 - fz)) if not waist_only else half_angle
        row = []
        for it in range(nt):
            ft = it / (nt - 1)
            theta = -math.pi * 0.5 + (ft - 0.5) * 2.0 * ang_w
            if z >= 0.84:
                pt, _ = env.torso_point(z, theta, clearance)
            else:
                # Below hips, drape slightly forward over thighs cleanly
                pt_h, nrm_h = env.torso_point(0.84, theta, clearance + 0.014 * (0.84 - z) / 0.22)
                pt = Vector((pt_h.x * (1.0 + 0.08 * (0.84 - z) / 0.22), pt_h.y - 0.012 * (0.84 - z) / 0.22, z))
            row.append(bm_ap.verts.new(pt))
        grid.append(row)
    for iz in range(nz - 1):
        for it in range(nt - 1):
            bm_ap.faces.new((grid[iz][it], grid[iz][it + 1], grid[iz + 1][it + 1], grid[iz + 1][it]))
    ab.add_bmesh("apron_body", bm_ap, mat_id, "torso_soft", solidify=0.008, subsurf=1, uv_mode="planar_y", uv_weight=2.8)

    # Waist tie strap around back
    bm_wt = bm_surface_patch(env, 0.96, 1.00, 0.0, math.pi, clearance=clearance + 0.002, nz=3, nt=20, closed_ring=False)
    ab.add_bmesh("apron_waist_tie", bm_wt, MAT_LEATHER, "torso_soft", solidify=0.006, uv_mode="cyl_z", uv_weight=0.45)

    if not waist_only:
        # Neck / X-back support straps
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_ns = bm_shoulder_strap(env, side, width=0.028, z_front=1.26, z_back=0.98, clearance=clearance + 0.002, segs=18, x_front=side * 0.082, x_back=-side * 0.065)
            ab.add_bmesh(f"apron_strap_{sn}", bm_ns, MAT_LEATHER, "torso_soft", solidify=0.006, uv_mode="box", uv_weight=0.45)


# =============================================================================
# Extended Helpers for Skins 21..40 (Strict |x| <= 0.215, Summer/Winter Fit)
# =============================================================================

def _torso_frame(env: SurfaceEnvelope, z: float, theta: float, clearance: float) -> Tuple[Vector, Vector, float]:
    """Return (surface_point, outward_radial_normal, yaw) where local -Y points along normal."""
    pt, nrm = env.torso_point(z, theta, clearance)
    yaw = math.atan2(nrm.y, nrm.x) + math.pi * 0.5
    return pt, nrm, yaw


def _xform_local(bm: bmesh.types.BMesh, origin: Vector, yaw: float) -> bmesh.types.BMesh:
    """Transform local-space bmesh (-Y outward, +X tangent, +Z up) onto torso frame."""
    mat = Matrix.Translation(origin) @ Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    return bm


def _bm_smooth_tube(
    pts: List[Vector],
    radius: float,
    radial_segs: int = 10,
    closed: bool = False,
    flat_aspect: float = 1.0,
) -> bmesh.types.BMesh:
    """Twist-free parallel-transport swept tube for hoses, ropes, tow coils, hooks & cables."""
    bm = bmesh.new()
    n = len(pts)
    if n < 2:
        return bm

    tangents: List[Vector] = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        if t.length < 1e-6:
            t = tangents[-1] if tangents else Vector((0.0, 0.0, 1.0))
        else:
            t = t.normalized()
        tangents.append(t)

    ref = Vector((0.0, 0.0, 1.0)) if abs(tangents[0].z) < 0.90 else Vector((1.0, 0.0, 0.0))
    b1 = tangents[0].cross(ref).normalized()
    b2 = tangents[0].cross(b1).normalized()

    rings = []
    for i, (p, t) in enumerate(zip(pts, tangents)):
        if i > 0:
            proj = b1 - t * b1.dot(t)
            if proj.length > 1e-6:
                b1 = proj.normalized()
            else:
                r_alt = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.90 else Vector((1.0, 0.0, 0.0))
                b1 = t.cross(r_alt).normalized()
            b2 = t.cross(b1).normalized()
        ring = []
        for k in range(radial_segs):
            a = 2.0 * math.pi * k / radial_segs
            off = b1 * (math.cos(a) * radius) + b2 * (math.sin(a) * radius * flat_aspect)
            ring.append(bm.verts.new(p + off))
        rings.append(ring)

    seg_count = n if closed else n - 1
    for i in range(seg_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for k in range(radial_segs):
            k1 = (k + 1) % radial_segs
            try:
                bm.faces.new((r0[k], r0[k1], r1[k1], r1[k]))
            except ValueError:
                pass
    if not closed and len(rings) >= 2:
        try:
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])
        except ValueError:
            pass
    return bm


def _bm_corrugated_hose(
    pts: List[Vector],
    r_min: float = 0.012,
    r_max: float = 0.0165,
    radial_segs: int = 10,
) -> bmesh.types.BMesh:
    """Twist-free accordion-ribbed breathing hose along a 3D spline."""
    bm = bmesh.new()
    n = len(pts)
    if n < 2:
        return bm

    tangents: List[Vector] = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        t = t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        tangents.append(t)

    ref = Vector((0.0, 0.0, 1.0)) if abs(tangents[0].z) < 0.90 else Vector((1.0, 0.0, 0.0))
    b1 = tangents[0].cross(ref).normalized()
    b2 = tangents[0].cross(b1).normalized()

    rings = []
    for i, (p, t) in enumerate(zip(pts, tangents)):
        if i > 0:
            proj = b1 - t * b1.dot(t)
            if proj.length > 1e-6:
                b1 = proj.normalized()
            else:
                r_alt = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.90 else Vector((1.0, 0.0, 0.0))
                b1 = t.cross(r_alt).normalized()
            b2 = t.cross(b1).normalized()
        rad = r_min if (i == 0 or i == n - 1 or i % 2 == 0) else r_max
        ring = []
        for k in range(radial_segs):
            a = 2.0 * math.pi * k / radial_segs
            off = b1 * (math.cos(a) * rad) + b2 * (math.sin(a) * rad)
            ring.append(bm.verts.new(p + off))
        rings.append(ring)

    for i in range(n - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for k in range(radial_segs):
            k1 = (k + 1) % radial_segs
            try:
                bm.faces.new((r0[k], r0[k1], r1[k1], r1[k]))
            except ValueError:
                pass
    try:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    except ValueError:
        pass
    return bm


def _shoulder_hose_points(
    env: SurfaceEnvelope,
    side: float,
    back_start: Vector,
    front_end: Vector,
    clearance: float,
    steps: int = 33,
) -> List[Vector]:
    """Generate smooth over-shoulder hose/tube points from back pack to front chest."""
    x_sh = side * 0.098
    y_f_sh = env.front_y(1.335, x_sh, clearance + 0.012)
    y_b_sh = env.back_y(1.335, x_sh, clearance + 0.012)
    yc = 0.5 * (y_f_sh + y_b_sh)
    ry = 0.5 * (y_b_sh - y_f_sh) + 0.014
    z_peak = env.shoulder_z + clearance + 0.022

    pts: List[Vector] = []
    for i in range(steps):
        t = i / (steps - 1)
        if t < 0.32:
            s = t / 0.32
            x = back_start.x + (x_sh - back_start.x) * s
            z = back_start.z + (1.335 - back_start.z) * s
            y_env = env.back_y(min(z, 1.335), x, clearance + 0.016)
            y = max(y_env, back_start.y * (1.0 - s) + (yc + ry) * s)
            pts.append(Vector((x, y, z)))
        elif t <= 0.62:
            s = (t - 0.32) / 0.30
            ang = math.pi * 0.5 - s * math.pi  # +pi/2 (back) -> -pi/2 (front)
            y = yc + ry * math.sin(ang)
            z = 1.335 + (z_peak - 1.335) * math.cos(ang)
            pts.append(Vector((x_sh, y, z)))
        else:
            s = (t - 0.62) / 0.38
            x = x_sh + (front_end.x - x_sh) * s
            z = 1.335 + (front_end.z - 1.335) * s
            y_env = env.front_y(min(z, 1.335), x, clearance + 0.016)
            y = min(y_env, (yc - ry) * (1.0 - s) + front_end.y * s)
            pts.append(Vector((x, y, z)))
    return pts


def _add_front_x_stripes(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    clearance: float = 0.025,
    mat_id: int = MAT_STRIPE,
    prefix: str = "front_x",
) -> None:
    """Raised diagonal X reflective bands across front chest (offset 2mm at crossing)."""
    for sign, sn, extra in ((+1.0, "A", 0.0), (-1.0, "B", 0.0025)):
        pts = []
        for i in range(10):
            t = i / 9.0
            z = 1.05 + t * 0.22
            x = sign * (-0.095 + t * 0.190)
            y = env.front_y(z, x, clearance + extra)
            pts.append(Vector((x, y, z)))
        bm_x = bm_tube_along_curve(pts, 0.016, radial_segs=6, flat_aspect=0.16)
        ab.add_bmesh(f"{prefix}_{sn}", bm_x, mat_id, "torso_soft", uv_mode="box", uv_weight=0.35, pattern="stripe_h")


def _add_dorsal_dring(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    clearance: float,
    z: float = 1.24,
    prefix: str = "dorsal",
) -> None:
    """Forged steel dorsal fall-arrest D-ring & reinforcement backplate on upper back."""
    yb = env.back_y(z, 0.0, clearance)
    anc = (0.0, yb, z)
    bm_dp = bm_box((0.112, 0.016, 0.092), loc=(0.0, yb + 0.008, z))
    ab.add_bmesh(f"{prefix}_plate", bm_dp, MAT_DARK, "rigid_anchor", anchor=anc, bevel=0.004, uv_mode="box", uv_weight=0.38)
    d_pts = [
        Vector((-0.036, yb + 0.020, z + 0.015)),
        Vector((0.036, yb + 0.020, z + 0.015)),
        Vector((0.036, yb + 0.032, z - 0.025)),
        Vector((0.0, yb + 0.038, z - 0.042)),
        Vector((-0.036, yb + 0.032, z - 0.025)),
    ]
    ab.add_bmesh(f"{prefix}_dring", _bm_smooth_tube(d_pts, 0.0075, 10, closed=True), MAT_METAL, "rigid_anchor", anchor=anc, uv_mode="box", uv_weight=0.30)


def _add_pressure_gauge(
    ab: AssemblyBuilder,
    origin: Vector,
    nrm: Vector,
    yaw: float,
    anc: Tuple[float, float, float],
    name: str,
    lx: float = 0.0,
    ly_out: float = 0.034,
    lz: float = 0.0,
    radius: float = 0.035,
    mat_rim: int = MAT_METAL,
    mat_boot: Optional[int] = None,
) -> None:
    """Detailed 3D circular dial pressure gauge facing outward along local -Y."""
    depth = 0.022
    if mat_boot is not None:
        bm_bt = _xform_local(
            bm_cylinder(radius + 0.0055, depth + 0.004, 22, loc=(lx, -ly_out + 0.001, lz), rot=(math.pi * 0.5, 0.0, 0.0)),
            origin, yaw,
        )
        ab.add_bmesh(f"{name}_boot", bm_bt, mat_boot, "rigid_anchor", anchor=anc, bevel=0.003, uv_mode="cyl_z", uv_weight=0.25, no_push=True)
    bm_case = _xform_local(
        bm_cylinder(radius, depth, 22, loc=(lx, -ly_out, lz), rot=(math.pi * 0.5, 0.0, 0.0)),
        origin, yaw,
    )
    ab.add_bmesh(f"{name}_case", bm_case, mat_rim, "rigid_anchor", anchor=anc, bevel=0.002, uv_mode="cyl_z", uv_weight=0.28, no_push=True)
    bm_dial = _xform_local(
        bm_cylinder(radius * 0.84, 0.004, 20, loc=(lx, -ly_out - depth * 0.50, lz), rot=(math.pi * 0.5, 0.0, 0.0)),
        origin, yaw,
    )
    ab.add_bmesh(f"{name}_dial", bm_dial, MAT_STRIPE, "rigid_anchor", anchor=anc, uv_mode="planar_y", uv_weight=0.26, pattern="ruler", no_push=True)
    bm_ndl = _xform_local(
        bm_box((0.004, 0.003, radius * 1.15), loc=(lx + radius * 0.14, -ly_out - depth * 0.58, lz + radius * 0.14), rot=(0.0, 0.62, 0.0)),
        origin, yaw,
    )
    ab.add_bmesh(f"{name}_needle", bm_ndl, MAT_DARK, "rigid_anchor", anchor=anc, uv_mode="box", uv_weight=0.08, no_push=True)
    bm_pin = _xform_local(
        bm_cylinder(0.0045, 0.006, 10, loc=(lx, -ly_out - depth * 0.58, lz), rot=(math.pi * 0.5, 0.0, 0.0)),
        origin, yaw,
    )
    ab.add_bmesh(f"{name}_pin", bm_pin, MAT_ACCENT, "rigid_anchor", anchor=anc, uv_mode="box", uv_weight=0.06, no_push=True)
    bm_stem = _xform_local(
        bm_cylinder(0.0075, 0.028, 12, loc=(lx, -ly_out + 0.002, lz - radius - 0.011)),
        origin, yaw,
    )
    ab.add_bmesh(f"{name}_stem", bm_stem, MAT_METAL, "rigid_anchor", anchor=anc, bevel=0.001, uv_mode="cyl_z", uv_weight=0.10, no_push=True)


def _add_shackle(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    name: str,
    theta: float,
    z: float,
    clearance: float,
    pin_mat: int = MAT_ACCENT,
) -> None:
    """Forged 3D bow shackle (omega loop + colored alloy screw pin) hanging from belt."""
    pt, nrm, yaw = _torso_frame(env, z, theta, clearance)
    anc = (pt + nrm * 0.022)[:]
    # Omega bow curve in local XZ plane at y_local = -0.024
    bow_pts = []
    for k in range(13):
        a = -math.pi * 0.30 + (math.pi * 1.60) * k / 12.0
        bx = math.cos(a) * 0.025
        bz = -0.044 - math.sin(a) * 0.029
        bow_pts.append(Vector((bx, -0.024, bz)))
    bm_bow = _xform_local(_bm_smooth_tube(bow_pts, 0.0068, 8, closed=False), pt, yaw)
    ab.add_bmesh(f"{name}_bow", bm_bow, MAT_METAL, "rigid_anchor", anchor=anc, uv_mode="box", uv_weight=0.22)
    # Threaded pin crossing the upper ears
    bm_pin = _xform_local(bm_cylinder(0.0075, 0.056, 12, loc=(0.0, -0.024, -0.018), rot=(0.0, math.pi * 0.5, 0.0)), pt, yaw)
    ab.add_bmesh(f"{name}_pin", bm_pin, pin_mat, "rigid_anchor", anchor=anc, bevel=0.0015, uv_mode="cyl_z", uv_weight=0.14)
    # Pin collar tab
    bm_hd = _xform_local(bm_cylinder(0.011, 0.010, 12, loc=(0.030, -0.024, -0.018), rot=(0.0, math.pi * 0.5, 0.0)), pt, yaw)
    ab.add_bmesh(f"{name}_head", bm_hd, pin_mat, "rigid_anchor", anchor=anc, uv_mode="box", uv_weight=0.08)


def _add_carabiner(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    name: str,
    theta: float,
    z: float,
    clearance: float,
    mat_id: int = MAT_ACCENT,
) -> None:
    """Anodized climbing carabiner hanging from hip gear loop."""
    pt, nrm, yaw = _torso_frame(env, z, theta, clearance)
    anc = (pt + nrm * 0.020)[:]
    c_pts = [
        Vector((math.cos(a) * 0.019, -0.022, -0.036 + math.sin(a) * 0.036))
        for a in [2.0 * math.pi * k / 14 for k in range(14)]
    ]
    bm_c = _xform_local(_bm_smooth_tube(c_pts, 0.0052, 8, closed=True), pt, yaw)
    ab.add_bmesh(f"{name}_ring", bm_c, mat_id, "rigid_anchor", anchor=anc, uv_mode="box", uv_weight=0.16)
    bm_gate = _xform_local(bm_cylinder(0.0062, 0.032, 8, loc=(0.019, -0.022, -0.036)), pt, yaw)
    ab.add_bmesh(f"{name}_gate", bm_gate, MAT_METAL, "rigid_anchor", anchor=anc, uv_mode="cyl_z", uv_weight=0.08)


def _add_thigh_loops(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    mat_id: int = MAT_SECONDARY,
    accent_mat: int = MAT_ACCENT,
    prefix: str = "legloop",
) -> None:
    """Two independent padded climbing-harness leg loops hugging each thigh separately (strictly leg_L / leg_R)."""
    # Measured from data.pack pants.skin at z=0.65..0.72:
    # Left thigh (+X) spans x=[+0.010, +0.197], y=[-0.093, +0.109]
    # Right thigh (-X) spans x=[-0.199, -0.011], y=[-0.093, +0.109]
    z_bot, z_top = 0.662, 0.714
    z_mid = 0.5 * (z_bot + z_top)
    for side, sname, smode in ((+1.0, "L", "leg_L"), (-1.0, "R", "leg_R")):
        cx = side * 0.104
        cy = 0.008
        rx = 0.096
        ry = 0.106
        bm_lp = bmesh.new()
        nu, nv = 28, 3
        grid = []
        for iv in range(nv):
            z = z_bot + (z_top - z_bot) * (iv / (nv - 1))
            row = []
            for iu in range(nu):
                a = 2.0 * math.pi * iu / nu
                px = cx + math.cos(a) * rx
                # Strictly keep inner thigh edge inside each leg's half-space (zero bridge across gap!)
                if side > 0.0:
                    px = max(px, 0.008)
                else:
                    px = min(px, -0.008)
                py = cy + math.sin(a) * ry
                row.append(bm_lp.verts.new((px, py, z)))
            grid.append(row)
        for iv in range(nv - 1):
            for iu in range(nu):
                iu1 = (iu + 1) % nu
                bm_lp.faces.new((grid[iv][iu], grid[iv][iu1], grid[iv + 1][iu1], grid[iv + 1][iu]))
        ab.add_bmesh(f"{prefix}_{sname}", bm_lp, mat_id, smode, solidify=0.0065, subsurf=1, uv_mode="cyl_z", uv_weight=0.55, no_push=True)
        # Front-outer quick-adjust orange alloy buckle sitting flush on outer thigh strap
        bk_ang = -math.pi * 0.5 + side * 0.58
        bk_x = cx + math.cos(bk_ang) * (rx + 0.006)
        bk_y = cy + math.sin(bk_ang) * (ry + 0.006)
        bm_bk = bm_box((0.026, 0.012, 0.044), loc=(bk_x, bk_y, z_mid), rot=(0.0, 0.0, side * 0.58))
        ab.add_bmesh(f"{prefix}_bk_{sname}", bm_bk, accent_mat, smode, bevel=0.003, uv_mode="box", uv_weight=0.14, no_push=True)


def _add_shin_gaiters(
    ab: AssemblyBuilder,
    env: SurfaceEnvelope,
    mat_id: int = MAT_METAL,
    strap_mat: int = MAT_DARK,
    prefix: str = "gaiter",
) -> None:
    """Aluminized heat-resistant shin gaiters/spats skinned cleanly to LeftLeg / RightLeg."""
    for side, sname, smode in ((+1.0, "L", "leg_L"), (-1.0, "R", "leg_R")):
        kc, kr = env.knee_info[sname]
        r_g = kr + 0.015
        bm_g = bmesh.new()
        nz_g, nt_g = 9, 16
        grid = []
        for iz in range(nz_g):
            fz = iz / (nz_g - 1)
            z = 0.27 + fz * 0.19
            rr = r_g * (0.94 + 0.08 * fz)
            row = []
            for it in range(nt_g):
                ft = it / (nt_g - 1)
                ang = -math.pi * 0.5 + (ft - 0.5) * 2.45
                row.append(bm_g.verts.new((kc[0] + math.cos(ang) * rr, kc[1] + math.sin(ang) * rr, z)))
            grid.append(row)
        for iz in range(nz_g - 1):
            for it in range(nt_g - 1):
                bm_g.faces.new((grid[iz][it], grid[iz][it + 1], grid[iz + 1][it + 1], grid[iz + 1][it]))
        ab.add_bmesh(f"{prefix}_shell_{sname}", bm_g, mat_id, smode, solidify=0.008, subsurf=1, uv_mode="planar_y", uv_weight=0.95, pattern="ribbed")
        for zs in (0.31, 0.42):
            pts = [
                Vector((kc[0] + math.cos(a) * (r_g + 0.003), kc[1] + math.sin(a) * (r_g + 0.003), zs))
                for a in [2.0 * math.pi * k / 20 for k in range(20)]
            ]
            ab.add_bmesh(f"{prefix}_strap_{sname}_{int(zs*100)}", _bm_smooth_tube(pts, 0.009, 6, closed=True, flat_aspect=0.28), strap_mat, smode, uv_mode="box", uv_weight=0.16)
        # Top hi-vis reflective trim ring
        t_pts = [
            Vector((kc[0] + math.cos(a) * (r_g + 0.008), kc[1] + math.sin(a) * (r_g + 0.008), 0.445))
            for a in [-math.pi * 0.5 + (k / 13.0 - 0.5) * 2.35 for k in range(14)]
        ]
        ab.add_bmesh(f"{prefix}_refl_{sname}", _bm_smooth_tube(t_pts, 0.008, 6, closed=False, flat_aspect=0.25), MAT_STRIPE, smode, uv_mode="box", uv_weight=0.14, pattern="stripe_h")


# =============================================================================
# All 20 Unique Body-Gear Builders
# =============================================================================

def build_body_gear(skin: Dict, env: SurfaceEnvelope, is_winter: bool = False) -> AssemblyBuilder:
    gt = skin["gear_type"]
    suffix = "_w" if is_winter else ""
    ab = AssemblyBuilder(f"gear_{skin['num']:02d}{suffix}")
    clr = 0.011 if not is_winter else 0.012

    if gt == "foreman_hivis_belt":
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.97, z_top=1.34, clearance=clr, pattern="stripe_h")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=True)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.23, clearance=clr + 0.013)
        # Clear ID badge & chest pocket on right chest
        _add_pouch(ab, env, "id_pocket", -math.pi * 0.5 - 0.52, 1.21, (0.075, 0.018, 0.092), MAT_STRIPE, clearance=clr + 0.011, buckle=False)
        _add_belt(ab, env, z_belt=0.955, mat_id=MAT_LEATHER, clearance=clr + 0.008)
        _add_pouch(ab, env, "hip_pouch_L", -0.35, 0.93, (0.095, 0.052, 0.115), MAT_LEATHER, clearance=clr + 0.012)
        _add_pouch(ab, env, "hip_pouch_R", -math.pi + 0.35, 0.93, (0.095, 0.052, 0.115), MAT_LEATHER, clearance=clr + 0.012)
        _add_3d_hammer(ab, env, theta=0.22, z=0.93, clearance=clr + 0.018)
        _add_tape_measure(ab, env, theta=-math.pi - 0.15, z=0.95, clearance=clr + 0.018)

    elif gt == "excavator_belt_harness":
        # Heavy work utility belt with 3D open-end wrenches + CAT chest radio harness
        _add_belt(ab, env, z_belt=0.96, height=0.058, mat_id=MAT_LEATHER, clearance=clr + 0.004, big_buckle=True)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.036, z_front=0.97, z_back=0.97, clearance=clr + 0.003, segs=20)
            ab.add_bmesh(f"cat_susp_{sn}", bm_s, MAT_DARK, "torso_soft", solidify=0.007, uv_mode="box", uv_weight=0.55)
        # Chest radio harness pad & walkie-talkie
        _add_pouch(ab, env, "chest_rig", -math.pi * 0.5, 1.22, (0.135, 0.026, 0.105), MAT_SECONDARY, clearance=clr + 0.008, flap_mat=MAT_ACCENT)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.24, clearance=clr + 0.012)
        # Dual wrench holsters & 3D chrome spanners
        _add_pouch(ab, env, "wrench_holster", -0.25, 0.93, (0.095, 0.044, 0.125), MAT_LEATHER, clearance=clr + 0.010)
        _add_3d_wrench(ab, env, "wrench_big", -0.05, 0.95, length=0.22, clearance=clr + 0.018)
        _add_3d_wrench(ab, env, "wrench_med", -math.pi + 0.25, 0.95, length=0.18, clearance=clr + 0.018)
        _add_pouch(ab, env, "pliers_pouch", -math.pi + 0.48, 0.93, (0.072, 0.044, 0.115), MAT_DARK, clearance=clr + 0.010)

    elif gt == "road_class3_vest":
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.95, z_top=1.34, clearance=clr, pattern="stripe_h")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=True)
        # Broad cargo pockets on lower front + radio + whistle lanyard
        _add_pouch(ab, env, "cargo_L", -math.pi * 0.5 + 0.52, 1.02, (0.105, 0.030, 0.110), MAT_SECONDARY, clearance=clr + 0.012, flap_mat=MAT_ACCENT, buckle=False)
        _add_pouch(ab, env, "cargo_R", -math.pi * 0.5 - 0.52, 1.02, (0.105, 0.030, 0.110), MAT_SECONDARY, clearance=clr + 0.012, flap_mat=MAT_ACCENT, buckle=False)
        _add_walkie_talkie(ab, env, side=-1.0, z=1.24, clearance=clr + 0.014)
        _add_belt(ab, env, z_belt=0.945, height=0.048, mat_id=MAT_DARK, clearance=clr + 0.010)

    elif gt == "engineer_tube_vest":
        # Open graphite organizer vest + iconic diagonal hard-shell blueprint cylinder across back!
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.97, z_top=1.33, clearance=clr, front_zip=False, pattern="plain")
        _add_pouch(ab, env, "eng_pad", -math.pi * 0.5 + 0.52, 1.18, (0.098, 0.026, 0.125), MAT_PRIMARY, clearance=clr + 0.012, buckle=False)
        _add_pouch(ab, env, "eng_caliper", -math.pi * 0.5 - 0.52, 1.16, (0.088, 0.026, 0.115), MAT_DARK, clearance=clr + 0.012, flap_mat=MAT_ACCENT)
        # Diagonal blueprint tube across the back (+Y)
        yb = env.back_y(1.16, 0.0, clr + 0.018) + 0.062
        anc = (0.0, yb, 1.16)
        rot_t = (0.08, math.radians(-38.0), 0.0)
        bm_tube = bm_cylinder(0.052, 0.62, 28, loc=anc, rot=rot_t)
        ab.add_bmesh("blueprint_tube", bm_tube, MAT_DARK, "rigid_anchor", anchor=anc, bevel=0.005, subsurf=1, uv_mode="cyl_z", uv_weight=2.0, pattern="ribbed")
        # Threaded bright accent end caps on both ends of tube
        dvec = Euler(rot_t, "XYZ").to_matrix() @ Vector((0, 0, 0.315))
        for sign, sn in ((+1.0, "top"), (-1.0, "bot")):
            ep = Vector(anc) + dvec * sign
            bm_cap = bm_cylinder(0.056, 0.042, 24, loc=ep[:], rot=rot_t)
            ab.add_bmesh(f"tube_cap_{sn}", bm_cap, MAT_PRIMARY if sign > 0 else MAT_ACCENT, "rigid_anchor", anchor=anc, bevel=0.004, uv_mode="cyl_z", uv_weight=0.45)
        # Cross-body sling strap across front chest from left shoulder to right hip
        sling_pts = []
        for i in range(14):
            t = i / 13.0
            z = 1.35 - t * 0.38
            x = 0.105 - t * 0.255
            y = env.front_y(z, x, clr + 0.015)
            sling_pts.append(Vector((x, y, z)))
        ab.add_bmesh("tube_sling", bm_tube_along_curve(sling_pts, 0.018, 8, flat_aspect=0.22), MAT_DARK, "torso_soft", uv_mode="box", uv_weight=0.45)

    elif gt == "trucker_quilted_vest":
        # Thick sculpted quilted insulated baffle vest + stand-up collar + big brass trucker belt!
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.95, z_top=1.34, clearance=clr + 0.002, thickness=0.012, quilted=True, pattern="ribbed")
        # Quilted stand-up collar
        bm_col = bm_surface_patch(env, 1.34, 1.41, -math.pi * 0.15, math.pi * 1.15, clearance=clr + 0.006, nz=5, nt=24, closed_ring=False)
        ab.add_bmesh("trucker_collar", bm_col, MAT_SECONDARY, "torso_soft", solidify=0.014, subsurf=1, uv_mode="cyl_z", uv_weight=0.75)
        _add_pouch(ab, env, "log_pocket", -math.pi * 0.5 + 0.52, 1.22, (0.092, 0.022, 0.108), MAT_SECONDARY, clearance=clr + 0.018, flap_mat=MAT_LEATHER, buckle=False)
        _add_belt(ab, env, z_belt=0.935, height=0.056, mat_id=MAT_LEATHER, clearance=clr + 0.008, big_buckle=True)
        # CB speaker mic clipped to left chest
        _add_pouch(ab, env, "cb_mic", -math.pi * 0.5 + 0.72, 1.26, (0.050, 0.028, 0.068), MAT_DARK, clearance=clr + 0.018, buckle=False)

    elif gt == "welder_leather_apron":
        # Full split-leather welding apron + chest electrode rod quiver with 3D steel rods!
        _add_apron_bib(ab, env, mat_id=MAT_SECONDARY, z_bot=0.66, z_top=1.30, clearance=clr + 0.002, half_angle=1.18)
        # Chest pocket + side electrode rod quiver
        _add_pouch(ab, env, "weld_bib_pkt", -math.pi * 0.5, 1.19, (0.145, 0.026, 0.105), MAT_LEATHER, clearance=clr + 0.012, buckle=False)
        # Cylindrical leather electrode rod tube on right hip with 5 3D welding rods sticking out!
        pt, nrm = env.torso_point(0.92, -math.pi + 0.42, clr + 0.018)
        pos = pt + nrm * 0.036
        anc = pos[:]
        bm_q = bm_cylinder(0.030, 0.24, 18, loc=(pos.x, pos.y, pos.z - 0.04), rot=(0.12, -0.18, 0.0))
        ab.add_bmesh("rod_quiver", bm_q, MAT_LEATHER, "rigid_anchor", anchor=anc, bevel=0.004, uv_mode="cyl_z", uv_weight=0.65)
        for ri in range(5):
            ang = 2 * math.pi * ri / 5
            rx = pos.x + math.cos(ang) * 0.012
            ry = pos.y + math.sin(ang) * 0.012
            bm_r = bm_cylinder(0.0032, 0.14, 8, loc=(rx, ry, pos.z + 0.10), rot=(0.12, -0.18, 0.0))
            ab.add_bmesh(f"weld_rod_{ri}", bm_r, MAT_METAL, "rigid_anchor", anchor=anc, uv_mode="box", uv_weight=0.08)
        _add_belt(ab, env, z_belt=0.97, height=0.050, mat_id=MAT_LEATHER, clearance=clr + 0.010)

    elif gt == "miner_battery_belt":
        # Heavy mining belt + brick battery pack on rear hip + coiled power cable + brass self-rescuer + reflective X-suspenders
        _add_belt(ab, env, z_belt=0.955, height=0.058, mat_id=MAT_DARK, clearance=clr + 0.004)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.042, z_front=0.96, z_back=0.96, clearance=clr + 0.004, segs=20, x_back=-side * 0.085)
            ab.add_bmesh(f"miner_susp_{sn}", bm_s, MAT_STRIPE, "torso_soft", solidify=0.007, uv_mode="box", uv_weight=0.65, pattern="stripe_h")
        # Heavy miner battery pack brick on rear-right hip
        bat_anc = _add_pouch(ab, env, "miner_battery", math.pi * 0.5 + 0.42, 0.94, (0.125, 0.068, 0.145), MAT_SECONDARY, clearance=clr + 0.012, flap_mat=MAT_DARK)
        # Coiled lamp power cable running from battery pack up the back to collar!
        c_pts = []
        for i in range(18):
            t = i / 17.0
            z = 1.01 + t * 0.37
            x = -0.075 * (1.0 - t) + 0.02 * math.sin(t * 14.0)
            y = env.back_y(z, x, clr + 0.018)
            c_pts.append(Vector((x, y, z)))
        ab.add_bmesh("miner_cable", bm_tube_along_curve(c_pts, 0.0065, 8), MAT_DARK, "torso_soft", uv_mode="box", uv_weight=0.3)
        # Brass self-rescuer oxygen canister on left hip
        _add_pouch(ab, env, "self_rescuer", 0.28, 0.94, (0.095, 0.062, 0.135), MAT_METAL, clearance=clr + 0.012, flap_mat=MAT_ACCENT)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.22, clearance=clr + 0.012)

    elif gt == "rigger_full_harness":
        # Full-body industrial fall-arrest harness: shoulder straps, sternum strap, waist belt, thigh leg loops, dorsal D-ring & 4 carabiners!
        _add_belt(ab, env, z_belt=0.965, height=0.062, mat_id=MAT_SECONDARY, clearance=clr + 0.004)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.048, z_front=0.97, z_back=0.97, clearance=clr + 0.004, segs=22)
            ab.add_bmesh(f"har_sh_{sn}", bm_s, MAT_SECONDARY, "torso_soft", solidify=0.009, subsurf=1, uv_mode="box", uv_weight=0.75, pattern="stripe_h")
            # Padded accent shoulder pads
            bm_p = bm_shoulder_strap(env, side, width=0.062, z_front=1.24, z_back=1.22, clearance=clr + 0.009, segs=12)
            ab.add_bmesh(f"har_pad_{sn}", bm_p, MAT_ACCENT, "torso_soft", solidify=0.010, subsurf=1, uv_mode="box", uv_weight=0.45)
        # Sternum chest strap & heavy quick-release buckle
        st_pts = [Vector((-0.105 + 0.21 * i / 8, env.front_y(1.22, -0.105 + 0.21 * i / 8, clr + 0.013), 1.22)) for i in range(9)]
        ab.add_bmesh("har_sternum", bm_tube_along_curve(st_pts, 0.016, 8, flat_aspect=0.25), MAT_SECONDARY, "torso_soft", uv_mode="box", uv_weight=0.25)
        bm_sb = bm_box((0.054, 0.018, 0.036), loc=(0.0, env.front_y(1.22, 0.0, clr + 0.018), 1.22))
        ab.add_bmesh("har_chest_bk", bm_sb, MAT_METAL, "rigid_anchor", anchor=(0.0, env.front_y(1.22, 0.0, clr + 0.016), 1.22), bevel=0.004, uv_mode="box", uv_weight=0.25)
        # Forged steel Dorsal D-Ring & back plate on upper back!
        yb = env.back_y(1.24, 0.0, clr + 0.016)
        anc_d = (0.0, yb, 1.24)
        bm_dp = bm_box((0.115, 0.016, 0.095), loc=(0.0, yb + 0.008, 1.24))
        ab.add_bmesh("dorsal_plate", bm_dp, MAT_DARK, "rigid_anchor", anchor=anc_d, bevel=0.004, uv_mode="box", uv_weight=0.4)
        d_pts = [
            Vector((-0.036, yb + 0.020, 1.255)),
            Vector((0.036, yb + 0.020, 1.255)),
            Vector((0.036, yb + 0.032, 1.215)),
            Vector((0.0, yb + 0.038, 1.198)),
            Vector((-0.036, yb + 0.032, 1.215)),
        ]
        ab.add_bmesh("dorsal_dring", bm_tube_along_curve(d_pts, 0.0075, 10, closed=True), MAT_METAL, "rigid_anchor", anchor=anc_d, uv_mode="box", uv_weight=0.3)
        # 4 anodized aluminum carabiners hanging from hip gear loops
        for idx, th in enumerate((-0.45, -0.15, -math.pi + 0.15, -math.pi + 0.45)):
            pt, nrm = env.torso_point(0.92, th, clr + 0.022)
            pos = pt + nrm * 0.022
            c_pts = [
                Vector((pos.x + math.cos(a) * 0.020, pos.y + math.sin(a) * 0.014, pos.z - 0.035 + math.sin(a) * 0.038))
                for a in [2 * math.pi * k / 14 for k in range(14)]
            ]
            ab.add_bmesh(f"carabiner_{idx}", bm_tube_along_curve(c_pts, 0.0055, 8, closed=True), MAT_ACCENT if idx % 2 == 0 else MAT_METAL, "rigid_anchor", anchor=pos[:], uv_mode="box", uv_weight=0.18)
        # Padded thigh leg loops (snug around thigh circumference, skinned strictly to LeftUpLeg / RightUpLeg!)
        for side, sname, smode in ((+1.0, "L", "leg_L"), (-1.0, "R", "leg_R")):
            tc, tr = env.thigh_info[sname]
            r_loop = min(tr, 0.084) + 0.009
            l_pts = [
                Vector((tc[0] + math.cos(a) * r_loop, tc[1] + math.sin(a) * r_loop, 0.75))
                for a in [2 * math.pi * k / 24 for k in range(24)]
            ]
            ab.add_bmesh(f"thigh_loop_{sname}", bm_tube_along_curve(l_pts, 0.016, 8, closed=True, flat_aspect=0.25), MAT_SECONDARY, smode, uv_mode="cyl_z", uv_weight=0.55)

    elif gt == "mechanic_bib_wrenches":
        # Heavy denim bib overalls front + wide elastic cross-back suspenders + brass clasps + red shop rag + mechanic wrench belt
        bm_bib = bm_surface_patch(env, 0.96, 1.28, -math.pi * 0.5 - 0.78, -math.pi * 0.5 + 0.78, clearance=clr + 0.002, nz=10, nt=18, closed_ring=False)
        ab.add_bmesh("bib_chest", bm_bib, MAT_SECONDARY, "torso_soft", solidify=0.009, subsurf=1, uv_mode="planar_y", uv_weight=1.8)
        # Front chest bib pocket with 3D screwdriver & brass clasps
        _add_pouch(ab, env, "bib_pocket", -math.pi * 0.5, 1.19, (0.140, 0.022, 0.105), MAT_SECONDARY, clearance=clr + 0.012, buckle=False)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.044, z_front=1.25, z_back=0.96, clearance=clr + 0.004, segs=20, x_back=-side * 0.075)
            ab.add_bmesh(f"mech_susp_{sn}", bm_s, MAT_SECONDARY, "torso_soft", solidify=0.008, uv_mode="box", uv_weight=0.65)
            yf = env.front_y(1.26, side * 0.095, clr + 0.015)
            bm_cl = bm_box((0.030, 0.014, 0.036), loc=(side * 0.095, yf, 1.26))
            ab.add_bmesh(f"brass_clasp_{sn}", bm_cl, MAT_STRIPE, "rigid_anchor", anchor=(side * 0.095, yf, 1.26), bevel=0.003, uv_mode="box", uv_weight=0.15)
        _add_belt(ab, env, z_belt=0.955, height=0.052, mat_id=MAT_LEATHER, clearance=clr + 0.008)
        _add_3d_wrench(ab, env, "mech_w1", -0.25, 0.94, length=0.22, clearance=clr + 0.018)
        _add_3d_wrench(ab, env, "mech_w2", -0.02, 0.94, length=0.18, clearance=clr + 0.018)
        _add_pouch(ab, env, "socket_pouch", -math.pi + 0.35, 0.93, (0.095, 0.048, 0.120), MAT_LEATHER, clearance=clr + 0.012)
        # Red shop rag hanging from back-left hip pocket!
        pt_r, nrm_r = env.torso_point(0.92, math.pi * 0.5 - 0.55, clr + 0.015)
        bm_rag = bm_box((0.085, 0.016, 0.165), loc=(pt_r.x + nrm_r.x * 0.018, pt_r.y + nrm_r.y * 0.018, 0.85), rot=(0.15, 0.08, 0.3), segs=2)
        ab.add_bmesh("shop_rag", bm_rag, MAT_ACCENT, "rigid_anchor", anchor=pt_r[:], bevel=0.005, subsurf=1, uv_mode="planar_y", uv_weight=0.55)

    elif gt == "logger_chaps_yoke":
        # Padded forestry shoulder log-carrying yoke + suspenders + logging wedge belt + ballistic chainsaw chaps on thighs!
        bm_yoke = bm_surface_patch(env, 1.24, 1.38, -math.pi, math.pi, clearance=clr + 0.004, nz=8, nt=32, closed_ring=True, v_neck_depth=0.07)
        ab.add_bmesh("logger_yoke", bm_yoke, MAT_SECONDARY, "torso_soft", solidify=0.014, subsurf=1, uv_mode="cyl_z", uv_weight=1.8, pattern="ribbed")
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.040, z_front=0.96, z_back=0.96, clearance=clr + 0.006, segs=20)
            ab.add_bmesh(f"log_susp_{sn}", bm_s, MAT_ACCENT, "torso_soft", solidify=0.007, uv_mode="box", uv_weight=0.55)
        _add_belt(ab, env, z_belt=0.955, height=0.055, mat_id=MAT_LEATHER, clearance=clr + 0.006)
        _add_pouch(ab, env, "wedge_pouch", 0.25, 0.92, (0.100, 0.050, 0.145), MAT_LEATHER, clearance=clr + 0.012, flap_mat=MAT_STRIPE)
        _add_pouch(ab, env, "chain_kit", -math.pi + 0.30, 0.93, (0.095, 0.048, 0.120), MAT_DARK, clearance=clr + 0.012)
        # Ballistic orange chainsaw chaps covering front of both thighs (skinned strictly to LeftUpLeg / RightUpLeg!)
        for side, sname, smode in ((+1.0, "L", "leg_L"), (-1.0, "R", "leg_R")):
            tc, tr = env.thigh_info[sname]
            r_chap = tr + 0.016
            bm_ch = bmesh.new()
            nz_c, nt_c = 10, 14
            grid = []
            for iz in range(nz_c):
                fz = iz / (nz_c - 1)
                z = 0.56 + fz * 0.27
                rr = r_chap * (0.86 + 0.14 * fz)
                row = []
                for it in range(nt_c):
                    ft = it / (nt_c - 1)
                    ang = -math.pi * 0.5 + (ft - 0.5) * 2.15
                    row.append(bm_ch.verts.new((tc[0] + math.cos(ang) * rr, tc[1] + math.sin(ang) * rr, z)))
                grid.append(row)
            for iz in range(nz_c - 1):
                for it in range(nt_c - 1):
                    bm_ch.faces.new((grid[iz][it], grid[iz][it + 1], grid[iz + 1][it + 1], grid[iz + 1][it]))
            ab.add_bmesh(f"chainsaw_chap_{sname}", bm_ch, MAT_SECONDARY, smode, solidify=0.010, subsurf=1, uv_mode="planar_y", uv_weight=1.35, pattern="stripe_h")
            # Rear leg cinch straps
            for zs in (0.61, 0.74):
                pts = [Vector((tc[0] + math.cos(a) * (r_chap + 0.002), tc[1] + math.sin(a) * (r_chap + 0.002), zs)) for a in [2 * math.pi * k / 20 for k in range(20)]]
                ab.add_bmesh(f"chap_strap_{sname}_{int(zs*100)}", bm_tube_along_curve(pts, 0.010, 6, closed=True, flat_aspect=0.25), MAT_DARK, smode, uv_mode="box", uv_weight=0.18)

    elif gt == "rescue_tactical_rig":
        # Crimson tactical rescue load-bearing vest + MOLLE pouches + shoulder radio + reflective chevrons + rescue belt
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.96, z_top=1.34, clearance=clr, thickness=0.010, pattern="stripe_x")
        _add_reflective_bands(ab, env, clearance=clr + 0.012, x_back=True)
        # Trauma chest pouch + dual side utility pouches + long-antenna rescue radio
        _add_pouch(ab, env, "trauma_pkt", -math.pi * 0.5 - 0.35, 1.12, (0.115, 0.044, 0.125), MAT_DARK, clearance=clr + 0.014, flap_mat=MAT_ACCENT)
        _add_pouch(ab, env, "rescue_pkt_L", -math.pi * 0.5 + 0.42, 1.07, (0.098, 0.042, 0.115), MAT_DARK, clearance=clr + 0.014, flap_mat=MAT_SECONDARY)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.24, clearance=clr + 0.015, long_antenna=True)
        _add_belt(ab, env, z_belt=0.945, height=0.056, mat_id=MAT_DARK, clearance=clr + 0.010)
        _add_pouch(ab, env, "rescue_back", math.pi * 0.5, 1.12, (0.210, 0.058, 0.220), MAT_SECONDARY, clearance=clr + 0.014, flap_mat=MAT_ACCENT)

    elif gt == "surveyor_vest_tube":
        # Multi-pocket orange surveyor vest + vertical cylindrical tripod/prism tube pack on back
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.96, z_top=1.34, clearance=clr, pattern="stripe_h")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=False)
        _add_pouch(ab, env, "fieldbook", -math.pi * 0.5 + 0.48, 1.18, (0.102, 0.028, 0.125), MAT_ACCENT, clearance=clr + 0.013, buckle=False)
        _add_pouch(ab, env, "compass_pkt", -math.pi * 0.5 - 0.48, 1.18, (0.084, 0.032, 0.095), MAT_ACCENT, clearance=clr + 0.013)
        _add_pouch(ab, env, "flagging_pkt", -math.pi * 0.5 + 0.55, 1.02, (0.105, 0.038, 0.105), MAT_DARK, clearance=clr + 0.013, flap_mat=MAT_STRIPE)
        # Vertical surveyor prism-case & tripod tube pack on back!
        yb = env.back_y(1.15, 0.0, clr + 0.018) + 0.068
        anc = (0.0, yb, 1.15)
        bm_pack = bm_box((0.23, 0.11, 0.36), loc=(0.0, yb, 1.12), segs=2)
        ab.add_bmesh("surv_pack", bm_pack, MAT_ACCENT, "rigid_anchor", anchor=anc, bevel=0.016, subsurf=1, uv_mode="box", uv_weight=2.0)
        bm_tube = bm_cylinder(0.044, 0.56, 22, loc=(-0.125, yb + 0.015, 1.20))
        ab.add_bmesh("surv_tube", bm_tube, MAT_DARK, "rigid_anchor", anchor=anc, bevel=0.005, uv_mode="cyl_z", uv_weight=1.1)
        bm_tcap = bm_cylinder(0.048, 0.034, 20, loc=(-0.125, yb + 0.015, 1.48))
        ab.add_bmesh("surv_tcap", bm_tcap, MAT_SECONDARY, "rigid_anchor", anchor=anc, bevel=0.003, uv_mode="cyl_z", uv_weight=0.3)

    elif gt == "arctic_expedition_pack":
        # Large polar expedition backpack with rolled sleeping mat, thermos & heavy stabilizer belt!
        _add_backpack_core(
            ab, env, mat_body=MAT_SECONDARY, mat_accent=MAT_DARK,
            size=(0.33, 0.19, 0.46), z_center=1.15, clearance=clr + 0.003,
            pattern="stripe_h", with_sleeping_roll="bottom", with_canteen=True, with_antenna=False,
        )
        _add_belt(ab, env, z_belt=0.955, height=0.062, mat_id=MAT_DARK, clearance=clr + 0.006)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.24, clearance=clr + 0.015)

    elif gt == "roughneck_apron_pad":
        # Oil-resistant rubberized slicker apron + padded right-shoulder pipe-handling guard + chest radio + chain belt
        _add_apron_bib(ab, env, mat_id=MAT_SECONDARY, z_bot=0.68, z_top=1.29, clearance=clr + 0.002, half_angle=1.16)
        # Heavy padded orange pipe-handling shoulder guard on right shoulder (-X)!
        bm_pad = bm_shoulder_strap(env, -1.0, width=0.105, z_front=1.22, z_back=1.20, clearance=clr + 0.005, segs=16, x_front=-0.125, x_back=-0.125)
        ab.add_bmesh("pipe_shoulder_pad", bm_pad, MAT_ACCENT, "torso_soft", solidify=0.018, subsurf=1, uv_mode="box", uv_weight=1.1, pattern="ribbed")
        _add_walkie_talkie(ab, env, side=+1.0, z=1.23, clearance=clr + 0.014)
        _add_belt(ab, env, z_belt=0.96, height=0.056, mat_id=MAT_DARK, clearance=clr + 0.010, big_buckle=True)
        _add_3d_wrench(ab, env, "rig_wrench", -0.18, 0.94, length=0.25, clearance=clr + 0.020)
        _add_pouch(ab, env, "rig_pouch", -math.pi + 0.35, 0.93, (0.102, 0.052, 0.130), MAT_LEATHER, clearance=clr + 0.012)

    elif gt == "blasting_chest_rig":
        # Tactical quarry blasting chest rig: 4 structured front pouches, center command pouch, X-harness, radio & rear demo pack
        bm_rig = bm_surface_patch(env, 1.01, 1.24, -math.pi * 0.5 - 1.15, -math.pi * 0.5 + 1.15, clearance=clr + 0.002, nz=8, nt=24, closed_ring=False)
        ab.add_bmesh("chest_panel", bm_rig, MAT_SECONDARY, "torso_soft", solidify=0.011, subsurf=1, uv_mode="planar_y", uv_weight=1.8)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.050, z_front=1.22, z_back=1.02, clearance=clr + 0.004, segs=20, x_back=-side * 0.080)
            ab.add_bmesh(f"blast_sh_{sn}", bm_s, MAT_DARK, "torso_soft", solidify=0.008, uv_mode="box", uv_weight=0.6)
        # 4 front detonator/charge magazine pouches across the chest
        for idx, th in enumerate((-math.pi * 0.5 - 0.72, -math.pi * 0.5 - 0.25, -math.pi * 0.5 + 0.25, -math.pi * 0.5 + 0.72)):
            _add_pouch(ab, env, f"mag_pouch_{idx}", th, 1.11, (0.070, 0.044, 0.128), MAT_SECONDARY, clearance=clr + 0.014, flap_mat=MAT_DARK)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.24, clearance=clr + 0.016, long_antenna=True)
        _add_belt(ab, env, z_belt=0.955, height=0.054, mat_id=MAT_DARK, clearance=clr + 0.006)
        # Compact rear demolition pack
        _add_pouch(ab, env, "demo_pack", math.pi * 0.5, 1.15, (0.24, 0.095, 0.27), MAT_SECONDARY, clearance=clr + 0.012, flap_mat=MAT_ACCENT)

    elif gt == "concrete_apron_kneepads":
        # Rubberized concrete waist apron + trowel holster + sculpted hard-shell hinged knee pads (skinned to LeftLeg / RightLeg!)
        _add_apron_bib(ab, env, mat_id=MAT_SECONDARY, z_bot=0.66, z_top=1.00, clearance=clr + 0.004, half_angle=1.22, waist_only=True)
        _add_belt(ab, env, z_belt=0.97, height=0.052, mat_id=MAT_DARK, clearance=clr + 0.011)
        _add_pouch(ab, env, "trowel_holster", -0.25, 0.93, (0.095, 0.044, 0.125), MAT_LEATHER, clearance=clr + 0.014)
        # 3D steel finishing trowel in holster!
        pt_t, nrm_t = env.torso_point(0.95, -0.05, clr + 0.022)
        pos_t = pt_t + nrm_t * 0.024
        anc_t = pos_t[:]
        bm_bl = bm_box((0.088, 0.006, 0.165), loc=(pos_t.x, pos_t.y, pos_t.z - 0.07), rot=(0.0, 0.1, 0.1))
        ab.add_bmesh("trowel_blade", bm_bl, MAT_METAL, "rigid_anchor", anchor=anc_t, bevel=0.0015, uv_mode="planar_y", uv_weight=0.35)
        bm_th = bm_cylinder(0.014, 0.095, 12, loc=(pos_t.x, pos_t.y, pos_t.z + 0.045), rot=(0.0, 0.1, 0.1))
        ab.add_bmesh("trowel_handle", bm_th, MAT_ACCENT, "rigid_anchor", anchor=anc_t, bevel=0.003, uv_mode="cyl_z", uv_weight=0.2)
        # Sculpted dual hard-shell articulated knee pads on BOTH knees!
        for side, sname, smode in ((+1.0, "L", "leg_L"), (-1.0, "R", "leg_R")):
            kc, kr = env.knee_info[sname]
            r_kp = kr + 0.014
            # Padded neoprene wrap around front of knee
            bm_kp = bmesh.new()
            nz_k, nt_k = 10, 14
            grid = []
            for iz in range(nz_k):
                fz = iz / (nz_k - 1)
                z = kc[2] - 0.082 + fz * 0.164
                bulge = 0.012 * math.sin(fz * math.pi)
                row = []
                for it in range(nt_k):
                    ft = it / (nt_k - 1)
                    ang = -math.pi * 0.5 + (ft - 0.5) * 1.95
                    row.append(bm_kp.verts.new((kc[0] + math.cos(ang) * (r_kp + bulge), kc[1] + math.sin(ang) * (r_kp + bulge), z)))
                grid.append(row)
            for iz in range(nz_k - 1):
                for it in range(nt_k - 1):
                    bm_kp.faces.new((grid[iz][it], grid[iz][it + 1], grid[iz + 1][it + 1], grid[iz + 1][it]))
            ab.add_bmesh(f"kneepad_foam_{sname}", bm_kp, MAT_DARK, smode, solidify=0.010, subsurf=1, uv_mode="planar_y", uv_weight=0.9)
            # Hard ribbed protective knee cap shell
            bm_sh = bm_sphere((0.056, 0.028, 0.068), loc=(kc[0], kc[1] - r_kp - 0.012, kc[2]), u_segs=18, v_segs=12)
            ab.add_bmesh(f"kneepad_cap_{sname}", bm_sh, MAT_ACCENT, smode, uv_mode="planar_y", uv_weight=0.75, pattern="ribbed")
            # Twin elastic rear knee straps
            for dz in (-0.048, 0.048):
                pts = [Vector((kc[0] + math.cos(a) * (r_kp + 0.002), kc[1] + math.sin(a) * (r_kp + 0.002), kc[2] + dz)) for a in [2 * math.pi * k / 20 for k in range(20)]]
                ab.add_bmesh(f"kp_strap_{sname}_{int(dz*1000)}", bm_tube_along_curve(pts, 0.010, 6, closed=True, flat_aspect=0.25), MAT_DARK, smode, uv_mode="box", uv_weight=0.18)

    elif gt == "hv_lineman_belt":
        # Dielectric lineman padded lumbar tool belt + side steel D-rings + insulated holsters + chest meter harness
        bm_lum = bm_surface_patch(env, 0.91, 1.03, 0.15, math.pi - 0.15, clearance=clr + 0.004, nz=6, nt=20, closed_ring=False)
        ab.add_bmesh("lumbar_pad", bm_lum, MAT_LEATHER, "torso_soft", solidify=0.018, subsurf=1, uv_mode="cyl_z", uv_weight=1.3)
        _add_belt(ab, env, z_belt=0.965, height=0.056, mat_id=MAT_LEATHER, clearance=clr + 0.010)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.038, z_front=0.97, z_back=0.99, clearance=clr + 0.004, segs=20)
            ab.add_bmesh(f"hv_susp_{sn}", bm_s, MAT_SECONDARY, "torso_soft", solidify=0.007, uv_mode="box", uv_weight=0.55)
            # Heavy lineman climbing D-ring on each hip
            th = 0.0 if side > 0 else math.pi
            pt, nrm = env.torso_point(0.965, th, clr + 0.022)
            pos = pt + nrm * 0.024
            d_pts = [Vector((pos.x, pos.y + math.cos(a) * 0.028, pos.z + math.sin(a) * 0.034)) for a in [2 * math.pi * k / 14 for k in range(14)]]
            ab.add_bmesh(f"hv_dring_{sn}", bm_tube_along_curve(d_pts, 0.007, 8, closed=True), MAT_METAL, "rigid_anchor", anchor=pos[:], uv_mode="box", uv_weight=0.25)
        # Insulated yellow voltage tester pouch & leather lineman tool pouches
        _add_pouch(ab, env, "hv_meter", -math.pi * 0.5 + 0.45, 1.21, (0.082, 0.038, 0.125), MAT_ACCENT, clearance=clr + 0.012, flap_mat=MAT_DARK)
        _add_pouch(ab, env, "hv_tools_L", -0.35, 0.92, (0.110, 0.056, 0.145), MAT_LEATHER, clearance=clr + 0.014, flap_mat=MAT_ACCENT)
        _add_pouch(ab, env, "hv_tools_R", -math.pi + 0.35, 0.92, (0.110, 0.056, 0.145), MAT_LEATHER, clearance=clr + 0.014, flap_mat=MAT_ACCENT)
        # Yellow insulated pliers handles sticking out of left pouch
        pt_p, nrm_p = env.torso_point(0.99, -0.32, clr + 0.028)
        for pi in (-1, 1):
            bm_pl = bm_cylinder(0.008, 0.105, 10, loc=(pt_p.x + nrm_p.x * 0.035 + pi * 0.012, pt_p.y + nrm_p.y * 0.035, 1.02), rot=(0.0, pi * 0.12, 0.0))
            ab.add_bmesh(f"ins_plier_{pi}", bm_pl, MAT_ACCENT, "rigid_anchor", anchor=pt_p[:], bevel=0.002, uv_mode="cyl_z", uv_weight=0.12)

    elif gt == "paramedic_vest_medpack":
        # High-visibility EMS vest + structured crimson medical trauma backpack with raised white/red cross!
        _add_vest_shell(ab, env, MAT_ACCENT, z_bot=0.97, z_top=1.34, clearance=clr, pattern="stripe_h")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=False)
        _add_pouch(ab, env, "ems_shears", -math.pi * 0.5 - 0.48, 1.19, (0.088, 0.028, 0.112), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_STRIPE)
        _add_pouch(ab, env, "ems_gloves", -math.pi * 0.5 + 0.48, 1.05, (0.098, 0.034, 0.105), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_STRIPE)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.24, clearance=clr + 0.015)
        _add_backpack_core(
            ab, env, mat_body=MAT_SECONDARY, mat_accent=MAT_STRIPE,
            size=(0.30, 0.15, 0.40), z_center=1.15, clearance=clr + 0.014,
            pattern="plain", with_cross=True,
        )

    elif gt == "carpenter_framing_rig":
        # Multi-pocket oiled-leather framing carpenter's rig: wide belt, dual deep nail aprons, 3D claw hammer, 3D framing square, 3D tape measure & suspenders!
        _add_belt(ab, env, z_belt=0.96, height=0.064, mat_id=MAT_LEATHER, clearance=clr + 0.005)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.044, z_front=0.97, z_back=0.97, clearance=clr + 0.004, segs=20)
            ab.add_bmesh(f"carp_susp_{sn}", bm_s, MAT_DARK, "torso_soft", solidify=0.008, uv_mode="box", uv_weight=0.55)
        # Dual deep leather fastener & nail bags on front-left & front-right hips
        _add_pouch(ab, env, "nail_bag_L", -0.58, 0.90, (0.145, 0.072, 0.175), MAT_SECONDARY, clearance=clr + 0.010, flap_mat=MAT_LEATHER, buckle=False)
        _add_pouch(ab, env, "nail_bag_R", -math.pi + 0.58, 0.90, (0.145, 0.072, 0.175), MAT_SECONDARY, clearance=clr + 0.010, flap_mat=MAT_LEATHER, buckle=False)
        # Secondary front sub-pockets
        _add_pouch(ab, env, "screw_pkt_L", -0.62, 0.87, (0.095, 0.042, 0.105), MAT_LEATHER, clearance=clr + 0.062, buckle=False)
        _add_pouch(ab, env, "screw_pkt_R", -math.pi + 0.62, 0.87, (0.095, 0.042, 0.105), MAT_LEATHER, clearance=clr + 0.062, buckle=False)
        # 3D claw hammer, 3D contractor tape measure, and 3D steel carpenter's framing square on back-left hip!
        _add_3d_hammer(ab, env, theta=0.22, z=0.93, clearance=clr + 0.018)
        _add_tape_measure(ab, env, theta=-math.pi - 0.15, z=0.94, clearance=clr + 0.020)
        pt_sq, nrm_sq = env.torso_point(0.95, math.pi * 0.5 - 0.35, clr + 0.022)
        pos_sq = pt_sq + nrm_sq * 0.022
        anc_sq = pos_sq[:]
        bm_sq1 = bm_box((0.036, 0.005, 0.24), loc=(pos_sq.x, pos_sq.y, pos_sq.z - 0.04), rot=(0.06, 0.18, 0.0))
        bm_sq2 = bm_box((0.165, 0.005, 0.032), loc=(pos_sq.x - 0.065, pos_sq.y + 0.006, pos_sq.z + 0.065), rot=(0.06, 0.18, 0.0))
        ab.add_bmesh("framing_sq_v", bm_sq1, MAT_METAL, "rigid_anchor", anchor=anc_sq, bevel=0.001, uv_mode="planar_y", uv_weight=0.25, pattern="ruler")
        ab.add_bmesh("framing_sq_h", bm_sq2, MAT_METAL, "rigid_anchor", anchor=anc_sq, bevel=0.001, uv_mode="planar_y", uv_weight=0.2, pattern="ruler")

    elif gt == "scout_alpine_pack":
        # Technical alpine expedition backpack with top rolled sleeping bag, aluminum canteen, tall folding antenna & waist belt!
        _add_backpack_core(
            ab, env, mat_body=MAT_SECONDARY, mat_accent=MAT_ACCENT,
            size=(0.30, 0.18, 0.44), z_center=1.15, clearance=clr + 0.003,
            pattern="plain", with_sleeping_roll="top", with_canteen=True, with_antenna=True,
        )
        _add_belt(ab, env, z_belt=0.955, height=0.054, mat_id=MAT_LEATHER, clearance=clr + 0.006)
        _add_pouch(ab, env, "scout_gps", -math.pi * 0.5 + 0.50, 1.22, (0.062, 0.028, 0.095), MAT_DARK, clearance=clr + 0.016, flap_mat=MAT_ACCENT, buckle=False)
        _add_pouch(ab, env, "scout_hip_pkt", -0.32, 0.93, (0.092, 0.044, 0.115), MAT_LEATHER, clearance=clr + 0.012)

    # =========================================================================
    # Skins 21..40 — 20 New Unique 3D Body-Gear Assemblies (v1.1.0)
    # =========================================================================

    elif gt == "asphalt_heat_vest_rake":
        # 21. Hi-vis vest with front & back X-stripes, heat apron + shin gaiters, belt thermal bottle & 3D asphalt temp probe/spatula
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.97, z_top=1.34, clearance=clr, pattern="stripe_h")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=True)
        _add_front_x_stripes(ab, env, clearance=clr + 0.016, mat_id=MAT_STRIPE, prefix="asp_fx")
        # Heat-resistant front waist apron & aluminized shin gaiters
        _add_apron_bib(ab, env, mat_id=MAT_DARK, z_bot=0.71, z_top=0.99, clearance=clr + 0.011, half_angle=1.02, waist_only=True)
        _add_shin_gaiters(ab, env, mat_id=MAT_METAL, strap_mat=MAT_DARK, prefix="asp_gaiter")
        _add_belt(ab, env, z_belt=0.965, height=0.050, mat_id=MAT_DARK, clearance=clr + 0.015)
        # Insulated belt thermal water bottle on front-left hip
        pt_b, nrm_b, yaw_b = _torso_frame(env, 0.92, -0.74, clr + 0.016)
        anc_b = (pt_b + nrm_b * 0.032)[:]
        ab.add_bmesh("asp_btl_cradle", _xform_local(bm_cylinder(0.034, 0.092, 18, loc=(0.0, -0.034, -0.025)), pt_b, yaw_b), MAT_DARK, "rigid_anchor", anchor=anc_b, bevel=0.003, uv_mode="cyl_z", uv_weight=0.35)
        ab.add_bmesh("asp_btl_body", _xform_local(bm_cylinder(0.030, 0.165, 20, loc=(0.0, -0.034, 0.015)), pt_b, yaw_b), MAT_METAL, "rigid_anchor", anchor=anc_b, bevel=0.004, uv_mode="cyl_z", uv_weight=0.48, no_push=True)
        ab.add_bmesh("asp_btl_cap", _xform_local(bm_cylinder(0.024, 0.032, 16, loc=(0.0, -0.034, 0.106), r_top=0.020), pt_b, yaw_b), MAT_ACCENT, "rigid_anchor", anchor=anc_b, bevel=0.002, uv_mode="cyl_z", uv_weight=0.18, no_push=True)
        # 3D asphalt temperature dial probe & flat metal scraper spatula on front-right hip
        pt_p, nrm_p, yaw_p = _torso_frame(env, 0.94, -math.pi + 0.90, clr + 0.016)
        anc_p = (pt_p + nrm_p * 0.026)[:]
        ab.add_bmesh("asp_holster", _xform_local(bm_box((0.068, 0.032, 0.112), loc=(0.0, -0.022, -0.028)), pt_p, yaw_p), MAT_LEATHER, "rigid_anchor", anchor=anc_p, bevel=0.005, uv_mode="box", uv_weight=0.35)
        # Spatula scraper blade + handle
        ab.add_bmesh("asp_spatula_bl", _xform_local(bm_box((0.052, 0.005, 0.135), loc=(0.012, -0.032, -0.068), rot=(0.0, 0.08, 0.0)), pt_p, yaw_p), MAT_METAL, "rigid_anchor", anchor=anc_p, bevel=0.001, uv_mode="planar_y", uv_weight=0.28, pattern="ruler", no_push=True)
        ab.add_bmesh("asp_spatula_h", _xform_local(bm_cylinder(0.012, 0.088, 12, loc=(0.016, -0.032, 0.032), rot=(0.0, 0.08, 0.0)), pt_p, yaw_p), MAT_ACCENT, "rigid_anchor", anchor=anc_p, bevel=0.002, uv_mode="cyl_z", uv_weight=0.18, no_push=True)
        # Long digital asphalt thermometer stem & circular dial head
        ab.add_bmesh("asp_probe_stem", _xform_local(bm_cylinder(0.004, 0.185, 10, loc=(-0.016, -0.034, -0.028), rot=(0.0, -0.08, 0.0)), pt_p, yaw_p), MAT_METAL, "rigid_anchor", anchor=anc_p, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
        ab.add_bmesh("asp_probe_dial", _xform_local(bm_cylinder(0.024, 0.016, 18, loc=(-0.022, -0.036, 0.070), rot=(math.pi * 0.5, 0.0, 0.0)), pt_p, yaw_p), MAT_DARK, "rigid_anchor", anchor=anc_p, bevel=0.002, uv_mode="cyl_z", uv_weight=0.20, no_push=True)
        ab.add_bmesh("asp_probe_face", _xform_local(bm_cylinder(0.019, 0.004, 16, loc=(-0.022, -0.044, 0.070), rot=(math.pi * 0.5, 0.0, 0.0)), pt_p, yaw_p), MAT_GLASS, "rigid_anchor", anchor=anc_p, uv_mode="planar_y", uv_weight=0.14, no_push=True)

    elif gt == "ironworker_bolt_rig":
        # 22. Heavy leather ironworker belt, 2 deep bolt bags, 3D spud wrench, 3D sledgehammer & shoulder harness with dorsal steel D-ring
        _add_belt(ab, env, z_belt=0.96, height=0.064, mat_id=MAT_LEATHER, clearance=clr + 0.005, big_buckle=True)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.048, z_front=0.97, z_back=0.97, clearance=clr + 0.004, segs=22)
            ab.add_bmesh(f"iw_har_{sn}", bm_s, MAT_ACCENT, "torso_soft", solidify=0.009, subsurf=1, uv_mode="box", uv_weight=0.72, pattern="stripe_h")
            bm_p = bm_shoulder_strap(env, side, width=0.060, z_front=1.24, z_back=1.22, clearance=clr + 0.009, segs=12)
            ab.add_bmesh(f"iw_pad_{sn}", bm_p, MAT_DARK, "torso_soft", solidify=0.010, subsurf=1, uv_mode="box", uv_weight=0.40)
        st_pts = [Vector((-0.102 + 0.204 * i / 8, env.front_y(1.22, -0.102 + 0.204 * i / 8, clr + 0.014), 1.22)) for i in range(9)]
        ab.add_bmesh("iw_sternum", bm_tube_along_curve(st_pts, 0.015, 8, flat_aspect=0.25), MAT_ACCENT, "torso_soft", uv_mode="box", uv_weight=0.24)
        yf_st = env.front_y(1.22, 0.0, clr + 0.018)
        ab.add_bmesh("iw_chest_bk", bm_box((0.052, 0.018, 0.036), loc=(0.0, yf_st, 1.22)), MAT_METAL, "rigid_anchor", anchor=(0.0, yf_st, 1.22), bevel=0.004, uv_mode="box", uv_weight=0.22)
        _add_dorsal_dring(ab, env, clr + 0.016, z=1.24, prefix="iw_dorsal")
        # Dual deep canvas/leather ironworker bolt bags on front-left & front-right hips
        for sn, th in (("L", -0.82), ("R", -math.pi + 0.98)):
            pt_bg, nrm_bg, yaw_bg = _torso_frame(env, 0.87, th, clr + 0.013)
            anc_bg = (pt_bg + nrm_bg * 0.042)[:]
            ab.add_bmesh(f"bolt_bag_{sn}", _xform_local(bm_cylinder(0.042, 0.185, 18, loc=(0.0, -0.044, 0.0), r_top=0.050), pt_bg, yaw_bg), MAT_SECONDARY, "rigid_anchor", anchor=anc_bg, bevel=0.006, subsurf=1, uv_mode="cyl_z", uv_weight=0.85)
            ab.add_bmesh(f"bolt_rim_{sn}", _xform_local(bm_cylinder(0.053, 0.030, 18, loc=(0.0, -0.044, 0.088)), pt_bg, yaw_bg), MAT_LEATHER, "rigid_anchor", anchor=anc_bg, bevel=0.004, uv_mode="cyl_z", uv_weight=0.30, no_push=True)
            for bi, bx in enumerate((-0.018, 0.0, 0.018)):
                ab.add_bmesh(f"bolt_hd_{sn}_{bi}", _xform_local(bm_cylinder(0.009, 0.022, 6, loc=(bx, -0.044, 0.104)), pt_bg, yaw_bg), MAT_METAL, "rigid_anchor", anchor=anc_bg, uv_mode="box", uv_weight=0.08, no_push=True)
        # 3D Spud Wrench (open crescent jaw + long conical alignment tail) on left-rear hip
        pt_sp, nrm_sp, yaw_sp = _torso_frame(env, 0.94, 0.80, clr + 0.016)
        anc_sp = (pt_sp + nrm_sp * 0.026)[:]
        ab.add_bmesh("spud_frog", _xform_local(bm_box((0.044, 0.024, 0.056), loc=(0.0, -0.020, 0.006)), pt_sp, yaw_sp), MAT_LEATHER, "rigid_anchor", anchor=anc_sp, bevel=0.004, uv_mode="box", uv_weight=0.22)
        ab.add_bmesh("spud_tail", _xform_local(bm_cylinder(0.0038, 0.255, 14, loc=(0.0, -0.030, -0.105), r_top=0.0135), pt_sp, yaw_sp), MAT_METAL, "rigid_anchor", anchor=anc_sp, uv_mode="cyl_z", uv_weight=0.32, no_push=True)
        ab.add_bmesh("spud_collar", _xform_local(bm_box((0.036, 0.014, 0.028), loc=(0.0, -0.030, 0.028)), pt_sp, yaw_sp), MAT_METAL, "rigid_anchor", anchor=anc_sp, bevel=0.003, uv_mode="box", uv_weight=0.18, no_push=True)
        ab.add_bmesh("spud_jaw_L", _xform_local(bm_box((0.013, 0.013, 0.042), loc=(0.015, -0.030, 0.056), rot=(0.0, -0.18, 0.0)), pt_sp, yaw_sp), MAT_METAL, "rigid_anchor", anchor=anc_sp, bevel=0.002, uv_mode="box", uv_weight=0.14, no_push=True)
        ab.add_bmesh("spud_jaw_R", _xform_local(bm_box((0.013, 0.013, 0.042), loc=(-0.015, -0.030, 0.056), rot=(0.0, 0.18, 0.0)), pt_sp, yaw_sp), MAT_METAL, "rigid_anchor", anchor=anc_sp, bevel=0.002, uv_mode="box", uv_weight=0.14, no_push=True)
        # 3D Ironworker Beater / Sledgehammer on right-rear hip
        pt_sl, nrm_sl, yaw_sl = _torso_frame(env, 0.94, math.pi - 0.98, clr + 0.016)
        anc_sl = (pt_sl + nrm_sl * 0.028)[:]
        ab.add_bmesh("sledge_loop", _xform_local(bm_box((0.050, 0.042, 0.034), loc=(0.0, -0.026, 0.012)), pt_sl, yaw_sl), MAT_METAL, "rigid_anchor", anchor=anc_sl, bevel=0.004, uv_mode="box", uv_weight=0.18)
        ab.add_bmesh("sledge_handle", _xform_local(bm_cylinder(0.015, 0.265, 14, loc=(0.0, -0.030, -0.115), r_top=0.013), pt_sl, yaw_sl), MAT_LEATHER, "rigid_anchor", anchor=anc_sl, bevel=0.003, uv_mode="cyl_z", uv_weight=0.35, no_push=True)
        ab.add_bmesh("sledge_head", _xform_local(bm_box((0.112, 0.044, 0.044), loc=(0.0, -0.030, 0.022)), pt_sl, yaw_sl), MAT_DARK, "rigid_anchor", anchor=anc_sl, bevel=0.008, subsurf=1, uv_mode="box", uv_weight=0.40, no_push=True)
        for sx, sn in ((+1.0, "L"), (-1.0, "R")):
            ab.add_bmesh(f"sledge_face_{sn}", _xform_local(bm_cylinder(0.019, 0.010, 8, loc=(sx * 0.057, -0.030, 0.022), rot=(0.0, math.pi * 0.5, 0.0)), pt_sl, yaw_sl), MAT_METAL, "rigid_anchor", anchor=anc_sl, uv_mode="box", uv_weight=0.14, no_push=True)

    elif gt == "mason_canvas_apron_level":
        # 23. Heavy canvas mason bib apron with chest pocket, 3D pointed trowel in holster, 3D bricklayer pick hammer & 3D torpedo level
        _add_apron_bib(ab, env, mat_id=MAT_SECONDARY, z_bot=0.67, z_top=1.29, clearance=clr + 0.003, half_angle=1.18)
        _add_pouch(ab, env, "mason_bib_pkt", -math.pi * 0.5, 1.19, (0.148, 0.026, 0.106), MAT_LEATHER, clearance=clr + 0.013, buckle=False)
        # Carpenter pencil & chalk stick peeking from chest pocket
        pt_pc, nrm_pc, yaw_pc = _torso_frame(env, 1.245, -math.pi * 0.5 + 0.18, clr + 0.024)
        ab.add_bmesh("mason_pencil", _xform_local(bm_cylinder(0.0045, 0.085, 8, loc=(0.0, -0.012, 0.012), rot=(0.0, 0.14, 0.0)), pt_pc, yaw_pc), MAT_ACCENT, "rigid_anchor", anchor=pt_pc[:], uv_mode="cyl_z", uv_weight=0.10, no_push=True)
        _add_belt(ab, env, z_belt=0.965, height=0.052, mat_id=MAT_LEATHER, clearance=clr + 0.013)
        # Leather trowel holster & 3D pointed bricklayer diamond trowel on front-left hip
        pt_tr, nrm_tr, yaw_tr = _torso_frame(env, 0.94, -0.76, clr + 0.017)
        anc_tr = (pt_tr + nrm_tr * 0.028)[:]
        ab.add_bmesh("mason_trowel_hol", _xform_local(bm_box((0.086, 0.036, 0.118), loc=(0.0, -0.022, -0.030)), pt_tr, yaw_tr), MAT_LEATHER, "rigid_anchor", anchor=anc_tr, bevel=0.005, uv_mode="box", uv_weight=0.38)
        bm_dia = bmesh.new()
        v0 = bm_dia.verts.new((0.0, -0.032, -0.155))
        v1 = bm_dia.verts.new((0.044, -0.032, -0.055))
        v2 = bm_dia.verts.new((0.0, -0.032, -0.010))
        v3 = bm_dia.verts.new((-0.044, -0.032, -0.055))
        bm_dia.faces.new((v0, v1, v2, v3))
        ab.add_bmesh("mason_trowel_bl", _xform_local(bm_dia, pt_tr, yaw_tr), MAT_METAL, "rigid_anchor", anchor=anc_tr, solidify=0.0045, uv_mode="planar_y", uv_weight=0.35, no_push=True)
        ab.add_bmesh("mason_trowel_neck", _xform_local(bm_cylinder(0.0055, 0.048, 10, loc=(0.0, -0.036, 0.006), rot=(0.25, 0.0, 0.0)), pt_tr, yaw_tr), MAT_METAL, "rigid_anchor", anchor=anc_tr, uv_mode="cyl_z", uv_weight=0.10, no_push=True)
        ab.add_bmesh("mason_trowel_hdl", _xform_local(bm_cylinder(0.014, 0.095, 14, loc=(0.0, -0.044, 0.062), r_top=0.011), pt_tr, yaw_tr), MAT_LEATHER, "rigid_anchor", anchor=anc_tr, bevel=0.003, uv_mode="cyl_z", uv_weight=0.22, no_push=True)
        # 3D Mason's Brick Hammer (flat face + chisel pick) on right-rear hip
        pt_mh, nrm_mh, yaw_mh = _torso_frame(env, 0.94, math.pi - 0.96, clr + 0.018)
        anc_mh = (pt_mh + nrm_mh * 0.026)[:]
        ab.add_bmesh("mason_hm_loop", _xform_local(bm_box((0.044, 0.036, 0.030), loc=(0.0, -0.024, 0.012)), pt_mh, yaw_mh), MAT_METAL, "rigid_anchor", anchor=anc_mh, bevel=0.003, uv_mode="box", uv_weight=0.14)
        ab.add_bmesh("mason_hm_hdl", _xform_local(bm_cylinder(0.013, 0.245, 14, loc=(0.0, -0.028, -0.106), r_top=0.011), pt_mh, yaw_mh), MAT_LEATHER, "rigid_anchor", anchor=anc_mh, bevel=0.002, uv_mode="cyl_z", uv_weight=0.32, no_push=True)
        ab.add_bmesh("mason_hm_poll", _xform_local(bm_box((0.056, 0.026, 0.028), loc=(0.024, -0.028, 0.020)), pt_mh, yaw_mh), MAT_DARK, "rigid_anchor", anchor=anc_mh, bevel=0.003, uv_mode="box", uv_weight=0.22, no_push=True)
        ab.add_bmesh("mason_hm_chisel", _xform_local(bm_box((0.078, 0.012, 0.022), loc=(-0.038, -0.028, 0.018), rot=(0.0, 0.14, 0.0)), pt_mh, yaw_mh), MAT_METAL, "rigid_anchor", anchor=anc_mh, bevel=0.002, uv_mode="box", uv_weight=0.22, no_push=True)
        # 3D Torpedo Spirit Level tucked diagonally in front-right waist belt!
        pt_lv, nrm_lv, yaw_lv = _torso_frame(env, 0.96, -math.pi + 0.92, clr + 0.018)
        anc_lv = (pt_lv + nrm_lv * 0.024)[:]
        lv_rot = (0.0, 0.22, 0.0)
        ab.add_bmesh("torpedo_body", _xform_local(bm_box((0.034, 0.020, 0.215), loc=(0.0, -0.026, 0.012), rot=lv_rot), pt_lv, yaw_lv), MAT_ACCENT, "rigid_anchor", anchor=anc_lv, bevel=0.004, uv_mode="planar_y", uv_weight=0.45, pattern="ruler")
        for dz_v, vn in ((-0.055, "bot"), (0.0, "mid"), (0.055, "top")):
            ab.add_bmesh(f"torpedo_vial_{vn}", _xform_local(bm_cylinder(0.0085, 0.024, 12, loc=(dz_v * math.sin(0.22), -0.030, 0.012 + dz_v * math.cos(0.22)), rot=(math.pi * 0.5, 0.0, 0.0)), pt_lv, yaw_lv), MAT_GLASS if vn != "mid" else MAT_STRIPE, "rigid_anchor", anchor=anc_lv, uv_mode="box", uv_weight=0.10, no_push=True)
        for dz_e, en in ((-0.106, "bot"), (0.106, "top")):
            ab.add_bmesh(f"torpedo_cap_{en}", _xform_local(bm_box((0.036, 0.022, 0.016), loc=(dz_e * math.sin(0.22), -0.026, 0.012 + dz_e * math.cos(0.22)), rot=lv_rot), pt_lv, yaw_lv), MAT_DARK, "rigid_anchor", anchor=anc_lv, bevel=0.002, uv_mode="box", uv_weight=0.10, no_push=True)

    elif gt == "painter_coverall_spray":
        # 24. Painter utility harness, belt holster with 3D HVLP gravity spray gun (top paint cup + nozzle!), spare nozzles pouch & masking tape roll
        bm_rig = bm_surface_patch(env, 1.03, 1.24, -math.pi * 0.5 - 0.95, -math.pi * 0.5 + 0.95, clearance=clr + 0.003, nz=8, nt=20, closed_ring=False)
        ab.add_bmesh("paint_chest_rig", bm_rig, MAT_SECONDARY, "torso_soft", solidify=0.009, subsurf=1, uv_mode="planar_y", uv_weight=1.6)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.042, z_front=1.22, z_back=0.97, clearance=clr + 0.004, segs=20, x_back=-side * 0.075)
            ab.add_bmesh(f"paint_susp_{sn}", bm_s, MAT_DARK, "torso_soft", solidify=0.007, uv_mode="box", uv_weight=0.55)
        _add_pouch(ab, env, "paint_filter_pkt", -math.pi * 0.5 - 0.42, 1.16, (0.095, 0.030, 0.105), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_ACCENT)
        # 3D Masking tape roll clipped on front-left chest strap
        pt_tp, nrm_tp, yaw_tp = _torso_frame(env, 1.15, -math.pi * 0.5 + 0.48, clr + 0.016)
        anc_tp = (pt_tp + nrm_tp * 0.022)[:]
        ab.add_bmesh("masking_tape", _xform_local(bm_cylinder(0.044, 0.036, 22, loc=(0.0, -0.024, 0.0), rot=(math.pi * 0.5, 0.0, 0.0), cap_ends=False), pt_tp, yaw_tp), MAT_ACCENT, "rigid_anchor", anchor=anc_tp, solidify=0.011, uv_mode="cyl_z", uv_weight=0.38)
        _add_belt(ab, env, z_belt=0.955, height=0.052, mat_id=MAT_DARK, clearance=clr + 0.008)
        # 3D HVLP Gravity-Feed Paint Spray Gun in front-right waist holster!
        pt_sg, nrm_sg, yaw_sg = _torso_frame(env, 0.94, -math.pi + 0.94, clr + 0.017)
        anc_sg = (pt_sg + nrm_sg * 0.032)[:]
        ab.add_bmesh("spray_holster", _xform_local(bm_box((0.064, 0.044, 0.118), loc=(0.0, -0.026, -0.042)), pt_sg, yaw_sg), MAT_DARK, "rigid_anchor", anchor=anc_sg, bevel=0.006, uv_mode="box", uv_weight=0.38)
        # Pistol grip inside holster + aluminum body + front spray nozzle + trigger
        ab.add_bmesh("spray_grip", _xform_local(bm_box((0.026, 0.024, 0.110), loc=(0.0, -0.032, -0.022), rot=(0.0, -0.20, 0.0)), pt_sg, yaw_sg), MAT_DARK, "rigid_anchor", anchor=anc_sg, bevel=0.004, uv_mode="box", uv_weight=0.22, no_push=True)
        ab.add_bmesh("spray_body", _xform_local(bm_box((0.105, 0.026, 0.034), loc=(0.024, -0.034, 0.032)), pt_sg, yaw_sg), MAT_METAL, "rigid_anchor", anchor=anc_sg, bevel=0.004, subsurf=1, uv_mode="box", uv_weight=0.32, no_push=True)
        ab.add_bmesh("spray_nozzle", _xform_local(bm_cylinder(0.013, 0.032, 16, loc=(0.084, -0.034, 0.032), rot=(0.0, math.pi * 0.5, 0.0), r_top=0.007), pt_sg, yaw_sg), MAT_ACCENT, "rigid_anchor", anchor=anc_sg, bevel=0.002, uv_mode="cyl_z", uv_weight=0.18, no_push=True)
        ab.add_bmesh("spray_trigger", _xform_local(bm_box((0.008, 0.010, 0.042), loc=(0.032, -0.034, 0.002), rot=(0.0, 0.25, 0.0)), pt_sg, yaw_sg), MAT_METAL, "rigid_anchor", anchor=anc_sg, uv_mode="box", uv_weight=0.08, no_push=True)
        # Iconic top cylindrical gravity paint cup with screw lid!
        ab.add_bmesh("spray_cup_neck", _xform_local(bm_cylinder(0.010, 0.028, 12, loc=(0.028, -0.034, 0.056)), pt_sg, yaw_sg), MAT_METAL, "rigid_anchor", anchor=anc_sg, uv_mode="cyl_z", uv_weight=0.10, no_push=True)
        ab.add_bmesh("spray_cup", _xform_local(bm_cylinder(0.032, 0.086, 20, loc=(0.028, -0.034, 0.106), r_top=0.036), pt_sg, yaw_sg), MAT_STRIPE, "rigid_anchor", anchor=anc_sg, bevel=0.004, subsurf=1, uv_mode="cyl_z", uv_weight=0.45, no_push=True)
        ab.add_bmesh("spray_cup_lid", _xform_local(bm_cylinder(0.038, 0.016, 20, loc=(0.028, -0.034, 0.154)), pt_sg, yaw_sg), MAT_ACCENT, "rigid_anchor", anchor=anc_sg, bevel=0.003, uv_mode="cyl_z", uv_weight=0.22, no_push=True)
        # Spare spray-nozzle organizer pouch on front-left hip with 4 visible tip caps
        pt_nz, nrm_nz, yaw_nz = _torso_frame(env, 0.92, -0.78, clr + 0.016)
        anc_nz = (pt_nz + nrm_nz * 0.028)[:]
        ab.add_bmesh("nozzle_pouch", _xform_local(bm_box((0.115, 0.046, 0.112), loc=(0.0, -0.028, -0.012)), pt_nz, yaw_nz), MAT_SECONDARY, "rigid_anchor", anchor=anc_nz, bevel=0.006, subsurf=1, uv_mode="box", uv_weight=0.48)
        for ni, nx in enumerate((-0.036, -0.012, 0.012, 0.036)):
            ab.add_bmesh(f"spare_noz_{ni}", _xform_local(bm_cylinder(0.0085, 0.030, 12, loc=(nx, -0.032, 0.052)), pt_nz, yaw_nz), MAT_METAL if ni % 2 == 0 else MAT_ACCENT, "rigid_anchor", anchor=anc_nz, bevel=0.001, uv_mode="cyl_z", uv_weight=0.10, no_push=True)
            ab.add_bmesh(f"spare_wing_{ni}", _xform_local(bm_box((0.020, 0.006, 0.010), loc=(nx, -0.032, 0.068)), pt_nz, yaw_nz), MAT_ACCENT if ni % 2 == 0 else MAT_STRIPE, "rigid_anchor", anchor=anc_nz, uv_mode="box", uv_weight=0.06, no_push=True)

    elif gt == "pipefitter_wrench_rig":
        # 25. Heavy belt with large 3D Stillson pipe wrench, leather fittings pouch, chest pocket with 3D pressure gauge & safety harness straps
        _add_belt(ab, env, z_belt=0.96, height=0.062, mat_id=MAT_LEATHER, clearance=clr + 0.005, big_buckle=True)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.046, z_front=0.97, z_back=0.97, clearance=clr + 0.004, segs=22)
            ab.add_bmesh(f"pf_susp_{sn}", bm_s, MAT_SECONDARY, "torso_soft", solidify=0.008, uv_mode="box", uv_weight=0.65, pattern="stripe_h")
        st_pts = [Vector((-0.102 + 0.204 * i / 8, env.front_y(1.18, -0.102 + 0.204 * i / 8, clr + 0.013), 1.18)) for i in range(9)]
        ab.add_bmesh("pf_chest_strap", bm_tube_along_curve(st_pts, 0.014, 8, flat_aspect=0.25), MAT_DARK, "torso_soft", uv_mode="box", uv_weight=0.22)
        # Chest pocket + large round 3D pressure gauge on front-left chest
        _add_pouch(ab, env, "pf_chest_pkt", -math.pi * 0.5 + 0.46, 1.19, (0.098, 0.028, 0.115), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_LEATHER, buckle=False)
        pt_g, nrm_g, yaw_g = _torso_frame(env, 1.22, -math.pi * 0.5 + 0.46, clr + 0.022)
        _add_pressure_gauge(ab, pt_g, nrm_g, yaw_g, (pt_g + nrm_g * 0.032)[:], "pf_gauge", ly_out=0.034, radius=0.036, mat_rim=MAT_METAL, mat_boot=MAT_DARK)
        # Large 3D Stillson Adjustable Pipe Wrench on front-right hip!
        pt_pw, nrm_pw, yaw_pw = _torso_frame(env, 0.94, -math.pi + 0.92, clr + 0.017)
        anc_pw = (pt_pw + nrm_pw * 0.028)[:]
        ab.add_bmesh("stillson_loop", _xform_local(bm_box((0.056, 0.038, 0.034), loc=(0.0, -0.024, 0.014)), pt_pw, yaw_pw), MAT_METAL, "rigid_anchor", anchor=anc_pw, bevel=0.003, uv_mode="box", uv_weight=0.16)
        ab.add_bmesh("stillson_handle", _xform_local(bm_box((0.026, 0.016, 0.285), loc=(0.0, -0.032, -0.105)), pt_pw, yaw_pw), MAT_ACCENT, "rigid_anchor", anchor=anc_pw, bevel=0.004, subsurf=1, uv_mode="box", uv_weight=0.45, no_push=True)
        ab.add_bmesh("stillson_housing", _xform_local(bm_box((0.048, 0.026, 0.052), loc=(-0.006, -0.032, 0.036)), pt_pw, yaw_pw), MAT_ACCENT, "rigid_anchor", anchor=anc_pw, bevel=0.004, uv_mode="box", uv_weight=0.25, no_push=True)
        ab.add_bmesh("stillson_nut", _xform_local(bm_cylinder(0.016, 0.022, 16, loc=(-0.008, -0.032, 0.036)), pt_pw, yaw_pw), MAT_DARK, "rigid_anchor", anchor=anc_pw, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
        ab.add_bmesh("stillson_heel_jaw", _xform_local(bm_box((0.036, 0.018, 0.024), loc=(0.018, -0.032, 0.052)), pt_pw, yaw_pw), MAT_METAL, "rigid_anchor", anchor=anc_pw, bevel=0.002, uv_mode="box", uv_weight=0.18, no_push=True)
        ab.add_bmesh("stillson_hook_stem", _xform_local(bm_box((0.018, 0.016, 0.072), loc=(-0.012, -0.032, 0.080)), pt_pw, yaw_pw), MAT_METAL, "rigid_anchor", anchor=anc_pw, bevel=0.002, uv_mode="box", uv_weight=0.18, no_push=True)
        ab.add_bmesh("stillson_hook_jaw", _xform_local(bm_box((0.044, 0.018, 0.022), loc=(0.012, -0.032, 0.106), rot=(0.0, -0.10, 0.0)), pt_pw, yaw_pw), MAT_METAL, "rigid_anchor", anchor=anc_pw, bevel=0.002, uv_mode="box", uv_weight=0.18, no_push=True)
        # Leather fittings & brass elbow pouch on front-left hip
        _add_pouch(ab, env, "pf_fittings", -0.82, 0.91, (0.120, 0.054, 0.142), MAT_LEATHER, clearance=clr + 0.013, flap_mat=MAT_SECONDARY)
        pt_ft, nrm_ft, yaw_ft = _torso_frame(env, 0.99, -0.82, clr + 0.028)
        ab.add_bmesh("pf_brass_fit", _xform_local(bm_cylinder(0.016, 0.054, 14, loc=(0.020, -0.026, 0.012), rot=(0.0, 0.35, 0.0)), pt_ft, yaw_ft), MAT_METAL, "rigid_anchor", anchor=pt_ft[:], bevel=0.002, uv_mode="cyl_z", uv_weight=0.16, no_push=True)

    elif gt == "dozer_vest_thermos":
        # 26. Quilted insulated work vest, heavy belt with large buckle, large 3D steel thermos in hip holster & shoulder walkie-talkie
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.95, z_top=1.34, clearance=clr + 0.002, thickness=0.012, quilted=True, pattern="ribbed")
        bm_col = bm_surface_patch(env, 1.34, 1.405, -math.pi * 0.14, math.pi * 1.14, clearance=clr + 0.007, nz=5, nt=24, closed_ring=False)
        ab.add_bmesh("dozer_collar", bm_col, MAT_DARK, "torso_soft", solidify=0.014, subsurf=1, uv_mode="cyl_z", uv_weight=0.72)
        _add_pouch(ab, env, "dozer_pkt_R", -math.pi * 0.5 - 0.50, 1.07, (0.098, 0.028, 0.108), MAT_SECONDARY, clearance=clr + 0.017, flap_mat=MAT_LEATHER, buckle=False)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.25, clearance=clr + 0.018)
        _add_belt(ab, env, z_belt=0.935, height=0.058, mat_id=MAT_LEATHER, clearance=clr + 0.010, big_buckle=True)
        # Large 3D Stanley-style rugged steel thermos in strapped leather hip holster (front-right hip)
        pt_th, nrm_th, yaw_th = _torso_frame(env, 0.92, -math.pi + 0.98, clr + 0.017)
        anc_th = (pt_th + nrm_th * 0.040)[:]
        ab.add_bmesh("thermos_body", _xform_local(bm_cylinder(0.039, 0.210, 22, loc=(0.0, -0.042, -0.010)), pt_th, yaw_th), MAT_ACCENT, "rigid_anchor", anchor=anc_th, bevel=0.005, subsurf=1, uv_mode="cyl_z", uv_weight=0.65)
        ab.add_bmesh("thermos_cup_lid", _xform_local(bm_cylinder(0.040, 0.056, 22, loc=(0.0, -0.042, 0.120)), pt_th, yaw_th), MAT_METAL, "rigid_anchor", anchor=anc_th, bevel=0.004, subsurf=1, uv_mode="cyl_z", uv_weight=0.35, no_push=True)
        ab.add_bmesh("thermos_base", _xform_local(bm_cylinder(0.040, 0.020, 22, loc=(0.0, -0.042, -0.118)), pt_th, yaw_th), MAT_METAL, "rigid_anchor", anchor=anc_th, bevel=0.002, uv_mode="cyl_z", uv_weight=0.18, no_push=True)
        for sz, sn in ((-0.052, "lo"), (0.042, "hi")):
            ab.add_bmesh(f"thermos_strap_{sn}", _xform_local(bm_cylinder(0.043, 0.026, 20, loc=(0.0, -0.042, sz)), pt_th, yaw_th), MAT_LEATHER, "rigid_anchor", anchor=anc_th, bevel=0.002, uv_mode="cyl_z", uv_weight=0.20, no_push=True)
        h_pts = [Vector((0.038, -0.042, -0.060)), Vector((0.054, -0.042, -0.048)), Vector((0.054, -0.042, 0.052)), Vector((0.038, -0.042, 0.064))]
        ab.add_bmesh("thermos_handle", _xform_local(_bm_smooth_tube(h_pts, 0.0065, 8), pt_th, yaw_th), MAT_DARK, "rigid_anchor", anchor=anc_th, uv_mode="box", uv_weight=0.16, no_push=True)
        _add_pouch(ab, env, "dozer_hip_pouch", -0.76, 0.92, (0.095, 0.046, 0.115), MAT_LEATHER, clearance=clr + 0.014)

    elif gt == "escort_beacon_vest":
        # 27. Class-3 hi-vis escort vest, long-antenna radio, 3D illuminated traffic wand on belt & rigid chest clipboard manifest
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.95, z_top=1.34, clearance=clr, pattern="stripe_h")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=True)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_rs = bm_shoulder_strap(env, side, width=0.034, z_front=1.15, z_back=1.16, clearance=clr + 0.012, segs=16)
            ab.add_bmesh(f"esc_refl_sh_{sn}", bm_rs, MAT_STRIPE, "torso_soft", solidify=0.004, uv_mode="box", uv_weight=0.35, pattern="stripe_h")
        _add_walkie_talkie(ab, env, side=+1.0, z=1.24, clearance=clr + 0.015, long_antenna=True)
        # Rigid chest manifest clipboard on front-right chest
        pt_cb, nrm_cb, yaw_cb = _torso_frame(env, 1.18, -math.pi * 0.5 - 0.45, clr + 0.016)
        anc_cb = (pt_cb + nrm_cb * 0.016)[:]
        ab.add_bmesh("esc_clip_board", _xform_local(bm_box((0.108, 0.012, 0.146), loc=(0.0, -0.014, 0.0)), pt_cb, yaw_cb), MAT_DARK, "rigid_anchor", anchor=anc_cb, bevel=0.003, uv_mode="planar_y", uv_weight=0.52)
        ab.add_bmesh("esc_clip_paper", _xform_local(bm_box((0.094, 0.005, 0.124), loc=(0.0, -0.021, -0.004)), pt_cb, yaw_cb), MAT_STRIPE, "rigid_anchor", anchor=anc_cb, uv_mode="planar_y", uv_weight=0.45, pattern="ruler", no_push=True)
        ab.add_bmesh("esc_clip_metal", _xform_local(bm_box((0.046, 0.012, 0.020), loc=(0.0, -0.022, 0.064)), pt_cb, yaw_cb), MAT_METAL, "rigid_anchor", anchor=anc_cb, bevel=0.002, uv_mode="box", uv_weight=0.14, no_push=True)
        ab.add_bmesh("esc_clip_pen", _xform_local(bm_cylinder(0.0045, 0.105, 8, loc=(0.044, -0.024, 0.005)), pt_cb, yaw_cb), MAT_ACCENT, "rigid_anchor", anchor=anc_cb, uv_mode="cyl_z", uv_weight=0.10, no_push=True)
        _add_belt(ab, env, z_belt=0.945, height=0.050, mat_id=MAT_DARK, clearance=clr + 0.011)
        # 3D Traffic marshaling signal baton/wand on front-right hip
        pt_wd, nrm_wd, yaw_wd = _torso_frame(env, 0.94, -math.pi + 0.90, clr + 0.017)
        anc_wd = (pt_wd + nrm_wd * 0.026)[:]
        ab.add_bmesh("wand_ring", _xform_local(bm_box((0.044, 0.036, 0.032), loc=(0.0, -0.022, 0.010)), pt_wd, yaw_wd), MAT_DARK, "rigid_anchor", anchor=anc_wd, bevel=0.003, uv_mode="box", uv_weight=0.16)
        ab.add_bmesh("wand_handle", _xform_local(bm_cylinder(0.016, 0.115, 16, loc=(0.0, -0.028, 0.018)), pt_wd, yaw_wd), MAT_DARK, "rigid_anchor", anchor=anc_wd, bevel=0.002, uv_mode="cyl_z", uv_weight=0.28, no_push=True)
        ab.add_bmesh("wand_collar", _xform_local(bm_cylinder(0.019, 0.018, 16, loc=(0.0, -0.028, -0.042)), pt_wd, yaw_wd), MAT_METAL, "rigid_anchor", anchor=anc_wd, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
        ab.add_bmesh("wand_cone", _xform_local(bm_cylinder(0.015, 0.185, 18, loc=(0.0, -0.028, -0.142), r_top=0.018), pt_wd, yaw_wd), MAT_ACCENT, "rigid_anchor", anchor=anc_wd, bevel=0.003, uv_mode="cyl_z", uv_weight=0.52, pattern="stripe_h", no_push=True)
        ab.add_bmesh("wand_tip", _xform_local(bm_cylinder(0.015, 0.014, 16, loc=(0.0, -0.028, -0.238)), pt_wd, yaw_wd), MAT_DARK, "rigid_anchor", anchor=anc_wd, uv_mode="cyl_z", uv_weight=0.10, no_push=True)
        _add_pouch(ab, env, "esc_hip_pkt", -0.76, 0.92, (0.098, 0.042, 0.115), MAT_SECONDARY, clearance=clr + 0.014, flap_mat=MAT_STRIPE)

    elif gt == "tanker_hazmat_harness":
        # 28. Flame-resistant reflective vest, 3D portable multi-gas analyzer on chest, grounding cable & alligator clamp, belt gloves
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.96, z_top=1.34, clearance=clr, thickness=0.009, pattern="stripe_h")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=True)
        # 3D Portable Multi-Gas Analyzer on front-left chest
        pt_ga, nrm_ga, yaw_ga = _torso_frame(env, 1.21, -math.pi * 0.5 + 0.48, clr + 0.016)
        anc_ga = (pt_ga + nrm_ga * 0.022)[:]
        ab.add_bmesh("gas_det_body", _xform_local(bm_box((0.068, 0.032, 0.112), loc=(0.0, -0.022, 0.0)), pt_ga, yaw_ga), MAT_ACCENT, "rigid_anchor", anchor=anc_ga, bevel=0.006, subsurf=1, uv_mode="box", uv_weight=0.45)
        ab.add_bmesh("gas_det_lcd", _xform_local(bm_box((0.048, 0.006, 0.034), loc=(0.0, -0.038, 0.022)), pt_ga, yaw_ga), MAT_GLASS, "rigid_anchor", anchor=anc_ga, uv_mode="planar_y", uv_weight=0.20, no_push=True)
        ab.add_bmesh("gas_det_grill", _xform_local(bm_box((0.046, 0.006, 0.032), loc=(0.0, -0.038, -0.024)), pt_ga, yaw_ga), MAT_DARK, "rigid_anchor", anchor=anc_ga, uv_mode="planar_y", uv_weight=0.20, pattern="grill", no_push=True)
        ab.add_bmesh("gas_det_led", _xform_local(bm_sphere((0.011, 0.011, 0.012), loc=(0.018, -0.024, 0.060), u_segs=12, v_segs=8), pt_ga, yaw_ga), MAT_PRIMARY, "rigid_anchor", anchor=anc_ga, uv_mode="box", uv_weight=0.10, no_push=True)
        ab.add_bmesh("gas_det_probe", _xform_local(bm_cylinder(0.005, 0.055, 10, loc=(-0.018, -0.024, 0.082)), pt_ga, yaw_ga), MAT_METAL, "rigid_anchor", anchor=anc_ga, uv_mode="cyl_z", uv_weight=0.12, no_push=True)
        _add_pouch(ab, env, "tanker_chest_pkt", -math.pi * 0.5 - 0.48, 1.19, (0.086, 0.026, 0.105), MAT_DARK, clearance=clr + 0.013, flap_mat=MAT_STRIPE)
        _add_belt(ab, env, z_belt=0.955, height=0.054, mat_id=MAT_DARK, clearance=clr + 0.011)
        # Coiled static-grounding wire & 3D heavy alligator clamp on front-right hip
        pt_gr, nrm_gr, yaw_gr = _torso_frame(env, 0.92, -math.pi + 0.94, clr + 0.017)
        anc_gr = (pt_gr + nrm_gr * 0.028)[:]
        for ci in range(3):
            c_pts = [
                Vector((math.cos(a) * (0.042 + ci * 0.004), -0.022 - ci * 0.008, -0.032 + math.sin(a) * 0.052))
                for a in [2.0 * math.pi * k / 18 for k in range(18)]
            ]
            ab.add_bmesh(f"ground_coil_{ci}", _xform_local(_bm_smooth_tube(c_pts, 0.0055, 8, closed=True), pt_gr, yaw_gr), MAT_ACCENT if ci == 1 else MAT_DARK, "rigid_anchor", anchor=anc_gr, uv_mode="box", uv_weight=0.18)
        # Alligator grounding clamp hanging at front of coil
        ab.add_bmesh("clamp_jaw_A", _xform_local(bm_box((0.022, 0.014, 0.088), loc=(-0.008, -0.044, -0.045), rot=(0.0, 0.14, 0.0)), pt_gr, yaw_gr), MAT_METAL, "rigid_anchor", anchor=anc_gr, bevel=0.002, uv_mode="box", uv_weight=0.22, no_push=True)
        ab.add_bmesh("clamp_jaw_B", _xform_local(bm_box((0.022, 0.014, 0.088), loc=(0.008, -0.044, -0.045), rot=(0.0, -0.14, 0.0)), pt_gr, yaw_gr), MAT_METAL, "rigid_anchor", anchor=anc_gr, bevel=0.002, uv_mode="box", uv_weight=0.22, no_push=True)
        ab.add_bmesh("clamp_grip_A", _xform_local(bm_box((0.014, 0.016, 0.038), loc=(-0.014, -0.044, -0.008), rot=(0.0, 0.14, 0.0)), pt_gr, yaw_gr), MAT_PRIMARY, "rigid_anchor", anchor=anc_gr, bevel=0.002, uv_mode="box", uv_weight=0.12, no_push=True)
        ab.add_bmesh("clamp_grip_B", _xform_local(bm_box((0.014, 0.016, 0.038), loc=(0.014, -0.044, -0.008), rot=(0.0, -0.14, 0.0)), pt_gr, yaw_gr), MAT_PRIMARY, "rigid_anchor", anchor=anc_gr, bevel=0.002, uv_mode="box", uv_weight=0.12, no_push=True)
        # Heavy FR work gloves tucked over front-left hip belt!
        pt_gl, nrm_gl, yaw_gl = _torso_frame(env, 0.93, -0.76, clr + 0.017)
        anc_gl = (pt_gl + nrm_gl * 0.026)[:]
        for gi, gx, gz_off in ((0, -0.018, 0.0), (1, 0.018, -0.010)):
            ab.add_bmesh(f"glove_cuff_{gi}", _xform_local(bm_box((0.056, 0.020, 0.072), loc=(gx, -0.022, 0.004 + gz_off), rot=(0.06, 0.08 * (1 - 2 * gi), 0.0)), pt_gl, yaw_gl), MAT_LEATHER, "rigid_anchor", anchor=anc_gl, bevel=0.005, subsurf=1, uv_mode="box", uv_weight=0.28)
            ab.add_bmesh(f"glove_palm_{gi}", _xform_local(bm_box((0.050, 0.018, 0.062), loc=(gx, -0.025, -0.055 + gz_off)), pt_gl, yaw_gl), MAT_ACCENT if gi == 0 else MAT_LEATHER, "rigid_anchor", anchor=anc_gl, bevel=0.006, subsurf=1, uv_mode="box", uv_weight=0.24, no_push=True)
            for fi in range(4):
                fx = gx - 0.018 + fi * 0.012
                ab.add_bmesh(f"glove_f_{gi}_{fi}", _xform_local(bm_cylinder(0.0055, 0.040, 8, loc=(fx, -0.026, -0.100 + gz_off)), pt_gl, yaw_gl), MAT_ACCENT if gi == 0 else MAT_LEATHER, "rigid_anchor", anchor=anc_gl, uv_mode="cyl_z", uv_weight=0.06, no_push=True)
        _add_pouch(ab, env, "tanker_spill_kit", math.pi * 0.5, 1.09, (0.205, 0.056, 0.185), MAT_DARK, clearance=clr + 0.014, flap_mat=MAT_STRIPE)

    elif gt == "grader_laser_rig":
        # 29. Compact organizer vest, waist holster with 3D laser level receiver, 3D folding ruler & radio
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.97, z_top=1.33, clearance=clr, front_zip=True, pattern="plain")
        bm_rb = bm_surface_patch(env, 1.00, 1.036, -math.pi, math.pi, clearance=clr + 0.015, nz=3, nt=28, closed_ring=True)
        ab.add_bmesh("grader_refl", bm_rb, MAT_STRIPE, "torso_soft", solidify=0.0035, uv_mode="cyl_z", uv_weight=0.50, pattern="stripe_h")
        _add_pouch(ab, env, "grader_chest_R", -math.pi * 0.5 - 0.48, 1.19, (0.092, 0.026, 0.112), MAT_DARK, clearance=clr + 0.013, flap_mat=MAT_ACCENT)
        _add_pouch(ab, env, "grader_low_L", -math.pi * 0.5 + 0.50, 1.05, (0.098, 0.030, 0.098), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_DARK)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.24, clearance=clr + 0.015)
        _add_belt(ab, env, z_belt=0.955, height=0.050, mat_id=MAT_DARK, clearance=clr + 0.010)
        # 3D Rotary Laser Receiver / Grade Detector in front-right hip holster
        pt_lr, nrm_lr, yaw_lr = _torso_frame(env, 0.93, -math.pi + 0.94, clr + 0.017)
        anc_lr = (pt_lr + nrm_lr * 0.030)[:]
        ab.add_bmesh("laser_holster", _xform_local(bm_box((0.082, 0.048, 0.112), loc=(0.0, -0.028, -0.034)), pt_lr, yaw_lr), MAT_DARK, "rigid_anchor", anchor=anc_lr, bevel=0.006, uv_mode="box", uv_weight=0.40)
        ab.add_bmesh("laser_rx_body", _xform_local(bm_box((0.068, 0.036, 0.148), loc=(0.0, -0.032, 0.014)), pt_lr, yaw_lr), MAT_ACCENT, "rigid_anchor", anchor=anc_lr, bevel=0.006, subsurf=1, uv_mode="box", uv_weight=0.52, no_push=True)
        ab.add_bmesh("laser_rx_sensor", _xform_local(bm_box((0.020, 0.006, 0.088), loc=(0.016, -0.051, 0.018)), pt_lr, yaw_lr), MAT_GLASS, "rigid_anchor", anchor=anc_lr, uv_mode="planar_y", uv_weight=0.24, pattern="lens", no_push=True)
        ab.add_bmesh("laser_rx_lcd", _xform_local(bm_box((0.028, 0.006, 0.044), loc=(-0.012, -0.051, 0.036)), pt_lr, yaw_lr), MAT_STRIPE, "rigid_anchor", anchor=anc_lr, uv_mode="planar_y", uv_weight=0.20, no_push=True)
        ab.add_bmesh("laser_rx_clamp", _xform_local(bm_cylinder(0.012, 0.022, 12, loc=(0.038, -0.030, 0.034), rot=(0.0, math.pi * 0.5, 0.0)), pt_lr, yaw_lr), MAT_METAL, "rigid_anchor", anchor=anc_lr, uv_mode="cyl_z", uv_weight=0.12, no_push=True)
        # 3D Folding Measuring Ruler tucked into front-left hip pocket!
        pt_rl, nrm_rl, yaw_rl = _torso_frame(env, 0.94, -0.76, clr + 0.017)
        anc_rl = (pt_rl + nrm_rl * 0.026)[:]
        ab.add_bmesh("ruler_holster", _xform_local(bm_box((0.066, 0.034, 0.118), loc=(0.0, -0.022, -0.032)), pt_rl, yaw_rl), MAT_LEATHER, "rigid_anchor", anchor=anc_rl, bevel=0.005, uv_mode="box", uv_weight=0.35)
        for si in range(4):
            sx = -0.014 + si * 0.009
            sy = -0.026 - si * 0.0055
            tilt = 0.06 if si % 2 == 0 else -0.06
            ab.add_bmesh(f"fold_slat_{si}", _xform_local(bm_box((0.020, 0.0045, 0.195), loc=(sx, sy, 0.016), rot=(0.0, tilt, 0.0)), pt_rl, yaw_rl), MAT_STRIPE if si % 2 == 0 else MAT_ACCENT, "rigid_anchor", anchor=anc_rl, bevel=0.0008, uv_mode="planar_y", uv_weight=0.22, pattern="ruler", no_push=True)
        ab.add_bmesh("fold_rivet", _xform_local(bm_cylinder(0.0045, 0.024, 10, loc=(0.0, -0.034, 0.095), rot=(math.pi * 0.5, 0.0, 0.0)), pt_rl, yaw_rl), MAT_METAL, "rigid_anchor", anchor=anc_rl, uv_mode="box", uv_weight=0.08, no_push=True)

    elif gt == "cranechief_rigging_vest":
        # 30. Chief's reflective vest, 3D Crane Remote Belly-Box with dual 3D joysticks & E-Stop button, 2 steel shackles & radio
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.96, z_top=1.34, clearance=clr, pattern="stripe_h")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=True)
        _add_walkie_talkie(ab, env, side=-1.0, z=1.25, clearance=clr + 0.016, long_antenna=True)
        _add_belt(ab, env, z_belt=0.945, height=0.054, mat_id=MAT_DARK, clearance=clr + 0.011)
        # Dual 3D forged steel rigging bow shackles on front-left & front-right hips
        _add_shackle(ab, env, "crane_shackle_L", -0.72, 0.94, clr + 0.017, pin_mat=MAT_PRIMARY)
        _add_shackle(ab, env, "crane_shackle_R", -math.pi + 0.90, 0.94, clr + 0.017, pin_mat=MAT_ACCENT)
        # ICONIC 3D Industrial Crane Belly-Box Remote Controller on chest harness!
        y_rem = env.front_y(1.07, 0.0, clr + 0.020) - 0.056
        z_rem = 1.075
        anc_r = (0.0, y_rem, z_rem)
        rem_rot = (0.34, 0.0, 0.0)
        rem_origin = Vector(anc_r)
        rem_mat = Matrix.Translation(rem_origin) @ Euler(rem_rot, "XYZ").to_matrix().to_4x4()

        def _rem_part(bm_in: bmesh.types.BMesh) -> bmesh.types.BMesh:
            bmesh.ops.transform(bm_in, matrix=rem_mat, verts=bm_in.verts)
            return bm_in

        # Remote neck/shoulder suspension straps
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            s_pts = [
                Vector((side * 0.095, env.front_y(1.33, side * 0.095, clr + 0.016), 1.33)),
                Vector((side * 0.098, env.front_y(1.22, side * 0.098, clr + 0.020), 1.22)),
                Vector((side * 0.096, y_rem + 0.022, z_rem + 0.028)),
            ]
            ab.add_bmesh(f"rem_strap_{sn}", _bm_smooth_tube(s_pts, 0.012, 8, flat_aspect=0.28), MAT_DARK, "torso_soft", uv_mode="box", uv_weight=0.22)

        # Molded belly-box housing + rubber side bumpers
        ab.add_bmesh("crane_rem_box", _rem_part(bm_box((0.212, 0.092, 0.066))), MAT_ACCENT, "rigid_anchor", anchor=anc_r, bevel=0.008, subsurf=1, uv_mode="box", uv_weight=0.95)
        for sx, sn in ((+1.0, "L"), (-1.0, "R")):
            ab.add_bmesh(f"crane_rem_bump_{sn}", _rem_part(bm_box((0.018, 0.098, 0.072), loc=(sx * 0.104, 0.0, 0.0))), MAT_DARK, "rigid_anchor", anchor=anc_r, bevel=0.005, uv_mode="box", uv_weight=0.25, no_push=True)
            # Dual-axis 3D joystick (rubber boot + chrome shaft + ball knob)
            jx = sx * 0.056
            ab.add_bmesh(f"crane_joy_boot_{sn}", _rem_part(bm_cylinder(0.018, 0.018, 14, loc=(jx, -0.005, 0.040), r_top=0.010)), MAT_DARK, "rigid_anchor", anchor=anc_r, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
            ab.add_bmesh(f"crane_joy_shaft_{sn}", _rem_part(bm_cylinder(0.005, 0.044, 10, loc=(jx, -0.005, 0.064), rot=(0.12, -sx * 0.10, 0.0))), MAT_METAL, "rigid_anchor", anchor=anc_r, uv_mode="cyl_z", uv_weight=0.10, no_push=True)
            ab.add_bmesh(f"crane_joy_knob_{sn}", _rem_part(bm_sphere((0.013, 0.013, 0.014), loc=(jx - sx * 0.003, -0.008, 0.088), u_segs=14, v_segs=10)), MAT_DARK, "rigid_anchor", anchor=anc_r, uv_mode="box", uv_weight=0.14, no_push=True)
        # Center status display + selector switches
        ab.add_bmesh("crane_rem_lcd", _rem_part(bm_box((0.046, 0.030, 0.006), loc=(0.0, 0.008, 0.035))), MAT_GLASS, "rigid_anchor", anchor=anc_r, uv_mode="planar_z", uv_weight=0.18, no_push=True)
        # Big red Emergency-Stop (E-Stop) mushroom button!
        ab.add_bmesh("crane_estop_base", _rem_part(bm_cylinder(0.016, 0.012, 16, loc=(0.0, -0.024, 0.038))), MAT_STRIPE, "rigid_anchor", anchor=anc_r, uv_mode="cyl_z", uv_weight=0.12, no_push=True)
        ab.add_bmesh("crane_estop_btn", _rem_part(bm_cylinder(0.015, 0.016, 16, loc=(0.0, -0.024, 0.050), r_top=0.018)), MAT_PRIMARY, "rigid_anchor", anchor=anc_r, bevel=0.003, uv_mode="cyl_z", uv_weight=0.16, no_push=True)

    elif gt == "hazmat_scba_pack":
        # 31. Hazmat SCBA harness with 3D breathing air cylinder + valve/gauge on back, corrugated hose over shoulder to chest & dosimeter
        yb_bp = env.back_y(1.15, 0.0, clr + 0.014) + 0.020
        anc_tk = (0.0, yb_bp + 0.078, 1.15)
        # Ergonomic SCBA harness backframe plate & wide shoulder/waist harness
        ab.add_bmesh("scba_backplate", bm_box((0.245, 0.028, 0.42), loc=(0.0, yb_bp, 1.15)), MAT_DARK, "rigid_anchor", anchor=anc_tk, bevel=0.009, subsurf=1, uv_mode="box", uv_weight=1.35)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_s = bm_shoulder_strap(env, side, width=0.052, z_front=0.96, z_back=0.98, clearance=clr + 0.005, segs=22)
            ab.add_bmesh(f"scba_sh_{sn}", bm_s, MAT_DARK, "torso_soft", solidify=0.010, subsurf=1, uv_mode="box", uv_weight=0.68)
            bm_r = bm_shoulder_strap(env, side, width=0.022, z_front=1.10, z_back=1.22, clearance=clr + 0.016, segs=16)
            ab.add_bmesh(f"scba_sh_refl_{sn}", bm_r, MAT_STRIPE, "torso_soft", solidify=0.0035, uv_mode="box", uv_weight=0.25, pattern="stripe_h")
        st_pts = [Vector((-0.102 + 0.204 * i / 8, env.front_y(1.22, -0.102 + 0.204 * i / 8, clr + 0.016), 1.22)) for i in range(9)]
        ab.add_bmesh("scba_sternum", bm_tube_along_curve(st_pts, 0.014, 8, flat_aspect=0.28), MAT_DARK, "torso_soft", uv_mode="box", uv_weight=0.22)
        _add_belt(ab, env, z_belt=0.955, height=0.060, mat_id=MAT_DARK, clearance=clr + 0.008, big_buckle=True)
        # 3D Compressed-Air SCBA Tank Cylinder + domed ends + retaining bands + bottom valve/gauge!
        yt = yb_bp + 0.095
        ab.add_bmesh("scba_tank_cyl", bm_cylinder(0.080, 0.36, 26, loc=(0.0, yt, 1.17)), MAT_ACCENT, "rigid_anchor", anchor=anc_tk, uv_mode="cyl_z", uv_weight=1.95, pattern="stripe_h")
        ab.add_bmesh("scba_tank_top", bm_sphere((0.080, 0.080, 0.062), loc=(0.0, yt, 1.35), u_segs=24, v_segs=14), MAT_ACCENT, "rigid_anchor", anchor=anc_tk, uv_mode="cyl_z", uv_weight=0.65, no_push=True)
        ab.add_bmesh("scba_tank_bot", bm_sphere((0.080, 0.080, 0.056), loc=(0.0, yt, 0.99), u_segs=24, v_segs=14), MAT_DARK, "rigid_anchor", anchor=anc_tk, uv_mode="cyl_z", uv_weight=0.55, no_push=True)
        for bz, bn in ((1.06, "lo"), (1.28, "hi")):
            ab.add_bmesh(f"scba_band_{bn}", bm_cylinder(0.084, 0.028, 24, loc=(0.0, yt, bz)), MAT_DARK, "rigid_anchor", anchor=anc_tk, bevel=0.003, uv_mode="cyl_z", uv_weight=0.35, no_push=True)
        # Bottom cylinder brass valve block + knurled handwheel + manifold gauge
        ab.add_bmesh("scba_valve", bm_cylinder(0.020, 0.054, 14, loc=(0.0, yt, 0.935)), MAT_METAL, "rigid_anchor", anchor=anc_tk, bevel=0.002, uv_mode="cyl_z", uv_weight=0.20, no_push=True)
        ab.add_bmesh("scba_wheel", bm_cylinder(0.028, 0.014, 16, loc=(0.0, yt + 0.024, 0.922), rot=(math.pi * 0.5, 0.0, 0.0)), MAT_PRIMARY, "rigid_anchor", anchor=anc_tk, bevel=0.003, uv_mode="cyl_z", uv_weight=0.18, no_push=True)
        ab.add_bmesh("scba_back_gauge", bm_cylinder(0.022, 0.016, 16, loc=(-0.042, yt + 0.012, 0.945), rot=(math.pi * 0.5, 0.0, 0.0)), MAT_METAL, "rigid_anchor", anchor=anc_tk, uv_mode="cyl_z", uv_weight=0.16, no_push=True)
        ab.add_bmesh("scba_back_dial", bm_cylinder(0.018, 0.004, 14, loc=(-0.042, yt + 0.021, 0.945), rot=(math.pi * 0.5, 0.0, 0.0)), MAT_STRIPE, "rigid_anchor", anchor=anc_tk, uv_mode="planar_y", uv_weight=0.12, no_push=True)
        # Corrugated breathing hose arching over RIGHT shoulder (-X) down onto chest regulator!
        pt_reg = Vector((-0.072, env.front_y(1.19, -0.072, clr + 0.022) - 0.018, 1.19))
        hose_pts = _shoulder_hose_points(env, -1.0, Vector((-0.055, yt - 0.015, 1.29)), pt_reg, clr + 0.006, steps=35)
        ab.add_bmesh("scba_hose", _bm_corrugated_hose(hose_pts, r_min=0.012, r_max=0.017, radial_segs=10), MAT_DARK, "torso_soft", uv_mode="cyl_z", uv_weight=0.85)
        # Chest demand regulator & pressure gauge console at front end of hose
        pt_rc, nrm_rc, yaw_rc = _torso_frame(env, 1.17, -math.pi * 0.5 - 0.45, clr + 0.018)
        anc_rc = (pt_rc + nrm_rc * 0.024)[:]
        ab.add_bmesh("scba_chest_reg", _xform_local(bm_box((0.052, 0.032, 0.076), loc=(0.0, -0.022, 0.0)), pt_rc, yaw_rc), MAT_DARK, "rigid_anchor", anchor=anc_rc, bevel=0.005, uv_mode="box", uv_weight=0.30)
        _add_pressure_gauge(ab, pt_rc, nrm_rc, yaw_rc, anc_rc, "scba_ch_gauge", ly_out=0.036, lz=-0.010, radius=0.024, mat_rim=MAT_METAL)
        # Chest radiation/chemical dosimeter on front-left chest
        pt_dm, nrm_dm, yaw_dm = _torso_frame(env, 1.21, -math.pi * 0.5 + 0.48, clr + 0.017)
        anc_dm = (pt_dm + nrm_dm * 0.020)[:]
        ab.add_bmesh("dosimeter_case", _xform_local(bm_box((0.056, 0.026, 0.094), loc=(0.0, -0.018, 0.0)), pt_dm, yaw_dm), MAT_SECONDARY, "rigid_anchor", anchor=anc_dm, bevel=0.005, uv_mode="box", uv_weight=0.35)
        ab.add_bmesh("dosimeter_lcd", _xform_local(bm_box((0.040, 0.005, 0.030), loc=(0.0, -0.032, 0.018)), pt_dm, yaw_dm), MAT_GLASS, "rigid_anchor", anchor=anc_dm, uv_mode="planar_y", uv_weight=0.16, no_push=True)
        ab.add_bmesh("dosimeter_btn", _xform_local(bm_cylinder(0.008, 0.008, 12, loc=(0.0, -0.033, -0.020), rot=(math.pi * 0.5, 0.0, 0.0)), pt_dm, yaw_dm), MAT_ACCENT, "rigid_anchor", anchor=anc_dm, uv_mode="box", uv_weight=0.08, no_push=True)
        _add_pouch(ab, env, "haz_hip_pkt", -0.76, 0.92, (0.090, 0.042, 0.110), MAT_SECONDARY, clearance=clr + 0.014, flap_mat=MAT_DARK)

    elif gt == "hydraulic_gauge_rig":
        # 32. Oil-resistant organizer vest, 3D chest hydraulic pressure gauge, 3D open-end wrenches, 3D coiled HP hose on hip & shop rag
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.96, z_top=1.34, clearance=clr, front_zip=True, pattern="plain")
        _add_pouch(ab, env, "hyd_chest_L", -math.pi * 0.5 + 0.48, 1.19, (0.094, 0.026, 0.112), MAT_DARK, clearance=clr + 0.013, flap_mat=MAT_ACCENT)
        # 3D Hydraulic Pressure Test Gauge & steel manifold block on front-right chest
        pt_hg, nrm_hg, yaw_hg = _torso_frame(env, 1.21, -math.pi * 0.5 - 0.46, clr + 0.017)
        anc_hg = (pt_hg + nrm_hg * 0.030)[:]
        ab.add_bmesh("hyd_manifold", _xform_local(bm_box((0.058, 0.028, 0.044), loc=(0.0, -0.022, -0.052)), pt_hg, yaw_hg), MAT_METAL, "rigid_anchor", anchor=anc_hg, bevel=0.003, uv_mode="box", uv_weight=0.24)
        _add_pressure_gauge(ab, pt_hg, nrm_hg, yaw_hg, anc_hg, "hyd_gauge", ly_out=0.034, lz=0.006, radius=0.038, mat_rim=MAT_METAL, mat_boot=MAT_ACCENT)
        _add_belt(ab, env, z_belt=0.955, height=0.054, mat_id=MAT_DARK, clearance=clr + 0.011)
        # Dual 3D chrome open-end spanners on front-right hip
        _add_pouch(ab, env, "hyd_wr_hol", -math.pi + 0.92, 0.92, (0.092, 0.042, 0.118), MAT_LEATHER, clearance=clr + 0.013)
        _add_3d_wrench(ab, env, "hyd_w1", -math.pi + 0.84, 0.95, length=0.22, clearance=clr + 0.020)
        _add_3d_wrench(ab, env, "hyd_w2", -math.pi + 1.00, 0.95, length=0.175, clearance=clr + 0.020)
        # 3D Coiled High-Pressure Hydraulic Hose with crimped steel fittings on front-left hip!
        pt_hh, nrm_hh, yaw_hh = _torso_frame(env, 0.89, -0.78, clr + 0.017)
        anc_hh = (pt_hh + nrm_hh * 0.026)[:]
        for ci in range(3):
            rr = 0.058 + ci * 0.007
            c_pts = [
                Vector((math.cos(a) * rr, -0.020 - ci * 0.009, math.sin(a) * (rr * 1.12)))
                for a in [2.0 * math.pi * k / 22 for k in range(22)]
            ]
            ab.add_bmesh(f"hyd_hose_coil_{ci}", _xform_local(_bm_smooth_tube(c_pts, 0.0085, 8, closed=True), pt_hh, yaw_hh), MAT_DARK, "rigid_anchor", anchor=anc_hh, uv_mode="cyl_z", uv_weight=0.28)
        # Steel crimped hydraulic JIC hex fittings & bright dust caps at top of coil
        for sx, fn in ((-0.018, "A"), (0.018, "B")):
            ab.add_bmesh(f"hyd_fit_{fn}", _xform_local(bm_cylinder(0.011, 0.036, 6, loc=(sx, -0.036, 0.068)), pt_hh, yaw_hh), MAT_METAL, "rigid_anchor", anchor=anc_hh, uv_mode="cyl_z", uv_weight=0.12, no_push=True)
            ab.add_bmesh(f"hyd_cap_{fn}", _xform_local(bm_cylinder(0.010, 0.014, 12, loc=(sx, -0.036, 0.092)), pt_hh, yaw_hh), MAT_ACCENT, "rigid_anchor", anchor=anc_hh, uv_mode="cyl_z", uv_weight=0.08, no_push=True)
        # Oil-stained shop rag hanging from rear-right belt!
        pt_rg, nrm_rg, yaw_rg = _torso_frame(env, 0.91, math.pi * 0.5 + 0.50, clr + 0.015)
        anc_rg = (pt_rg + nrm_rg * 0.018)[:]
        ab.add_bmesh("hyd_rag", _xform_local(bm_box((0.082, 0.016, 0.165), loc=(0.0, -0.020, -0.068), rot=(0.12, 0.08, 0.0), segs=2), pt_rg, yaw_rg), MAT_ACCENT, "rigid_anchor", anchor=anc_rg, bevel=0.005, subsurf=1, uv_mode="planar_y", uv_weight=0.52)

    elif gt == "minerescue_rebreather_pack":
        # 33. Reflective rescue vest, rigid 3D mine-rescue rebreather pack with twin chest hoses, radio & 3D crowbar on side
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.96, z_top=1.34, clearance=clr, thickness=0.010, pattern="stripe_x")
        _add_reflective_bands(ab, env, clearance=clr + 0.012, x_back=False)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_rs = bm_shoulder_strap(env, side, width=0.032, z_front=1.12, z_back=1.20, clearance=clr + 0.013, segs=16)
            ab.add_bmesh(f"mr_refl_sh_{sn}", bm_rs, MAT_STRIPE, "torso_soft", solidify=0.004, uv_mode="box", uv_weight=0.30, pattern="stripe_h")
        _add_walkie_talkie(ab, env, side=+1.0, z=1.22, clearance=clr + 0.016, long_antenna=True)
        _add_belt(ab, env, z_belt=0.95, height=0.056, mat_id=MAT_DARK, clearance=clr + 0.011)
        # Rigid 3D closed-circuit mine-rescue rebreather pack on back (BG4 style)
        yb = env.back_y(1.15, 0.0, clr + 0.016) + 0.092
        anc_rb = (0.0, yb, 1.15)
        ab.add_bmesh("rebreather_shell", bm_box((0.275, 0.162, 0.405), loc=anc_rb, segs=2), MAT_PRIMARY, "rigid_anchor", anchor=anc_rb, bevel=0.018, subsurf=1, uv_mode="box", uv_weight=2.4, pattern="ribbed")
        ab.add_bmesh("rebreather_frame", bm_box((0.285, 0.042, 0.415), loc=(0.0, yb - 0.062, 1.15)), MAT_DARK, "rigid_anchor", anchor=anc_rb, bevel=0.010, uv_mode="box", uv_weight=0.95, no_push=True)
        ab.add_bmesh("rebreather_refl", bm_box((0.185, 0.014, 0.115), loc=(0.0, yb + 0.084, 1.20)), MAT_STRIPE, "rigid_anchor", anchor=anc_rb, bevel=0.003, uv_mode="planar_y", uv_weight=0.65, pattern="stripe_x", no_push=True)
        ab.add_bmesh("rebreather_vent", bm_box((0.175, 0.014, 0.095), loc=(0.0, yb + 0.084, 1.04)), MAT_DARK, "rigid_anchor", anchor=anc_rb, bevel=0.003, uv_mode="planar_y", uv_weight=0.45, pattern="grill", no_push=True)
        # Twin corrugated breathing hoses over BOTH shoulders meeting at central chest manifold!
        yf_m = env.front_y(1.23, 0.0, clr + 0.022) - 0.018
        anc_m = (0.0, yf_m, 1.23)
        ab.add_bmesh("rebreather_tvalve", bm_box((0.086, 0.032, 0.044), loc=anc_m), MAT_DARK, "rigid_anchor", anchor=anc_m, bevel=0.006, uv_mode="box", uv_weight=0.30)
        ab.add_bmesh("rebreather_tport", bm_cylinder(0.014, 0.022, 14, loc=(0.0, yf_m - 0.018, 1.23), rot=(math.pi * 0.5, 0.0, 0.0)), MAT_METAL, "rigid_anchor", anchor=anc_m, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            h_pts = _shoulder_hose_points(
                env, side,
                Vector((side * 0.082, yb + 0.025, 1.32)),
                Vector((side * 0.038, yf_m, 1.23)),
                clr + 0.007, steps=33,
            )
            ab.add_bmesh(f"rebreather_hose_{sn}", _bm_corrugated_hose(h_pts, r_min=0.011, r_max=0.0155, radial_segs=10), MAT_DARK, "torso_soft", uv_mode="cyl_z", uv_weight=0.72)
        # 3D Forged Steel Crowbar / Pry Bar strapped along right side of pack (|x| <= 0.205!)
        cx_bar = -0.168
        cy_bar = yb + 0.010
        ab.add_bmesh("crowbar_shaft", bm_cylinder(0.0105, 0.44, 6, loc=(cx_bar, cy_bar, 1.13)), MAT_ACCENT, "rigid_anchor", anchor=anc_rb, uv_mode="cyl_z", uv_weight=0.45, no_push=True)
        hook_pts = [
            Vector((cx_bar, cy_bar, 1.345)),
            Vector((cx_bar, cy_bar + 0.018, 1.395)),
            Vector((cx_bar, cy_bar + 0.056, 1.402)),
            Vector((cx_bar, cy_bar + 0.072, 1.375)),
        ]
        ab.add_bmesh("crowbar_hook", _bm_smooth_tube(hook_pts, 0.0105, 8, flat_aspect=0.65), MAT_METAL, "rigid_anchor", anchor=anc_rb, uv_mode="box", uv_weight=0.22, no_push=True)
        ab.add_bmesh("crowbar_chisel", bm_box((0.022, 0.008, 0.068), loc=(cx_bar, cy_bar + 0.010, 0.895), rot=(0.35, 0.0, 0.0)), MAT_METAL, "rigid_anchor", anchor=anc_rb, bevel=0.0015, uv_mode="box", uv_weight=0.16, no_push=True)
        for sz, sn in ((1.03, "lo"), (1.26, "hi")):
            ab.add_bmesh(f"crowbar_strap_{sn}", bm_box((0.044, 0.036, 0.022), loc=(cx_bar + 0.014, cy_bar, sz)), MAT_DARK, "rigid_anchor", anchor=anc_rb, uv_mode="box", uv_weight=0.10, no_push=True)

    elif gt == "security_patrol_vest":
        # 34. Patrol vest with reflective bar & metallic badge, shoulder radio, patrol belt with large 3D Maglite baton, keyring bunch & duty pouch
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.96, z_top=1.34, clearance=clr, thickness=0.010, front_zip=True, pattern="plain")
        # Front chest reflective patrol bar + broad rear reflective patrol banner
        bm_rf = bm_surface_patch(env, 1.12, 1.165, -math.pi * 0.5 - 0.95, -math.pi * 0.5 + 0.95, clearance=clr + 0.013, nz=3, nt=18, closed_ring=False)
        ab.add_bmesh("sec_refl_front", bm_rf, MAT_STRIPE, "torso_soft", solidify=0.0035, uv_mode="planar_y", uv_weight=0.45, pattern="stripe_h")
        bm_rb = bm_surface_patch(env, 1.15, 1.24, math.pi * 0.5 - 0.85, math.pi * 0.5 + 0.85, clearance=clr + 0.013, nz=4, nt=18, closed_ring=False)
        ab.add_bmesh("sec_refl_back", bm_rb, MAT_STRIPE, "torso_soft", solidify=0.0035, uv_mode="planar_y", uv_weight=0.72, pattern="badge")
        # 3D metallic patrol shield badge on front-left chest
        pt_bd, nrm_bd, yaw_bd = _torso_frame(env, 1.24, -math.pi * 0.5 + 0.48, clr + 0.014)
        anc_bd = (pt_bd + nrm_bd * 0.012)[:]
        ab.add_bmesh("sec_badge_back", _xform_local(bm_box((0.058, 0.008, 0.068), loc=(0.0, -0.008, 0.0)), pt_bd, yaw_bd), MAT_DARK, "rigid_anchor", anchor=anc_bd, bevel=0.002, uv_mode="planar_y", uv_weight=0.22)
        ab.add_bmesh("sec_badge_shield", _xform_local(bm_cylinder(0.024, 0.007, 6, loc=(0.0, -0.014, 0.002), rot=(math.pi * 0.5, 0.0, 0.0)), pt_bd, yaw_bd), MAT_METAL, "rigid_anchor", anchor=anc_bd, bevel=0.0015, uv_mode="planar_y", uv_weight=0.24, pattern="badge", no_push=True)
        _add_walkie_talkie(ab, env, side=-1.0, z=1.24, clearance=clr + 0.016)
        _add_belt(ab, env, z_belt=0.95, height=0.056, mat_id=MAT_DARK, clearance=clr + 0.011, big_buckle=True)
        # Large 3D Maglite Baton Flashlight in belt ring on front-right hip
        pt_fl, nrm_fl, yaw_fl = _torso_frame(env, 0.94, -math.pi + 0.92, clr + 0.017)
        anc_fl = (pt_fl + nrm_fl * 0.028)[:]
        ab.add_bmesh("mag_ring", _xform_local(bm_box((0.048, 0.040, 0.032), loc=(0.0, -0.024, 0.010)), pt_fl, yaw_fl), MAT_METAL, "rigid_anchor", anchor=anc_fl, bevel=0.003, uv_mode="box", uv_weight=0.16)
        ab.add_bmesh("mag_barrel", _xform_local(bm_cylinder(0.019, 0.295, 18, loc=(0.0, -0.030, -0.112)), pt_fl, yaw_fl), MAT_DARK, "rigid_anchor", anchor=anc_fl, bevel=0.002, uv_mode="cyl_z", uv_weight=0.55, pattern="ribbed", no_push=True)
        ab.add_bmesh("mag_head", _xform_local(bm_cylinder(0.019, 0.056, 20, loc=(0.0, -0.030, 0.058), r_top=0.031), pt_fl, yaw_fl), MAT_DARK, "rigid_anchor", anchor=anc_fl, bevel=0.003, uv_mode="cyl_z", uv_weight=0.35, no_push=True)
        ab.add_bmesh("mag_bezel", _xform_local(bm_cylinder(0.032, 0.012, 20, loc=(0.0, -0.030, 0.090)), pt_fl, yaw_fl), MAT_METAL, "rigid_anchor", anchor=anc_fl, uv_mode="cyl_z", uv_weight=0.18, no_push=True)
        ab.add_bmesh("mag_lens", _xform_local(bm_cylinder(0.027, 0.004, 18, loc=(0.0, -0.030, 0.096)), pt_fl, yaw_fl), MAT_GLASS, "rigid_anchor", anchor=anc_fl, uv_mode="planar_z", uv_weight=0.16, pattern="lens", no_push=True)
        # 3D Keyring bunch clipped on front-left waist!
        pt_ky, nrm_ky, yaw_ky = _torso_frame(env, 0.94, -0.96, clr + 0.017)
        anc_ky = (pt_ky + nrm_ky * 0.024)[:]
        ab.add_bmesh("key_clip", _xform_local(bm_box((0.022, 0.016, 0.044), loc=(0.0, -0.018, 0.012)), pt_ky, yaw_ky), MAT_DARK, "rigid_anchor", anchor=anc_ky, bevel=0.002, uv_mode="box", uv_weight=0.12)
        kr_pts = [Vector((math.cos(a) * 0.018, -0.024, -0.024 + math.sin(a) * 0.018)) for a in [2.0 * math.pi * k / 14 for k in range(14)]]
        ab.add_bmesh("key_ring", _xform_local(_bm_smooth_tube(kr_pts, 0.003, 6, closed=True), pt_ky, yaw_ky), MAT_METAL, "rigid_anchor", anchor=anc_ky, uv_mode="box", uv_weight=0.10, no_push=True)
        for ki, ka in enumerate((-0.42, -0.20, 0.0, 0.20, 0.42)):
            ab.add_bmesh(f"key_blade_{ki}", _xform_local(bm_box((0.010, 0.003, 0.052), loc=(math.sin(ka) * 0.024, -0.025 - (ki % 2) * 0.004, -0.062), rot=(0.0, ka, 0.0)), pt_ky, yaw_ky), MAT_METAL if ki % 2 == 0 else MAT_STRIPE, "rigid_anchor", anchor=anc_ky, uv_mode="box", uv_weight=0.08, no_push=True)
        ab.add_bmesh("key_fob", _xform_local(bm_box((0.018, 0.005, 0.036), loc=(0.026, -0.030, -0.056), rot=(0.0, 0.35, 0.0)), pt_ky, yaw_ky), MAT_ACCENT, "rigid_anchor", anchor=anc_ky, bevel=0.002, uv_mode="box", uv_weight=0.10, no_push=True)
        _add_pouch(ab, env, "sec_duty_pouch", -0.70, 0.92, (0.095, 0.044, 0.125), MAT_DARK, clearance=clr + 0.014, flap_mat=MAT_SECONDARY)

    elif gt == "geologist_sample_pack":
        # 35. Multi-pocket geologist vest, 3D pointed rock pick hammer on belt, canvas rock sample sack & field backpack with core-sample tube
        _add_vest_shell(ab, env, MAT_SECONDARY, z_bot=0.96, z_top=1.34, clearance=clr, front_zip=True, pattern="plain")
        _add_pouch(ab, env, "geo_compass_pkt", -math.pi * 0.5 + 0.48, 1.22, (0.088, 0.028, 0.105), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_LEATHER)
        _add_pouch(ab, env, "geo_loupe_pkt", -math.pi * 0.5 - 0.48, 1.22, (0.084, 0.026, 0.102), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_ACCENT)
        _add_pouch(ab, env, "geo_cargo_L", -math.pi * 0.5 + 0.54, 1.05, (0.104, 0.036, 0.108), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_LEATHER)
        _add_pouch(ab, env, "geo_cargo_R", -math.pi * 0.5 - 0.54, 1.05, (0.104, 0.036, 0.108), MAT_SECONDARY, clearance=clr + 0.013, flap_mat=MAT_LEATHER)
        _add_belt(ab, env, z_belt=0.945, height=0.050, mat_id=MAT_LEATHER, clearance=clr + 0.011)
        # 3D Estwing Geologist Rock Pick Hammer (sharp pointed pick beak pointing medially-forward!) on front-right hip
        pt_gh, nrm_gh, yaw_gh = _torso_frame(env, 0.94, -math.pi + 0.96, clr + 0.017)
        anc_gh = (pt_gh + nrm_gh * 0.028)[:]
        ab.add_bmesh("geo_hm_loop", _xform_local(bm_box((0.044, 0.034, 0.030), loc=(0.0, -0.022, 0.010)), pt_gh, yaw_gh), MAT_LEATHER, "rigid_anchor", anchor=anc_gh, bevel=0.003, uv_mode="box", uv_weight=0.14)
        ab.add_bmesh("geo_hm_shank", _xform_local(bm_box((0.014, 0.009, 0.145), loc=(0.0, -0.028, -0.055)), pt_gh, yaw_gh), MAT_METAL, "rigid_anchor", anchor=anc_gh, bevel=0.002, uv_mode="box", uv_weight=0.22, no_push=True)
        ab.add_bmesh("geo_hm_grip", _xform_local(bm_cylinder(0.014, 0.135, 14, loc=(0.0, -0.028, -0.172)), pt_gh, yaw_gh), MAT_ACCENT, "rigid_anchor", anchor=anc_gh, bevel=0.004, uv_mode="cyl_z", uv_weight=0.28, pattern="ribbed", no_push=True)
        ab.add_bmesh("geo_hm_poll", _xform_local(bm_box((0.056, 0.024, 0.024), loc=(-0.020, -0.028, 0.018)), pt_gh, yaw_gh), MAT_METAL, "rigid_anchor", anchor=anc_gh, bevel=0.003, uv_mode="box", uv_weight=0.22, no_push=True)
        ab.add_bmesh("geo_hm_beak", _xform_local(bm_cylinder(0.012, 0.105, 12, loc=(0.054, -0.028, 0.014), rot=(0.0, math.pi * 0.5 - 0.14, 0.0), r_top=0.0025), pt_gh, yaw_gh), MAT_METAL, "rigid_anchor", anchor=anc_gh, uv_mode="cyl_z", uv_weight=0.24, no_push=True)
        # Canvas rock sample drawstring bag hanging on front-left hip
        pt_sb, nrm_sb, yaw_sb = _torso_frame(env, 0.89, -0.82, clr + 0.016)
        anc_sb = (pt_sb + nrm_sb * 0.036)[:]
        ab.add_bmesh("sample_sack", _xform_local(bm_sphere((0.062, 0.042, 0.082), loc=(0.0, -0.040, -0.032), u_segs=18, v_segs=14), pt_sb, yaw_sb), MAT_STRIPE, "rigid_anchor", anchor=anc_sb, subsurf=1, uv_mode="box", uv_weight=0.65)
        ab.add_bmesh("sample_neck", _xform_local(bm_cylinder(0.026, 0.038, 16, loc=(0.0, -0.036, 0.046), r_top=0.034), pt_sb, yaw_sb), MAT_STRIPE, "rigid_anchor", anchor=anc_sb, uv_mode="cyl_z", uv_weight=0.22, no_push=True)
        ab.add_bmesh("sample_cord", _xform_local(bm_cylinder(0.029, 0.012, 16, loc=(0.0, -0.036, 0.040)), pt_sb, yaw_sb), MAT_LEATHER, "rigid_anchor", anchor=anc_sb, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
        ab.add_bmesh("sample_tag", _xform_local(bm_box((0.040, 0.006, 0.032), loc=(0.0, -0.082, -0.020)), pt_sb, yaw_sb), MAT_ACCENT, "rigid_anchor", anchor=anc_sb, bevel=0.001, uv_mode="planar_y", uv_weight=0.14, pattern="badge", no_push=True)
        # Field backpack + tall vertical cylindrical core-sample tube on right side of back (|x| <= 0.205!)
        anc_gp = _add_backpack_core(
            ab, env, mat_body=MAT_SECONDARY, mat_accent=MAT_LEATHER,
            size=(0.255, 0.145, 0.39), z_center=1.15, clearance=clr + 0.014,
            pattern="plain", with_sleeping_roll="none",
        )
        cx_ct = -0.155
        cy_ct = anc_gp[1] + 0.015
        ab.add_bmesh("core_tube_body", bm_cylinder(0.042, 0.50, 22, loc=(cx_ct, cy_ct, 1.21)), MAT_DARK, "rigid_anchor", anchor=anc_gp, bevel=0.004, uv_mode="cyl_z", uv_weight=1.10, pattern="ribbed", no_push=True)
        for cz, cn in ((1.46, "top"), (0.96, "bot")):
            ab.add_bmesh(f"core_tube_cap_{cn}", bm_cylinder(0.046, 0.032, 20, loc=(cx_ct, cy_ct, cz)), MAT_ACCENT, "rigid_anchor", anchor=anc_gp, bevel=0.003, uv_mode="cyl_z", uv_weight=0.32, no_push=True)
        for sz, sn in ((1.07, "lo"), (1.27, "hi")):
            ab.add_bmesh(f"core_tube_strap_{sn}", bm_cylinder(0.046, 0.020, 20, loc=(cx_ct, cy_ct, sz)), MAT_LEATHER, "rigid_anchor", anchor=anc_gp, uv_mode="cyl_z", uv_weight=0.18, no_push=True)

    elif gt == "swamp_wader_winch_rig":
        # 36. High chest swamp waders bib with wide straps, 3D coiled dynamic recovery tow strap + forged winch hook, waterproof radio
        bm_wad = bm_surface_patch(env, 0.81, 1.29, -math.pi, math.pi, clearance=clr + 0.004, nz=14, nt=28, closed_ring=True, v_neck_depth=0.04)
        ab.add_bmesh("wader_bib_torso", bm_wad, MAT_SECONDARY, "torso_soft", solidify=0.011, subsurf=1, uv_mode="cyl_z", uv_weight=3.2)
        # Upper neoprene wader thigh cuffs extending cleanly over both thighs (leg_L / leg_R)
        for side, sname, smode in ((+1.0, "L", "leg_L"), (-1.0, "R", "leg_R")):
            tc, tr = env.thigh_info[sname]
            r_w = tr + 0.015
            bm_wt = bmesh.new()
            nz_w, nt_w = 8, 18
            grid = []
            for iz in range(nz_w):
                fz = iz / (nz_w - 1)
                z = 0.60 + fz * 0.23
                rr = r_w * (0.90 + 0.12 * fz)
                row = []
                for it in range(nt_w):
                    ang = 2.0 * math.pi * it / nt_w
                    row.append(bm_wt.verts.new((tc[0] + math.cos(ang) * rr, tc[1] + math.sin(ang) * rr, z)))
                grid.append(row)
            for iz in range(nz_w - 1):
                for it in range(nt_w):
                    it1 = (it + 1) % nt_w
                    bm_wt.faces.new((grid[iz][it], grid[iz][it1], grid[iz + 1][it1], grid[iz + 1][it]))
            ab.add_bmesh(f"wader_thigh_{sname}", bm_wt, MAT_SECONDARY, smode, solidify=0.009, subsurf=1, uv_mode="cyl_z", uv_weight=1.1)
        # Wide heavy-duty wader suspender straps & oversized quick-release front buckles
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_ws = bm_shoulder_strap(env, side, width=0.056, z_front=1.26, z_back=1.24, clearance=clr + 0.007, segs=18)
            ab.add_bmesh(f"wader_strap_{sn}", bm_ws, MAT_ACCENT, "torso_soft", solidify=0.008, subsurf=1, uv_mode="box", uv_weight=0.65)
            yf = env.front_y(1.26, side * 0.098, clr + 0.020)
            ab.add_bmesh(f"wader_bk_{sn}", bm_box((0.044, 0.018, 0.052), loc=(side * 0.098, yf, 1.26)), MAT_DARK, "rigid_anchor", anchor=(side * 0.098, yf, 1.26), bevel=0.004, uv_mode="box", uv_weight=0.20)
        # Waterproof front chest hand-warmer / winch-controller pocket + marine radio
        _add_pouch(ab, env, "wader_chest_pkt", -math.pi * 0.5, 1.16, (0.175, 0.032, 0.112), MAT_DARK, clearance=clr + 0.017, flap_mat=MAT_ACCENT)
        _add_walkie_talkie(ab, env, side=+1.0, z=1.24, clearance=clr + 0.020, long_antenna=True)
        _add_belt(ab, env, z_belt=0.96, height=0.056, mat_id=MAT_DARK, clearance=clr + 0.016, big_buckle=True)
        _add_shackle(ab, env, "swamp_belt_shackle", -0.74, 0.95, clr + 0.022, pin_mat=MAT_ACCENT)
        _add_pouch(ab, env, "swamp_dry_pouch", -math.pi + 0.96, 0.92, (0.102, 0.044, 0.122), MAT_ACCENT, clearance=clr + 0.018, flap_mat=MAT_DARK)
        # 3D Coiled Dynamic Recovery Tow Strap + Heavy Forged 3D Winch Hook strapped across back!
        yb_tw = env.back_y(1.13, 0.0, clr + 0.020) + 0.036
        anc_tw = (0.0, yb_tw, 1.13)
        for ci in range(3):
            rx_c = 0.112 + ci * 0.008
            rz_c = 0.135 + ci * 0.008
            tw_pts = [
                Vector((math.cos(a) * rx_c, yb_tw + ci * 0.018, 1.13 + math.sin(a) * rz_c))
                for a in [2.0 * math.pi * k / 26 for k in range(26)]
            ]
            ab.add_bmesh(f"tow_strap_coil_{ci}", _bm_smooth_tube(tw_pts, 0.019, 8, closed=True, flat_aspect=0.38), MAT_ACCENT, "rigid_anchor", anchor=anc_tw, uv_mode="cyl_z", uv_weight=0.72, pattern="stripe_h")
        for sx, sn in ((+1.0, "L"), (-1.0, "R")):
            ab.add_bmesh(f"tow_keeper_{sn}", bm_box((0.036, 0.068, 0.048), loc=(sx * 0.118, yb_tw + 0.018, 1.13)), MAT_DARK, "rigid_anchor", anchor=anc_tw, bevel=0.004, uv_mode="box", uv_weight=0.18, no_push=True)
        # Heavy Forged 3D Clevis Winch J-Hook hanging prominently below tow strap!
        hk_pts = [
            Vector((0.0, yb_tw + 0.026, 1.005)),
            Vector((0.0, yb_tw + 0.030, 0.955)),
            Vector((0.022, yb_tw + 0.032, 0.922)),
            Vector((0.052, yb_tw + 0.032, 0.925)),
            Vector((0.064, yb_tw + 0.032, 0.955)),
            Vector((0.048, yb_tw + 0.032, 0.976)),
        ]
        ab.add_bmesh("winch_hook_body", _bm_smooth_tube(hk_pts, 0.0115, 10, closed=False), MAT_PRIMARY, "rigid_anchor", anchor=anc_tw, uv_mode="box", uv_weight=0.35, no_push=True)
        ab.add_bmesh("winch_hook_eye", bm_cylinder(0.016, 0.026, 14, loc=(0.0, yb_tw + 0.026, 1.015), rot=(math.pi * 0.5, 0.0, 0.0)), MAT_METAL, "rigid_anchor", anchor=anc_tw, uv_mode="cyl_z", uv_weight=0.16, no_push=True)
        ab.add_bmesh("winch_hook_latch", bm_box((0.042, 0.006, 0.010), loc=(0.024, yb_tw + 0.032, 0.970), rot=(0.0, 0.35, 0.0)), MAT_METAL, "rigid_anchor", anchor=anc_tw, uv_mode="box", uv_weight=0.10, no_push=True)

    elif gt == "taiga_canvas_rucksack":
        # 37. Vintage canvas rucksack with leather straps, 3D camp hatchet on pack side, leather pouch & aluminum belt canteen
        anc_tr = _add_backpack_core(
            ab, env, mat_body=MAT_SECONDARY, mat_accent=MAT_LEATHER,
            size=(0.285, 0.165, 0.43), z_center=1.15, clearance=clr + 0.004,
            pattern="plain", with_sleeping_roll="bottom", with_canteen=False, with_antenna=False,
        )
        # Vintage twin saddle-leather lid buckle straps & brass buckles across rear rucksack face
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            ab.add_bmesh(f"taiga_lstrap_{sn}", bm_box((0.028, 0.014, 0.31), loc=(side * 0.082, anc_tr[1] + 0.088, 1.19)), MAT_LEATHER, "rigid_anchor", anchor=anc_tr, bevel=0.003, uv_mode="box", uv_weight=0.32, no_push=True)
            ab.add_bmesh(f"taiga_lbuck_{sn}", bm_box((0.036, 0.018, 0.030), loc=(side * 0.082, anc_tr[1] + 0.094, 1.14)), MAT_METAL, "rigid_anchor", anchor=anc_tr, bevel=0.003, uv_mode="box", uv_weight=0.16, no_push=True)
        # 3D Camp Hatchet lashed vertically on LEFT side of rucksack (blade pointing +Y rearward, |x| <= 0.205!)
        ax_x = 0.166
        ax_y = anc_tr[1] + 0.012
        ax_pts = [
            Vector((ax_x, ax_y - 0.008, 0.96)),
            Vector((ax_x, ax_y + 0.004, 1.08)),
            Vector((ax_x, ax_y - 0.004, 1.21)),
            Vector((ax_x, ax_y, 1.35)),
        ]
        ab.add_bmesh("hatchet_handle", _bm_smooth_tube(ax_pts, 0.0145, 10, flat_aspect=0.65), MAT_LEATHER, "rigid_anchor", anchor=anc_tr, uv_mode="cyl_z", uv_weight=0.45, no_push=True)
        # Sculpted wedge steel hatchet head (closed 8-vertex flared prism pointing rearward +Y!)
        bm_ah = bmesh.new()
        w_poll, w_bit = 0.012, 0.0025
        y_poll, y_bit = ax_y - 0.026, ax_y + 0.096
        z_p0, z_p1 = 1.318, 1.366
        z_b0, z_b1 = 1.288, 1.384
        vp = [
            bm_ah.verts.new((ax_x - w_poll, y_poll, z_p0)),
            bm_ah.verts.new((ax_x + w_poll, y_poll, z_p0)),
            bm_ah.verts.new((ax_x + w_poll, y_poll, z_p1)),
            bm_ah.verts.new((ax_x - w_poll, y_poll, z_p1)),
        ]
        vb = [
            bm_ah.verts.new((ax_x - w_bit, y_bit, z_b0)),
            bm_ah.verts.new((ax_x + w_bit, y_bit, z_b0)),
            bm_ah.verts.new((ax_x + w_bit, y_bit, z_b1)),
            bm_ah.verts.new((ax_x - w_bit, y_bit, z_b1)),
        ]
        bm_ah.faces.new((vp[0], vp[3], vp[2], vp[1]))
        bm_ah.faces.new((vb[0], vb[1], vb[2], vb[3]))
        for k in range(4):
            k1 = (k + 1) % 4
            bm_ah.faces.new((vp[k], vp[k1], vb[k1], vb[k]))
        ab.add_bmesh("hatchet_head", bm_ah, MAT_METAL, "rigid_anchor", anchor=anc_tr, bevel=0.002, uv_mode="box", uv_weight=0.42, no_push=True)
        for sz, sn in ((1.04, "lo"), (1.24, "hi")):
            ab.add_bmesh(f"hatchet_lash_{sn}", bm_box((0.044, 0.042, 0.022), loc=(ax_x - 0.014, ax_y, sz)), MAT_LEATHER, "rigid_anchor", anchor=anc_tr, uv_mode="box", uv_weight=0.12, no_push=True)
        # Heavy leather belt + leather belt pouch + classic flattened aluminum field canteen on front-right hip
        _add_belt(ab, env, z_belt=0.955, height=0.056, mat_id=MAT_LEATHER, clearance=clr + 0.007, big_buckle=True)
        _add_pouch(ab, env, "taiga_belt_pouch", -0.78, 0.92, (0.104, 0.048, 0.124), MAT_LEATHER, clearance=clr + 0.013, flap_mat=MAT_SECONDARY)
        pt_cn, nrm_cn, yaw_cn = _torso_frame(env, 0.91, -math.pi + 0.98, clr + 0.016)
        anc_cn = (pt_cn + nrm_cn * 0.032)[:]
        ab.add_bmesh("taiga_canteen_body", _xform_local(bm_sphere((0.052, 0.029, 0.076), loc=(0.0, -0.034, -0.020), u_segs=20, v_segs=14), pt_cn, yaw_cn), MAT_METAL, "rigid_anchor", anchor=anc_cn, uv_mode="planar_y", uv_weight=0.52)
        ab.add_bmesh("taiga_canteen_neck", _xform_local(bm_cylinder(0.014, 0.028, 14, loc=(0.0, -0.034, 0.062)), pt_cn, yaw_cn), MAT_METAL, "rigid_anchor", anchor=anc_cn, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
        ab.add_bmesh("taiga_canteen_cap", _xform_local(bm_cylinder(0.017, 0.018, 14, loc=(0.0, -0.034, 0.080)), pt_cn, yaw_cn), MAT_DARK, "rigid_anchor", anchor=anc_cn, bevel=0.002, uv_mode="cyl_z", uv_weight=0.12, no_push=True)
        ab.add_bmesh("taiga_canteen_strap", _xform_local(bm_box((0.110, 0.062, 0.022), loc=(0.0, -0.034, -0.018)), pt_cn, yaw_cn), MAT_LEATHER, "rigid_anchor", anchor=anc_cn, bevel=0.003, uv_mode="box", uv_weight=0.22, no_push=True)

    elif gt == "alpine_rope_pack":
        # 38. Climbing harness with thigh leg loops (leg_L/leg_R), assault pack with 3D coiled climbing rope over lid, 3D ice axe & carabiners
        _add_belt(ab, env, z_belt=0.965, height=0.062, mat_id=MAT_SECONDARY, clearance=clr + 0.006)
        yf_bl = env.front_y(0.955, 0.0, clr + 0.020)
        ab.add_bmesh("alpine_belay_loop", bm_box((0.022, 0.022, 0.095), loc=(0.0, yf_bl - 0.012, 0.945)), MAT_ACCENT, "rigid_anchor", anchor=(0.0, yf_bl, 0.955), bevel=0.005, uv_mode="box", uv_weight=0.20)
        _add_thigh_loops(ab, env, mat_id=MAT_SECONDARY, accent_mat=MAT_ACCENT, prefix="alp_leg")
        # 4 anodized climbing carabiners on front/side hip gear loops
        for idx, th in enumerate((-0.84, -0.62, -math.pi + 0.80, -math.pi + 1.00)):
            _add_carabiner(ab, env, f"alp_biner_{idx}", th, 0.93, clr + 0.016, mat_id=MAT_ACCENT if idx % 2 == 0 else MAT_METAL)
        # Technical Alpine Assault Backpack
        anc_ap = _add_backpack_core(
            ab, env, mat_body=MAT_SECONDARY, mat_accent=MAT_ACCENT,
            size=(0.275, 0.158, 0.43), z_center=1.16, clearance=clr + 0.004,
            pattern="plain", with_sleeping_roll="none",
        )
        # 3D Coiled Alpine Climbing Rope draped over top lid of pack!
        yb_ap = anc_ap[1]
        for ci in range(4):
            y_c = yb_ap - 0.036 + ci * 0.024
            r_pts = []
            for k in range(21):
                t = k / 20.0
                ang = math.pi * (0.06 + 0.88 * t)  # right side -> over lid -> left side
                rx = math.cos(ang) * 0.165
                rz = 1.24 + math.sin(ang) * 0.195
                r_pts.append(Vector((rx, y_c, rz)))
            ab.add_bmesh(f"alpine_rope_coil_{ci}", _bm_smooth_tube(r_pts, 0.0105, 8, closed=False), MAT_ACCENT, "rigid_anchor", anchor=anc_ap, uv_mode="cyl_z", uv_weight=0.38, pattern="ribbed", no_push=True)
        # Top center compression strap cinching the coiled rope tight onto lid
        ab.add_bmesh("alpine_rope_cinch", bm_box((0.034, 0.125, 0.042), loc=(0.0, yb_ap, 1.435)), MAT_DARK, "rigid_anchor", anchor=anc_ap, bevel=0.004, uv_mode="box", uv_weight=0.18, no_push=True)
        # 3D Mountaineering Ice Axe lashed along right side of pack (pick pointing rearward +Y, |x| <= 0.205!)
        ix = -0.158
        iy = yb_ap + 0.026
        ab.add_bmesh("iceaxe_shaft", bm_cylinder(0.0105, 0.49, 14, loc=(ix, iy, 1.15)), MAT_METAL, "rigid_anchor", anchor=anc_ap, uv_mode="cyl_z", uv_weight=0.48, no_push=True)
        ab.add_bmesh("iceaxe_spike", bm_cylinder(0.0025, 0.055, 10, loc=(ix, iy, 0.885), r_top=0.0105), MAT_METAL, "rigid_anchor", anchor=anc_ap, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
        pick_pts = [
            Vector((ix, iy, 1.395)),
            Vector((ix, iy + 0.048, 1.402)),
            Vector((ix, iy + 0.098, 1.390)),
            Vector((ix, iy + 0.132, 1.366)),
        ]
        ab.add_bmesh("iceaxe_pick", _bm_smooth_tube(pick_pts, 0.0085, 8, flat_aspect=0.45), MAT_METAL, "rigid_anchor", anchor=anc_ap, uv_mode="box", uv_weight=0.28, no_push=True)
        ab.add_bmesh("iceaxe_adze", bm_box((0.032, 0.056, 0.010), loc=(ix, iy - 0.032, 1.396), rot=(-0.22, 0.0, 0.0)), MAT_DARK, "rigid_anchor", anchor=anc_ap, bevel=0.002, uv_mode="box", uv_weight=0.18, no_push=True)
        for sz, sn in ((1.03, "lo"), (1.26, "hi")):
            ab.add_bmesh(f"iceaxe_loop_{sn}", bm_box((0.040, 0.038, 0.022), loc=(ix + 0.014, iy, sz)), MAT_DARK, "rigid_anchor", anchor=anc_ap, uv_mode="box", uv_weight=0.10, no_push=True)

    elif gt == "desert_hydration_rig":
        # 39. Lightweight chest rig, 3D slimline CamelBak hydration pack with over-shoulder drinking tube, dual belt canteens & radio case
        bm_dr = bm_surface_patch(env, 1.03, 1.22, -math.pi * 0.5 - 0.92, -math.pi * 0.5 + 0.92, clearance=clr + 0.003, nz=7, nt=20, closed_ring=False)
        ab.add_bmesh("desert_chest_rig", bm_dr, MAT_SECONDARY, "torso_soft", solidify=0.008, subsurf=1, uv_mode="planar_y", uv_weight=1.45)
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_ds = bm_shoulder_strap(env, side, width=0.046, z_front=0.98, z_back=1.00, clearance=clr + 0.004, segs=20)
            ab.add_bmesh(f"desert_sh_{sn}", bm_ds, MAT_SECONDARY, "torso_soft", solidify=0.008, subsurf=1, uv_mode="box", uv_weight=0.60)
        # Radio holster case + compact desert comms radio on front-right chest
        pt_rd, nrm_rd, yaw_rd = _torso_frame(env, 1.18, -math.pi * 0.5 - 0.48, clr + 0.014)
        anc_rd = (pt_rd + nrm_rd * 0.022)[:]
        ab.add_bmesh("des_radio_case", _xform_local(bm_box((0.066, 0.036, 0.108), loc=(0.0, -0.022, -0.008)), pt_rd, yaw_rd), MAT_SECONDARY, "rigid_anchor", anchor=anc_rd, bevel=0.006, uv_mode="box", uv_weight=0.40)
        ab.add_bmesh("des_radio_unit", _xform_local(bm_box((0.050, 0.026, 0.095), loc=(0.0, -0.024, 0.016)), pt_rd, yaw_rd), MAT_DARK, "rigid_anchor", anchor=anc_rd, bevel=0.004, uv_mode="box", uv_weight=0.35, pattern="grill", no_push=True)
        ab.add_bmesh("des_radio_ant", _xform_local(bm_cylinder(0.0038, 0.145, 10, loc=(0.014, -0.024, 0.130), r_top=0.002), pt_rd, yaw_rd), MAT_DARK, "rigid_anchor", anchor=anc_rd, uv_mode="cyl_z", uv_weight=0.16, no_push=True)
        ab.add_bmesh("des_radio_knob", _xform_local(bm_cylinder(0.006, 0.014, 10, loc=(-0.012, -0.024, 0.068)), pt_rd, yaw_rd), MAT_ACCENT, "rigid_anchor", anchor=anc_rd, uv_mode="cyl_z", uv_weight=0.08, no_push=True)
        # Slimline 3D Hydration Pack (CamelBak) on back
        yb_hy = env.back_y(1.16, 0.0, clr + 0.012) + 0.056
        anc_hy = (0.0, yb_hy, 1.16)
        bm_hy = bm_box((0.215, 0.094, 0.39), loc=anc_hy, segs=3)
        for v in bm_hy.verts:
            fz = (v.co.z - (1.16 - 0.195)) / 0.39
            v.co.x *= 0.84 + 0.16 * math.sin(fz * math.pi)
            v.co.y += 0.012 * math.sin(fz * math.pi)
        ab.add_bmesh("hydro_pack", bm_hy, MAT_SECONDARY, "rigid_anchor", anchor=anc_hy, bevel=0.018, subsurf=1, uv_mode="box", uv_weight=2.1)
        ab.add_bmesh("hydro_fill_ring", bm_cylinder(0.038, 0.016, 20, loc=(0.0, yb_hy + 0.052, 1.24), rot=(math.pi * 0.5, 0.0, 0.0)), MAT_DARK, "rigid_anchor", anchor=anc_hy, bevel=0.003, uv_mode="cyl_z", uv_weight=0.30, no_push=True)
        ab.add_bmesh("hydro_fill_cap", bm_cylinder(0.028, 0.010, 18, loc=(0.0, yb_hy + 0.060, 1.24), rot=(math.pi * 0.5, 0.0, 0.0)), MAT_ACCENT, "rigid_anchor", anchor=anc_hy, uv_mode="cyl_z", uv_weight=0.20, no_push=True)
        # 3D Hydration Drinking Tube over LEFT shoulder (+X) with angled silicone bite valve on chest!
        pt_bv = Vector((0.086, env.front_y(1.17, 0.086, clr + 0.020) - 0.012, 1.17))
        dt_pts = _shoulder_hose_points(env, +1.0, Vector((0.058, yb_hy + 0.010, 1.32)), pt_bv, clr + 0.006, steps=29)
        ab.add_bmesh("hydro_drink_tube", _bm_smooth_tube(dt_pts, 0.0075, 8, closed=False), MAT_DARK, "torso_soft", uv_mode="cyl_z", uv_weight=0.52)
        ab.add_bmesh("hydro_bite_valve", bm_cylinder(0.008, 0.036, 10, loc=(pt_bv.x - 0.012, pt_bv.y - 0.006, pt_bv.z - 0.010), rot=(0.0, 0.85, 0.0)), MAT_ACCENT, "rigid_anchor", anchor=pt_bv[:], bevel=0.002, uv_mode="cyl_z", uv_weight=0.12, no_push=True)
        # Utility belt + TWO 3D desert water canteens on front-left & front-right hips
        _add_belt(ab, env, z_belt=0.955, height=0.052, mat_id=MAT_LEATHER, clearance=clr + 0.007)
        for sn, th in (("L", -0.80), ("R", -math.pi + 0.98)):
            pt_dc, nrm_dc, yaw_dc = _torso_frame(env, 0.91, th, clr + 0.015)
            anc_dc = (pt_dc + nrm_dc * 0.034)[:]
            ab.add_bmesh(f"des_canteen_cvr_{sn}", _xform_local(bm_box((0.096, 0.054, 0.118), loc=(0.0, -0.034, -0.026)), pt_dc, yaw_dc), MAT_LEATHER, "rigid_anchor", anchor=anc_dc, bevel=0.010, subsurf=1, uv_mode="box", uv_weight=0.45)
            ab.add_bmesh(f"des_canteen_top_{sn}", _xform_local(bm_sphere((0.044, 0.026, 0.034), loc=(0.0, -0.034, 0.036), u_segs=16, v_segs=10), pt_dc, yaw_dc), MAT_METAL, "rigid_anchor", anchor=anc_dc, uv_mode="cyl_z", uv_weight=0.22, no_push=True)
            ab.add_bmesh(f"des_canteen_cap_{sn}", _xform_local(bm_cylinder(0.015, 0.022, 14, loc=(0.0, -0.034, 0.072)), pt_dc, yaw_dc), MAT_ACCENT, "rigid_anchor", anchor=anc_dc, bevel=0.002, uv_mode="cyl_z", uv_weight=0.14, no_push=True)

    elif gt == "nightshift_reflex_pack":
        # 40. Night tactical vest with bright reflective X-stripes, 3D shoulder strobe beacon, belt battery pack & compact reflective backpack
        _add_vest_shell(ab, env, MAT_DARK, z_bot=0.96, z_top=1.34, clearance=clr, thickness=0.009, front_zip=True, pattern="plain")
        _add_reflective_bands(ab, env, clearance=clr + 0.011, x_back=False)
        _add_front_x_stripes(ab, env, clearance=clr + 0.016, mat_id=MAT_STRIPE, prefix="night_fx")
        # 3D Shoulder-Mounted Strobe Beacon Light on LEFT shoulder crest!
        sx_st = 0.112
        sz_st = env.shoulder_z + clr + 0.016
        sy_st = 0.5 * (env.front_y(1.335, sx_st, clr + 0.006) + env.back_y(1.335, sx_st, clr + 0.006)) - 0.012
        anc_st = (sx_st, sy_st, sz_st)
        ab.add_bmesh("strobe_base", bm_box((0.046, 0.058, 0.020), loc=(sx_st, sy_st, sz_st)), MAT_DARK, "rigid_anchor", anchor=anc_st, bevel=0.004, uv_mode="box", uv_weight=0.22)
        ab.add_bmesh("strobe_core", bm_cylinder(0.017, 0.036, 18, loc=(sx_st, sy_st, sz_st + 0.026)), MAT_ACCENT, "rigid_anchor", anchor=anc_st, uv_mode="cyl_z", uv_weight=0.26, no_push=True)
        ab.add_bmesh("strobe_dome", bm_sphere((0.021, 0.021, 0.026), loc=(sx_st, sy_st, sz_st + 0.036), u_segs=18, v_segs=12), MAT_GLASS, "rigid_anchor", anchor=anc_st, uv_mode="cyl_z", uv_weight=0.28, pattern="lens", no_push=True)
        ab.add_bmesh("strobe_cage", bm_cylinder(0.023, 0.010, 18, loc=(sx_st, sy_st, sz_st + 0.014)), MAT_METAL, "rigid_anchor", anchor=anc_st, uv_mode="cyl_z", uv_weight=0.14, no_push=True)
        _add_belt(ab, env, z_belt=0.95, height=0.052, mat_id=MAT_DARK, clearance=clr + 0.011)
        # 3D Heavy-Duty Rechargeable Battery Pack on front-right hip + power lead up right side
        pt_bt, nrm_bt, yaw_bt = _torso_frame(env, 0.93, -math.pi + 0.96, clr + 0.017)
        anc_bt = (pt_bt + nrm_bt * 0.030)[:]
        ab.add_bmesh("night_batt_box", _xform_local(bm_box((0.098, 0.050, 0.128), loc=(0.0, -0.030, -0.010)), pt_bt, yaw_bt), MAT_SECONDARY, "rigid_anchor", anchor=anc_bt, bevel=0.006, subsurf=1, uv_mode="box", uv_weight=0.55, pattern="ribbed")
        ab.add_bmesh("night_batt_cap", _xform_local(bm_box((0.102, 0.054, 0.024), loc=(0.0, -0.030, 0.054)), pt_bt, yaw_bt), MAT_DARK, "rigid_anchor", anchor=anc_bt, bevel=0.004, uv_mode="box", uv_weight=0.22, no_push=True)
        ab.add_bmesh("night_batt_led", _xform_local(bm_box((0.052, 0.006, 0.016), loc=(0.0, -0.056, 0.024)), pt_bt, yaw_bt), MAT_ACCENT, "rigid_anchor", anchor=anc_bt, uv_mode="planar_y", uv_weight=0.16, no_push=True)
        # Power cord routing neatly from battery pack up right flank to collar
        pwr_pts = []
        for i in range(14):
            t = i / 13.0
            z = 0.99 + t * 0.35
            th_c = (-math.pi + 0.96) * (1.0 - t) + (-math.pi * 0.5 - 0.55) * t
            pc, _ = env.torso_point(z, th_c, clr + 0.020)
            pwr_pts.append(pc)
        ab.add_bmesh("night_pwr_cord", _bm_smooth_tube(pwr_pts, 0.0055, 8, closed=False), MAT_DARK, "torso_soft", uv_mode="cyl_z", uv_weight=0.22)
        _add_pouch(ab, env, "night_hip_pkt", -0.76, 0.92, (0.090, 0.042, 0.114), MAT_DARK, clearance=clr + 0.014, flap_mat=MAT_STRIPE)
        # Compact Night-Work Backpack with large high-visibility prismatic reflector panel on back
        anc_np = _add_backpack_core(
            ab, env, mat_body=MAT_DARK, mat_accent=MAT_SECONDARY,
            size=(0.255, 0.132, 0.37), z_center=1.15, clearance=clr + 0.014,
            pattern="plain", with_sleeping_roll="none",
        )
        ab.add_bmesh("night_pack_refl", bm_box((0.180, 0.014, 0.148), loc=(0.0, anc_np[1] + 0.072, 1.18)), MAT_STRIPE, "rigid_anchor", anchor=anc_np, bevel=0.004, uv_mode="planar_y", uv_weight=0.95, pattern="stripe_x", no_push=True)
        ab.add_bmesh("night_pack_trim", bm_box((0.194, 0.010, 0.026), loc=(0.0, anc_np[1] + 0.070, 1.04)), MAT_ACCENT, "rigid_anchor", anchor=anc_np, bevel=0.002, uv_mode="planar_y", uv_weight=0.30, no_push=True)

    else:
        raise ValueError(f"Unknown gear_type: {gt}")

    return ab
