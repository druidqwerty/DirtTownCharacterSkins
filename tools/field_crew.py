"""Field Crew #41–48: original wearable instruments, tools and helmets.

Local dimensions are millimetres; +Y points towards the back, +Z up. A multi-part
instrument has ONE shared skeletal anchor, so its components move as a unit.
"""
from math import cos, pi, sin, tau

import bmesh
from mathutils import Euler, Vector

from gear_parts import _add_belt, _add_pouch, _add_vest_shell, _add_walkie_talkie
from mesh_parts import (
    AssemblyBuilder, MAT_ACCENT as A, MAT_DARK as D, MAT_GLASS as G, MAT_LEATHER as L,
    MAT_METAL as M, MAT_PRIMARY as P, MAT_SECONDARY as S, MAT_STRIPE as W,
    _add_baseball_cap, _add_chinstrap, _add_earmuffs, _add_goggles, _add_hardhat_shell,
    _add_headlamp, _add_neck_buff, _add_safety_glasses, _add_skull_liner,
    bm_box, bm_curved_visor, bm_cylinder, bm_dome_shell, bm_sphere, bm_tube_along_curve,
)

ACROSS = (0, pi / 2, 0)
FRONT = (pi / 2, 0, 0)
BACK = (-pi / 2, 0, 0)
UP = (0, 0, 0)


class Mount:
    def __init__(self, assembly, origin=None):
        self.ab = assembly
        self.origin = origin

    def add(self, name, mesh, mat, bevel=0, weight=0.25, pattern="plain"):
        bmesh.ops.scale(mesh, vec=(0.001,) * 3, verts=mesh.verts)
        if self.origin is not None:
            bmesh.ops.translate(mesh, vec=self.origin, verts=mesh.verts)
        self.ab.add_bmesh(name, mesh, mat, "head" if self.origin is None else "rigid_anchor",
                          anchor=self.origin, bevel=bevel * 0.001, uv_weight=weight,
                          pattern=pattern, no_push=True)

    def box(self, name, mat, center, size, bevel=2, rot=UP, pattern="plain"):
        self.add(name, bm_box(size, center, rot), mat, bevel, max(size) / 250, pattern)

    def cyl(self, name, mat, center, radius, length, rot=UP, top=None, bevel=1, sides=16):
        self.add(name, bm_cylinder(radius, length, sides, center, rot, top), mat, bevel,
                 max(0.12, radius / 90, length / 360))

    def ring(self, name, mat, center, radius, tube, start=0, sweep=tau):
        # Explicit radial basis avoids twisting the tube at the vertical tangents.
        mesh = bmesh.new()
        x, y, z = center
        count = max(4, round(40 * sweep / tau))
        rows = []
        for i in range(count + (sweep != tau)):
            angle = start + i * sweep / count
            row = []
            for j in range(12):
                r = radius + tube * cos(j * tau / 12)
                row.append(mesh.verts.new((x + r * cos(angle), y + tube * sin(j * tau / 12),
                                           z + r * sin(angle))))
            rows.append(row)
        for i in range(count):
            a, b = rows[i], rows[(i + 1) % len(rows)]
            for j in range(12):
                mesh.faces.new((a[j - 1], a[j], b[j], b[j - 1]))
        self.add(name, mesh, mat, weight=radius * sweep / 620)

    def hose(self, name, mat, points, radius):
        self.add(name, bm_tube_along_curve([Vector(p) for p in points], radius), mat)


