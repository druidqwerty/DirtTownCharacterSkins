"""Package the tested Windows build. Use the same allowlist locally and in CI."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from skin_catalog import SKINS

ROOT = Path(__file__).resolve().parents[1]


def payload(dll: Path) -> dict[str, Path]:
    catalog = ROOT / "assets" / "character_skins"
    names = {"skins.toml"}
    for skin in SKINS:
        number = f"{skin['num']:02d}"
        for part in (f"head_{number}", f"gear_{number}", f"gear_{number}_w"):
            names.update((part + ".skin", part + ".png"))
        for part in ("flannel", "puffer", "pants", "shorts", "boots"):
            names.add(f"{part}_{number}.png")
    difference = {p.name for p in catalog.iterdir()} ^ names
    if difference or len(names) != 1 + len(SKINS) * 11:
        raise ValueError(f"Unexpected or missing catalog files: {sorted(difference)}")
    files = {"dxgi.dll": dll}
    files.update({f"character_skins/{name}": catalog / name for name in sorted(names)})
    files["README.md"] = ROOT / "README.md"
    files["LICENSE"] = ROOT / "LICENSE"
    files["MinHook.LICENSE.txt"] = ROOT / "third_party/minhook/LICENSE.txt"
    for name, path in files.items():
        if not path.is_file() or path.is_symlink() or not path.stat().st_size:
            raise ValueError(f"Invalid payload: {name}")
    return files


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tag", help="vX.Y.Z or ci-<8 lowercase hex digits>")
    ap.add_argument("--dll", type=Path, default=ROOT / "build/dxgi.dll")
    ap.add_argument("--out", type=Path, default=ROOT / "dist")
    args = ap.parse_args()
    if not re.fullmatch(r"v\d+\.\d+\.\d+|ci-[0-9a-f]{8}", args.tag):
        ap.error("invalid release label")
    if args.tag.startswith("v"):
        version = args.tag[1:]
        if (f'kModVersion[] = "{version}";' not in (ROOT / 'src/hooks.cpp').read_text('utf8') or
                not (ROOT / f'docs/RELEASE_{args.tag}.md').is_file() or
                args.tag not in (ROOT / 'README.md').read_text('utf8')):
            ap.error("tag, runtime version, release notes and README must match")
    files = payload(args.dll)
    args.out.mkdir(parents=True, exist_ok=True)
    archive = args.out / f"DirtTownCharacterSkins-{args.tag}-win64.zip"
    hashes = {}
    with ZipFile(archive, "w") as package:
        for name, path in files.items():
            raw = path.read_bytes()
            # Only the four text files are normalized; never transform binary assets.
            if not name.endswith((".dll", ".skin", ".png")):
                raw = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            info = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 0
            info.external_attr = 0x20
            method = ZIP_STORED if name.endswith(".png") else ZIP_DEFLATED
            package.writestr(info, raw, compress_type=method, compresslevel=9)
            hashes[name] = hashlib.sha256(raw).hexdigest().upper()
    with ZipFile(archive) as package:
        if package.namelist() != list(files):
            raise ValueError("ZIP inventory mismatch")
        for name, expected in hashes.items():
            if hashlib.sha256(package.read(name)).hexdigest().upper() != expected:
                raise ValueError(f"ZIP mismatch: {name}")
    hashes[archive.name] = hashlib.sha256(archive.read_bytes()).hexdigest().upper()
    sums = ''.join(f"{hashes[name]}  {name}\n" for name in ("dxgi.dll", "character_skins/skins.toml", archive.name))
    (args.out / "SHA256SUMS.txt").write_bytes(sums.encode('ascii'))
    print(f"Verified {len(files)} entries ({archive.stat().st_size} bytes)\n{sums}")


if __name__ == "__main__":
    main()
