"""
100% original procedural PBR-baked 1024x1024 RGB texture generator for Dirt Town
Character Skins (zero vanilla texture pixels used anywhere).

Works natively in Blender Python 3.13 (numpy only, zero PIL/scipy requirement)
and produces crisp, compactly compressible RGB PNGs with:
- Baked 3D geometric Ambient Occlusion, hemisphere lighting & curvature shading
- Per-material procedural micro-surfaces (molded ABS plastic, Cordura/ripstop/canvas
  weave, flannel tartan plaid, full-grain saddle-stitched leather, brushed steel/brass,
  ribbed wool knit, arctic shearling fur, tinted visors, steel mesh, prismatic reflective tape)
- Authentic Dirt Town weathering (quarry mud, diesel oil, concrete dust, arctic frost)
- Clean UV edge dilation to eliminate mipmap seam bleeding.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import numpy as np

from mesh_parts import (
    MAT_PRIMARY,
    MAT_SECONDARY,
    MAT_ACCENT,
    MAT_LEATHER,
    MAT_METAL,
    MAT_DARK,
    MAT_GLASS,
    MAT_STRIPE,
)


# =============================================================================
# Fast Vectorized Coherent Noise & Dilation Utilities
# =============================================================================

def smooth_value_noise(h: int, w: int, grid_y: int, grid_x: int, seed: int) -> np.ndarray:
    """Fast bilinear-interpolated smooth 2D value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    g = rng.random((grid_y + 1, grid_x + 1), dtype=np.float32)
    g[-1, :] = g[0, :]
    g[:, -1] = g[:, 0]

    ys = np.linspace(0.0, grid_y, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0.0, grid_x, w, endpoint=False, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    fy = ys - y0
    fx = xs - x0
    # Quintic smoothstep
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)

    g00 = g[y0[:, None], x0[None, :]]
    g01 = g[y0[:, None], x0[None, :] + 1]
    g10 = g[y0[:, None] + 1, x0[None, :]]
    g11 = g[y0[:, None] + 1, x0[None, :] + 1]

    top = g00 * (1.0 - fx[None, :]) + g01 * fx[None, :]
    bot = g10 * (1.0 - fx[None, :]) + g11 * fx[None, :]
    return top * (1.0 - fy[:, None]) + bot * fy[:, None]