def build_headgear(skin, env):
    ab = AssemblyBuilder(f"head_{skin['num']:02d}")
    h = Mount(ab)
    kind = skin["head_type"]
    if kind == "glazier_shield":
        _add_hardhat_shell(ab, reflective_band=True)
        _add_chinstrap(ab)
        # A short wraparound shield with a contrasting brow and visible hinge caps.
        for name, mat, z0, z1, radius in (("shield", G, 1.509, 1.566, 0.143),
                                          ("brow", S, 1.557, 1.571, 0.148),
                                          ("rim", A, 1.506, 1.513, 0.147)):
            part = bm_curved_visor((0, 0, 1.54), 0.118, radius, z0, z1, ang_half=1.45, tilt_out=0.004)
            ab.add_bmesh(name, part, mat, solidify=0.003, uv_mode="planar_y", pattern="lens" if mat == G else "plain")
        for s in (-1, 1):
            h.cyl(f"hinge{s}", A, (s * 114, -22, 1558), 14, 18, ACROSS)
    elif kind == "cable_lamp":
        _add_hardhat_shell(ab, full_brim=True, crest_height=0.009)
        _add_headlamp(ab, y_front=-0.122, z_lamp=1.622)
        _add_safety_glasses(ab)
        h.box("battery", S, (0, 119, 1612), (81, 23, 43), 6, pattern="ribbed")
        h.hose("lamp_lead", D, [(0, 123, 1622), (-75, 94, 1620), (-109, 18, 1613),
                                (-97, -56, 1613), (-60, -108, 1619), (0, -125, 1620)], 4)
    elif kind == "pit_ear_defenders":
        _add_baseball_cap(ab, flat_brim=True)
        _add_earmuffs(ab, cup_mat=A, helmet_mounted=False)
        _add_goggles(ab, round_style=True)
    elif kind == "pump_splash_helmet":
        _add_hardhat_shell(ab, full_brim=True, side_ribs=False, reflective_band=True)
        _add_goggles(ab, frame_mat=S)
        _add_neck_buff(ab, high_face=False)
    elif kind == "fpv_display":
        _add_baseball_cap(ab, flat_brim=True)
        h.box("eye_seal", D, (0, -107, 1540), (170, 46, 65), 14)
        h.box("fpv", W, (0, -140, 1541), (166, 43, 59), 11)
        h.box("front_vents", D, (0, -162, 1541), (124, 5, 31), pattern="grill")
        for s in (-1, 1):
            h.box(f"band{s}", D, (s * 89, -33, 1548), (14, 150, 25), 4, (0, 0, -s * 0.12))
            h.cyl(f"receiver{s}", D, (s * 90, -130, 1587), 5, 99, (0, s * 0.31, 0))
            h.cyl(f"antenna{s}", A, (s * 105, -130, 1634), 11, 14)
            h.cyl(f"optic{s}", A, (s * 45, -166, 1541), 10, 6, FRONT)
    elif kind == "canvas_sunhat":
        _add_skull_liner(ab)
        _add_safety_glasses(ab, aviator=True)
        def brim(u, t):
            f = max(0, 1 - t / 0.28) ** 2
            return 0.59 * f, f * (0.009 * cos(3 * u) - 0.025)
        crown = bm_dome_shell((0, 0.002, 1.59), 0.105, 0.119, 0.099, brim_fn=brim, v_start=-0.03, v_end=1.55)
        ab.add_bmesh("canvas", crown, P, subsurf=1, solidify=0.004, uv_weight=2.5, uv_mode="cyl_z")
        band = bm_dome_shell((0, 0.002, 1.59), 0.114, 0.128, 0.100, v_start=0.26, v_end=0.46, v_segs=4)
        band.verts.remove(list(band.verts)[-1])
        ab.add_bmesh("hat_band", band, L, solidify=0.003, uv_mode="cyl_z")
        for s in (-1, 1):
            h.cyl(f"snap{s}", A, (s * 109, 0, 1625), 8, 6, ACROSS)
    elif kind == "river_helmet":
        _add_skull_liner(ab)
        _add_chinstrap(ab)
        _add_safety_glasses(ab)
        dome = bm_dome_shell((0, 0, 1.581), 0.107, 0.122, 0.110, v_start=-0.06, v_end=1.55)
        ab.add_bmesh("river_dome", dome, P, solidify=0.007, uv_mode="cyl_z", uv_weight=2.6)
        for s in (-1, 1):
            h.cyl(f"ear_guard{s}", P, (s * 101, 0, 1550), 44, 16, ACROSS)
            for i in (-1, 0, 1):
                h.box(f"drain{s}_{i}", D, (s * 109, i * 15, 1548), (4, 7, 33), 1.8)
            h.box(f"rail{s}", D, (s * 105, -4, 1615), (10, 82, 17), 4)
        h.box("helmet_mount", D, (0, -5, 1696), (54, 45, 12))
        h.box("action_cam", S, (0, -5, 1720), (57, 33, 39), 4)
        h.cyl("lens", G, (11, -25, 1720), 13, 10, FRONT)
    elif kind == "storm_knit":
        _add_skull_liner(ab)
        _add_neck_buff(ab, mat_id=P, trim_mat=W)
        _add_goggles(ab, frame_mat=W)
        for name, mat, rx, ry, start, end in (("knit_cap", P, 0.103, 0.114, -0.04, 1.553),
                                              ("fold", S, 0.111, 0.123, -0.04, 0.31),
                                              ("ice_band", W, 0.117, 0.130, 0.12, 0.20)):
            mesh = bm_dome_shell((0, 0, 1.581), rx, ry, 0.129, v_start=start, v_end=end, v_segs=12)
            if name != "knit_cap":
                mesh.verts.remove(list(mesh.verts)[-1])
            ab.add_bmesh(name, mesh, mat, solidify=0.005, pattern="knit", uv_mode="cyl_z")
        h.add("pompom", bm_sphere((31, 31, 30), (0, 4, 1729)), W, pattern="fur")
    else:
        raise ValueError(kind)
    return ab


