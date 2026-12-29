"""
Strict offline validator for Dirt Town Character Skins Pack.
Validates every .skin (DIGS v2), .png (<=2048px RGB), and skins.toml contract.

Usage:
  python tools/validate_skins.py
  python tools/validate_skins.py --ci   # skips data.pack skeleton check in CI
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
ASSETS_DIR = PROJECT_DIR / "assets" / "character_skins"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from digs_io import DEFAULT_DATA_PACK, DataPackReader, parse_skin
from skin_catalog import SKINS

VALID_CATEGORIES = {"construction", "heavy_machinery", "specialist", "expedition"}


def parse_skins_toml(path: Path) -> Tuple[str, List[Dict]]:
    """Parse skins.toml using stdlib tomllib (3.11+) or built-in fallback (3.10)."""
    text = path.read_text(encoding="utf-8")
    try:
        import tomllib  # type: ignore

        data = tomllib.loads(text)
        return str(data.get("version", "")), list(data.get("skin", []))
    except ImportError:
        pass

    version = ""
    skins: List[Dict] = []
    cur: Dict | None = None
    kv_re = re.compile(r'^([a-zA-Z0-9_]+)\s*=\s*"([^"]*)"$')
    inline_re = re.compile(r'^([a-zA-Z0-9_]+)\s*=\s*\{(.*)\}$')
    pair_re = re.compile(r'"([^"]+)"\s*=\s*"([^"]*)"')

    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line == "[[skin]]":
            cur = {}
            skins.append(cur)
            continue
        m = kv_re.match(line)
        if m:
            k, v = m.group(1), m.group(2)
            if cur is None and k == "version":
                version = v
            elif cur is not None:
                cur[k] = v
            continue
        m = inline_re.match(line)
        if m and cur is not None:
            k = m.group(1)
            body = m.group(2)
            cur[k] = {pm.group(1): pm.group(2) for pm in pair_re.finditer(body)}
            continue
        raise ValueError(f"Unrecognized skins.toml line: {line}")
    return version, skins


def resolve_dtskins_path(assets_dir: Path, virt_path: str) -> Path:
    prefix = "avatar/dtskins/"
    if not virt_path.startswith(prefix):
        raise ValueError(f"Expected avatar/dtskins/ prefix, got: {virt_path}")
    name = virt_path[len(prefix) :]
    # Official pack is flat. Reject path aliases before touching the filesystem.
    if not re.fullmatch(r"[A-Za-z0-9_-]+[.](skin|png)", name):
        raise ValueError(f"Invalid pack filename: {name!r}")
    return assets_dir / name


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate Dirt Town Character Skins assets")
    ap.add_argument("--assets-dir", type=Path, default=ASSETS_DIR)
    ap.add_argument("--data-pack", type=Path, default=DEFAULT_DATA_PACK)
    ap.add_argument("--expected-count", type=int, default=len(SKINS), help="Expected skin count (default: %(default)s)")
    ap.add_argument("--ci", action="store_true", help="Skip data.pack bare_body.skin byte comparison")
    args = ap.parse_args()

    errors: List[str] = []
    warnings: List[str] = []

    toml_path = args.assets_dir / "skins.toml"
    if not toml_path.is_file():
        print(f"FAIL: missing {toml_path}")
        return 1

    version, skins = parse_skins_toml(toml_path)
    if not version:
        errors.append("skins.toml missing top-level version")
    if len(skins) != args.expected_count:
        errors.append(f"Expected exactly {args.expected_count} skins in skins.toml, found {len(skins)}")

    # A referenced file can still be bound to the wrong skin, season, or slot.
    field_meshes = set()
    if args.expected_count == len(SKINS):
        if version != "1.3.0":
            errors.append(f"Unexpected official catalog version: {version!r}")
        for item, expected in zip(skins, SKINS):
            tag = f"{expected['num']:02d}"
            fields = {k: expected[k] for k in ("id", "name_en", "name_ru", "category")}
            if 41 <= expected["num"] <= 48:
                fields["collection"] = "field_crew"
                field_meshes.update((f"head_{tag}.skin", f"gear_{tag}.skin", f"gear_{tag}_w.skin"))
            fields["summer_garments"] = {"avatar/hair.skin": f"avatar/dtskins/head_{tag}.skin",
                                        "avatar/goggles.skin": f"avatar/dtskins/gear_{tag}.skin"}
            fields["winter_garments"] = {"avatar/beanie.skin": f"avatar/dtskins/head_{tag}.skin",
                                        "avatar/goggles_winter.skin": f"avatar/dtskins/gear_{tag}_w.skin"}
            fields["textures"] = {f"avatar/{slot}.skin": f"avatar/dtskins/{slot}_{tag}.png"
                                  for slot in ("flannel", "puffer", "pants", "shorts", "boots")}
            if fields != item:
                diff = sorted(k for k in fields.keys() | item.keys() if fields.get(k) != item.get(k))
                errors.append(f"Skin #{tag} differs from official catalog: {diff}")

    seen_ids = set()
    ref_skins: set[Path] = set()
    ref_pngs: set[Path] = set()

    for i, s in enumerate(skins, 1):
        sid = s.get("id", "")
        if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", sid):
            errors.append(f"Skin #{i} invalid or missing id")
            continue
        elif sid in seen_ids:
            errors.append(f"Duplicate skin id: {sid}")
        seen_ids.add(sid)

        if not s.get("name_en") or not s.get("name_ru"):
            errors.append(f"Skin {sid} missing name_en or name_ru")
        if s.get("category") not in VALID_CATEGORIES:
            errors.append(f"Skin {sid} has invalid category: {s.get('category')!r}")

        for gkey in ("summer_garments", "winter_garments"):
            gmap = s.get(gkey)
            if not isinstance(gmap, dict) or not gmap:
                errors.append(f"Skin {sid} missing or empty {gkey}")
                continue
            for slot, vpath in gmap.items():
                try:
                    p = resolve_dtskins_path(args.assets_dir, vpath)
                    ref_skins.add(p)
                    if not p.is_file():
                        errors.append(f"Skin {sid} {gkey}[{slot}] missing file: {p.name}")
                except ValueError as e:
                    errors.append(f"Skin {sid}: {e}")

        tmap = s.get("textures")
        if not isinstance(tmap, dict) or not tmap:
            errors.append(f"Skin {sid} missing textures map")
        else:
            for slot, vpath in tmap.items():
                try:
                    p = resolve_dtskins_path(args.assets_dir, vpath)
                    ref_pngs.add(p)
                    if not p.is_file():
                        errors.append(f"Skin {sid} textures[{slot}] missing file: {p.name}")
                except ValueError as e:
                    errors.append(f"Skin {sid}: {e}")

    # Load reference bare_body skeleton if not --ci
    ref_joints_raw: bytes | None = None
    if not args.ci:
        if args.data_pack.is_file():
            pack = DataPackReader(args.data_pack)
            bb = parse_skin(pack.read_bytes("avatar/bare_body.skin"))
            ref_joints_raw = bb["joints_raw"]
        else:
            errors.append(f"data.pack not found at {args.data_pack} (use --ci to skip)")

    # Validate every .skin file in assets_dir
    skin_files = sorted(args.assets_dir.glob("*.skin"))
    head_stats = []
    gear_s_stats = []
    gear_w_stats = []

    for sf in skin_files:
        try:
            sk = parse_skin(sf.read_bytes())
        except Exception as e:
            errors.append(f"{sf.name}: parse failed: {e}")
            continue

        if sk["joint_count"] != 74:
            errors.append(f"{sf.name}: joint_count={sk['joint_count']} != 74")
        if sk["clip_count"] < 1:
            errors.append(f"{sf.name}: clip_count={sk['clip_count']} < 1")
        if (sk["flags"] & 1) == 0:
            errors.append(f"{sf.name}: flags={sk['flags']} missing textured bit (& 1)")
        else:
            pair_png = sf.with_suffix(".png")
            ref_pngs.add(pair_png)
            if not pair_png.is_file():
                errors.append(f"{sf.name}: missing companion texture {pair_png.name}")

        if ref_joints_raw is not None and sk["joints_raw"] != ref_joints_raw:
            errors.append(f"{sf.name}: 74-joint skeleton does NOT match bare_body.skin byte-for-byte!")

        v = sk["verts"]
        idx = sk["indices"]
        vcnt = len(v)
        icnt = len(idx)
        if icnt == 0 or icnt % 3 != 0:
            errors.append(f"{sf.name}: invalid index_count={icnt}")
            continue
        if int(idx.max()) >= vcnt:
            errors.append(f"{sf.name}: index out of bounds ({idx.max()} >= {vcnt})")
            continue

        pos = v["pos"]
        nrm = v["nrm"]
        uv = v["uv"]
        if np.isnan(pos).any() or np.isinf(pos).any():
            errors.append(f"{sf.name}: NaN/Inf in positions")
        if np.isnan(nrm).any() or np.isinf(nrm).any():
            errors.append(f"{sf.name}: NaN/Inf in normals")
        if np.isnan(uv).any() or np.isinf(uv).any():
            errors.append(f"{sf.name}: NaN/Inf in UVs")

        nlen = np.linalg.norm(nrm, axis=1)
        if float(np.abs(nlen - 1.0).max()) > 0.05:
            errors.append(f"{sf.name}: non-unit normals (len range {nlen.min():.3f}..{nlen.max():.3f})")

        if float(uv.min()) < -1e-5 or float(uv.max()) > 1.0 + 1e-5:
            errors.append(f"{sf.name}: UVs outside [0,1]: {uv.min():.4f}..{uv.max():.4f}")

        if int(v["joints"].max()) >= 74:
            errors.append(f"{sf.name}: joint index >= 74")

        wsum = v["weights"].astype(np.int32).sum(axis=1)
        if int(wsum.min()) != 255 or int(wsum.max()) != 255:
            errors.append(f"{sf.name}: weight sum not 255 (range {wsum.min()}..{wsum.max()})")

        if int(v["rgba"][:, 3].min()) != 255:
            warnings.append(f"{sf.name}: vertex alpha < 255")

        # Check CCW outward winding
        tris = idx.reshape(-1, 3)
        e1 = pos[tris[:, 1]] - pos[tris[:, 0]]
        e2 = pos[tris[:, 2]] - pos[tris[:, 0]]
        fn = np.cross(e1, e2)
        avg_n = nrm[tris[:, 0]] + nrm[tris[:, 1]] + nrm[tris[:, 2]]
        ccw = float(np.mean(np.sum(fn * avg_n, axis=1) >= 0.0))
        if ccw < 0.99:
            errors.append(f"{sf.name}: winding CCW ratio too low ({ccw:.3f})")

        if sf.name in field_meshes:
            # Old meshes are frozen; hold new equipment to stricter geometry and bone rules.
            if np.any(np.linalg.norm(fn, axis=1) == 0) or ccw < 1.0:
                errors.append(f"{sf.name}: degenerate or inverted triangle")
            allowed = {13, 18, 23} if sf.name.startswith("head_") else {0, 3, 10, 13, 17, 20}
            if not set(v["joints"][v["weights"] > 0]).issubset(allowed):
                errors.append(f"{sf.name}: unexpected joint for equipment region")

        tcnt = icnt // 3
        if sf.name.startswith("head_"):
            head_stats.append((sf.name, vcnt, tcnt))
        elif sf.name.endswith("_w.skin"):
            gear_w_stats.append((sf.name, vcnt, tcnt))
        else:
            gear_s_stats.append((sf.name, vcnt, tcnt))

    # Validate every PNG file
    png_files = sorted(args.assets_dir.glob("*.png"))
    for label, actual, refs in (("mesh", skin_files, ref_skins), ("texture", png_files, ref_pngs)):
        if set(actual) != refs:
            errors.append(f"{label} inventory mismatch: {len(set(actual) - refs)} unreferenced, "
                          f"{len(refs - set(actual))} missing or wrong extension")
    for pf in png_files:
        try:
            with Image.open(pf) as im:
                im.verify()
            with Image.open(pf) as im:
                w, h = im.size
                if w > 2048 or h > 2048 or w < 64 or h < 64:
                    errors.append(f"{pf.name}: invalid dimensions {w}x{h}")
                if im.format != "PNG":
                    errors.append(f"{pf.name}: not a PNG")
                if im.mode not in ("RGB", "RGBA"):
                    errors.append(f"{pf.name}: unexpected PNG mode {im.mode}")
        except Exception as e:
            errors.append(f"{pf.name}: invalid PNG: {e}")

    total_bytes = sum(p.stat().st_size for p in args.assets_dir.rglob("*") if p.is_file())
    total_mb = total_bytes / (1024 * 1024)

    print("=== Dirt Town Character Skins Validator ===")
    print(f"  skins.toml: version={version}, skins={len(skins)}, unique_ids={len(seen_ids)}")
    print(f"  Skeleton byte-parity check: {'SKIPPED (--ci)' if args.ci else 'VERIFIED 100% (74 joints + inv_bind)'}")
    print(f"  Files: {len(skin_files)} .skin, {len(png_files)} .png | Total size: {total_mb:.2f} MB")
    for label, st in (("Heads", head_stats), ("Gear (Summer)", gear_s_stats), ("Gear (Winter)", gear_w_stats)):
        if st:
            vs = [x[1] for x in st]
            ts = [x[2] for x in st]
            print(f"  {label:14s}: n={len(st):2d} | verts={min(vs)}..{max(vs)} (avg {sum(vs)//len(vs)}) | tris={min(ts)}..{max(ts)} (avg {sum(ts)//len(ts)})")
    if warnings:
        print(f"  Warnings ({len(warnings)}):")
        for w in warnings[:10]:
            print(f"    WARN: {w}")
    if errors:
        print(f"  FAILED with {len(errors)} error(s):")
        for e in errors[:30]:
            print(f"    ERR: {e}")
        return 1

    print("  RESULT: ALL CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
