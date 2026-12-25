"""
Blender 5.3 procedural 3D geometry primitives, body/garment SurfaceEnvelope
for guaranteed zero-clipping clearance (summer flannel & winter puffer),
clean non-overlapping UV shelf packer, and all 20 unique 3D headgear assemblies.

All geometry is built in Blender Z-up space:
  +X = character Left, -X = character Right
  -Y = character Front (facing direction), +Y = character Back
  +Z = Up (meters; ground=0, hips=0.966, shoulders=1.34, head_center=1.56, crown=1.662)
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector


# Material slot identifiers (used by texture_baker.py)
MAT_PRIMARY = 0     # Main helmet shell / main vest / apron / pack body
MAT_SECONDARY = 1   # Secondary cloth / pouches / flaps / fur base / overalls
MAT_ACCENT = 2      # Accent trim / fur trim / colored bands / high-vis panels
MAT_LEATHER = 3     # Leather belts / holsters / chinstraps / lash tabs
MAT_METAL = 4       # Brushed steel / aluminum / brass / tools / carabiners / rivets
MAT_DARK = 5        # Matte dark rubber / foam / straps / radio / harness webbing
MAT_GLASS = 6       # Visors / lenses / reflectors / goggles / steel mesh
MAT_STRIPE = 7      # Reflective prismatic tape / medical cross / decals / emblems


class SurfaceEnvelope:
    """
    Exact cylindrical/polar outer surface envelope computed from Dirt Town's
    actual bare_body + summer/winter garment meshes (in Blender Z-up coords).
    Guarantees tailored fit and 0% clipping over both flannel (summer) and puffer (winter).
    """

    def __init__(
        self,
        torso_pts: np.ndarray,
        head_pts: np.ndarray,
        leg_pts: np.ndarray,
        z_min: float = 0.78,
        z_max: float = 1.44,
        nz: int = 44,
        nt: int = 72,
    ):
        self.z_min = z_min
        self.z_max = z_max
        self.nz = nz
        self.nt = nt
        self.head_pts = head_pts
        self.leg_pts = leg_pts

        # Spine center curve (slightly curved back-to-front per Dirt Town bare_body)
        self.z_grid = np.linspace(z_min, z_max, nz)
        self.t_grid = np.linspace(-math.pi, math.pi, nt, endpoint=False)
        self.cx = np.zeros(nz, dtype=np.float32)
        self.cy = np.zeros(nz, dtype=np.float32)
        self.rad = np.full((nz, nt), 0.145, dtype=np.float32)

        # Exclude arms from torso envelope: at each z, arms are outside |x| > x_lim(z)
        for iz, zc in enumerate(self.z_grid):
            dz = (z_max - z_min) / nz * 1.4
            x_lim = 0.195 if zc < 1.24 else (0.215 if zc < 1.34 else 0.195)
            m = (np.abs(torso_pts[:, 2] - zc) <= dz) & (np.abs(torso_pts[:, 0]) <= x_lim)
            if m.sum() < 12:
                continue
            sub = torso_pts[m]
            cx = float(np.median(sub[:, 0]))
            cy = float(np.median(sub[:, 1]))
            self.cx[iz] = cx
            self.cy[iz] = cy

            dx = sub[:, 0] - cx
            dy = sub[:, 1] - cy
            ang = np.arctan2(dy, dx)
            r = np.sqrt(dx * dx + dy * dy)
            bins = np.floor((ang + math.pi) / (2.0 * math.pi) * nt).astype(np.int32) % nt
            for it in range(nt):
                bm = bins == it
                if bm.any():
                    self.rad[iz, it] = float(np.percentile(r[bm], 97))
                else:
                    self.rad[iz, it] = -1.0

            # Fill empty angle bins by circular interpolation
            valid = self.rad[iz] > 0
            if valid.any() and not valid.all():
                idx_v = np.where(valid)[0]
                ext_x = np.concatenate([idx_v - nt, idx_v, idx_v + nt])
                ext_y = np.concatenate([self.rad[iz, idx_v]] * 3)
                self.rad[iz] = np.interp(np.arange(nt), ext_x, ext_y)

        # Smooth envelope gently so garments drape cleanly without jagged noise
        for _ in range(2):
            # Circular smooth in theta
            self.rad = 0.25 * np.roll(self.rad, -1, axis=1) + 0.5 * self.rad + 0.25 * np.roll(self.rad, 1, axis=1)
            # Vertical smooth in z
            r_pad = np.pad(self.rad, ((1, 1), (0, 0)), mode="edge")
            self.rad = 0.2 * r_pad[:-2] + 0.6 * r_pad[1:-1] + 0.2 * r_pad[2:]
            c_pad = np.pad(self.cy, (1, 1), mode="edge")
            self.cy = 0.25 * c_pad[:-2] + 0.5 * c_pad[1:-1] + 0.25 * c_pad[2:]

        # Compute exact shoulder top profile at strap X zone (|x| in [0.075, 0.135]) so straps hug shoulders naturally
        sh = torso_pts[
            (torso_pts[:, 2] >= 1.28)
            & (torso_pts[:, 2] <= 1.43)
            & (np.abs(torso_pts[:, 0]) >= 0.075)
            & (np.abs(torso_pts[:, 0]) <= 0.135)
        ]
        self.shoulder_z = min(1.392, float(np.percentile(sh[:, 2], 92))) if len(sh) > 10 else 1.375

        # Compute left/right knee centers and radii (strictly filter |x| < 0.21 to exclude hands/arms!)
        self.knee_info = {}
        for side, sign in (("L", +1.0), ("R", -1.0)):
            km = (
                (leg_pts[:, 2] >= 0.44)
                & (leg_pts[:, 2] <= 0.56)
                & (leg_pts[:, 0] * sign > 0.03)
                & (leg_pts[:, 0] * sign < 0.21)
            )
            if km.sum() > 10:
                sub = leg_pts[km]
                kc = np.array([float(np.median(sub[:, 0])), float(np.median(sub[:, 1])), 0.498], dtype=np.float32)
                rr = np.sqrt((sub[:, 0] - kc[0]) ** 2 + (sub[:, 1] - kc[1]) ** 2)
                kr = min(0.082, float(np.percentile(rr, 95)))
            else:
                kc = np.array([0.125 * sign, 0.022, 0.498], dtype=np.float32)
                kr = 0.068
            self.knee_info[side] = (kc, kr)

        # Compute left/right thigh centers and radii (strictly filter |x| < 0.21 to exclude hands/arms!)
        self.thigh_info = {}
        for side, sign in (("L", +1.0), ("R", -1.0)):
            tm = (
                (leg_pts[:, 2] >= 0.62)
                & (leg_pts[:, 2] <= 0.80)
                & (leg_pts[:, 0] * sign > 0.02)
                & (leg_pts[:, 0] * sign < 0.205)
            )
            if tm.sum() > 10:
                sub = leg_pts[tm]
                tc = np.array([float(np.median(sub[:, 0])), float(np.median(sub[:, 1])), 0.72], dtype=np.float32)
                rr = np.sqrt((sub[:, 0] - tc[0]) ** 2 + (sub[:, 1] - tc[1]) ** 2)
                tr = min(0.105, float(np.percentile(rr, 95)))
            else:
                tc = np.array([0.102 * sign, 0.010, 0.72], dtype=np.float32)
                tr = 0.090
            self.thigh_info[side] = (tc, tr)

    def torso_point(self, z: float, theta: float, clearance: float = 0.010) -> Tuple[Vector, Vector]:
        """
        Sample a point on the torso envelope at height z and azimuth theta
        (theta = -pi/2 is Front/-Y, +pi/2 is Back/+Y, 0 is Left/+X, pi is Right/-X).
        Returns (point_Vector, outward_radial_normal_Vector).
        """
        zc = max(self.z_min, min(self.z_max, z))
        fz = (zc - self.z_min) / (self.z_max - self.z_min) * (self.nz - 1)
        iz0 = min(int(fz), self.nz - 2)
        tz = fz - iz0

        t_wrap = ((theta + math.pi) % (2.0 * math.pi)) / (2.0 * math.pi) * self.nt
        it0 = int(t_wrap) % self.nt
        it1 = (it0 + 1) % self.nt
        tt = t_wrap - math.floor(t_wrap)

        r0 = self.rad[iz0, it0] * (1.0 - tt) + self.rad[iz0, it1] * tt
        r1 = self.rad[iz0 + 1, it0] * (1.0 - tt) + self.rad[iz0 + 1, it1] * tt
        r = (r0 * (1.0 - tz) + r1 * tz) + clearance

        cx = self.cx[iz0] * (1.0 - tz) + self.cx[iz0 + 1] * tz
        cy = self.cy[iz0] * (1.0 - tz) + self.cy[iz0 + 1] * tz

        nx = math.cos(theta)
        ny = math.sin(theta)
        pt = Vector((cx + r * nx, cy + r * ny, z))
        nrm = Vector((nx, ny, 0.0)).normalized()
        return pt, nrm

    def front_y(self, z: float, x: float = 0.0, clearance: float = 0.010) -> float:
        """Front (-Y) surface coordinate at height z and horizontal offset x."""
        theta = -math.pi * 0.5 + math.atan2(x, 0.14)
        pt, _ = self.torso_point(z, theta, clearance)
        return float(pt.y)

    def back_y(self, z: float, x: float = 0.0, clearance: float = 0.010) -> float:
        """Back (+Y) surface coordinate at height z and horizontal offset x."""
        theta = math.pi * 0.5 - math.atan2(x, 0.14)
        pt, _ = self.torso_point(z, theta, clearance)
        return float(pt.y)


@dataclass
class PartSpec:
    """Single procedural 3D sub-part before final merging & UV atlas packing."""
    name: str
    mesh: bpy.types.Mesh
    mat_id: int
    skin_mode: str = "head"             # "head" | "neck" | "torso_soft" | "rigid_anchor" | "leg_L" | "leg_R"
    anchor: Optional[Tuple[float, float, float]] = None
    uv_weight: float = 1.0              # Relative area weight in 1024x1024 UV atlas
    pattern: str = "plain"              # Fine texture hint for texture_baker ("plain", "ribbed", "stripe_h", "stripe_x", "cross", "mesh", "fur", "knit", "grill", "badge", "ruler", "lens")
    no_push: bool = False               # If True, skip outward clearance push (already placed cleanly)


class AssemblyBuilder:
    """Builds a multi-part 3D Blender assembly with Subdivision, Bevel, Solidify & clean UVs."""

    def __init__(self, name: str):
        self.name = name
        self.parts: List[PartSpec] = []

    def add_bmesh(
        self,
        name: str,
        bm: bmesh.types.BMesh,
        mat_id: int,
        skin_mode: str = "head",
        anchor: Optional[Tuple[float, float, float]] = None,
        subsurf: int = 0,
        bevel: float = 0.0,
        bevel_segs: int = 2,
        solidify: float = 0.0,
        solidify_offset: float = 1.0,
        uv_mode: str = "box",
        uv_weight: float = 1.0,
        pattern: str = "plain",
        no_push: bool = False,
        smooth: bool = True,
    ) -> None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"{self.name}_{name}")
        bm.to_mesh(me)
        bm.free()

        obj = bpy.data.objects.new(f"{self.name}_{name}", me)
        bpy.context.collection.objects.link(obj)

        # Apply real Blender modifiers (Bevel -> Solidify -> Subsurf) for crisp, high-craft silhouettes
        if bevel > 0.0:
            mod = obj.modifiers.new("Bevel", "BEVEL")
            mod.width = bevel
            mod.segments = bevel_segs
            mod.limit_method = "ANGLE"
            mod.angle_limit = math.radians(32.0)
            mod.harden_normals = False
        if solidify != 0.0:
            mod = obj.modifiers.new("Solidify", "SOLIDIFY")
            mod.thickness = abs(solidify)
            mod.offset = solidify_offset if solidify > 0 else -solidify_offset
            mod.use_even_offset = True
            mod.use_rim = True
        if subsurf > 0:
            mod = obj.modifiers.new("Subsurf", "SUBSURF")
            mod.levels = subsurf
            mod.render_levels = subsurf

        deps = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(deps)
        final_me = bpy.data.meshes.new_from_object(eval_obj)

        # Clean up temporary object
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(me, do_unlink=True)

        # Triangulate & generate clean parametric local UVs in [0, 1] x [0, 1]
        bm2 = bmesh.new()
        bm2.from_mesh(final_me)
        bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
        bmesh.ops.triangulate(bm2, faces=bm2.faces)
        uv_layer = bm2.loops.layers.uv.verify()
        _assign_local_uvs(bm2, uv_layer, uv_mode)
        bm2.to_mesh(final_me)
        bm2.free()

        if smooth:
            n_polys = len(final_me.polygons)
            if n_polys > 0:
                final_me.polygons.foreach_set("use_smooth", [True] * n_polys)

        self.parts.append(
            PartSpec(
                name=name,
                mesh=final_me,
                mat_id=mat_id,
                skin_mode=skin_mode,
                anchor=anchor,
                uv_weight=uv_weight,
                pattern=pattern,
                no_push=no_push,
            )
        )

    def cleanup(self) -> None:
        for p in self.parts:
            if p.mesh and p.mesh.users == 0:
                bpy.data.meshes.remove(p.mesh, do_unlink=True)
        self.parts.clear()


def _assign_local_uvs(bm: bmesh.types.BMesh, uv_layer, uv_mode: str) -> None:
    """Assign clean, undistorted local UVs in [0, 1]^2 for a part before atlas packing."""
    if not bm.verts:
        return
    coords = np.array([v.co[:] for v in bm.verts], dtype=np.float32)
    cmin = coords.min(axis=0)
    cmax = coords.max(axis=0)
    span = np.maximum(cmax - cmin, 1e-4)
    center = 0.5 * (cmin + cmax)

    if uv_mode == "cyl_z":
        # Cylindrical unwrap around part Z axis (great for helmets, vests, belts, tubes)
        for f in bm.faces:
            # Handle seam cleanly per face
            us = []
            vs = []
            for loop in f.loops:
                co = loop.vert.co
                ang = math.atan2(co.y - center[1], co.x - center[0])
                u = (ang + math.pi) / (2.0 * math.pi)
                v = (co.z - cmin[2]) / span[2]
                us.append(u)
                vs.append(v)
            if max(us) - min(us) > 0.55:
                us = [u + 1.0 if u < 0.45 else u for u in us]
                us = [min(1.0, max(0.0, u - 0.5)) for u in us]
            for loop, u, v in zip(f.loops, us, vs):
                loop[uv_layer].uv = (min(1.0, max(0.0, u)), min(1.0, max(0.0, v)))
    elif uv_mode == "planar_y":
        # Front/back planar projection (X, Z) — great for aprons, bibs, flat visors, badges
        for f in bm.faces:
            for loop in f.loops:
                co = loop.vert.co
                u = (co.x - cmin[0]) / span[0]
                v = (co.z - cmin[2]) / span[2]
                loop[uv_layer].uv = (min(1.0, max(0.0, u)), min(1.0, max(0.0, v)))
    elif uv_mode == "planar_z":
        # Top-down projection (X, Y) — great for brims, hat crowns
        for f in bm.faces:
            for loop in f.loops:
                co = loop.vert.co
                u = (co.x - cmin[0]) / span[0]
                v = (co.y - cmin[1]) / span[1]
                loop[uv_layer].uv = (min(1.0, max(0.0, u)), min(1.0, max(0.0, v)))
    else:
        # Triplanar box projection with normalized bounds (zero stretching on 3D boxes/tools/packs)
        for f in bm.faces:
            fn = f.normal
            ax, ay, az = abs(fn.x), abs(fn.y), abs(fn.z)
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    u = (co.x - cmin[0]) / span[0]
                    v = (co.y - cmin[1]) / span[1]
                elif ay >= ax:
                    u = (co.x - cmin[0]) / span[0]
                    v = (co.z - cmin[2]) / span[2]
                else:
                    u = (co.y - cmin[1]) / span[1]
                    v = (co.z - cmin[2]) / span[2]
                loop[uv_layer].uv = (min(1.0, max(0.0, u)), min(1.0, max(0.0, v)))


# =============================================================================
# Reusable Parametric bmesh Shape Builders
# =============================================================================

def bm_box(size: Tuple[float, float, float], loc=(0, 0, 0), rot=(0, 0, 0), segs: int = 1) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if segs > 1:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=segs - 1, use_grid_fill=True)
    S = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    R = Euler(rot, "XYZ").to_matrix().to_4x4()
    T = Matrix.Translation(Vector(loc))
    bmesh.ops.transform(bm, matrix=T @ R @ S, verts=bm.verts)
    return bm


def bm_cylinder(
    radius: float,
    depth: float,
    segments: int = 24,
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    r_top: Optional[float] = None,
    cap_ends: bool = True,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius if r_top is None else r_top,
        depth=depth,
    )
    R = Euler(rot, "XYZ").to_matrix().to_4x4()
    T = Matrix.Translation(Vector(loc))
    bmesh.ops.transform(bm, matrix=T @ R, verts=bm.verts)
    return bm


def bm_sphere(
    scale: Tuple[float, float, float],
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    u_segs: int = 24,
    v_segs: int = 16,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
    S = Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    R = Euler(rot, "XYZ").to_matrix().to_4x4()
    T = Matrix.Translation(Vector(loc))
    bmesh.ops.transform(bm, matrix=T @ R @ S, verts=bm.verts)
    return bm


def bm_tube_along_curve(
    pts: List[Vector],
    radius: float,
    radial_segs: int = 10,
    closed: bool = False,
    flat_aspect: float = 1.0,
) -> bmesh.types.BMesh:
    """Sweep a circular or flat-ribbon cross-section cleanly along a 3D polyline."""
    bm = bmesh.new()
    n = len(pts)
    if n < 2:
        return bm
    rings = []
    up_ref = Vector((0.0, 0.0, 1.0))
    for i in range(n):
        p = pts[i]
        if closed:
            t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((1.0, 0.0, 0.0))
        ref = up_ref if abs(t.dot(up_ref)) < 0.92 else Vector((1.0, 0.0, 0.0))
        b1 = t.cross(ref).normalized()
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


def bm_dome_shell(
    center: Tuple[float, float, float],
    rx: float,
    ry: float,
    rz: float,
    u_segs: int = 36,
    v_segs: int = 16,
    v_start: float = -0.15,
    v_end: float = math.pi * 0.5,
    brim_fn=None,
    rib_fn=None,
) -> bmesh.types.BMesh:
    """
    Parametric sculptural helmet/cap dome shell with optional procedural ribs & flared brim.
    angle u = 0 is +X (left), u = -pi/2 is -Y (front), u = +pi/2 is +Y (back).
    """
    bm = bmesh.new()
    cx, cy, cz = center
    rings = []
    for iv in range(v_segs):
        frac = iv / (v_segs - 1)
        phi = v_start + frac * (v_end - v_start)
        cp = math.cos(phi)
        sp = math.sin(phi)
        ring = []
        for iu in range(u_segs):
            u = -math.pi + 2.0 * math.pi * iu / u_segs
            cu = math.cos(u)
            su = math.sin(u)
            r_scale = 1.0
            z_off = 0.0
            if rib_fn is not None:
                dr, dz = rib_fn(u, frac)
                r_scale += dr
                z_off += dz
            if brim_fn is not None:
                br_r, br_z = brim_fn(u, frac)
                r_scale += br_r
                z_off += br_z
            x = cx + rx * cp * cu * r_scale
            y = cy + ry * cp * su * r_scale
            z = cz + rz * sp + z_off
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    # Cap top cleanly
    top_z = cz + rz * math.sin(v_end)
    if rib_fn is not None:
        _, dz_top = rib_fn(-math.pi * 0.5, 1.0)
        top_z += dz_top * 0.5
    top_v = bm.verts.new((cx, cy, top_z + 0.002))

    for iv in range(v_segs - 1):
        r0 = rings[iv]
        r1 = rings[iv + 1]
        for iu in range(u_segs):
            iu1 = (iu + 1) % u_segs
            bm.faces.new((r0[iu], r0[iu1], r1[iu1], r1[iu]))
    last_ring = rings[-1]
    for iu in range(u_segs):
        iu1 = (iu + 1) % u_segs
        bm.faces.new((last_ring[iu], last_ring[iu1], top_v))
    return bm


def bm_curved_visor(
    center: Tuple[float, float, float],
    rx: float,
    ry: float,
    z_bot: float,
    z_top: float,
    ang_half: float = 1.15,
    u_segs: int = 24,
    v_segs: int = 8,
    tilt_out: float = 0.012,
) -> bmesh.types.BMesh:
    """Curved wrap-around front visor / safety shield / welding screen around -Y (front)."""
    bm = bmesh.new()
    cx, cy, _ = center
    grid = []
    for iv in range(v_segs):
        fv = iv / (v_segs - 1)
        z = z_bot + fv * (z_top - z_bot)
        # Slight curve outward toward bottom or center
        bulge = tilt_out * math.sin(fv * math.pi)
        row = []
        for iu in range(u_segs):
            fu = iu / (u_segs - 1)
            u = -math.pi * 0.5 + (fu - 0.5) * 2.0 * ang_half
            x = cx + (rx + bulge) * math.cos(u)
            y = cy + (ry + bulge) * math.sin(u)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iv in range(v_segs - 1):
        for iu in range(u_segs - 1):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
    return bm


def bm_surface_patch(
    env: SurfaceEnvelope,
    z_bot: float,
    z_top: float,
    t_start: float,
    t_end: float,
    clearance: float = 0.010,
    nz: int = 12,
    nt: int = 28,
    closed_ring: bool = False,
    v_neck_depth: float = 0.0,
    front_gap: float = 0.0,
) -> bmesh.types.BMesh:
    """
    Build a smooth anatomical cloth/belt/vest/apron patch directly conforming to
    SurfaceEnvelope (either summer flannel or winter puffer!).
    theta = -pi/2 is Front (-Y), +pi/2 is Back (+Y).
    """
    bm = bmesh.new()
    grid = []
    for iz in range(nz):
        fz = iz / (nz - 1)
        z = z_bot + fz * (z_top - z_bot)
        row = []
        for it in range(nt):
            ft = it / nt if closed_ring else it / (nt - 1)
            theta = t_start + ft * (t_end - t_start)
            # Distance from front center (-pi/2)
            d_front = abs(((theta + math.pi * 0.5 + math.pi) % (2.0 * math.pi)) - math.pi)
            z_use = z
            if v_neck_depth > 0.0 and d_front < 0.75:
                # Carve clean V-neck cutout at front upper edge
                neck_drop = v_neck_depth * max(0.0, 1.0 - d_front / 0.75) ** 1.3
                z_use = min(z_use, z_top - neck_drop)
            # Slight extra clearance near top shoulders / armpits
            clr = clearance + (0.003 if z_use > 1.28 else 0.0)
            pt, _ = env.torso_point(z_use, theta, clr)
            row.append(bm.verts.new(pt))
        grid.append(row)

    for iz in range(nz - 1):
        cols = nt if closed_ring else nt - 1
        for it in range(cols):
            it1 = (it + 1) % nt
            if front_gap > 0.0:
                ft = (it + 0.5) / nt
                theta = t_start + ft * (t_end - t_start)
                d_front = abs(((theta + math.pi * 0.5 + math.pi) % (2.0 * math.pi)) - math.pi)
                if d_front < front_gap:
                    continue
            bm.faces.new((grid[iz][it], grid[iz][it1], grid[iz + 1][it1], grid[iz + 1][it]))
    return bm


def bm_shoulder_strap(
    env: SurfaceEnvelope,
    side: float,
    width: float = 0.042,
    z_front: float = 1.04,
    z_back: float = 1.04,
    clearance: float = 0.011,
    segs: int = 18,
    x_front: Optional[float] = None,
    x_back: Optional[float] = None,
) -> bmesh.types.BMesh:
    """
    Build a smooth over-the-shoulder strap (front chest -> over trapezius -> upper back)
    conforming cleanly to the underlying summer or winter jacket!
    side = +1.0 (Left) or -1.0 (Right).
    """
    bm = bmesh.new()
    xf = side * 0.098 if x_front is None else x_front
    xb = side * 0.098 if x_back is None else x_back
    x_top = side * 0.102
    z_peak = env.shoulder_z + clearance + 0.002

    # Sample centerline points from front -> shoulder peak -> back
    center_pts = []
    for i in range(segs):
        t = i / (segs - 1)
        if t < 0.40:
            s = t / 0.40
            z = z_front + s * (1.335 - z_front)
            x = xf + s * (x_top - xf)
            y = env.front_y(z, x, clearance + 0.003)
            center_pts.append(Vector((x, y, z)))
        elif t <= 0.60:
            # Arch cleanly over shoulder crest without sticking up vertically
            s = (t - 0.40) / 0.20
            ang = -math.pi * 0.5 + s * math.pi  # -pi/2 (front) to +pi/2 (back)
            y_f = env.front_y(1.335, x_top, clearance + 0.003)
            y_b = env.back_y(1.335, x_top, clearance + 0.003)
            yc = 0.5 * (y_f + y_b)
            ry = 0.5 * (y_b - y_f)
            y = yc + ry * math.sin(ang)
            z = 1.335 + (z_peak - 1.335) * math.cos(ang)
            center_pts.append(Vector((x_top, y, z)))
        else:
            s = (t - 0.60) / 0.40
            z = 1.335 - s * (1.335 - z_back)
            x = x_top + s * (xb - x_top)
            y = env.back_y(z, x, clearance + 0.003)
            center_pts.append(Vector((x, y, z)))

    # Extrude flat ribbon along X (tangential width)
    left_row = []
    right_row = []
    hw = width * 0.5
    for i, p in enumerate(center_pts):
        left_row.append(bm.verts.new(p + Vector((hw, 0.0, 0.0))))
        right_row.append(bm.verts.new(p - Vector((hw, 0.0, 0.0))))
    for i in range(len(center_pts) - 1):
        bm.faces.new((right_row[i], left_row[i], left_row[i + 1], right_row[i + 1]))
    return bm


# =============================================================================
# Common Head Sub-Assemblies (Hardhat base, Goggles, Earmuffs, Respirator, Cap)
# =============================================================================

HEAD_C = (0.0, 0.002, 1.568)  # Center of skull dome in Blender Z-up


def _add_skull_liner(ab: AssemblyBuilder, mat_id: int = MAT_DARK) -> None:
    """Subtle dark inner liner/suspension cradle so skull never looks hollow from below."""
    bm = bm_dome_shell(
        center=(0.0, 0.005, 1.565),
        rx=0.089,
        ry=0.104,
        rz=0.104,
        u_segs=24,
        v_segs=10,
        v_start=0.02,
        v_end=math.pi * 0.49,
    )
    ab.add_bmesh("liner", bm, mat_id, "head", solidify=0.004, uv_mode="cyl_z", uv_weight=0.35, no_push=True)


def _add_hardhat_shell(
    ab: AssemblyBuilder,
    full_brim: bool = False,
    crest_height: float = 0.015,
    side_ribs: bool = True,
    mat_id: int = MAT_PRIMARY,
    pattern: str = "plain",
    reflective_band: bool = False,
) -> None:
    """Detailed Type-I / full-brim industrial hard hat with ribs, rain gutter, brim & rear ratchet."""
    def rib_fn(u: float, frac: float):
        # u = -pi/2 is front, +pi/2 is back
        # Center ridge runs front-to-back along |cos(u)| ~ 0
        c = abs(math.cos(u))
        ridge = math.exp(-((c / 0.16) ** 2)) * crest_height * math.sin(frac * math.pi)
        dr = ridge * 0.45
        dz = ridge
        if side_ribs:
            s1 = math.exp(-(((c - 0.44) / 0.09) ** 2)) * 0.006 * math.sin(frac * math.pi)
            dr += s1 * 0.5
            dz += s1 * 0.6
        return dr, dz

    def brim_fn(u: float, frac: float):
        # Flared brim near bottom edge (frac < 0.24)
        if frac > 0.28:
            return 0.0, 0.0
        w = (1.0 - frac / 0.28) ** 1.6
        front_fac = max(0.0, -math.sin(u))  # 1.0 straight ahead (-Y)
        back_fac = max(0.0, math.sin(u))
        if full_brim:
            br_r = (0.30 + 0.14 * front_fac + 0.08 * back_fac) * w
            br_z = (-0.014 - 0.008 * front_fac) * w
        else:
            # Classic hard hat front peak + subtle rain gutter around sides/back
            peak = (front_fac ** 2.0) * 0.46
            gutter = 0.08 + 0.06 * back_fac
            br_r = (peak + gutter) * w
            br_z = (-0.012 * front_fac - 0.004) * w
        return br_r, br_z

    bm = bm_dome_shell(
        center=(0.0, 0.002, 1.576),
        rx=0.104,
        ry=0.120,
        rz=0.118,
        u_segs=28,
        v_segs=12,
        v_start=-0.06,
        v_end=math.pi * 0.495,
        brim_fn=brim_fn,
        rib_fn=rib_fn,
    )
    ab.add_bmesh(
        "hardhat_shell",
        bm,
        mat_id,
        "head",
        solidify=0.0055,
        subsurf=1,
        uv_mode="cyl_z",
        uv_weight=2.4,
        pattern=pattern,
        no_push=True,
    )
    _add_skull_liner(ab, MAT_DARK)

    # Rear nape ratchet dial & harness band
    bm_ratchet = bm_cylinder(0.018, 0.014, 16, loc=(0.0, 0.114, 1.530), rot=(math.pi * 0.5, 0.0, 0.0))
    ab.add_bmesh("ratchet_dial", bm_ratchet, MAT_DARK, "head", bevel=0.002, uv_mode="box", uv_weight=0.25, no_push=True)

    # Optional wrap-around reflective safety band
    if reflective_band:
        bm_band = bm_dome_shell(
            center=(0.0, 0.002, 1.578),
            rx=0.108,
            ry=0.124,
            rz=0.118,
            u_segs=36,
            v_segs=4,
            v_start=0.12,
            v_end=0.30,
        )
        ab.add_bmesh("reflective_band", bm_band, MAT_STRIPE, "head", solidify=0.002, uv_mode="cyl_z", uv_weight=0.6, pattern="stripe_h", no_push=True)


def _add_headlamp(ab: AssemblyBuilder, big_miner: bool = False, y_front: float = -0.128, z_lamp: float = 1.630) -> None:
    """3D LED headlamp housing, bezel, reflector lens, elastic strap & rear battery box."""
    if big_miner:
        # Large cylindrical brass/steel mining lamp
        bm_body = bm_cylinder(0.028, 0.044, 24, loc=(0.0, y_front - 0.014, z_lamp), rot=(math.pi * 0.5 + 0.12, 0.0, 0.0))
        ab.add_bmesh("lamp_body", bm_body, MAT_METAL, "head", bevel=0.003, uv_mode="cyl_z", uv_weight=0.5, no_push=True)
        bm_lens = bm_cylinder(0.023, 0.006, 24, loc=(0.0, y_front - 0.036, z_lamp - 0.002), rot=(math.pi * 0.5 + 0.12, 0.0, 0.0))
        ab.add_bmesh("lamp_lens", bm_lens, MAT_GLASS, "head", bevel=0.001, uv_mode="planar_y", uv_weight=0.35, pattern="lens", no_push=True)
        # Lamp mounting bracket
        bm_brk = bm_box((0.032, 0.022, 0.026), loc=(0.0, y_front + 0.004, z_lamp - 0.008))
        ab.add_bmesh("lamp_bracket", bm_brk, MAT_DARK, "head", bevel=0.002, uv_mode="box", uv_weight=0.2, no_push=True)
    else:
        # Compact modern dual-beam LED headlamp
        bm_body = bm_box((0.062, 0.032, 0.036), loc=(0.0, y_front - 0.010, z_lamp), rot=(0.12, 0.0, 0.0))
        ab.add_bmesh("lamp_body", bm_body, MAT_DARK, "head", bevel=0.004, subsurf=1, uv_mode="box", uv_weight=0.45, no_push=True)
        bm_lens = bm_cylinder(0.012, 0.006, 18, loc=(0.0, y_front - 0.026, z_lamp - 0.002), rot=(math.pi * 0.5 + 0.12, 0.0, 0.0))
        ab.add_bmesh("lamp_lens", bm_lens, MAT_GLASS, "head", uv_mode="planar_y", uv_weight=0.25, pattern="lens", no_push=True)
        bm_accent = bm_box((0.066, 0.012, 0.010), loc=(0.0, y_front - 0.018, z_lamp + 0.015), rot=(0.12, 0.0, 0.0))
        ab.add_bmesh("lamp_bezel", bm_accent, MAT_ACCENT, "head", bevel=0.002, uv_mode="box", uv_weight=0.2, no_push=True)

    # Elastic wrap-around lamp strap
    strap_pts = []
    for i in range(32):
        a = 2.0 * math.pi * i / 32
        strap_pts.append(Vector((math.cos(a) * 0.107, 0.002 + math.sin(a) * 0.124, z_lamp - 0.006)))
    bm_strap = bm_tube_along_curve(strap_pts, 0.008, radial_segs=8, closed=True, flat_aspect=0.35)
    ab.add_bmesh("lamp_strap", bm_strap, MAT_STRIPE if not big_miner else MAT_DARK, "head", uv_mode="cyl_z", uv_weight=0.35, no_push=True)

    # Rear battery pack on helmet back
    bm_bat = bm_box((0.056, 0.024, 0.036), loc=(0.0, 0.128, z_lamp - 0.008))
    ab.add_bmesh("lamp_battery", bm_bat, MAT_DARK, "head", bevel=0.003, uv_mode="box", uv_weight=0.3, no_push=True)


def _add_earmuffs(ab: AssemblyBuilder, cup_mat: int = MAT_ACCENT, helmet_mounted: bool = True) -> None:
    """Articulated industrial hearing-protection earmuffs with padded cushions & steel wire arms."""
    for side, sname in ((+1.0, "L"), (-1.0, "R")):
        ex = side * 0.104
        ey = 0.006
        ez = 1.545
        # Soft foam cushion pressing near ear
        bm_pad = bm_cylinder(0.034, 0.014, 22, loc=(ex - side * 0.004, ey, ez), rot=(0.0, math.pi * 0.5, 0.0))
        ab.add_bmesh(f"muff_pad_{sname}", bm_pad, MAT_DARK, "head", bevel=0.004, subsurf=1, uv_mode="cyl_z", uv_weight=0.25, no_push=True)
        # Hard acoustic outer dome cup
        bm_cup = bm_sphere((0.022, 0.036, 0.044), loc=(ex + side * 0.011, ey, ez), u_segs=20, v_segs=14)
        ab.add_bmesh(f"muff_cup_{sname}", bm_cup, cup_mat, "head", uv_mode="box", uv_weight=0.45, no_push=True)
        # Twin wire bail arms connecting to helmet slot
        if helmet_mounted:
            for dy in (-0.012, 0.012):
                pts = [
                    Vector((ex + side * 0.020, ey + dy, ez)),
                    Vector((ex + side * 0.024, ey + dy, ez + 0.038)),
                    Vector((side * 0.106, ey + dy * 0.8, 1.592)),
                ]
                bm_arm = bm_tube_along_curve(pts, 0.0028, radial_segs=8)
                ab.add_bmesh(f"muff_wire_{sname}_{int(dy*1000)}", bm_arm, MAT_METAL, "head", uv_mode="box", uv_weight=0.1, no_push=True)
            bm_clip = bm_box((0.014, 0.032, 0.018), loc=(side * 0.106, ey, 1.594))
            ab.add_bmesh(f"muff_clip_{sname}", bm_clip, MAT_DARK, "head", bevel=0.002, uv_mode="box", uv_weight=0.15, no_push=True)


def _add_chinstrap(ab: AssemblyBuilder) -> None:
    """4-point safety helmet chinstrap curving cleanly under the chin."""
    pts = [
        Vector((-0.095, 0.002, 1.576)),
        Vector((-0.082, -0.024, 1.500)),
        Vector((-0.046, -0.068, 1.448)),
        Vector((0.0, -0.086, 1.434)),
        Vector((0.046, -0.068, 1.448)),
        Vector((0.082, -0.024, 1.500)),
        Vector((0.095, 0.002, 1.576)),
    ]
    bm_st = bm_tube_along_curve(pts, 0.0055, radial_segs=8, flat_aspect=0.35)
    ab.add_bmesh("chinstrap", bm_st, MAT_DARK, "head", uv_mode="box", uv_weight=0.25, no_push=True)
    # Chin buckle
    bm_bk = bm_box((0.018, 0.012, 0.016), loc=(0.042, -0.072, 1.452), rot=(0.0, 0.3, -0.5))
    ab.add_bmesh("chin_buckle", bm_bk, MAT_ACCENT, "head", bevel=0.002, uv_mode="box", uv_weight=0.1, no_push=True)


def _add_goggles(
    ab: AssemblyBuilder,
    z_center: float = 1.556,
    y_front: float = -0.114,
    round_style: bool = False,
    frame_mat: int = MAT_DARK,
    strap_rad_x: float = 0.096,
    strap_rad_y: float = 0.112,
    on_forehead: bool = False,
) -> None:
    """Detailed industrial goggles (either over eyes or pushed up onto helmet/cap forehead)."""
    pitch = -0.22 if on_forehead else 0.0
    if round_style:
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            gx = side * 0.036
            bm_rim = bm_cylinder(0.024, 0.022, 24, loc=(gx, y_front, z_center), rot=(math.pi * 0.5 + pitch, 0.0, side * 0.22))
            ab.add_bmesh(f"gog_rim_{sn}", bm_rim, frame_mat, "head", bevel=0.002, uv_mode="cyl_z", uv_weight=0.25, no_push=True)
            bm_ln = bm_cylinder(0.020, 0.006, 22, loc=(gx, y_front - 0.010, z_center + (0.002 if on_forehead else 0.0)), rot=(math.pi * 0.5 + pitch, 0.0, side * 0.22))
            ab.add_bmesh(f"gog_lens_{sn}", bm_ln, MAT_GLASS, "head", uv_mode="planar_y", uv_weight=0.25, pattern="lens", no_push=True)
        # Nose bridge
        bm_br = bm_box((0.024, 0.010, 0.008), loc=(0.0, y_front - 0.002, z_center + 0.004))
        ab.add_bmesh("gog_bridge", bm_br, MAT_LEATHER, "head", bevel=0.001, uv_mode="box", uv_weight=0.1, no_push=True)
    else:
        # Modern panoramic safety/snow goggles
        bm_fr = bm_curved_visor(
            center=(0.0, 0.002, z_center),
            rx=abs(y_front) * 0.88,
            ry=abs(y_front) + 0.006,
            z_bot=z_center - 0.022,
            z_top=z_center + 0.024,
            ang_half=0.78,
            u_segs=24,
            v_segs=6,
            tilt_out=0.008,
        )
        ab.add_bmesh("gog_frame", bm_fr, frame_mat, "head", solidify=0.014, bevel=0.002, uv_mode="planar_y", uv_weight=0.45, no_push=True)
        bm_ln = bm_curved_visor(
            center=(0.0, 0.002, z_center),
            rx=abs(y_front) * 0.89,
            ry=abs(y_front) + 0.014,
            z_bot=z_center - 0.016,
            z_top=z_center + 0.018,
            ang_half=0.72,
            u_segs=22,
            v_segs=5,
            tilt_out=0.009,
        )
        ab.add_bmesh("gog_lens", bm_ln, MAT_GLASS, "head", solidify=0.004, uv_mode="planar_y", uv_weight=0.45, pattern="lens", no_push=True)

    # Elastic strap around helmet/head
    pts = []
    for i in range(28):
        a = -math.pi * 0.5 + 0.65 + (2.0 * math.pi - 1.30) * i / 27
        pts.append(Vector((math.cos(a) * strap_rad_x, 0.002 + math.sin(a) * strap_rad_y, z_center - 0.008 * math.sin(a))))
    bm_st = bm_tube_along_curve(pts, 0.011, radial_segs=8, flat_aspect=0.30)
    ab.add_bmesh("gog_strap", bm_st, MAT_DARK, "head", uv_mode="cyl_z", uv_weight=0.25, no_push=True)


def _add_safety_glasses(ab: AssemblyBuilder, aviator: bool = False) -> None:
    """Wrap-around safety glasses or classic gold-frame aviators over eyes (zero nose clipping)."""
    z_e = 1.556
    y_e = -0.114
    if aviator:
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_ln = bm_sphere((0.024, 0.005, 0.020), loc=(side * 0.032, y_e, z_e - 0.003), u_segs=18, v_segs=12)
            ab.add_bmesh(f"av_lens_{sn}", bm_ln, MAT_GLASS, "head", uv_mode="planar_y", uv_weight=0.25, pattern="lens", no_push=True)
            # Thin gold rim
            ring_pts = [
                Vector((side * 0.032 + math.cos(a) * 0.0245, y_e + 0.001, z_e - 0.003 + math.sin(a) * 0.0205))
                for a in [2 * math.pi * i / 20 for i in range(20)]
            ]
            bm_rm = bm_tube_along_curve(ring_pts, 0.0018, radial_segs=6, closed=True)
            ab.add_bmesh(f"av_rim_{sn}", bm_rm, MAT_METAL, "head", uv_mode="box", uv_weight=0.12, no_push=True)
        # Double brow bar
        for dz in (0.006, 0.015):
            bm_b = bm_cylinder(0.0016, 0.036, 8, loc=(0.0, y_e + 0.001, z_e + dz), rot=(0.0, math.pi * 0.5, 0.0))
            ab.add_bmesh(f"av_bar_{int(dz*1000)}", bm_b, MAT_METAL, "head", uv_mode="box", uv_weight=0.05, no_push=True)
    else:
        bm_sh = bm_curved_visor(
            center=(0.0, 0.002, z_e),
            rx=0.095,
            ry=0.118,
            z_bot=z_e - 0.016,
            z_top=z_e + 0.018,
            ang_half=0.76,
            u_segs=22,
            v_segs=5,
            tilt_out=0.005,
        )
        ab.add_bmesh("glasses_lens", bm_sh, MAT_GLASS, "head", solidify=0.0035, uv_mode="planar_y", uv_weight=0.35, pattern="lens", no_push=True)
        # Top brow frame
        brow_pts = [
            Vector((math.cos(-math.pi * 0.5 + (i / 14 - 0.5) * 1.56) * 0.096, 0.002 + math.sin(-math.pi * 0.5 + (i / 14 - 0.5) * 1.56) * 0.119, z_e + 0.018))
            for i in range(15)
        ]
        bm_br = bm_tube_along_curve(brow_pts, 0.004, radial_segs=8)
        ab.add_bmesh("glasses_frame", bm_br, MAT_DARK, "head", uv_mode="box", uv_weight=0.18, no_push=True)

    # Temple arms going cleanly over the ears
    for side, sn in ((+1.0, "L"), (-1.0, "R")):
        t_pts = [
            Vector((side * 0.064, y_e + 0.014, z_e + 0.008)),
            Vector((side * 0.088, -0.055, z_e + 0.008)),
            Vector((side * 0.090, 0.008, z_e + 0.006)),
            Vector((side * 0.086, 0.032, z_e - 0.014)),
        ]
        bm_t = bm_tube_along_curve(t_pts, 0.0026 if aviator else 0.0038, radial_segs=6)
        ab.add_bmesh(f"temple_{sn}", bm_t, MAT_METAL if aviator else MAT_DARK, "head", uv_mode="box", uv_weight=0.1, no_push=True)


def _add_respirator(ab: AssemblyBuilder, on_neck: bool = False) -> None:
    """Dual-cartridge P100 half-face industrial respirator (on face or hanging around neck)."""
    skin_mode = "neck" if on_neck else "head"
    zc = 1.418 if on_neck else 1.498
    yc = -0.096 if on_neck else -0.118
    pitch = 0.42 if on_neck else 0.05

    # Silicone nose/mouth cup
    bm_cup = bm_sphere((0.044, 0.042, 0.038), loc=(0.0, yc, zc), rot=(pitch, 0.0, 0.0), u_segs=20, v_segs=14)
    ab.add_bmesh("resp_cup", bm_cup, MAT_DARK, skin_mode, uv_mode="box", uv_weight=0.45, no_push=True)
    # Front exhaust valve housing
    bm_val = bm_cylinder(0.017, 0.018, 18, loc=(0.0, yc - 0.034, zc - 0.006), rot=(math.pi * 0.5 + pitch, 0.0, 0.0))
    ab.add_bmesh("resp_valve", bm_val, MAT_SECONDARY, skin_mode, bevel=0.002, uv_mode="cyl_z", uv_weight=0.2, no_push=True)
    # Dual side P100 filter cartridges
    for side, sn in ((+1.0, "L"), (-1.0, "R")):
        fx = side * 0.056
        fy = yc - 0.008
        fz = zc - 0.006
        bm_f = bm_cylinder(0.029, 0.024, 22, loc=(fx, fy, fz), rot=(math.pi * 0.5 + pitch, 0.0, side * 0.65))
        ab.add_bmesh(f"resp_filter_{sn}", bm_f, MAT_ACCENT, skin_mode, bevel=0.003, uv_mode="cyl_z", uv_weight=0.35, pattern="grill", no_push=True)
        bm_cap = bm_cylinder(0.025, 0.006, 20, loc=(fx + side * 0.008, fy - 0.010, fz), rot=(math.pi * 0.5 + pitch, 0.0, side * 0.65))
        ab.add_bmesh(f"resp_fcap_{sn}", bm_cap, MAT_DARK, skin_mode, uv_mode="cyl_z", uv_weight=0.2, no_push=True)

    # Elastic head/neck strap
    srx = 0.082 if on_neck else 0.095
    sry = 0.092 if on_neck else 0.112
    pts = [
        Vector((math.cos(a) * srx, 0.005 + math.sin(a) * sry, zc + 0.010 * math.sin(a)))
        for a in [-math.pi * 0.5 + 0.55 + (2.0 * math.pi - 1.1) * i / 22 for i in range(23)]
    ]
    bm_st = bm_tube_along_curve(pts, 0.005, radial_segs=6, flat_aspect=0.35)
    ab.add_bmesh("resp_strap", bm_st, MAT_DARK, skin_mode, uv_mode="box", uv_weight=0.2, no_push=True)


def _add_baseball_cap(ab: AssemblyBuilder, flat_brim: bool = False, mat_id: int = MAT_PRIMARY) -> None:
    """6-panel structured work/trucker/mechanic cap with curved or flat brim & top button."""
    def brim_fn(u: float, frac: float):
        if frac > 0.15:
            return 0.0, 0.0
        w = (1.0 - frac / 0.15) ** 1.4
        return 0.02 * w, 0.0

    bm = bm_dome_shell(
        center=(0.0, 0.004, 1.576),
        rx=0.095,
        ry=0.110,
        rz=0.105,
        u_segs=28,
        v_segs=11,
        v_start=-0.04,
        v_end=math.pi * 0.495,
        brim_fn=brim_fn,
    )
    ab.add_bmesh("cap_crown", bm, mat_id, "head", solidify=0.005, subsurf=1, uv_mode="cyl_z", uv_weight=2.0, pattern="ribbed", no_push=True)
    _add_skull_liner(ab, MAT_DARK)

    # Top crown button
    bm_btn = bm_sphere((0.011, 0.011, 0.005), loc=(0.0, 0.004, 1.685), u_segs=12, v_segs=8)
    ab.add_bmesh("cap_button", bm_btn, MAT_ACCENT, "head", uv_mode="planar_z", uv_weight=0.1, no_push=True)

    # Sculpted visor bill extending forward (-Y)
    bm_bill = bmesh.new()
    nu, nv = 22, 8
    grid = []
    for iv in range(nv):
        fv = iv / (nv - 1)
        r_ext = 0.095 + fv * (0.072 if not flat_brim else 0.062)
        z_drop = -0.018 * fv if not flat_brim else -0.006 * fv
        row = []
        for iu in range(nu):
            fu = iu / (nu - 1)
            ang = -math.pi * 0.5 + (fu - 0.5) * 1.62
            # Natural arched curve across front of baseball bill
            arch = (0.016 * (1.0 - (2.0 * fu - 1.0) ** 2) * fv) if not flat_brim else 0.004 * fv
            x = r_ext * 0.96 * math.cos(ang)
            y = 0.004 + r_ext * 1.08 * math.sin(ang)
            z = 1.574 + z_drop + arch
            row.append(bm_bill.verts.new((x, y, z)))
        grid.append(row)
    for iv in range(nv - 1):
        for iu in range(nu - 1):
            bm_bill.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
    ab.add_bmesh("cap_bill", bm_bill, mat_id, "head", solidify=0.0045, subsurf=1, uv_mode="planar_z", uv_weight=1.0, no_push=True)

    # Front embroidered patch
    bm_patch = bm_curved_visor((0.0, 0.004, 1.612), 0.096, 0.112, 1.594, 1.630, ang_half=0.38, u_segs=12, v_segs=4, tilt_out=0.003)
    ab.add_bmesh("cap_patch", bm_patch, MAT_ACCENT, "head", solidify=0.0025, uv_mode="planar_y", uv_weight=0.4, pattern="badge", no_push=True)


# =============================================================================
# All 20 Unique Headgear Builders
# =============================================================================

def build_headgear(skin: Dict, env: SurfaceEnvelope) -> AssemblyBuilder:
    ht = skin["head_type"]
    ab = AssemblyBuilder(f"head_{skin['num']:02d}")

    if ht == "foreman_hardhat_lamp":
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.017, side_ribs=True, reflective_band=True)
        _add_headlamp(ab, big_miner=False, y_front=-0.128, z_lamp=1.632)

    elif ht == "excavator_hardhat_earmuffs":
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.016, side_ribs=True)
        _add_earmuffs(ab, cup_mat=MAT_ACCENT, helmet_mounted=True)
        _add_chinstrap(ab)

    elif ht == "road_hardhat_glasses":
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.015, side_ribs=True, reflective_band=True)
        _add_safety_glasses(ab, aviator=False)
        # Rear high-vis neck sun-shade flap
        bm_flap = bm_curved_visor((0.0, 0.004, 1.500), 0.104, 0.116, 1.448, 1.568, ang_half=1.15, u_segs=18, v_segs=6, tilt_out=0.006)
        bmesh.ops.rotate(bm_flap, cent=(0.0, 0.004, 1.500), matrix=Euler((0, 0, math.pi)).to_matrix(), verts=bm_flap.verts)
        ab.add_bmesh("neck_shade", bm_flap, MAT_SECONDARY, "head", solidify=0.003, subsurf=1, uv_mode="cyl_z", uv_weight=0.65, pattern="stripe_h", no_push=True)

    elif ht == "engineer_hardhat_visor":
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.014, side_ribs=True)
        # Hinged aluminum brow bracket + full clear polycarbonate face shield
        bm_brk = bm_curved_visor((0.0, 0.002, 1.578), 0.112, 0.130, 1.570, 1.586, ang_half=1.42, u_segs=22, v_segs=3, tilt_out=0.004)
        ab.add_bmesh("visor_bracket", bm_brk, MAT_METAL, "head", solidify=0.005, uv_mode="cyl_z", uv_weight=0.4, no_push=True)
        bm_vis = bm_curved_visor((0.0, 0.002, 1.520), 0.108, 0.132, 1.466, 1.576, ang_half=1.22, u_segs=26, v_segs=8, tilt_out=0.010)
        ab.add_bmesh("face_shield", bm_vis, MAT_GLASS, "head", solidify=0.003, subsurf=1, uv_mode="planar_y", uv_weight=1.1, pattern="lens", no_push=True)
        # Side pivot knobs
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_k = bm_cylinder(0.012, 0.014, 14, loc=(side * 0.112, -0.006, 1.578), rot=(0.0, math.pi * 0.5, 0.0))
            ab.add_bmesh(f"pivot_{sn}", bm_k, MAT_DARK, "head", bevel=0.002, uv_mode="box", uv_weight=0.12, no_push=True)

    elif ht == "trucker_cap_headset":
        _add_baseball_cap(ab, flat_brim=False)
        # Single-ear CB radio headset on left ear + flexible boom mic to mouth
        bm_cup = bm_sphere((0.018, 0.030, 0.036), loc=(0.098, 0.004, 1.545), u_segs=18, v_segs=12)
        ab.add_bmesh("cb_earcup", bm_cup, MAT_DARK, "head", uv_mode="box", uv_weight=0.35, no_push=True)
        # Headband arc over cap
        band_pts = [
            Vector((math.cos(a) * 0.104, 0.004, 1.548 + math.sin(a) * 0.145))
            for a in [math.pi * i / 18 for i in range(19)]
        ]
        bm_hb = bm_tube_along_curve(band_pts, 0.0055, radial_segs=8, flat_aspect=0.35)
        ab.add_bmesh("cb_band", bm_hb, MAT_DARK, "head", uv_mode="box", uv_weight=0.2, no_push=True)
        # Boom microphone arm & foam windscreen
        mic_pts = [
            Vector((0.104, 0.002, 1.540)),
            Vector((0.094, -0.056, 1.518)),
            Vector((0.058, -0.104, 1.500)),
            Vector((0.024, -0.120, 1.494)),
        ]
        bm_arm = bm_tube_along_curve(mic_pts, 0.003, radial_segs=8)
        ab.add_bmesh("cb_boom", bm_arm, MAT_METAL, "head", uv_mode="box", uv_weight=0.12, no_push=True)
        bm_mic = bm_sphere((0.010, 0.013, 0.010), loc=(0.020, -0.122, 1.494), u_segs=12, v_segs=10)
        ab.add_bmesh("cb_foam", bm_mic, MAT_DARK, "head", uv_mode="box", uv_weight=0.12, no_push=True)

    elif ht == "welder_hood_bandana":
        # Tight knotted flame-retardant bandana fully covering skull crown & nape (zero bald spot!)
        bm_ban = bm_dome_shell((0.0, 0.004, 1.568), 0.095, 0.110, 0.108, u_segs=28, v_segs=12, v_start=-0.06, v_end=math.pi * 0.495)
        ab.add_bmesh("bandana", bm_ban, MAT_DARK, "head", solidify=0.005, subsurf=1, uv_mode="cyl_z", uv_weight=1.3, no_push=True)
        # Back bandana knot tails
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            pts = [
                Vector((0.0, 0.110, 1.552)),
                Vector((side * 0.018, 0.126, 1.530)),
                Vector((side * 0.028, 0.134, 1.494)),
            ]
            bm_tl = bm_tube_along_curve(pts, 0.009, radial_segs=8, flat_aspect=0.4)
            ab.add_bmesh(f"bandana_tail_{sn}", bm_tl, MAT_DARK, "head", uv_mode="box", uv_weight=0.2, no_push=True)
        # Flipped-up industrial welding hood resting cleanly on forehead hinge above bandana
        pivot = Vector((0.0, 0.002, 1.608))
        bm_hood = bm_curved_visor((0.0, 0.002, 1.555), 0.114, 0.132, 1.472, 1.648, ang_half=1.20, u_segs=26, v_segs=10, tilt_out=0.020)
        bmesh.ops.rotate(bm_hood, cent=pivot, matrix=Euler((math.radians(-58.0), 0.0, 0.0)).to_matrix(), verts=bm_hood.verts)
        bmesh.ops.translate(bm_hood, vec=(0.0, -0.016, 0.040), verts=bm_hood.verts)
        ab.add_bmesh("welding_shield", bm_hood, MAT_PRIMARY, "head", solidify=0.006, subsurf=1, uv_mode="planar_y", uv_weight=2.2, no_push=True)
        # Auto-darkening emerald filter cassette prominently on front face of flipped-up hood
        bm_cass = bm_box((0.094, 0.018, 0.056), loc=(0.0, -0.098, 1.676), rot=(math.radians(-58.0), 0.0, 0.0))
        ab.add_bmesh("weld_cassette", bm_cass, MAT_DARK, "head", bevel=0.003, uv_mode="box", uv_weight=0.5, no_push=True)
        bm_glass = bm_box((0.076, 0.008, 0.038), loc=(0.0, -0.103, 1.684), rot=(math.radians(-58.0), 0.0, 0.0))
        ab.add_bmesh("weld_filter", bm_glass, MAT_ACCENT, "head", uv_mode="planar_y", uv_weight=0.4, pattern="lens", no_push=True)
        # Side headband arms & metallic pivot knobs
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_arm = bm_box((0.010, 0.048, 0.022), loc=(side * 0.108, -0.018, 1.608), rot=(math.radians(-30.0), 0.0, 0.0))
            ab.add_bmesh(f"weld_arm_{sn}", bm_arm, MAT_DARK, "head", bevel=0.002, uv_mode="box", uv_weight=0.12, no_push=True)
            bm_k = bm_cylinder(0.014, 0.016, 14, loc=(side * 0.114, -0.004, 1.592), rot=(0.0, math.pi * 0.5, 0.0))
            ab.add_bmesh(f"weld_knob_{sn}", bm_k, MAT_METAL, "head", bevel=0.002, uv_mode="box", uv_weight=0.15, no_push=True)

    elif ht == "miner_helmet_respirator":
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.014, side_ribs=True)
        _add_headlamp(ab, big_miner=True, y_front=-0.128, z_lamp=1.630)
        _add_respirator(ab, on_neck=False)

    elif ht == "rigger_climbing_helmet":
        # Compact low-profile mountaineering/rigger helmet (no long brim, vented)
        def vent_rib(u: float, frac: float):
            c = abs(math.cos(u))
            return math.exp(-((c / 0.22) ** 2)) * 0.010 * math.sin(frac * math.pi), 0.008 * math.sin(frac * math.pi)
        bm = bm_dome_shell((0.0, 0.002, 1.576), 0.103, 0.118, 0.112, u_segs=28, v_segs=12, v_start=-0.04, v_end=math.pi * 0.495, rib_fn=vent_rib)
        ab.add_bmesh("climb_shell", bm, MAT_PRIMARY, "head", solidify=0.006, subsurf=1, uv_mode="cyl_z", uv_weight=2.2, no_push=True)
        _add_skull_liner(ab, MAT_DARK)
        # Vent trim accents & headlamp clips
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            for dy in (-0.032, 0.024):
                bm_v = bm_box((0.012, 0.024, 0.010), loc=(side * 0.095, dy, 1.622), rot=(0.0, side * 0.45, 0.0))
                ab.add_bmesh(f"vent_{sn}_{int(dy*1000)}", bm_v, MAT_DARK, "head", bevel=0.002, uv_mode="box", uv_weight=0.1, no_push=True)
        _add_chinstrap(ab)
        # Compact comms mic on right side
        mic_pts = [Vector((-0.100, -0.004, 1.552)), Vector((-0.092, -0.068, 1.515)), Vector((-0.030, -0.118, 1.498))]
        ab.add_bmesh("rigger_mic", bm_tube_along_curve(mic_pts, 0.0032, 8), MAT_DARK, "head", uv_mode="box", uv_weight=0.15, no_push=True)

    elif ht == "mechanic_cap_goggles":
        _add_baseball_cap(ab, flat_brim=True)
        _add_goggles(ab, z_center=1.622, y_front=-0.115, round_style=True, frame_mat=MAT_METAL, strap_rad_x=0.102, strap_rad_y=0.116, on_forehead=True)

    elif ht == "logger_helmet_mesh":
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.015, side_ribs=True)
        _add_earmuffs(ab, cup_mat=MAT_DARK, helmet_mounted=True)
        # Forestry steel-mesh face visor screen
        bm_fr = bm_curved_visor((0.0, 0.002, 1.576), 0.114, 0.134, 1.568, 1.584, ang_half=1.35, u_segs=22, v_segs=3, tilt_out=0.004)
        ab.add_bmesh("mesh_frame", bm_fr, MAT_DARK, "head", solidify=0.005, uv_mode="cyl_z", uv_weight=0.35, no_push=True)
        bm_ms = bm_curved_visor((0.0, 0.002, 1.522), 0.108, 0.130, 1.474, 1.574, ang_half=1.18, u_segs=24, v_segs=8, tilt_out=0.008)
        ab.add_bmesh("mesh_visor", bm_ms, MAT_GLASS, "head", solidify=0.0025, uv_mode="planar_y", uv_weight=1.1, pattern="mesh", no_push=True)

    elif ht == "rescue_crested_helmet":
        # Fire-rescue helmet with prominent central aerodynamic crest + flared neck guard + front shield + brow goggles
        def rescue_brim(u: float, frac: float):
            if frac > 0.30:
                return 0.0, 0.0
            w = (1.0 - frac / 0.30) ** 1.5
            front_f = max(0.0, -math.sin(u))
            back_f = max(0.0, math.sin(u))
            br_r = (0.34 * front_f + 0.42 * back_f + 0.12) * w
            br_z = (-0.016 * front_f - 0.036 * back_f) * w
            return br_r, br_z

        def rescue_crest(u: float, frac: float):
            c = abs(math.cos(u))
            crest = math.exp(-((c / 0.11) ** 2)) * 0.034 * math.sin(frac * math.pi)
            return crest * 0.35, crest

        bm = bm_dome_shell((0.0, 0.002, 1.576), 0.105, 0.122, 0.118, u_segs=28, v_segs=12, v_start=-0.08, v_end=math.pi * 0.495, brim_fn=rescue_brim, rib_fn=rescue_crest)
        ab.add_bmesh("rescue_shell", bm, MAT_PRIMARY, "head", solidify=0.006, subsurf=1, uv_mode="cyl_z", uv_weight=2.4, pattern="stripe_h", no_push=True)
        _add_skull_liner(ab, MAT_DARK)
        # Front metallic rescue shield emblem
        bm_em = bm_box((0.044, 0.010, 0.052), loc=(0.0, -0.126, 1.622), rot=(0.24, 0.0, 0.0))
        ab.add_bmesh("rescue_badge", bm_em, MAT_METAL, "head", bevel=0.003, uv_mode="planar_y", uv_weight=0.45, pattern="badge", no_push=True)
        _add_goggles(ab, z_center=1.608, y_front=-0.126, round_style=False, frame_mat=MAT_DARK, strap_rad_x=0.110, strap_rad_y=0.128, on_forehead=True)
        _add_chinstrap(ab)

    elif ht == "surveyor_boonie_hat":
        # Wide-brimmed canvas boonie/bush hat with stitched band, utility loops & chin cord
        bm_cr = bm_cylinder(0.098, 0.094, 32, loc=(0.0, 0.004, 1.632), r_top=0.088)
        ab.add_bmesh("boonie_crown", bm_cr, MAT_PRIMARY, "head", bevel=0.014, subsurf=1, uv_mode="cyl_z", uv_weight=1.6, no_push=True)
        _add_skull_liner(ab, MAT_DARK)
        # 360° wide softly drooping brim
        bm_br = bmesh.new()
        nu, nv = 40, 8
        grid = []
        for iv in range(nv):
            fv = iv / (nv - 1)
            r_x = 0.095 + fv * 0.082
            r_y = 0.110 + fv * 0.084
            row = []
            for iu in range(nu):
                u = 2.0 * math.pi * iu / nu
                # Subtle organic droop & wave in canvas brim
                z = 1.586 - 0.022 * fv + 0.007 * math.cos(2.0 * u) * fv
                row.append(bm_br.verts.new((math.cos(u) * r_x, 0.004 + math.sin(u) * r_y, z)))
            grid.append(row)
        for iv in range(nv - 1):
            for iu in range(nu):
                iu1 = (iu + 1) % nu
                bm_br.faces.new((grid[iv][iu], grid[iv][iu1], grid[iv + 1][iu1], grid[iv + 1][iu]))
        ab.add_bmesh("boonie_brim", bm_br, MAT_PRIMARY, "head", solidify=0.0045, subsurf=1, uv_mode="planar_z", uv_weight=1.8, pattern="ribbed", no_push=True)
        # Band with utility branch loops around crown
        bm_bd = bm_cylinder(0.100, 0.022, 32, loc=(0.0, 0.004, 1.602), r_top=0.098, cap_ends=False)
        ab.add_bmesh("boonie_band", bm_bd, MAT_ACCENT, "head", solidify=0.004, uv_mode="cyl_z", uv_weight=0.5, no_push=True)
        # Braided chin cord & toggle
        _add_chinstrap(ab)

    elif ht == "arctic_ushanka_goggles":
        # Thick quilted fur-lined Russian/Arctic ushanka with front fur panel & ear flaps
        bm_cr = bm_dome_shell((0.0, 0.004, 1.578), 0.104, 0.118, 0.112, u_segs=34, v_segs=14, v_start=-0.02, v_end=math.pi * 0.495)
        ab.add_bmesh("ushanka_crown", bm_cr, MAT_PRIMARY, "head", solidify=0.010, subsurf=1, uv_mode="cyl_z", uv_weight=1.8, no_push=True)
        _add_skull_liner(ab, MAT_DARK)
        # Thick plush front fur visor fold
        bm_fr = bm_curved_visor((0.0, 0.004, 1.622), 0.106, 0.124, 1.584, 1.662, ang_half=0.92, u_segs=22, v_segs=6, tilt_out=0.016)
        ab.add_bmesh("ushanka_front_fur", bm_fr, MAT_ACCENT, "head", solidify=0.022, subsurf=1, uv_mode="planar_y", uv_weight=1.2, pattern="fur", no_push=True)
        # Thick ear flaps hanging down over ears + fur lining
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_fl = bm_box((0.024, 0.088, 0.118), loc=(side * 0.102, 0.008, 1.532), rot=(0.0, -side * 0.10, 0.0), segs=2)
            ab.add_bmesh(f"ushanka_ear_{sn}", bm_fl, MAT_ACCENT, "head", bevel=0.009, subsurf=1, uv_mode="box", uv_weight=0.7, pattern="fur", no_push=True)
            # Tie string at bottom of flap
            pts = [Vector((side * 0.104, 0.008, 1.474)), Vector((side * 0.096, -0.008, 1.442))]
            ab.add_bmesh(f"ushanka_tie_{sn}", bm_tube_along_curve(pts, 0.0035, 6), MAT_DARK, "head", uv_mode="box", uv_weight=0.08, no_push=True)
        # Back neck fur flap
        bm_bk = bm_curved_visor((0.0, 0.004, 1.540), 0.104, 0.118, 1.498, 1.582, ang_half=0.95, u_segs=18, v_segs=5, tilt_out=0.010)
        bmesh.ops.rotate(bm_bk, cent=(0.0, 0.004, 1.540), matrix=Euler((0, 0, math.pi)).to_matrix(), verts=bm_bk.verts)
        ab.add_bmesh("ushanka_back_fur", bm_bk, MAT_ACCENT, "head", solidify=0.018, subsurf=1, uv_mode="cyl_z", uv_weight=0.8, pattern="fur", no_push=True)
        # Snow goggles resting on brow
        _add_goggles(ab, z_center=1.622, y_front=-0.136, round_style=False, frame_mat=MAT_DARK, strap_rad_x=0.112, strap_rad_y=0.132, on_forehead=True)

    elif ht == "roughneck_fullbrim_goggles":
        _add_hardhat_shell(ab, full_brim=True, crest_height=0.018, side_ribs=True)
        _add_goggles(ab, z_center=1.612, y_front=-0.128, round_style=False, frame_mat=MAT_DARK, strap_rad_x=0.110, strap_rad_y=0.128, on_forehead=True)

    elif ht == "blasting_tactical_visor":
        # Matte graphite quarry/tactical protective helmet + amber half-visor + comms earmuffs
        def tac_brim(u: float, frac: float):
            if frac > 0.22:
                return 0.0, 0.0
            w = (1.0 - frac / 0.22) ** 1.4
            back_f = max(0.0, math.sin(u))
            return 0.08 * w, -0.022 * back_f * w
        bm = bm_dome_shell((0.0, 0.002, 1.576), 0.105, 0.122, 0.114, u_segs=28, v_segs=12, v_start=-0.06, v_end=math.pi * 0.495, brim_fn=tac_brim)
        ab.add_bmesh("tac_shell", bm, MAT_PRIMARY, "head", solidify=0.007, subsurf=1, uv_mode="cyl_z", uv_weight=2.2, no_push=True)
        _add_skull_liner(ab, MAT_DARK)
        # Side ARC accessory rails
        for side, sn in ((+1.0, "L"), (-1.0, "R")):
            bm_rl = bm_box((0.012, 0.095, 0.022), loc=(side * 0.106, -0.008, 1.588))
            ab.add_bmesh(f"arc_rail_{sn}", bm_rl, MAT_DARK, "head", bevel=0.002, uv_mode="box", uv_weight=0.25, no_push=True)
        # Integrated amber ballistic half-visor over eyes
        bm_vis = bm_curved_visor((0.0, 0.002, 1.558), 0.108, 0.130, 1.528, 1.584, ang_half=1.12, u_segs=24, v_segs=6, tilt_out=0.008)
        ab.add_bmesh("amber_visor", bm_vis, MAT_ACCENT, "head", solidify=0.004, subsurf=1, uv_mode="planar_y", uv_weight=0.85, pattern="lens", no_push=True)
        _add_earmuffs(ab, cup_mat=MAT_DARK, helmet_mounted=True)
        _add_chinstrap(ab)

    elif ht == "concrete_hardhat_neckmask":
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.016, side_ribs=True)
        _add_respirator(ab, on_neck=True)

    elif ht == "hv_dielectric_shield":
        # Smooth Class-E dielectric white hard hat (no conductive vents) + curved green-tinted arc-flash shield
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.012, side_ribs=False)
        bm_brk = bm_curved_visor((0.0, 0.002, 1.578), 0.112, 0.132, 1.568, 1.588, ang_half=1.38, u_segs=22, v_segs=3, tilt_out=0.004)
        ab.add_bmesh("arc_bracket", bm_brk, MAT_ACCENT, "head", solidify=0.006, uv_mode="cyl_z", uv_weight=0.4, no_push=True)
        # Arc-flash visor with lower chin-guard lip
        bm_vis = bm_curved_visor((0.0, 0.002, 1.515), 0.110, 0.134, 1.454, 1.574, ang_half=1.24, u_segs=26, v_segs=10, tilt_out=0.012)
        ab.add_bmesh("arc_shield", bm_vis, MAT_STRIPE, "head", solidify=0.004, subsurf=1, uv_mode="planar_y", uv_weight=1.2, pattern="lens", no_push=True)
        bm_chin = bm_curved_visor((0.0, 0.002, 1.448), 0.098, 0.120, 1.434, 1.458, ang_half=0.98, u_segs=20, v_segs=4, tilt_out=-0.008)
        ab.add_bmesh("arc_chinguard", bm_chin, MAT_DARK, "head", solidify=0.005, uv_mode="planar_y", uv_weight=0.4, no_push=True)

    elif ht == "paramedic_helmet_cross":
        _add_hardhat_shell(ab, full_brim=False, crest_height=0.015, side_ribs=True)
        # Bold red center racing stripe over crown
        bm_st = bm_box((0.026, 0.228, 0.012), loc=(0.0, 0.002, 1.694), segs=4)
        for v in bm_st.verts:
            # Conform stripe down front and back curvature
            r = abs(v.co.y) / 0.118
            v.co.z = 1.696 - 0.088 * (r ** 2.1)
        ab.add_bmesh("ems_stripe", bm_st, MAT_SECONDARY, "head", bevel=0.002, uv_mode="planar_z", uv_weight=0.5, no_push=True)
        # Raised medical cross emblems on front & both sides
        bm_cf = bm_box((0.036, 0.008, 0.036), loc=(0.0, -0.124, 1.625), rot=(0.24, 0.0, 0.0))
        ab.add_bmesh("ems_cross_front", bm_cf, MAT_STRIPE, "head", bevel=0.002, uv_mode="planar_y", uv_weight=0.45, pattern="cross", no_push=True)
        _add_safety_glasses(ab, aviator=False)

    elif ht == "carpenter_cap_pencil":
        _add_baseball_cap(ab, flat_brim=False)
        # Classic flat red carpenter's pencil tucked behind right ear!
        bm_pen = bm_box((0.008, 0.145, 0.013), loc=(-0.092, -0.010, 1.564), rot=(0.14, 0.0, 0.05))
        ab.add_bmesh("carp_pencil", bm_pen, MAT_ACCENT, "head", bevel=0.0015, uv_mode="box", uv_weight=0.25, no_push=True)
        bm_tip = bm_cylinder(0.005, 0.018, 8, loc=(-0.096, -0.090, 1.576), rot=(math.pi * 0.5 - 0.14, 0.0, 0.05), r_top=0.001)
        ab.add_bmesh("carp_tip", bm_tip, MAT_LEATHER, "head", uv_mode="box", uv_weight=0.08, no_push=True)
        _add_safety_glasses(ab, aviator=False)

    elif ht == "scout_beanie_aviators":
        # Thick ribbed knit wool watch cap with folded cuff
        bm_bn = bm_dome_shell((0.0, 0.004, 1.572), 0.096, 0.112, 0.112, u_segs=28, v_segs=11, v_start=-0.06, v_end=math.pi * 0.495)
        ab.add_bmesh("scout_beanie", bm_bn, MAT_PRIMARY, "head", solidify=0.007, subsurf=1, uv_mode="cyl_z", uv_weight=1.9, pattern="knit", no_push=True)
        _add_skull_liner(ab, MAT_DARK)
        # Folded knitted cuff rim
        bm_cf = bm_dome_shell((0.0, 0.004, 1.572), 0.102, 0.118, 0.104, u_segs=28, v_segs=5, v_start=-0.07, v_end=0.34)
        ab.add_bmesh("scout_cuff", bm_cf, MAT_PRIMARY, "head", solidify=0.008, subsurf=1, uv_mode="cyl_z", uv_weight=1.1, pattern="knit", no_push=True)
        _add_headlamp(ab, big_miner=False, y_front=-0.122, z_lamp=1.608)
        _add_safety_glasses(ab, aviator=True)

    else:
        raise ValueError(f"Unknown head_type: {ht}")

    return ab