def _vacuum_lifter(back, front):
    for s in (-1, 1):
        z = 101 * s
        back.cyl(f"suction{s}", D, (0, 26, z), 77, 14, BACK, 70, sides=32)
        back.cyl(f"housing{s}", A, (0, 44, z), 64, 26, BACK, 37, sides=32)
        back.cyl(f"collar{s}", M, (0, 62, z), 29, 16, BACK)
        back.box(f"pump{s}", D, (0, 81, z), (34, 40, 31), 5)
        back.box(f"lever{s}", A, (0, 104, z + s * 22), (20, 13, 62), 4, (s * -0.24, 0, 0))
    back.cyl("bridge", S, (0, 84, 0), 16, 184)
    back.cyl("soft_grip", D, (0, 84, 0), 20, 116)
    for x in (-94, 94):
        front.box(f"holster{x}", L, (x, 5, -20), (55, 28, 94), 7)
        front.box(f"blade{x}", A, (x, 5, 39), (21, 16, 53), 4)
        front.box(f"clip{x}", M, (x, -10, 6), (10, 6, 63))


def _cable_reel(back, front):
    back.cyl("drum", D, (0, 67, 0), 107, 76, BACK, sides=36)
    for i in range(5):
        back.ring(f"coil{i}", A, (0, 35 + i * 16, 0), 109, 8.3)
    for y in (23, 111):
        back.ring(f"cage{y}", W, (0, y, 0), 136, 8)
        for i in range(6):
            t = i * pi / 3
            back.box(f"spoke{y}_{i}", M, (67 * cos(t), y, 67 * sin(t)), (134, 11, 13), 2, (0, -t, 0))
    back.cyl("hub", S, (0, 114, 0), 44, 25, BACK)
    back.box("crank", W, (0, 134, -36), (17, 12, 87))
    back.cyl("handle", D, (0, 148, -73), 14, 36, BACK)
    front.box("tester", A, (0, -13, 0), (85, 40, 135), 9)
    front.box("lcd", G, (0, -34, 27), (66, 6, 44))
    front.cyl("selector", D, (0, -40, -24), 23, 14, FRONT)
    front.box("pointer", W, (0, -48, -24), (7, 4, 32), 1, (0, 0.5, 0))