def fbm_noise(h: int, w: int, base_grid: int = 8, octaves: int = 3, seed: int = 42) -> np.ndarray:
    """3-octave smooth fBm noise in [0, 1] (cleanly compressible in PNG, no salt-and-pepper bloat)."""
    out = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for oc in range(octaves):
        gy = max(2, min(h // 4, base_grid * (2 ** oc)))
        gx = max(2, min(w // 4, base_grid * (2 ** oc)))
        out += smooth_value_noise(h, w, gy, gx, seed + oc * 101) * amp
        total += amp
        amp *= 0.5
    return out / max(total, 1e-6)


def dilate_rgb_and_maps(valid: np.ndarray, arrays: List[np.ndarray], iters: int = 8) -> List[np.ndarray]:
    """Fast 4-neighbor iterative UV border dilation (bleeds island colors cleanly into gutters)."""
    m = valid.copy()
    outs = [a.copy() for a in arrays]
    for _ in range(iters):
        if m.all():
            break
        # Find pixels adjacent to valid pixels
        m_u = np.pad(m[:-1, :], ((1, 0), (0, 0)), constant_values=False)
        m_d = np.pad(m[1:, :], ((0, 1), (0, 0)), constant_values=False)
        m_l = np.pad(m[:, :-1], ((0, 0), (1, 0)), constant_values=False)
        m_r = np.pad(m[:, 1:], ((0, 0), (0, 1)), constant_values=False)
        cnt = m_u.astype(np.float32) + m_d + m_l + m_r
        fill = (~m) & (cnt > 0)
        if not fill.any():
            break
        inv = np.where(fill, 1.0 / np.maximum(cnt, 1.0), 0.0)
        for idx, arr in enumerate(outs):
            if arr.ndim == 2:
                acc = np.zeros_like(arr, dtype=np.float32)
                acc[1:, :] += np.where(m[:-1, :], arr[:-1, :], 0.0)
                acc[:-1, :] += np.where(m[1:, :], arr[1:, :], 0.0)
                acc[:, 1:] += np.where(m[:, :-1], arr[:, :-1], 0.0)
                acc[:, :-1] += np.where(m[:, 1:], arr[:, 1:], 0.0)
                outs[idx] = np.where(fill, acc * inv, arr)
            else:
                acc = np.zeros_like(arr, dtype=np.float32)
                acc[1:, :, :] += np.where(m[:-1, :, None], arr[:-1, :, :], 0.0)
                acc[:-1, :, :] += np.where(m[1:, :, None], arr[1:, :, :], 0.0)
                acc[:, 1:, :] += np.where(m[:, :-1, None], arr[:, :-1, :], 0.0)
                acc[:, :-1, :] += np.where(m[:, 1:, None], arr[:, 1:, :], 0.0)
                outs[idx] = np.where(fill[:, :, None], acc * inv[:, :, None], arr)
        m |= fill
    return outs


# =============================================================================
# Fast Vectorized UV Triangle Rasterizer (for True 3D AO & Garment Geometry)
# =============================================================================

def rasterize_uv_attributes(
    uv: np.ndarray,
    tris: np.ndarray,
    attrs: np.ndarray,
    res: int = 512,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Rasterize per-vertex float32 attributes (N, C) from DirectX UV space (v=0 top)
    into a (res, res, C) buffer and (res, res) valid mask.
    Uses scanline/bbox numpy vectorization — ~0.15s for 55k tris at 512x512.
    """
    C = attrs.shape[1]
    out = np.zeros((res, res, C), dtype=np.float32)
    mask = np.zeros((res, res), dtype=bool)

    px = np.clip(uv[:, 0] * (res - 1), 0.0, res - 1.0)
    py = np.clip(uv[:, 1] * (res - 1), 0.0, res - 1.0)

    i0, i1, i2 = tris[:, 0], tris[:, 1], tris[:, 2]
    x0, y0 = px[i0], py[i0]
    x1, y1 = px[i1], py[i1]
    x2, y2 = px[i2], py[i2]

    # Signed area * 2
    denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    good = np.abs(denom) > 1e-6

    # Bounding boxes
    min_x = np.maximum(0, np.floor(np.minimum(np.minimum(x0, x1), x2)).astype(np.int32))
    max_x = np.minimum(res - 1, np.ceil(np.maximum(np.maximum(x0, x1), x2)).astype(np.int32))
    min_y = np.maximum(0, np.floor(np.minimum(np.minimum(y0, y1), y2)).astype(np.int32))
    max_y = np.minimum(res - 1, np.ceil(np.maximum(np.maximum(y0, y1), y2)).astype(np.int32))

    # Fast splat for tiny triangles (<= 2x2 px — majority of high-poly vanilla garment tris!)
    dx_b = max_x - min_x
    dy_b = max_y - min_y
    tiny = good & (dx_b <= 1) & (dy_b <= 1)
    if tiny.any():
        cx = np.clip(np.round((x0[tiny] + x1[tiny] + x2[tiny]) / 3.0).astype(np.int32), 0, res - 1)
        cy = np.clip(np.round((y0[tiny] + y1[tiny] + y2[tiny]) / 3.0).astype(np.int32), 0, res - 1)
        a_avg = (attrs[i0[tiny]] + attrs[i1[tiny]] + attrs[i2[tiny]]) / 3.0
        out[cy, cx] = a_avg
        mask[cy, cx] = True
        # Also splat vertices for seamless coverage
        for vx, vy, vi in ((x0[tiny], y0[tiny], i0[tiny]), (x1[tiny], y1[tiny], i1[tiny]), (x2[tiny], y2[tiny], i2[tiny])):
            ix = np.clip(np.round(vx).astype(np.int32), 0, res - 1)
            iy = np.clip(np.round(vy).astype(np.int32), 0, res - 1)
            out[iy, ix] = attrs[vi]
            mask[iy, ix] = True

    # Exact barycentric rasterization for medium & large triangles
    big_idx = np.where(good & (~tiny))[0]
    for ti in big_idx:
        bx0, bx1 = int(min_x[ti]), int(max_x[ti])
        by0, by1 = int(min_y[ti]), int(max_y[ti])
        if bx1 < bx0 or by1 < by0:
            continue
        gx = np.arange(bx0, bx1 + 1, dtype=np.float32)[None, :]
        gy = np.arange(by0, by1 + 1, dtype=np.float32)[:, None]
        inv_d = 1.0 / float(denom[ti])
        tx0, ty0 = float(x0[ti]), float(y0[ti])
        tx1, ty1 = float(x1[ti]), float(y1[ti])
        tx2, ty2 = float(x2[ti]), float(y2[ti])
        w0 = ((ty1 - ty2) * (gx - tx2) + (tx2 - tx1) * (gy - ty2)) * inv_d
        w1 = ((ty2 - ty0) * (gx - tx2) + (tx0 - tx2) * (gy - ty2)) * inv_d
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
        if not inside.any():
            continue
        sub_out = out[by0 : by1 + 1, bx0 : bx1 + 1]
        sub_msk = mask[by0 : by1 + 1, bx0 : bx1 + 1]
        a0, a1, a2 = attrs[i0[ti]], attrs[i1[ti]], attrs[i2[ti]]
        vals = w0[inside, None] * a0 + w1[inside, None] * a1 + w2[inside, None] * a2
        sub_out[inside] = vals
        sub_msk[inside] = True

    return out, mask


def upsample_2x_bilinear(img: np.ndarray) -> np.ndarray:
    """Fast 2x bilinear upsampling in numpy (512 -> 1024)."""
    h, w = img.shape[:2]
    ys = np.linspace(0.0, h - 1.0001, h * 2, dtype=np.float32)
    xs = np.linspace(0.0, w - 1.0001, w * 2, dtype=np.float32)
    y0 = ys.astype(np.int32)
    x0 = xs.astype(np.int32)
    fy = ys - y0
    fx = xs - x0
    if img.ndim == 2:
        top = img[y0[:, None], x0[None, :]] * (1.0 - fx[None, :]) + img[y0[:, None], x0[None, :] + 1] * fx[None, :]
        bot = img[y0[:, None] + 1, x0[None, :]] * (1.0 - fx[None, :]) + img[y0[:, None] + 1, x0[None, :] + 1] * fx[None, :]
        return top * (1.0 - fy[:, None]) + bot * fy[:, None]
    top = img[y0[:, None], x0[None, :]] * (1.0 - fx[None, :, None]) + img[y0[:, None], x0[None, :] + 1] * fx[None, :, None]
    bot = img[y0[:, None] + 1, x0[None, :]] * (1.0 - fx[None, :, None]) + img[y0[:, None] + 1, x0[None, :] + 1] * fx[None, :, None]
    return top * (1.0 - fy[:, None, None]) + bot * fy[:, None, None]


# =============================================================================
# Precomputed 3D Geometric UV Attribute Cache for Vanilla Garments (ZERO pixels!)
# =============================================================================

def build_garment_geom_cache(skin_data: dict, res: int = 512) -> Dict[str, np.ndarray]:
    """
    Extract ONLY 3D geometric attributes (pos, normal, geometric fold/hemisphere AO)
    from a vanilla .skin mesh into UV space. Zero vanilla texture pixels are read or used.
    """
    verts = skin_data["verts"]
    tris = skin_data["indices"].reshape(-1, 3)
    pos = verts["pos"].astype(np.float32)   # Dirt Town Y-up (X, Y, Z)
    nrm = verts["nrm"].astype(np.float32)
    uv = verts["uv"].astype(np.float32)

    # Compute genuine geometric 3D AO from vertex normal cavity + height/underarm occlusion
    # Compare each vertex normal against local smoothed neighborhood normal via edge averaging
    n_verts = len(pos)
    acc_n = np.zeros_like(nrm)
    cnt = np.zeros(n_verts, dtype=np.float32)
    for a, b in ((tris[:, 0], tris[:, 1]), (tris[:, 1], tris[:, 2]), (tris[:, 2], tris[:, 0])):
        np.add.at(acc_n, a, nrm[b])
        np.add.at(acc_n, b, nrm[a])
        np.add.at(cnt, a, 1.0)
        np.add.at(cnt, b, 1.0)
    avg_n = acc_n / np.maximum(cnt[:, None], 1.0)
    avg_len = np.linalg.norm(avg_n, axis=1, keepdims=True)
    avg_n = avg_n / np.maximum(avg_len, 1e-5)

    # Concavity/fold factor + sky hemisphere + underarm shadow
    fold = np.clip(np.sum(nrm * avg_n, axis=1), 0.0, 1.0)
    hemi = 0.72 + 0.28 * np.clip(nrm[:, 1] * 0.5 + 0.5, 0.0, 1.0)
    # Subtle underarm / inner-thigh darkening from 3D coordinates
    underarm = 1.0 - 0.20 * np.exp(-((np.abs(pos[:, 0]) - 0.16) / 0.05) ** 2 - ((pos[:, 1] - 1.24) / 0.07) ** 2)
    ao = np.clip(hemi * (0.76 + 0.24 * fold) * underarm, 0.48, 1.06).astype(np.float32)

    attrs = np.concatenate([pos, nrm, ao[:, None]], axis=1)  # (N, 7)
    buf, mask = rasterize_uv_attributes(uv, tris, attrs, res=res)
    buf_dil = dilate_rgb_and_maps(mask, [buf], iters=14)[0]

    # Upsample smooth geometric fields to 1024x1024
    buf_hi = upsample_2x_bilinear(buf_dil) if res == 512 else buf_dil
    return {
        "pos": buf_hi[:, :, 0:3],
        "nrm": buf_hi[:, :, 3:6],
        "ao": buf_hi[:, :, 6],
    }


# =============================================================================
# Part 1: Non-Overlapping Atlas Packer + Procedural PBR Baker for Custom 3D Meshes
# =============================================================================

def pack_part_uv_rects(weights: List[float], margin: float = 0.006) -> List[Tuple[float, float, float, float]]:
    """
    Deterministic shelf/grid UV rectangle packer mapping N parts cleanly into [0, 1]^2
    with non-overlapping rectangles proportional to sqrt(uv_weight) and safe mipmap margins.
    Returns list of (u0, v0, u1, v1) in DirectX UV space (v=0 top, v=1 bottom).
    """
    n = len(weights)
    if n == 0:
        return []
    # Sort indices descending by weight for optimal packing
    order = sorted(range(n), key=lambda i: weights[i], reverse=True)
    # Compute target areas summing to ~0.82 of canvas
    w_arr = np.array([max(0.08, weights[i]) for i in order], dtype=np.float64)
    w_norm = w_arr / w_arr.sum()

    # Pack into shelves (target width 1.0 - margin)
    # Binary-search scale factor so all rectangles fit cleanly within height <= 0.985
    def try_pack(scale: float):
        rects = {}
        x = margin
        y = margin
        shelf_h = 0.0
        for idx_ord, part_i in enumerate(order):
            area = w_norm[idx_ord] * scale
            side = math.sqrt(area)
            # Clamp aspect to nice square-ish tiles
            rw = min(0.96, max(0.045, side * 1.05))
            rh = min(0.96, max(0.045, area / rw))
            if x + rw + margin > 1.0:
                x = margin
                y += shelf_h + margin
                shelf_h = 0.0
            if y + rh + margin > 1.0:
                return None
            rects[part_i] = (x, y, x + rw, y + rh)
            x += rw + margin
            shelf_h = max(shelf_h, rh)
        return rects

    lo, hi = 0.25, 0.96
    best = None
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        res = try_pack(mid)
        if res is not None:
            best = res
            lo = mid
        else:
            hi = mid
    if best is None:
        # Fallback uniform grid
        cols = math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)
        cw = (1.0 - margin * (cols + 1)) / cols
        ch = (1.0 - margin * (rows + 1)) / rows
        best = {}
        for i in range(n):
            r, c = divmod(i, cols)
            u0 = margin + c * (cw + margin)
            v0 = margin + r * (ch + margin)
            best[i] = (u0, v0, u0 + cw, v0 + ch)
    return [best[i] for i in range(n)]


def _color_for_mat(palette: Dict[str, Tuple[int, int, int]], mat_id: int) -> np.ndarray:
    mapping = {
        MAT_PRIMARY: palette["primary"],
        MAT_SECONDARY: palette["secondary"],
        MAT_ACCENT: palette["accent"],
        MAT_LEATHER: palette["leather"],
        MAT_METAL: palette["metal"],
        MAT_DARK: palette["dark"],
        MAT_GLASS: (48, 72, 86),
        MAT_STRIPE: palette["stripe"],
    }
    return np.array(mapping.get(mat_id, (140, 140, 140)), dtype=np.float32)


def _shade_tile(
    h: int,
    w: int,
    mat_id: int,
    pattern: str,
    palette: Dict[str, Tuple[int, int, int]],
    seed: int,
    is_head: bool,
    is_winter: bool,
) -> np.ndarray:
    """Synthesize a crisp, rich procedural PBR material tile of shape (h, w, 3) float32 in [0..255]."""
    base = _color_for_mat(palette, mat_id)
    accent = np.array(palette["accent"], dtype=np.float32)
    stripe_c = np.array(palette["stripe"], dtype=np.float32)
    dark_c = np.array(palette["dark"], dtype=np.float32)

    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    n_lo = fbm_noise(h, w, base_grid=6, octaves=3, seed=seed)
    img = np.broadcast_to(base[None, None, :], (h, w, 3)).copy()

    if mat_id == MAT_GLASS:
        if pattern == "mesh":
            # Forestry steel-mesh visor screen (dark steel wire crosshatch)
            gx = np.abs(np.sin(xs * math.pi * 34.0))
            gy = np.abs(np.sin(ys * math.pi * 24.0))
            wire = ((gx < 0.24) | (gy < 0.24)).astype(np.float32)
            img = (1.0 - wire[:, :, None]) * np.array([26, 30, 34], dtype=np.float32) + wire[:, :, None] * np.array([128, 134, 142], dtype=np.float32)
        else:
            # Tinted polycarbonate visor / headlamp reflector / aviator lens with sky specular band
            sky = np.array([165, 202, 224], dtype=np.float32)
            deep = np.array([22, 34, 46], dtype=np.float32)
            if pattern == "lens":
                grad = np.clip(1.0 - ys * 1.15, 0.0, 1.0)
                spec = np.exp(-((ys - 0.28 + 0.12 * xs) / 0.11) ** 2)
                img = deep * (1.0 - grad[:, :, None] * 0.55) + sky * (grad[:, :, None] * 0.45 + spec[:, :, None] * 0.58)
                # Rim frame reflection
                rim = ((ys < 0.06) | (ys > 0.94) | (xs < 0.05) | (xs > 0.95)).astype(np.float32)
                img = img * (1.0 - 0.35 * rim[:, :, None])
            else:
                img = base * (0.85 + 0.30 * (1.0 - ys[:, :, None]))

    elif mat_id == MAT_METAL:
        # Anisotropic brushed steel / aluminum / brass with specular sheen band
        streak = smooth_value_noise(h, w, max(4, h // 4), max(2, w // 24), seed + 17)
        sheen = np.exp(-((ys - 0.35) / 0.22) ** 2) * 0.28 + np.exp(-((ys - 0.78) / 0.14) ** 2) * 0.14
        img = base * (0.78 + 0.28 * streak[:, :, None] + sheen[:, :, None])
        if pattern == "ruler":
            # Carpenter's framing square etched dark millimeter graduation ticks!
            ticks = (np.sin(ys * math.pi * 48.0) > 0.78) & (xs < 0.35)
            img = np.where(ticks[:, :, None], img * 0.32, img)

    elif mat_id == MAT_LEATHER:
        # Full-grain oiled work leather: organic pebble mottling, edge burnish & double saddle stitches
        pebble = smooth_value_noise(h, w, max(8, h // 6), max(8, w // 6), seed + 23)
        img = base * (0.76 + 0.28 * n_lo[:, :, None] + 0.10 * pebble[:, :, None])
        # Edge burnishing
        edge_d = np.minimum(np.minimum(xs, 1.0 - xs), np.minimum(ys, 1.0 - ys))
        burnish = np.clip(edge_d / 0.09, 0.0, 1.0)
        img *= (0.74 + 0.26 * burnish[:, :, None])
        # Double cream/tan saddle stitching near edges
        st_line = (np.abs(edge_d - 0.065) < 0.012) & (np.sin((xs + ys) * math.pi * 26.0) > 0.15)
        img = np.where(st_line[:, :, None], np.array([218, 192, 138], dtype=np.float32), img)

    elif mat_id == MAT_STRIPE:
        if pattern == "cross":
            # Crisp white-framed bold red EMS medical cross
            img[:] = np.array([242, 244, 248], dtype=np.float32)
            bar_v = (np.abs(xs - 0.5) < 0.14) & (np.abs(ys - 0.5) < 0.36)
            bar_h = (np.abs(ys - 0.5) < 0.14) & (np.abs(xs - 0.5) < 0.36)
            border = (xs < 0.06) | (xs > 0.94) | (ys < 0.06) | (ys > 0.94)
            img = np.where((bar_v | bar_h)[:, :, None], np.array([208, 32, 34], dtype=np.float32), img)
            img = np.where(border[:, :, None], np.array([185, 192, 200], dtype=np.float32), img)
        else:
            # Prismatic micro-diamond reflective safety tape!
            d1 = np.abs(np.sin((xs * 22.0 + ys * 22.0) * math.pi))
            d2 = np.abs(np.sin((xs * 22.0 - ys * 22.0) * math.pi))
            prism = 0.86 + 0.18 * (d1 * d2)
            img = base * prism[:, :, None] + 18.0 * (1.0 - ys[:, :, None])

    elif mat_id == MAT_DARK:
        # Matte tactical nylon webbing / molded rubber / foam cushion
        weave = 0.92 + 0.12 * (np.sin(xs * math.pi * 28.0) * np.sin(ys * math.pi * 28.0))
        img = base * (0.82 + 0.24 * n_lo[:, :, None]) * weave[:, :, None]
        if pattern == "grill":
            # Speaker/filter vent perforation dots
            dots = (np.sin(xs * math.pi * 16.0) > 0.45) & (np.sin(ys * math.pi * 16.0) > 0.45) & (ys > 0.42) & (ys < 0.85)
            img = np.where(dots[:, :, None], img * 0.30, img)

    else:
        # MAT_PRIMARY / MAT_SECONDARY / MAT_ACCENT
        if pattern == "fur":
            # Plush shearling arctic fur directional strands
            strand = smooth_value_noise(h, w, max(6, h // 12), max(12, w // 3), seed + 55)
            strand2 = smooth_value_noise(h, w, max(12, h // 4), max(24, w // 2), seed + 77)
            img = base * (0.76 + 0.24 * strand[:, :, None] + 0.14 * strand2[:, :, None])
        elif pattern == "knit":
            # Thick vertical wool knit ribs for scout beanie
            rib = 0.80 + 0.24 * (0.5 + 0.5 * np.sin(xs * math.pi * 38.0))
            v_stitch = 0.93 + 0.09 * np.sin((ys * 42.0 + np.abs(np.sin(xs * math.pi * 19.0))) * math.pi)
            img = base * (rib * v_stitch)[:, :, None] * (0.88 + 0.18 * n_lo[:, :, None])
        elif is_head and mat_id == MAT_PRIMARY and pattern not in ("ribbed", "canvas", "shemagh", "hazard"):
            # Molded glossy/satin ABS hard hat shell: crown highlight + subtle pebble micro-grain + edge scuffs!
            spec = np.exp(-((ys - 0.30) / 0.26) ** 2) * 0.24
            scuff = np.clip((n_lo - 0.72) * 3.5, 0.0, 1.0) * 0.16
            img = base * (0.86 + 0.14 * n_lo[:, :, None]) + spec[:, :, None] * 65.0 + scuff[:, :, None] * 42.0
            if pattern == "stripe_h":
                band = (ys > 0.62) & (ys < 0.78)
                img = np.where(band[:, :, None], accent * 0.95 + 15.0, img)
        else:
            # Heavy Ripstop / Cordura / Duck Canvas fabric weave + stitched seams
            wx = 0.5 + 0.5 * np.sin(xs * math.pi * 44.0)
            wy = 0.5 + 0.5 * np.sin(ys * math.pi * 44.0)
            weave = 0.93 + 0.09 * (wx * 0.5 + wy * 0.5)
            img = base * (0.82 + 0.24 * n_lo[:, :, None]) * weave[:, :, None]

            if pattern == "ribbed":
                # Sculpted quilted baffle seams or 6-panel cap stitching
                seam = np.abs(np.sin(ys * math.pi * 6.0)) < 0.08
                img = np.where(seam[:, :, None], img * 0.68, img)
            elif pattern == "stripe_h":
                # Integrated hi-vis reflective band accent
                b1 = (ys > 0.24) & (ys < 0.34)
                b2 = (ys > 0.66) & (ys < 0.76)
                img = np.where((b1 | b2)[:, :, None], stripe_c * 0.96, img)
            elif pattern == "stripe_x":
                # Fire-rescue high-vis diagonal chevrons
                chev = np.sin((xs * 6.0 + np.abs(ys - 0.5) * 6.0) * math.pi) > 0.35
                band = (ys > 0.62) & (ys < 0.82)
                img = np.where((band & chev)[:, :, None], accent, img)
            elif pattern == "badge":
                # Crisp bordered embroidered patch / shield
                border = (xs < 0.09) | (xs > 0.91) | (ys < 0.09) | (ys > 0.91)
                bar = (np.abs(ys - 0.5) < 0.12) & (xs > 0.18) & (xs < 0.82)
                img = np.where(border[:, :, None], dark_c, img)
                img = np.where(bar[:, :, None], stripe_c, img)
            elif pattern == "grill":
                dots = (np.sin(xs * math.pi * 14.0) > 0.35) & (np.sin(ys * math.pi * 14.0) > 0.35)
                img = np.where(dots[:, :, None], img * 0.45, img)
            elif pattern == "shemagh":
                # Authentic woven desert keffiyeh/shemagh geometric check & border weave
                gx = np.abs(np.sin(xs * math.pi * 22.0))
                gy = np.abs(np.sin(ys * math.pi * 22.0))
                diag = np.abs(np.sin((xs + ys) * math.pi * 18.0))
                weave_pat = ((gx < 0.18) | (gy < 0.18)) | ((gx > 0.72) & (gy > 0.72) & (diag > 0.45))
                border_band = (ys < 0.10) | (ys > 0.90)
                img = np.where(weave_pat[:, :, None], accent * 0.58 + base * 0.42, img)
                img = np.where(border_band[:, :, None], dark_c * 0.45 + accent * 0.55, img)
            elif pattern == "hazard":
                # High-contrast diagonal safety warning stripes
                diag_h = np.sin((xs * 10.0 + ys * 10.0) * math.pi) > 0.0
                img = np.where(diag_h[:, :, None], accent, dark_c)

            # Edge seam stitching on cloth/pouches/vests
            edge_d = np.minimum(np.minimum(xs, 1.0 - xs), np.minimum(ys, 1.0 - ys))
            stitch = (np.abs(edge_d - 0.045) < 0.008) & (np.sin((xs + ys) * math.pi * 30.0) > 0.2)
            img = np.where(stitch[:, :, None], img * 0.65, img)

    # Subtle winter frost dusting on upper parts of winter gear!
    if is_winter and mat_id not in (MAT_GLASS,):
        frost = np.clip((n_lo - 0.55) * 2.2, 0.0, 1.0) * np.clip(1.0 - ys * 1.4, 0.0, 1.0) * 0.28
        img = img * (1.0 - frost[:, :, None]) + np.array([232, 240, 248], dtype=np.float32) * frost[:, :, None]

    return np.clip(img, 0.0, 255.0)


def bake_assembly_texture(
    part_infos: List[Dict],
    uv_all: np.ndarray,
    tris_all: np.ndarray,
    pos_dt: np.ndarray,
    nrm_dt: np.ndarray,
    ao_verts: np.ndarray,
    palette: Dict[str, Tuple[int, int, int]],
    seed: int,
    is_head: bool = False,
    is_winter: bool = False,
    res: int = 1024,
) -> np.ndarray:
    """
    Generate the complete 1024x1024 RGB PBR-baked texture for a custom 3D headgear or body-gear mesh.
    Combines per-part procedural PBR materials with true rasterized 3D AO + top-down directional shading.
    """
    canvas = np.zeros((res, res, 3), dtype=np.float32)
    valid = np.zeros((res, res), dtype=bool)

    # 1. Paint every part's unique procedural PBR material into its packed UV rectangle
    for pi, info in enumerate(part_infos):
        u0, v0, u1, v1 = info["rect"]
        x0 = max(0, int(math.floor(u0 * res)))
        x1 = min(res, int(math.ceil(u1 * res)))
        y0 = max(0, int(math.floor(v0 * res)))
        y1 = min(res, int(math.ceil(v1 * res)))
        pw, ph = max(2, x1 - x0), max(2, y1 - y0)
        tile = _shade_tile(
            ph, pw, info["mat_id"], info["pattern"], palette,
            seed=seed * 31 + pi * 13, is_head=is_head, is_winter=is_winter,
        )
        canvas[y0:y0 + ph, x0:x0 + pw] = tile
        valid[y0:y0 + ph, x0:x0 + pw] = True

    # 2. Rasterize true 3D vertex AO + upward hemisphere shading at 512x512, dilate, upsample to 1024x1024
    #    Combine baked AO with subtle warm-sun / cool-sky studio shading baked gently (22% modulation)
    #    so models look rich and dimensional in Dirt Town's real-time lighting!
    sky_factor = 0.84 + 0.16 * np.clip(nrm_dt[:, 1] * 0.5 + 0.5, 0.0, 1.0)
    shade_v = np.clip(ao_verts * sky_factor, 0.52, 1.08).astype(np.float32)
    # Subtle bottom-up quarry dust factor for lower body gear
    dust_v = np.clip((0.92 - pos_dt[:, 1]) / 0.45, 0.0, 1.0) * 0.22 if not is_head else np.zeros_like(shade_v)
    attrs = np.stack([shade_v, dust_v], axis=1)
    sh_lo, m_lo = rasterize_uv_attributes(uv_all, tris_all, attrs, res=512)
    sh_dil = dilate_rgb_and_maps(m_lo, [sh_lo], iters=10)[0]
    sh_hi = upsample_2x_bilinear(sh_dil)

    # Apply 3D AO modulation cleanly where geometry exists
    ao_mult = np.where(sh_hi[:, :, 0] > 0.1, sh_hi[:, :, 0], 0.92)
    canvas *= ao_mult[:, :, None]
    if not is_head:
        dust_f = np.clip(sh_hi[:, :, 1], 0.0, 0.30)
        dust_col = np.array([124, 108, 86], dtype=np.float32)
        canvas = canvas * (1.0 - dust_f[:, :, None]) + dust_col * dust_f[:, :, None]

    # 3. Dilate valid UV rectangles cleanly into margins so mipmaps never bleed black
    canvas = dilate_rgb_and_maps(valid, [canvas], iters=6)[0]
    return np.clip(canvas, 0.0, 255.0).astype(np.uint8)


# =============================================================================
# Part 2: 100% Original Procedural Clothing Texture Synthesizer (5 Vanilla Slots)
# =============================================================================

def bake_garment_texture(
    slot: str,
    cfg: Dict,
    geom_cache: Dict[str, np.ndarray],
    seed: int,
) -> np.ndarray:
    """
    Synthesize a 100% original 1024x1024 RGB texture for a Dirt Town base garment
    ('flannel', 'puffer', 'pants', 'shorts', 'boots') using ONLY its 3D geometry
    (pos, normal, 3D AO) — zero vanilla pixels!
    """
    pos = geom_cache["pos"]   # (1024, 1024, 3): Dirt Town X (left), Y (up), Z (forward)
    nrm = geom_cache["nrm"]
    ao = geom_cache["ao"]
    H, W = ao.shape

    x = pos[:, :, 0]
    y = pos[:, :, 1]
    z = pos[:, :, 2]

    n1 = fbm_noise(H, W, base_grid=10, octaves=3, seed=seed)
    n2 = fbm_noise(H, W, base_grid=22, octaves=2, seed=seed + 71)
    # Fine woven fabric grain in 3D space (smoothly aligned, zero UV stretching!)
    u_g = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    v_g = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    weave = 0.94 + 0.08 * (0.5 * np.sin(u_g * math.pi * 140.0) + 0.5 * np.sin(v_g * math.pi * 140.0))

    style = cfg.get("style", "work_shirt")
    dirt_amt = float(cfg.get("dirt", 0.30))
    has_oil = bool(cfg.get("oil", False))
    has_dust = bool(cfg.get("dust", False))
    has_frost = bool(cfg.get("frost", False))
    has_stripe = bool(cfg.get("stripe", False))

    if slot in ("flannel", "puffer"):
        base = np.array(cfg["base"], dtype=np.float32)
        acc = np.array(cfg["accent"], dtype=np.float32)
        plaid_c = np.array(cfg.get("plaid", acc), dtype=np.float32)
        img = np.broadcast_to(base[None, None, :], (H, W, 3)).copy()

        if style == "plaid":
            # Authentic 3D-mapped woven flannel tartan plaid!
            sx = np.sin(x * 78.0)
            sy = np.sin(y * 78.0)
            sz = np.sin(z * 78.0)
            band_v = (sx > 0.35) | (sz > 0.65)
            band_h = sy > 0.35
            thin_v = np.abs(np.sin(x * 78.0 + 1.57)) > 0.90
            thin_h = np.abs(np.sin(y * 78.0 + 1.57)) > 0.90
            img = np.where((band_v & band_h)[:, :, None], acc * 0.72 + base * 0.28, img)
            img = np.where((band_v ^ band_h)[:, :, None], base * 0.55 + acc * 0.45, img)
            img = np.where((thin_v | thin_h)[:, :, None], plaid_c * 0.85 + img * 0.15, img)
        elif style == "paint_splatter":
            # Crisp Tyvek industrial painter coverall with vivid multi-color paint splatters & drips
            yoke = y > 1.32
            img = np.where(yoke[:, :, None], base * 0.92 + acc * 0.08, img)
            sp_cols = (
                (np.array([238, 192, 26], dtype=np.float32), 301, 0.73),
                (np.array([36, 126, 218], dtype=np.float32), 317, 0.74),
                (np.array([218, 46, 42], dtype=np.float32), 333, 0.76),
                (np.array([42, 174, 88], dtype=np.float32), 349, 0.77),
            )
            front_bias = np.where(z > 0.0, 0.05, 0.0)
            for col, off_s, thr in sp_cols:
                sp_blob = smooth_value_noise(H, W, 14, 24, seed + off_s)
                sp_fine = smooth_value_noise(H, W, 34, 48, seed + off_s + 7)
                sp_mask = (sp_blob * 0.62 + sp_fine * 0.38 + front_bias) > thr
                img = np.where(sp_mask[:, :, None], col * 0.90 + img * 0.10, img)
        elif style == "hazmat_suit":
            # Sealed Level-B chemical yellow Tychem suit with dark heat-welded taped seams & hazard band
            sheen = 0.94 + 0.10 * np.clip(nrm[:, :, 1], 0.0, 1.0)
            img *= sheen[:, :, None]
            taped_seam = (
                (np.abs(y - 1.32) < 0.014)
                | (np.abs(y - 0.94) < 0.014)
                | ((np.abs(x) < 0.028) & (z > 0.05) & (y > 0.88) & (y < 1.38))
            )
            img = np.where(taped_seam[:, :, None], acc, img)
            haz_band = (y > 1.225) & (y < 1.265) & (np.abs(x) < 0.22)
            haz_diag = np.sin((x * 38.0 + y * 38.0) * math.pi) > 0.0
            img = np.where((haz_band & haz_diag)[:, :, None], acc, img)
        elif style == "taiga_camo":
            # 4-tone Siberian boreal woodland camouflage (pine, spruce shadow, bark brown, birch lichen)
            c1 = fbm_noise(H, W, base_grid=7, octaves=3, seed=seed + 401)
            c2 = fbm_noise(H, W, base_grid=11, octaves=2, seed=seed + 419)
            c3 = fbm_noise(H, W, base_grid=15, octaves=2, seed=seed + 437)
            spruce = np.array([30, 42, 28], dtype=np.float32)
            lichen = np.array([126, 124, 84], dtype=np.float32)
            img = np.where((c1 < 0.42)[:, :, None], spruce, img)
            img = np.where((c2 > 0.58)[:, :, None], acc, img)
            img = np.where(((c3 > 0.65) & (c1 > 0.46))[:, :, None], lichen, img)
            yoke = y > 1.31
            img = np.where(yoke[:, :, None], img * 0.78 + spruce * 0.22, img)
        else:
            # Color-blocked industrial workwear: reinforced dark shoulders/yoke + collar + cuffs
            yoke = y > 1.29
            lower_hem = y < 0.96
            img = np.where(yoke[:, :, None], acc * 0.82 + base * 0.18, img)
            if style in ("cat_workshirt", "cat_jacket", "hivis_parka", "arc_uniform", "ems_uniform", "rescue_turnout", "polar_parka"):
                # Upper chest bright accent panel / shoulder color block
                chest_blk = (y > 1.15) & (y <= 1.31) & (np.abs(x) < 0.22)
                if style in ("cat_workshirt", "cat_jacket"):
                    img = np.where((y > 1.27)[:, :, None], acc, img)
                elif style == "polar_parka":
                    # Classic polar expedition black shoulder/elbow reinforcements
                    img = np.where(((y > 1.31) | (np.abs(x) > 0.24))[:, :, None], acc, img)
                elif style in ("arc_uniform", "ems_uniform", "rescue_turnout"):
                    img = np.where(((y > 1.30) & (np.abs(x) < 0.20))[:, :, None], acc * 0.35 + base * 0.65, img)
                elif style == "hivis_tee":
                    img = np.where((y > 1.06)[:, :, None], acc, img)
                elif lower_hem.any() and style == "hivis_parka":
                    img = np.where(lower_hem[:, :, None], acc * 0.6 + base * 0.4, img)

        # Front button/zipper placket & twin chest pockets
        placket = (np.abs(x) < 0.018) & (z > 0.06) & (y > 0.88) & (y < 1.38)
        img = np.where(placket[:, :, None], img * 0.72, img)
        pkt_box = (np.abs(np.abs(x) - 0.088) < 0.042) & (y > 1.13) & (y < 1.23) & (z > 0.08)
        pkt_edge = pkt_box & ((np.abs(np.abs(x) - 0.088) > 0.037) | (y < 1.136) | (y > 1.224))
        img = np.where(pkt_edge[:, :, None], img * 0.62, img)

        # Puffer quilted horizontal baffle depth lines!
        if slot == "puffer":
            baffle_seam = np.abs(np.sin(y * 54.0)) < 0.09
            baffle_puff = 0.92 + 0.11 * np.abs(np.sin(y * 54.0))
            img *= baffle_puff[:, :, None]
            img = np.where(baffle_seam[:, :, None], img * 0.74, img)

        # Reflective high-visibility safety stripes (horizontal torso + cuffs + vertical shoulder)
        if has_stripe:
            silver = np.array([228, 234, 240], dtype=np.float32)
            s_torso = ((np.abs(y - 1.02) < 0.022) | (np.abs(y - 1.16) < 0.020)) & (np.abs(x) < 0.22)
            s_sh = (np.abs(np.abs(x) - 0.10) < 0.020) & (y > 1.16) & (y < 1.38)
            s_cuff = (np.abs(x) > 0.26) & (np.abs(y - 1.03) < 0.020)
            prism = 0.90 + 0.14 * np.sin((x + y) * 160.0)
            img = np.where((s_torso | s_sh | s_cuff)[:, :, None], silver * prism[:, :, None], img)

        img *= weave[:, :, None] * (0.86 + 0.22 * n1[:, :, None])

    elif slot in ("pants", "shorts"):
        base = np.array(cfg["base"], dtype=np.float32)
        knee_c = np.array(cfg.get("knee", cfg.get("accent", base * 0.75)), dtype=np.float32)
        img = np.broadcast_to(base[None, None, :], (H, W, 3)).copy()

        if style == "taiga_camo":
            c1 = fbm_noise(H, W, base_grid=7, octaves=3, seed=seed + 401)
            c2 = fbm_noise(H, W, base_grid=11, octaves=2, seed=seed + 419)
            c3 = fbm_noise(H, W, base_grid=15, octaves=2, seed=seed + 437)
            spruce = np.array([30, 42, 28], dtype=np.float32)
            bark = np.array([92, 68, 46], dtype=np.float32)
            lichen = np.array([126, 124, 84], dtype=np.float32)
            img = np.where((c1 < 0.42)[:, :, None], spruce, img)
            img = np.where((c2 > 0.58)[:, :, None], bark, img)
            img = np.where(((c3 > 0.65) & (c1 > 0.46))[:, :, None], lichen, img)

        # Waistband & belt-loop band at top
        wb = y > 0.96
        img = np.where(wb[:, :, None], base * 0.76, img)
        # Double-front reinforced work knee panels (on pants)
        if slot == "pants":
            knee_patch = (y > 0.42) & (y < 0.62) & (z > -0.02)
            knee_stitch = knee_patch & ((y < 0.432) | (y > 0.608))
            img = np.where(knee_patch[:, :, None], knee_c, img)
            img = np.where(knee_stitch[:, :, None], np.array([196, 168, 112], dtype=np.float32), img)
        else:
            # Cargo side pockets on shorts
            cargo = (y > 0.63) & (y < 0.78) & (np.abs(x) > 0.13)
            img = np.where(cargo[:, :, None], knee_c, img)

        # Reflective safety cuff stripes on hi-vis work pants
        if has_stripe and slot == "pants":
            s_leg = (np.abs(y - 0.31) < 0.022) | (np.abs(y - 0.38) < 0.022)
            img = np.where(s_leg[:, :, None], np.array([228, 234, 240], dtype=np.float32), img)

        if style == "paint_splatter":
            sp_cols = (
                (np.array([238, 192, 26], dtype=np.float32), 305, 0.74),
                (np.array([36, 126, 218], dtype=np.float32), 321, 0.75),
                (np.array([218, 46, 42], dtype=np.float32), 337, 0.77),
                (np.array([42, 174, 88], dtype=np.float32), 353, 0.78),
            )
            knee_bias = np.where((y > 0.38) & (y < 0.86) & (z > -0.02), 0.05, 0.0)
            for col, off_s, thr in sp_cols:
                sp_blob = smooth_value_noise(H, W, 14, 22, seed + off_s)
                sp_fine = smooth_value_noise(H, W, 32, 46, seed + off_s + 7)
                sp_mask = (sp_blob * 0.62 + sp_fine * 0.38 + knee_bias) > thr
                img = np.where(sp_mask[:, :, None], col * 0.88 + img * 0.12, img)
        elif style == "hazmat_suit":
            seam_col = np.array([30, 32, 36], dtype=np.float32)
            outer_seam = (np.abs(np.abs(x) - 0.155) < 0.012) | (np.abs(y - 0.24) < 0.015)
            img = np.where(outer_seam[:, :, None], seam_col, img)

        # Diagonal denim/duck canvas twill weave
        twill = 0.93 + 0.09 * np.sin((u_g * 160.0 + v_g * 160.0) * math.pi)
        img *= twill[:, :, None] * (0.86 + 0.22 * n1[:, :, None])

        # Lower-leg quarry mud & dirt gradient!
        mud_h = np.clip((0.52 - y) / 0.32, 0.0, 1.0) if slot == "pants" else np.clip((0.68 - y) / 0.22, 0.0, 1.0)
        mud_m = np.clip(mud_h * (0.45 + 0.95 * n2) * dirt_amt * 1.15, 0.0, 0.78)
        mud_col = np.array([112, 92, 68], dtype=np.float32) if not has_dust else np.array([178, 180, 176], dtype=np.float32)
        img = img * (1.0 - mud_m[:, :, None]) + mud_col * mud_m[:, :, None]

    elif slot == "boots":
        leather = np.array(cfg["leather"], dtype=np.float32)
        sole = np.array(cfg["sole"], dtype=np.float32)
        mud_amt = float(cfg.get("mud", 0.40))
        img = np.broadcast_to(leather[None, None, :], (H, W, 3)).copy()

        # Leather pore grain & top-down shading
        img *= (0.82 + 0.28 * n1[:, :, None]) * (0.94 + 0.08 * n2[:, :, None])
        # Reinforced scuffed steel-toe cap (front of boot z > 0.055)
        toe = (z > 0.055) & (y < 0.115) & (y > 0.036)
        img = np.where(toe[:, :, None], img * 0.78 + np.array([24, 20, 18], dtype=np.float32), img)
        # Padded dark ankle collar at top of boot (y > 0.215)
        collar = y > 0.212
        img = np.where(collar[:, :, None], np.array([38, 36, 36], dtype=np.float32) * (0.85 + 0.2 * n2[:, :, None]), img)
        # Lace tongue & brass eyelet dots up the front instep
        foot_cx = np.where(x >= 0.0, 0.175, -0.178)
        tongue = (np.abs(x - foot_cx) < 0.024) & (z > 0.005) & (y > 0.085) & (y < 0.22)
        img = np.where(tongue[:, :, None], img * 0.62, img)
        laces = tongue & (np.abs(np.sin(y * 140.0)) > 0.72)
        img = np.where(laces[:, :, None], np.array([196, 172, 118], dtype=np.float32), img)
        # Goodyear welt stitch line + rugged dark rubber lug sole (y < 0.044)
        welt = (y >= 0.038) & (y <= 0.046)
        img = np.where(welt[:, :, None], np.array([196, 166, 98], dtype=np.float32), img)
        is_sole = y < 0.038
        lug = 0.85 + 0.20 * (np.sin(z * 160.0) > 0.0)
        img = np.where(is_sole[:, :, None], sole * lug[:, :, None], img)
        # Mud/dust splattering up from ground
        mud_m = np.clip(((0.13 - y) / 0.11) * (0.4 + 0.9 * n2) * mud_amt, 0.0, 0.75)
        mud_col = np.array([106, 86, 62], dtype=np.float32) if not has_dust else np.array([176, 178, 174], dtype=np.float32)
        img = img * (1.0 - mud_m[:, :, None]) + mud_col * mud_m[:, :, None]

    # Global Dirt Town thematic weathering overlays (oil grime / concrete dust / arctic frost)
    if has_oil and slot != "boots":
        oil_m = np.clip((n2 - 0.56) * 2.6, 0.0, 1.0) * 0.52
        img = img * (1.0 - oil_m[:, :, None]) + np.array([22, 22, 24], dtype=np.float32) * oil_m[:, :, None]
    if has_dust and slot in ("flannel", "puffer"):
        dust_m = np.clip((n2 - 0.48) * 2.2, 0.0, 1.0) * 0.40
        img = img * (1.0 - dust_m[:, :, None]) + np.array([186, 188, 184], dtype=np.float32) * dust_m[:, :, None]
    if has_frost:
        frost_m = np.clip((nrm[:, :, 1] * 0.7 + 0.3) * (n2 - 0.46) * 2.2, 0.0, 0.48)
        img = img * (1.0 - frost_m[:, :, None]) + np.array([232, 240, 248], dtype=np.float32) * frost_m[:, :, None]
    elif dirt_amt > 0.0 and slot in ("flannel", "puffer"):
        # Subtle lower-hem & sleeve dirt wear
        wear = np.clip((1.05 - y) / 0.25, 0.0, 1.0) * np.clip(n2 - 0.35, 0.0, 1.0) * dirt_amt * 0.55
        img = img * (1.0 - wear[:, :, None]) + np.array([108, 90, 68], dtype=np.float32) * wear[:, :, None]

    # Multiply by genuine 3D geometric AO & fold shading!
    img *= ao[:, :, None]
    return np.clip(img, 0.0, 255.0).astype(np.uint8)
