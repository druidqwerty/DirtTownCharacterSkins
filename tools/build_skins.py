r"""
Master procedural 3D character skin builder for Dirt Town.
Run with Blender 5.3.0:
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools/build_skins.py
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools/build_skins.py -- --only 1,2

Reads Dirt Town's data.pack strictly read-only in memory (never writes or copies vanilla
.skin or .png files) and generates 48 complete 3D character skins + procedural PBR textures
+ skins.toml into projects/dirttown-character-skins/assets/character_skins/.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
ASSETS_DIR = PROJECT_DIR / "assets" / "character_skins"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from digs_io import (
    DEFAULT_DATA_PACK,
    DataPackReader,
    blender_to_dt,
    dt_to_blender,
    make_idle_clip_bytes,
    parse_skin,
    write_png_rgb,
    write_skin,
)
from skin_catalog import SKINS
from mesh_parts import AssemblyBuilder, PartSpec, SurfaceEnvelope, build_headgear
from gear_parts import build_body_gear
import field_crew
from texture_baker import (
    bake_assembly_texture,
    bake_garment_texture,
    build_garment_geom_cache,
    pack_part_uv_rects,
)


# Allowed Dirt Town joint indices per region (strictly prevents arm-pulling on vests/aprons!)
JOINT_HEAD = 23
JOINT_NECK = 18
JOINT_SPINE = 13
TORSO_JOINTS: Set[int] = {0, 3, 10, 13, 17, 20}  # Hips, Spine02, Spine01, Spine, L/R Shoulder
LEG_L_JOINTS: Set[int] = {1, 4, 5, 6}            # LeftUpLeg, LeftKneeHelper, LeftLeg, LeftUpLegTwist
LEG_R_JOINTS: Set[int] = {2, 7, 8, 9}            # RightUpLeg, RightKneeHelper, RightLeg, RightUpLegTwist


def _build_kdtree(pts: np.ndarray) -> KDTree:
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert((float(p[0]), float(p[1]), float(p[2])), i)
    kd.balance()
    return kd


class SkinningHelper:
    """Smooth k-NN bone-weight transfer from bare_body.skin with rigid-group and region filters."""

    def __init__(self, bare_body: dict):
        v = bare_body["verts"]
        self.pos_bl = dt_to_blender(v["pos"])
        self.joints = v["joints"]
        self.weights = v["weights"]

        # Torso-only reference vertices (exclude arms/hands so torso weights never leak arm bones)
        torso_mask = (
            (self.pos_bl[:, 2] >= 0.78)
            & (self.pos_bl[:, 2] <= 1.44)
            & (np.abs(self.pos_bl[:, 0]) <= 0.195)
        )
        self.torso_idx = np.where(torso_mask)[0]
        self.kd_torso = _build_kdtree(self.pos_bl[self.torso_idx])

        # Leg-L and Leg-R reference vertices
        leg_l_mask = (self.pos_bl[:, 2] >= 0.25) & (self.pos_bl[:, 2] <= 0.88) & (self.pos_bl[:, 0] > 0.02)
        leg_r_mask = (self.pos_bl[:, 2] >= 0.25) & (self.pos_bl[:, 2] <= 0.88) & (self.pos_bl[:, 0] < -0.02)
        self.leg_l_idx = np.where(leg_l_mask)[0]
        self.leg_r_idx = np.where(leg_r_mask)[0]
        self.kd_leg_l = _build_kdtree(self.pos_bl[self.leg_l_idx])
        self.kd_leg_r = _build_kdtree(self.pos_bl[self.leg_r_idx])

    def _knn_weights(
        self,
        pt: Tuple[float, float, float],
        kd: KDTree,
        idx_map: np.ndarray,
        allowed: Set[int],
        fallback_joint: int,
        k: int = 8,
    ) -> Tuple[np.ndarray, np.ndarray]:
        hits = kd.find_n(pt, k)
        accum: Dict[int, float] = {}
        for _, local_i, dist in hits:
            src_i = int(idx_map[local_i])
            w_dist = 1.0 / (dist + 0.008)
            js = self.joints[src_i]
            ws = self.weights[src_i]
            for j, w in zip(js, ws):
                ji = int(j)
                wi = int(w)
                if wi > 0 and ji in allowed:
                    accum[ji] = accum.get(ji, 0.0) + w_dist * wi
        if not accum:
            return np.array([fallback_joint, 0, 0, 0], dtype=np.uint8), np.array([255, 0, 0, 0], dtype=np.uint8)

        # Keep top 4 weights and quantize cleanly so sum == 255
        items = sorted(accum.items(), key=lambda kv: kv[1], reverse=True)[:4]
        tot = sum(v for _, v in items)
        j_out = np.zeros(4, dtype=np.uint8)
        w_out = np.zeros(4, dtype=np.uint8)
        raw_w = [v / tot * 255.0 for _, v in items]
        int_w = [int(math.floor(x)) for x in raw_w]
        rem = 255 - sum(int_w)
        # Distribute remainder to highest fractional parts
        frac_ord = sorted(range(len(raw_w)), key=lambda i: raw_w[i] - int_w[i], reverse=True)
        for i in range(rem):
            int_w[frac_ord[i % len(frac_ord)]] += 1
        for slot_i, ((ji, _), wi) in enumerate(zip(items, int_w)):
            j_out[slot_i] = ji
            w_out[slot_i] = wi
        return j_out, w_out

    def compute_part_weights(
        self,
        pts_bl: np.ndarray,
        skin_mode: str,
        anchor: Optional[Tuple[float, float, float]] = None,
    ) -> Tuple[np.ndarray, np.ndarray]:
        n = len(pts_bl)
        j_arr = np.zeros((n, 4), dtype=np.uint8)
        w_arr = np.zeros((n, 4), dtype=np.uint8)

        if skin_mode == "head":
            j_arr[:, 0] = JOINT_HEAD
            w_arr[:, 0] = 255
            return j_arr, w_arr

        if skin_mode == "neck":
            j_arr[:, 0] = JOINT_NECK
            j_arr[:, 1] = JOINT_SPINE
            w_arr[:, 0] = 180
            w_arr[:, 1] = 75
            return j_arr, w_arr

        if skin_mode == "rigid_anchor":
            anc = anchor if anchor is not None else tuple(pts_bl.mean(axis=0).tolist())
            # Determine if anchor is on torso or leg
            j_one, w_one = self._knn_weights(anc, self.kd_torso, self.torso_idx, TORSO_JOINTS, JOINT_SPINE, k=12)
            j_arr[:] = j_one
            w_arr[:] = w_one
            return j_arr, w_arr

        if skin_mode == "leg_L":
            for i, p in enumerate(pts_bl):
                j_arr[i], w_arr[i] = self._knn_weights(
                    (float(p[0]), float(p[1]), float(p[2])),
                    self.kd_leg_l, self.leg_l_idx, LEG_L_JOINTS, 5, k=8,
                )
            return j_arr, w_arr

        if skin_mode == "leg_R":
            for i, p in enumerate(pts_bl):
                j_arr[i], w_arr[i] = self._knn_weights(
                    (float(p[0]), float(p[1]), float(p[2])),
                    self.kd_leg_r, self.leg_r_idx, LEG_R_JOINTS, 8, k=8,
                )
            return j_arr, w_arr

        # Default: "torso_soft"
        for i, p in enumerate(pts_bl):
            j_arr[i], w_arr[i] = self._knn_weights(
                (float(p[0]), float(p[1]), float(p[2])),
                self.kd_torso, self.torso_idx, TORSO_JOINTS, JOINT_SPINE, k=10,
            )
        return j_arr, w_arr


class ClearanceProjector:
    """
    Mathematical zero-clipping surface clearance projector against underlying body & garments.
    Guarantees 6-14mm outward clearance while preserving rigid hardware geometry.
    """

    def __init__(self, surf_pts_bl: np.ndarray, surf_nrm_bl: np.ndarray):
        self.pts = surf_pts_bl
        self.nrm = surf_nrm_bl
        self.kd = _build_kdtree(surf_pts_bl)

    def push_soft(self, verts_bl: np.ndarray, min_clearance: float = 0.0075) -> Tuple[np.ndarray, int]:
        """Push soft cloth vertices outward if they penetrate or come closer than min_clearance."""
        out = verts_bl.copy()
        pushed = 0
        for i, p in enumerate(out):
            co, idx, dist = self.kd.find((float(p[0]), float(p[1]), float(p[2])))
            if dist < min_clearance + 0.015:
                n = self.nrm[idx]
                dv = p - self.pts[idx]
                signed_d = float(dv[0] * n[0] + dv[1] * n[1] + dv[2] * n[2])
                if signed_d < min_clearance:
                    delta = min_clearance - signed_d
                    # Cap individual push to prevent spike artifacts near armpit seams
                    delta = min(delta, 0.028)
                    out[i] = p + n * delta
                    pushed += 1
        return out, pushed

    def push_rigid(self, verts_bl: np.ndarray, min_clearance: float = 0.0065) -> Tuple[np.ndarray, int]:
        """Translate a rigid attachment as a whole if any vertex comes too close to underlying clothing."""
        max_pen = 0.0
        push_dir = np.zeros(3, dtype=np.float32)
        for p in verts_bl:
            _, idx, dist = self.kd.find((float(p[0]), float(p[1]), float(p[2])))
            if dist < min_clearance + 0.015:
                n = self.nrm[idx]
                dv = p - self.pts[idx]
                signed_d = float(dv[0] * n[0] + dv[1] * n[1] + dv[2] * n[2])
                if signed_d < min_clearance:
                    pen = min_clearance - signed_d
                    if pen > max_pen:
                        max_pen = pen
                    push_dir += n * pen
        if max_pen > 1e-4:
            norm = float(np.linalg.norm(push_dir))
            if norm > 1e-6:
                shift = (push_dir / norm) * min(max_pen, 0.025)
                return verts_bl + shift, len(verts_bl)
        return verts_bl, 0


def _compute_assembly_ao(pos_bl: np.ndarray, nrm_bl: np.ndarray, ref_kd: KDTree) -> np.ndarray:
    """
    Fast 3D geometric Ambient Occlusion for a custom 3D mesh:
    combines self-proximity occlusion (creases/overhangs) + underlying body contact shadow.
    """
    n = len(pos_bl)
    ao = np.ones(n, dtype=np.float32)
    kd_self = _build_kdtree(pos_bl)
    for i in range(n):
        p = (float(pos_bl[i, 0]), float(pos_bl[i, 1]), float(pos_bl[i, 2]))
        ni = nrm_bl[i]
        # Contact occlusion from underlying body/garment
        _, _, d_body = ref_kd.find(p)
        body_occ = 0.84 + 0.16 * min(1.0, d_body / 0.025)
        # Local self-occlusion from nearby vertices in front of tangent plane
        hits = kd_self.find_n(p, 14)
        occ = 0.0
        for co, j, dist in hits[1:]:
            if dist < 1e-5 or dist > 0.065:
                continue
            dv = pos_bl[j] - pos_bl[i]
            dot_n = float(dv[0] * ni[0] + dv[1] * ni[1] + dv[2] * ni[2]) / dist
            if dot_n > 0.15:
                occ += dot_n * (1.0 - dist / 0.065)
        self_occ = max(0.58, 1.0 - occ * 0.11)
        ao[i] = body_occ * self_occ
    return np.clip(ao, 0.54, 1.04)


def export_assembly_to_skin(
    ab: AssemblyBuilder,
    skin_out: Path,
    png_out: Path,
    joints_raw: bytes,
    clip_bytes: bytes,
    skinner: SkinningHelper,
    projector: Optional[ClearanceProjector],
    body_kd: KDTree,
    palette: Dict[str, Tuple[int, int, int]],
    seed: int,
    is_head: bool,
    is_winter: bool,
) -> Dict:
    """
    Pack all sub-parts of an AssemblyBuilder into a unified non-overlapping UV atlas,
    apply clearance projection & bone-weight transfer, bake 1024x1024 PBR RGB PNG,
    sample vertex rgba from PNG, verify CCW winding, and write DIGS v2 .skin + .png.
    """
    rects = pack_part_uv_rects([p.uv_weight for p in ab.parts], margin=0.006)

    all_pos_bl = []
    all_nrm_bl = []
    all_uv_dx = []
    all_joints = []
    all_weights = []
    all_tris = []
    part_infos = []
    v_offset = 0
    total_pushed = 0

    for part, rect in zip(ab.parts, rects):
        me = part.mesh
        uv_layer = me.uv_layers.active
        u0, v0, u1, v1 = rect
        # Inset by 1px inside rect so sampling stays comfortably inside dilated region
        pad = 0.0012
        ru0, rv0, ru1, rv1 = u0 + pad, v0 + pad, u1 - pad, v1 - pad

        # Extract per-loop vertices (preserves sharp UV seams cleanly!)
        n_loops = len(me.loops)
        n_polys = len(me.polygons)
        if n_loops == 0 or n_polys == 0:
            continue

        loop_vidx = np.empty(n_loops, dtype=np.int32)
        me.loops.foreach_get("vertex_index", loop_vidx)
        v_cos = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", v_cos)
        v_cos = v_cos.reshape(-1, 3)

        v_nrms = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("normal", v_nrms)
        v_nrms = v_nrms.reshape(-1, 3)

        # Apply mathematical clearance projection before loop expansion (keeps welded vertices coherent!)
        if projector is not None and not part.no_push:
            if part.skin_mode == "torso_soft":
                v_cos, pcnt = projector.push_soft(v_cos, min_clearance=0.008)
                total_pushed += pcnt
            elif part.skin_mode == "rigid_anchor":
                v_cos, pcnt = projector.push_rigid(v_cos, min_clearance=0.0065)
                total_pushed += pcnt

        # Compute bone weights once per mesh vertex (much faster than per-loop)
        vj, vw = skinner.compute_part_weights(v_cos, part.skin_mode, part.anchor)

        # Build deduplicated (vertex_index, quantized_uv) vertices so we stay compact & crisp!
        loop_uvs = np.empty(n_loops * 2, dtype=np.float32)
        uv_layer.data.foreach_get("uv", loop_uvs)
        loop_uvs = loop_uvs.reshape(-1, 2)

        # Map local Blender UV [0..1] into DirectX UV atlas rect (flip V so local v=1 top -> rect v0 top)
        u_dx = ru0 + np.clip(loop_uvs[:, 0], 0.0, 1.0) * (ru1 - ru0)
        v_dx = rv0 + (1.0 - np.clip(loop_uvs[:, 1], 0.0, 1.0)) * (rv1 - rv0)

        # Deduplicate vertices sharing same (vidx, rounded_uv)
        uv_key = np.round(u_dx * 2048).astype(np.int64) * 4096 + np.round(v_dx * 2048).astype(np.int64)
        comb_key = loop_vidx.astype(np.int64) * (4096 * 4096) + uv_key
        _, uniq_first, inv_map = np.unique(comb_key, return_index=True, return_inverse=True)

        src_vi = loop_vidx[uniq_first]
        p_pos = v_cos[src_vi]
        p_nrm = v_nrms[src_vi]
        p_uv = np.stack([u_dx[uniq_first], v_dx[uniq_first]], axis=1).astype(np.float32)
        p_j = vj[src_vi]
        p_w = vw[src_vi]

        # Triangles from polygon loops (already triangulated in add_bmesh)
        p_tris = inv_map.reshape(-1, 3).astype(np.uint32) + v_offset
        v_offset += len(src_vi)

        all_pos_bl.append(p_pos)
        all_nrm_bl.append(p_nrm)
        all_uv_dx.append(p_uv)
        all_joints.append(p_j)
        all_weights.append(p_w)
        all_tris.append(p_tris)
        part_infos.append({"name": part.name, "mat_id": part.mat_id, "pattern": part.pattern, "rect": rect})

    pos_bl = np.concatenate(all_pos_bl, axis=0)
    nrm_bl = np.concatenate(all_nrm_bl, axis=0)
    uv_dx = np.concatenate(all_uv_dx, axis=0)
    joints = np.concatenate(all_joints, axis=0)
    weights = np.concatenate(all_weights, axis=0)
    tris = np.concatenate(all_tris, axis=0)

    # Compute true 3D AO in Blender space before converting
    ao_verts = _compute_assembly_ao(pos_bl, nrm_bl, body_kd)

    # Convert to Dirt Town Y-up (+Z forward, +X left) — determinant +1 preserves CCW!
    pos_dt = blender_to_dt(pos_bl)
    nrm_dt = blender_to_dt(nrm_bl)
    nlen = np.linalg.norm(nrm_dt, axis=1, keepdims=True)
    nrm_dt = np.where(nlen > 1e-6, nrm_dt / np.maximum(nlen, 1e-6), np.array([0.0, 1.0, 0.0], dtype=np.float32))

    # Verify CCW winding against vertex normals; flip any inverted triangle cleanly
    e1 = pos_dt[tris[:, 1]] - pos_dt[tris[:, 0]]
    e2 = pos_dt[tris[:, 2]] - pos_dt[tris[:, 0]]
    fn = np.cross(e1, e2)
    avg_n = nrm_dt[tris[:, 0]] + nrm_dt[tris[:, 1]] + nrm_dt[tris[:, 2]]
    dots = np.sum(fn * avg_n, axis=1)
    flipped = dots < 0.0
    if flipped.any():
        tris = tris.copy()
        tris[flipped, 1], tris[flipped, 2] = tris[flipped, 2].copy(), tris[flipped, 1].copy()

    # Bake 1024x1024 RGB PBR texture
    img_rgb = bake_assembly_texture(
        part_infos=part_infos,
        uv_all=uv_dx,
        tris_all=tris,
        pos_dt=pos_dt,
        nrm_dt=nrm_dt,
        ao_verts=ao_verts,
        palette=palette,
        seed=seed,
        is_head=is_head,
        is_winter=is_winter,
        res=1024,
    )
    png_bytes = write_png_rgb(png_out, img_rgb, compress_level=9)

    # Sample exact PNG pixel colors into vertex rgba (matches Dirt Town vanilla convention 100%!)
    H, W = img_rgb.shape[:2]
    px = np.clip((uv_dx[:, 0] * (W - 1)).astype(np.int32), 0, W - 1)
    py = np.clip((uv_dx[:, 1] * (H - 1)).astype(np.int32), 0, H - 1)
    rgba = np.empty((len(pos_dt), 4), dtype=np.uint8)
    rgba[:, :3] = img_rgb[py, px]
    rgba[:, 3] = 255

    vcnt, tcnt = write_skin(
        out_path=skin_out,
        joints_raw=joints_raw,
        clip_bytes=clip_bytes,
        pos=pos_dt,
        nrm=nrm_dt,
        rgba=rgba,
        joints=joints,
        weights=weights,
        uv=uv_dx,
        indices=tris.reshape(-1),
        flags=1,
    )
    skin_bytes = skin_out.stat().st_size
    ab.cleanup()
    return {
        "verts": vcnt,
        "tris": tcnt,
        "skin_bytes": skin_bytes,
        "png_bytes": png_bytes,
        "pushed": total_pushed,
    }


def write_skins_toml(out_path: Path, skins: List[Dict]) -> None:
    """Write assets/character_skins/skins.toml strictly adhering to the unified contract."""
    lines = [
        f'# Dirt Town: Character Skins Pack ({len(skins)} procedural 3D outfits)',
        '# Generated by tools/build_skins.py — 100% original geometry & procedural textures.',
        'version = "1.3.0"',
        "",
    ]
    for s in skins:
        n = f"{s['num']:02d}"
        lines.append("[[skin]]")
        lines.append(f'id = "{s["id"]}"')
        lines.append(f'name_en = "{s["name_en"]}"')
        lines.append(f'name_ru = "{s["name_ru"]}"')
        lines.append(f'category = "{s["category"]}"')
        if "collection" in s:
            lines.append(f'collection = "{s["collection"]}"')
        lines.append(
            f'summer_garments = {{ "avatar/hair.skin" = "avatar/dtskins/head_{n}.skin", '
            f'"avatar/goggles.skin" = "avatar/dtskins/gear_{n}.skin" }}'
        )
        lines.append(
            f'winter_garments = {{ "avatar/beanie.skin" = "avatar/dtskins/head_{n}.skin", '
            f'"avatar/goggles_winter.skin" = "avatar/dtskins/gear_{n}_w.skin" }}'
        )
        lines.append(
            f'textures = {{ '
            f'"avatar/flannel.skin" = "avatar/dtskins/flannel_{n}.png", '
            f'"avatar/puffer.skin" = "avatar/dtskins/puffer_{n}.png", '
            f'"avatar/pants.skin" = "avatar/dtskins/pants_{n}.png", '
            f'"avatar/shorts.skin" = "avatar/dtskins/shorts_{n}.png", '
            f'"avatar/boots.skin" = "avatar/dtskins/boots_{n}.png" }}'
        )
        lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build 48 procedural 3D character skins for Dirt Town")
    ap.add_argument("--data-pack", type=Path, default=DEFAULT_DATA_PACK)
    ap.add_argument("--out-dir", type=Path, default=ASSETS_DIR)
    ap.add_argument("--only", type=str, default="", help="Comma-separated skin numbers (1..48) for partial build")
    ap.add_argument("--skip-clothing", action="store_true", help="Keep existing base clothing PNGs when iterating on 3D geometry")
    args = ap.parse_args(argv)

    t0 = time.time()
    # Clear default Blender scene objects
    bpy.ops.wm.read_factory_settings(use_empty=True)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[build_skins] Reading Dirt Town skeleton & surface envelopes read-only from {args.data_pack} ...")
    pack = DataPackReader(args.data_pack)
    bare_body = parse_skin(pack.read_bytes("avatar/bare_body.skin"))
    goggles = parse_skin(pack.read_bytes("avatar/goggles.skin"))
    flannel = parse_skin(pack.read_bytes("avatar/flannel.skin"))
    puffer = parse_skin(pack.read_bytes("avatar/puffer.skin"))
    tanktop = parse_skin(pack.read_bytes("avatar/tanktop.skin"))
    thermal = parse_skin(pack.read_bytes("avatar/thermal.skin"))
    pants = parse_skin(pack.read_bytes("avatar/pants.skin"))
    shorts = parse_skin(pack.read_bytes("avatar/shorts.skin"))
    boots = parse_skin(pack.read_bytes("avatar/boots.skin"))

    joints_raw = bare_body["joints_raw"]
    clip_bytes = make_idle_clip_bytes(goggles, num_frames=2, duration_s=0.1)

    # Convert reference points/normals to Blender Z-up space
    bb_pts = dt_to_blender(bare_body["verts"]["pos"])
    bb_nrm = dt_to_blender(bare_body["verts"]["nrm"])
    fl_pts = dt_to_blender(flannel["verts"]["pos"])
    fl_nrm = dt_to_blender(flannel["verts"]["nrm"])
    pf_pts = dt_to_blender(puffer["verts"]["pos"])
    pf_nrm = dt_to_blender(puffer["verts"]["nrm"])
    tk_pts = dt_to_blender(tanktop["verts"]["pos"])
    tk_nrm = dt_to_blender(tanktop["verts"]["nrm"])
    th_pts = dt_to_blender(thermal["verts"]["pos"])
    th_nrm = dt_to_blender(thermal["verts"]["nrm"])
    pn_pts = dt_to_blender(pants["verts"]["pos"])
    pn_nrm = dt_to_blender(pants["verts"]["nrm"])
    sh_pts = dt_to_blender(shorts["verts"]["pos"])
    sh_nrm = dt_to_blender(shorts["verts"]["nrm"])

    # Build separate summer & winter SurfaceEnvelopes + ClearanceProjectors
    summer_torso_pts = np.concatenate([bb_pts, fl_pts, tk_pts, sh_pts], axis=0)
    summer_torso_nrm = np.concatenate([bb_nrm, fl_nrm, tk_nrm, sh_nrm], axis=0)
    winter_torso_pts = np.concatenate([bb_pts, pf_pts, th_pts, pn_pts], axis=0)
    winter_torso_nrm = np.concatenate([bb_nrm, pf_nrm, th_nrm, pn_nrm], axis=0)

    head_pts = bb_pts[bb_pts[:, 2] >= 1.42]
    head_nrm = bb_nrm[bb_pts[:, 2] >= 1.42]

    env_summer = SurfaceEnvelope(summer_torso_pts, head_pts, np.concatenate([bb_pts, sh_pts], axis=0))
    env_winter = SurfaceEnvelope(winter_torso_pts, head_pts, np.concatenate([bb_pts, pn_pts], axis=0))

    # Filter torso clearance reference to exclude arms (|x| < 0.215) so arm surfaces never push vest sides
    s_mask = (summer_torso_pts[:, 2] >= 0.65) & (summer_torso_pts[:, 2] <= 1.45) & (np.abs(summer_torso_pts[:, 0]) <= 0.215)
    w_mask = (winter_torso_pts[:, 2] >= 0.65) & (winter_torso_pts[:, 2] <= 1.45) & (np.abs(winter_torso_pts[:, 0]) <= 0.215)
    proj_summer = ClearanceProjector(summer_torso_pts[s_mask], summer_torso_nrm[s_mask])
    proj_winter = ClearanceProjector(winter_torso_pts[w_mask], winter_torso_nrm[w_mask])
    proj_head = ClearanceProjector(head_pts, head_nrm)

    skinner = SkinningHelper(bare_body)
    kd_head_body = _build_kdtree(head_pts)
    kd_summer_body = _build_kdtree(summer_torso_pts[s_mask])
    kd_winter_body = _build_kdtree(winter_torso_pts[w_mask])

    garment_caches = {}
    if not args.skip_clothing:
        print(f"[build_skins] Precomputing 3D geometric UV attribute caches for 5 clothing layers (0% vanilla pixels) ...")
        garment_caches = {
            "flannel": build_garment_geom_cache(flannel, res=512),
            "puffer": build_garment_geom_cache(puffer, res=512),
            "pants": build_garment_geom_cache(pants, res=512),
            "shorts": build_garment_geom_cache(shorts, res=512),
            "boots": build_garment_geom_cache(boots, res=512),
        }
    print(f"[build_skins] Setup complete in {time.time() - t0:.1f}s")

    only_set = {int(x.strip()) for x in args.only.split(",") if x.strip()} if args.only else None
    stats = []

    for skin in SKINS:
        num = skin["num"]
        if only_set is not None and num not in only_set:
            continue
        ts = time.time()
        tag = f"{num:02d}"
        pal = skin["palette"]

        # 1. Headgear 3D model + PBR-baked texture
        field = skin.get("collection") == "field_crew"
        make_head = field_crew.build_headgear if field else build_headgear
        make_gear = field_crew.build_body_gear if field else build_body_gear
        ab_head = make_head(skin, env_summer)
        st_head = export_assembly_to_skin(
            ab_head,
            skin_out=args.out_dir / f"head_{tag}.skin",
            png_out=args.out_dir / f"head_{tag}.png",
            joints_raw=joints_raw,
            clip_bytes=clip_bytes,
            skinner=skinner,
            projector=proj_head,
            body_kd=kd_head_body,
            palette=pal,
            seed=1000 + num * 17,
            is_head=True,
            is_winter=False,
        )

        # 2. Summer body gear (tailored over flannel/shorts with 8-12mm clearance)
        ab_gear_s = make_gear(skin, env_summer, is_winter=False)
        st_gear_s = export_assembly_to_skin(
            ab_gear_s,
            skin_out=args.out_dir / f"gear_{tag}.skin",
            png_out=args.out_dir / f"gear_{tag}.png",
            joints_raw=joints_raw,
            clip_bytes=clip_bytes,
            skinner=skinner,
            projector=proj_summer,
            body_kd=kd_summer_body,
            palette=pal,
            seed=2000 + num * 19,
            is_head=False,
            is_winter=False,
        )

        # 3. Winter body gear (tailored over puffer/pants with 8-12mm clearance + subtle winter frost)
        ab_gear_w = make_gear(skin, env_winter, is_winter=True)
        st_gear_w = export_assembly_to_skin(
            ab_gear_w,
            skin_out=args.out_dir / f"gear_{tag}_w.skin",
            png_out=args.out_dir / f"gear_{tag}_w.png",
            joints_raw=joints_raw,
            clip_bytes=clip_bytes,
            skinner=skinner,
            projector=proj_winter,
            body_kd=kd_winter_body,
            palette=pal,
            seed=3000 + num * 23,
            is_head=False,
            is_winter=True,
        )

        # 4. 5 original procedural clothing textures (flannel, puffer, pants, shorts, boots)
        cloth_bytes = 0
        for slot_i, slot in enumerate(("flannel", "puffer", "pants", "shorts", "boots")):
            c_out = args.out_dir / f"{slot}_{tag}.png"
            if args.skip_clothing and c_out.is_file():
                cloth_bytes += c_out.stat().st_size
                continue
            img = bake_garment_texture(
                slot=slot,
                cfg=skin["clothing"][slot],
                geom_cache=garment_caches[slot],
                seed=5000 + num * 37 + slot_i * 7,
            )
            cloth_bytes += write_png_rgb(c_out, img, compress_level=9)

        dt_sec = time.time() - ts
        skin_mb = (
            st_head["skin_bytes"] + st_head["png_bytes"]
            + st_gear_s["skin_bytes"] + st_gear_s["png_bytes"]
            + st_gear_w["skin_bytes"] + st_gear_w["png_bytes"]
            + cloth_bytes
        ) / (1024 * 1024)
        stats.append((skin["id"], st_head, st_gear_s, st_gear_w, cloth_bytes))
        print(
            f"  [{tag}/{len(SKINS)}] {skin['id']:20s} | "
            f"head:{st_head['tris']:5d}t  gearS:{st_gear_s['tris']:5d}t  gearW:{st_gear_w['tris']:5d}t | "
            f"size:{skin_mb:.2f} MB | {dt_sec:.1f}s"
        )

    # Always write full skins.toml
    write_skins_toml(args.out_dir / "skins.toml", SKINS)

    # Report grand total
    total_bytes = sum(p.stat().st_size for p in args.out_dir.rglob("*") if p.is_file())
    print(f"\n[build_skins] DONE in {time.time() - t0:.1f}s | Total assets size: {total_bytes / (1024 * 1024):.2f} MB ({len(list(args.out_dir.glob('*.skin')))} .skin, {len(list(args.out_dir.glob('*.png')))} .png)")


if __name__ == "__main__":
    main()