def _impact_driver(back, front):
    back.cyl("motor", A, (23, 65, 77), 48, 136, ACROSS, 43, bevel=5, sides=24)
    back.cyl("rear_vent", D, (87, 65, 77), 45, 27, ACROSS, 33, bevel=3)
    back.cyl("hammer", M, (-71, 65, 77), 30, 65, ACROSS, 47, bevel=4)
    back.cyl("anvil", D, (-118, 65, 77), 22, 44, ACROSS, sides=8)
    back.box("grip", D, (31, 65, -24), (54, 55, 143), 12, (0, -0.16, 0))
    back.box("trigger", A, (-5, 65, 12), (23, 34, 34), 5)
    back.box("battery", A, (26, 65, -111), (139, 88, 56), 8)
    back.box("battery_foot", D, (26, 65, -143), (143, 91, 19), 5)
    for i in range(4):
        back.box(f"vent{i}", D, (40 + i * 10, 110, 77), (5, 6, 32), 1, (0, 0.2, 0))
    front.box("rail", A, (0, 0, -27), (235, 40, 29), 4)
    for i in range(5):
        x = (i - 2) * 45
        front.cyl(f"socket{i}", M, (x, -4, 8), 13 + i * 2, 50 + 6 * i, sides=12)
        front.cyl(f"bore{i}", D, (x, -4, 33 + 3 * i), 9 + i * 2, 2, sides=6, bevel=0)


def _pump_manifold(back, front):
    back.cyl("header", P, (0, 60, -46), 42, 252, ACROSS, bevel=4)
    back.cyl("stem", M, (0, 60, 32), 26, 132)
    for s in (-1, 1):
        back.cyl(f"coupling{s}", M, (s * 126, 60, -46), 54, 42, ACROSS, sides=10)
        back.cyl(f"cap{s}", D, (s * 153, 60, -46), 38, 14, ACROSS)
        back.cyl(f"outlet{s}", M, (s * 82, 104, -46), 34, 53, BACK, sides=10)
        back.cyl(f"seal{s}", D, (s * 82, 131, -46), 24, 4, BACK)
    back.cyl("valve", P, (0, 87, 77), 31, 82, BACK)
    back.ring("handwheel", A, (0, 133, 77), 78, 10)
    for i in range(3):
        back.box(f"bar{i}", A, (0, 133, 77), (155, 13, 11), 2, (0, pi * i / 3, 0))
    back.cyl("bolt", M, (0, 143, 77), 17, 14, BACK, sides=6)
    front.cyl("dial", D, (0, -11, 0), 56, 37, FRONT, bevel=3, sides=32)
    front.cyl("face", W, (0, -32, 0), 47, 6, FRONT, sides=32)
    for i in range(-4, 5):
        t = i * 0.56
        front.box(f"tick{i}", D, (39 * sin(t), -36, 39 * cos(t)), (4, 3, 9), 0, (0, t, 0))
    front.box("needle", A, (10, -39, 10), (6, 4, 54), 1, (0, 0.79, 0))


def _quad_carrier(back, front):
    back.box("fuselage", W, (0, 58, 0), (86, 68, 193), 18)
    back.box("battery", D, (0, 94, -12), (64, 15, 100), 5, pattern="grill")
    back.cyl("gimbal", G, (0, 93, 69), 21, 21, BACK)
    for s in (-1, 1):
        back.box(f"arms{s}", D, (0, 49, 0), (28, 26, 364), 5, (0, s * 0.648, 0))
        for t in (-1, 1):
            x, z = s * 109, t * 144
            back.cyl(f"motor{s}_{t}", A, (x, 65, z), 20, 51, BACK)
            back.add(f"prop{s}_{t}", bm_sphere((70, 5, 11), (x, 93, z), (0, s * t * 0.55, 0), 16, 8), W)
            back.cyl(f"hub{s}_{t}", D, (x, 100, z), 11, 12, BACK)
        front.cyl(f"aerial{s}", D, (s * 68, -8, 68), 6, 89, (0, s * 0.18, 0))
        front.cyl(f"stick{s}", A, (s * 74, -46, 6), 13, 23, FRONT)
    front.box("controller", W, (0, -15, 0), (213, 51, 104), 16)
    front.box("screen", G, (0, -42, 0), (91, 6, 68))


