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

    else:
        raise ValueError(f"Unknown gear_type: {gt}")

    return ab