def _camera_tripod(back, front):
    for i in (-1, 0, 1):
        x = i * 47
        back.cyl(f"leg{i}", D, (x, 46, -12), 19, 342)
        for z in (-133, -55, 89):
            back.cyl(f"lock{i}_{z}", M, (x, 46, z), 22, 23)
        back.cyl(f"foot{i}", L, (x, 46, -190), 21, 26)
    back.box("pivot", A, (0, 46, 147), (151, 50, 39), 7)
    back.cyl("ballhead", D, (0, 46, 182), 32, 49)
    back.box("shoe", M, (0, 46, 214), (94, 65, 15))
    back.hose("pan_arm", D, [(0, 49, 182), (-83, 63, 158), (-126, 73, 48)], 8)
    back.box("tie", L, (0, 43, 0), (161, 72, 42), 7)
    front.box("camera", D, (0, -26, 0), (176, 68, 105), 9)
    front.box("viewfinder", M, (0, -25, 56), (66, 56, 28), 6)
    front.box("grip", L, (-68, -59, 0), (46, 37, 97), 8)
    front.cyl("shutter", M, (-66, -53, 52), 13, 12)
    for name, mat, y, radius, length in (("lens", D, -104, 45, 97), ("focus", M, -77, 47, 19),
                                         ("aperture", A, -137, 47, 9), ("glass", G, -154, 38, 6)):
        front.cyl(name, mat, (9, y, 0), radius, length, FRONT, sides=24)


def _life_ring(back, front):
    back.ring("buoy", S, (0, 67, 0), 134, 41)
    for i in range(4):
        back.ring(f"tape{i}", W, (0, 67, 0), 134, 43, i * pi / 2 + 0.55, 0.47)
    back.ring("grab_rope", A, (0, 67, 0), 186, 5)
    for s in (-1, 1):
        for t in (-1, 1):
            back.box(f"rope_tie{s}_{t}", W, (s * 126, 67, t * 126), (40, 18, 22), 4, (0, -s * t * pi / 4, 0))
        front.box(f"foam{s}", S, (s * 81, 0, 15), (123, 60, 268), 26, (0, 0, s * 0.21))
        front.box(f"reflector{s}", W, (s * 85, -32, 91), (76, 6, 46), 2, (0, 0, s * 0.21))
    for z in (-62, 12):
        front.box(f"webbing{z}", D, (0, -41, z), (233, 11, 27), 3)
        front.box(f"buckle{z}", P, (0, -49, z), (48, 15, 37), 4)


def _weather_station(back, front):
    back.box("logger_case", P, (0, 64, -25), (246, 110, 264), 19, pattern="ribbed")
    back.box("solar_frame", M, (0, 121, -26), (195, 14, 198), 4)
    for x in (-1, 0, 1):
        for z in (-1, 0, 1):
            back.box(f"cell{x}_{z}", G, (x * 62, 130, z * 62 - 26), (57, 5, 57), 1)
    back.cyl("mast", M, (63, 64, 269), 11, 337)
    for z in (113, 196, 399):
        back.cyl(f"clamp{z}", A, (63, 64, z), 17, 20)
    for i in range(3):
        t = i * tau / 3 + 0.72
        back.box(f"arm{i}", D, (63 + 45 * cos(t), 64 + 45 * sin(t), 430), (96, 8, 9), 1, (0, 0, t))
        cup = bm_dome_shell((0, 0, 0), 30, 30, 30, u_segs=18, v_segs=8, v_start=0, v_end=1.54)
        bmesh.ops.rotate(cup, matrix=Euler((pi / 2, 0, t)).to_matrix(), verts=cup.verts)
        bmesh.ops.translate(cup, vec=(63 + 92 * cos(t), 64 + 92 * sin(t), 430), verts=cup.verts)
        bmesh.ops.solidify(cup, geom=cup.faces[:], thickness=2)
        back.add(f"cup{i}", cup, W)
    back.cyl("hub", A, (63, 64, 430), 17, 30)
    front.box("logger", A, (0, -15, 0), (105, 42, 140), 8)
    front.box("readout", G, (0, -38, 23), (85, 6, 67))
    for x in (-28, 0, 28):
        front.cyl(f"key{x}", D, (x, -39, -35), 10, 8, FRONT)


TOOLS = {
    "vacuum_lifter": _vacuum_lifter, "cable_reel": _cable_reel,
    "impact_driver": _impact_driver, "pump_manifold": _pump_manifold,
    "quad_carrier": _quad_carrier, "camera_tripod": _camera_tripod,
    "life_ring": _life_ring, "weather_station": _weather_station,
}


def build_body_gear(skin, env, is_winter=False):
    kind = skin["gear_type"]
    ab = AssemblyBuilder(f"gear_{skin['num']:02d}" + ("_w" if is_winter else ""))
    clr = 0.014 if is_winter else 0.011
    # The open summer shirt has raised lapels: give the vest extra room at
    # the centre front only, without extending the sides towards the arms.
    if not is_winter:
        from copy import copy
        from math import exp
        env = copy(env)
        env.rad = env.rad.copy()
        for i, z in enumerate(env.z_grid):
            if 0.92 < z < 1.33:
                for j, theta in enumerate(env.t_grid):
                    env.rad[i, j] += 0.017 * exp(-((theta + pi / 2) / 0.70) ** 2)
    _add_vest_shell(ab, env, clearance=clr, strap_mat=L if kind == "camera_tripod" else S,
                    pattern="stripe_h" if skin["category"] == "construction" else "plain",
                    quilted=kind in ("life_ring", "weather_station"))
    _add_belt(ab, env, clearance=clr + 0.012, big_buckle=kind == "impact_driver")
    _add_pouch(ab, env, "tool_pocket", -2.35, 0.936, (0.088, 0.038, 0.109), L,
               clearance=clr + 0.020, flap_mat=S)
    if kind in ("pump_manifold", "cable_reel", "weather_station"):
        _add_walkie_talkie(ab, env, clearance=clr + 0.015)
    # Mount to the highest point under the entire rack, not just its centre.
    by = max(env.back_y(z, clearance=clr + 0.010) for z in (1.02, 1.10, 1.18, 1.26, 1.32))
    fy = min(env.front_y(z, clearance=clr + 0.018) for z in (1.08, 1.16, 1.24))
    back = Mount(ab, (0, by, 1.17))
    front = Mount(ab, (0, fy, 1.162))
    back.box("padded_rack", D, (0, 0, 0), (189, 42, 284), 16, pattern="ribbed")
    for side in (-1, 1):
        back.box(f"rack_rail{side}", L, (side * 87, 6, 0), (26, 42, 307), 6)
    if kind != "life_ring":
        width = {"vacuum_lifter": 238, "impact_driver": 222, "quad_carrier": 192,
                 "camera_tripod": 144}.get(kind, 88)
        front.box("chest_mount", D, (0, 17, 0), (width, 41, 76), 7, pattern="ribbed")
        if kind in ("camera_tripod", "quad_carrier", "vacuum_lifter"):
            for side in (-1, 1):
                front.box(f"retainer{side}", L, (side * 92, 10, 60), (24, 16, 147), 4,
                          (-0.16, side * 0.14, 0))
                front.box(f"clip{side}", M, (side * 100, 12, 107), (28, 12, 20))
    TOOLS[kind](back, front)
    return ab
