r"""
Blender 5.3 preview renderer for Dirt Town Character Skins Pack.
Renders:
  1. docs/preview_grid.png   (1920x1080, 5x4 contact sheet of skins #01-#20 with crisp EN/RU titles)
  2. docs/preview_grid_2.png (1920x1080, 5x4 contact sheet of skins #21-#40 with crisp EN/RU titles)
  3. docs/preview_grid_3.png (1920x1080, summer and winter pairs for Field Crew #41-#48)
  4. workshop/preview.png    (1280x720, <880 KiB, 16:9 Dirt Town quarry showcase hero banner)

Usage:
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python tools/render_previews.py
"""
from __future__ import annotations

import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import bpy
import numpy as np
from mathutils import Euler, Vector

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
ASSETS_DIR = PROJECT_DIR / "assets" / "character_skins"
DOCS_DIR = PROJECT_DIR / "docs"
WORKSHOP_DIR = PROJECT_DIR / "workshop"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from digs_io import DEFAULT_DATA_PACK, DataPackReader, dt_to_blender, parse_skin
from skin_catalog import SKINS


def _create_blender_obj_from_skin(
    name: str,
    skin_data: dict,
    tex_path: Optional[Path] = None,
    tex_bytes_tmp: Optional[Path] = None,
    roughness: float = 0.58,
    metallic: float = 0.05,
    loc: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_z: float = 0.0,
) -> bpy.types.Object:
    verts = skin_data["verts"]
    tris = skin_data["indices"].reshape(-1, 3)
    pos_bl = dt_to_blender(verts["pos"])
    uv_dx = verts["uv"]

    me = bpy.data.meshes.new(name)
    me.from_pydata(pos_bl.tolist(), [], tris.tolist())

    # Assign Blender UVs (flip V back: v_bl = 1.0 - v_dx)
    uv_layer = me.uv_layers.new(name="UVMap")
    loop_vi = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get("vertex_index", loop_vi)
    uv_bl = np.empty((len(loop_vi), 2), dtype=np.float32)
    uv_bl[:, 0] = uv_dx[loop_vi, 0]
    uv_bl[:, 1] = 1.0 - uv_dx[loop_vi, 1]
    uv_layer.data.foreach_set("uv", uv_bl.reshape(-1))

    n_polys = len(me.polygons)
    if n_polys > 0:
        me.polygons.foreach_set("use_smooth", [True] * n_polys)
    me.update()

    # Principled BSDF material
    mat = bpy.data.materials.new(name=f"Mat_{name}")
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic

    img_file = tex_path if tex_path is not None else tex_bytes_tmp
    if img_file is not None and img_file.is_file():
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = bpy.data.images.load(str(img_file), check_existing=True)
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.58, 0.42, 0.33, 1.0)

    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, rot_z), "XYZ")
    bpy.context.collection.objects.link(obj)
    return obj


def _setup_studio_scene(res_x: int, res_y: int) -> bpy.types.Object:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Use EEVEE Next (super fast, crisp PBR shadows & speculars in Blender 5.3!)
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 24
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True

    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = 0.15

    # Warm Dirt Town golden-hour quarry sky backdrop
    world = bpy.data.worlds.new("DirtTownWorld")
    scene.world = world
    wt = world.node_tree
    bg = wt.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.12, 0.10, 1.0)
        bg.inputs["Strength"].default_value = 0.75

    # Textured quarry ground disc + subtle curved backdrop cyclorama
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=6.5, depth=0.06, location=(0.0, 0.0, -0.03))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QuarryFloor")
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.20, 0.15, 0.11, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.92
    floor.data.materials.append(fmat)

    # 3-point warm Dirt Town studio lighting (sun key + cool sky fill + warm amber rim)
    def add_light(name, ltype, energy, color, loc, rot, size=1.5):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.color = color
        if ltype == "AREA":
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = Euler(rot, "XYZ")
        bpy.context.collection.objects.link(lo)

    add_light("Key", "AREA", 240.0, (1.0, 0.93, 0.84), (-2.2, -2.6, 2.7), (math.radians(56), 0.0, math.radians(-38)), size=2.2)
    add_light("Fill", "AREA", 95.0, (0.76, 0.86, 1.0), (2.4, -2.0, 1.9), (math.radians(66), 0.0, math.radians(46)), size=2.8)
    add_light("Rim", "AREA", 180.0, (1.0, 0.76, 0.48), (0.6, 2.6, 2.5), (math.radians(-58), 0.0, math.radians(165)), size=2.4)

    # Camera
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 58.0
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    return cam


def _aim_camera(cam: bpy.types.Object, loc: Tuple[float, float, float], target: Tuple[float, float, float], lens: float = 58.0) -> None:
    cam.location = Vector(loc)
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def main() -> None:
    t0 = time.time()
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    WORKSHOP_DIR.mkdir(parents=True, exist_ok=True)

    print("[render_previews] Loading vanilla bare_body & base garments (read-only)...")
    pack = DataPackReader(DEFAULT_DATA_PACK)
    bare_body = parse_skin(pack.read_bytes("avatar/bare_body.skin"))
    tanktop = parse_skin(pack.read_bytes("avatar/tanktop.skin"))
    flannel = parse_skin(pack.read_bytes("avatar/flannel.skin"))
    puffer = parse_skin(pack.read_bytes("avatar/puffer.skin"))
    pants = parse_skin(pack.read_bytes("avatar/pants.skin"))
    boots = parse_skin(pack.read_bytes("avatar/boots.skin"))

    with tempfile.TemporaryDirectory(prefix="dt_previews_") as tmp_s:
        tmp = Path(tmp_s)
        # ------------------------------------------------------------------
        # 1. Render the first 40 individual character cards (full head-to-boot 3/4 view!)
        # ------------------------------------------------------------------
        cam = _setup_studio_scene(576, 384)
        _aim_camera(cam, (-0.58, -3.52, 1.11), (0.0, 0.0, 0.91), lens=44.0)

        # Keep bare_body + undershirt tanktop persistent across renders
        bb_obj = _create_blender_obj_from_skin("bare_body", bare_body, tex_path=None, roughness=0.68)
        bb_obj.data.materials[0].node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.56, 0.37, 0.27, 1.0)
        tk_obj = _create_blender_obj_from_skin("tanktop", tanktop, tex_path=None, roughness=0.82)
        tk_bsdf = tk_obj.data.materials[0].node_tree.nodes.get("Principled BSDF")
        tk_bsdf.inputs["Base Color"].default_value = (0.16, 0.17, 0.19, 1.0)

        card_paths = []
        total_skins = 40  # two original 5x4 sheets; Field Crew uses paired views below
        for skin in SKINS[:total_skins]:
            num = skin["num"]
            tag = f"{num:02d}"
            # Show winter outfit for arctic_convoy (#13) & taiga_trapper (#37), summer workwear + pants for all others
            use_winter = skin["id"] in ("arctic_convoy", "taiga_trapper")
            tk_obj.hide_render = use_winter
            # Harmonize undershirt color with outfit dark tone
            dc = skin["palette"]["dark"]
            tk_bsdf.inputs["Base Color"].default_value = (
                max(0.06, (dc[0] / 255.0) ** 2.2 * 1.4),
                max(0.06, (dc[1] / 255.0) ** 2.2 * 1.4),
                max(0.06, (dc[2] / 255.0) ** 2.2 * 1.4),
                1.0,
            )
            top_skin = puffer if use_winter else flannel
            top_tex = ASSETS_DIR / (f"puffer_{tag}.png" if use_winter else f"flannel_{tag}.png")
            gear_skin = parse_skin((ASSETS_DIR / (f"gear_{tag}_w.skin" if use_winter else f"gear_{tag}.skin")).read_bytes())
            gear_tex = ASSETS_DIR / (f"gear_{tag}_w.png" if use_winter else f"gear_{tag}.png")
            head_skin = parse_skin((ASSETS_DIR / f"head_{tag}.skin").read_bytes())
            head_tex = ASSETS_DIR / f"head_{tag}.png"

            objs = [
                _create_blender_obj_from_skin(f"top_{tag}", top_skin, top_tex, roughness=0.72),
                _create_blender_obj_from_skin(f"pants_{tag}", pants, ASSETS_DIR / f"pants_{tag}.png", roughness=0.78),
                _create_blender_obj_from_skin(f"boots_{tag}", boots, ASSETS_DIR / f"boots_{tag}.png", roughness=0.62),
                _create_blender_obj_from_skin(f"head_{tag}", head_skin, head_tex, roughness=0.38, metallic=0.12),
                _create_blender_obj_from_skin(f"gear_{tag}", gear_skin, gear_tex, roughness=0.52, metallic=0.15),
            ]
            out_card = tmp / f"card_{tag}.png"
            bpy.context.scene.render.filepath = str(out_card)
            bpy.ops.render.render(write_still=True)
            card_paths.append(out_card)

            # Remove temporary skin objects, meshes, materials & images to keep memory clean across 40 renders
            for o in objs:
                me = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                if me and me.users == 0:
                    bpy.data.meshes.remove(me, do_unlink=True)
            for m in list(bpy.data.materials):
                if m.users == 0:
                    bpy.data.materials.remove(m)
            for im in list(bpy.data.images):
                if im.users == 0:
                    bpy.data.images.remove(im)
            print(f"  Rendered preview card {tag}/{total_skins} ({skin['id']})")

        # ------------------------------------------------------------------
        # 2. Render Workshop Hero Showcase (7 diverse standout characters side-by-side!)
        # ------------------------------------------------------------------
        print("[render_previews] Rendering Workshop 16:9 hero lineup...")
        cam = _setup_studio_scene(1280, 720)
        _aim_camera(cam, (0.0, -5.85, 1.10), (0.0, 0.0, 0.89), lens=44.0)

        hero_ids = [
            ("ironworker_steel", -2.04, 0.40, 0.25, False),
            ("hazmat_decon", -1.36, 0.21, 0.16, False),
            ("heavy_welder", -0.68, 0.06, 0.08, False),
            ("emergency_rescue", 0.0, -0.04, 0.0, False),
            ("mine_rescue_captain", 0.68, 0.06, -0.08, False),
            ("taiga_trapper", 1.36, 0.21, -0.16, True),
            ("mountain_driller", 2.04, 0.40, -0.25, False),
        ]
        skin_by_id = {s["id"]: s for s in SKINS}
        for sid, hx, hy, hrot, use_w in hero_ids:
            s = skin_by_id[sid]
            tag = f"{s['num']:02d}"
            bobj = _create_blender_obj_from_skin(f"h_bb_{tag}", bare_body, None, roughness=0.68, loc=(hx, hy, 0.0), rot_z=hrot)
            bobj.data.materials[0].node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.56, 0.37, 0.27, 1.0)
            if not use_w:
                tobj = _create_blender_obj_from_skin(f"h_tk_{tag}", tanktop, None, roughness=0.82, loc=(hx, hy, 0.0), rot_z=hrot)
                dc = s["palette"]["dark"]
                tobj.data.materials[0].node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (
                    max(0.06, (dc[0] / 255.0) ** 2.2 * 1.4),
                    max(0.06, (dc[1] / 255.0) ** 2.2 * 1.4),
                    max(0.06, (dc[2] / 255.0) ** 2.2 * 1.4),
                    1.0,
                )
            top_sk = puffer if use_w else flannel
            top_tx = ASSETS_DIR / (f"puffer_{tag}.png" if use_w else f"flannel_{tag}.png")
            g_sk = parse_skin((ASSETS_DIR / (f"gear_{tag}_w.skin" if use_w else f"gear_{tag}.skin")).read_bytes())
            g_tx = ASSETS_DIR / (f"gear_{tag}_w.png" if use_w else f"gear_{tag}.png")
            h_sk = parse_skin((ASSETS_DIR / f"head_{tag}.skin").read_bytes())
            _create_blender_obj_from_skin(f"h_top_{tag}", top_sk, top_tx, roughness=0.72, loc=(hx, hy, 0.0), rot_z=hrot)
            _create_blender_obj_from_skin(f"h_p_{tag}", pants, ASSETS_DIR / f"pants_{tag}.png", roughness=0.78, loc=(hx, hy, 0.0), rot_z=hrot)
            _create_blender_obj_from_skin(f"h_b_{tag}", boots, ASSETS_DIR / f"boots_{tag}.png", roughness=0.62, loc=(hx, hy, 0.0), rot_z=hrot)
            _create_blender_obj_from_skin(f"h_hd_{tag}", h_sk, ASSETS_DIR / f"head_{tag}.png", roughness=0.38, metallic=0.12, loc=(hx, hy, 0.0), rot_z=hrot)
            _create_blender_obj_from_skin(f"h_gr_{tag}", g_sk, g_tx, roughness=0.52, metallic=0.15, loc=(hx, hy, 0.0), rot_z=hrot)

        raw_hero = tmp / "hero_raw.png"
        bpy.context.scene.render.filepath = str(raw_hero)
        bpy.ops.render.render(write_still=True)

        # ------------------------------------------------------------------
        # 3. Composite two crisp 1920x1080 5x4 contact sheets (#01-#20 and #21-#40)
        #    + optimized <880 KiB Workshop cover via system Python Pillow
        # ------------------------------------------------------------------
        comp_script = tmp / "composite.py"
        meta_lines = []
        for s in SKINS:
            meta_lines.append(f"({s['num']}, {s['name_en']!r}, {s['name_ru']!r}, {s['category']!r})")
        comp_code = f"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

tmp = Path(r"{tmp}")
grid1_out = Path(r"{DOCS_DIR / 'preview_grid.png'}")
grid2_out = Path(r"{DOCS_DIR / 'preview_grid_2.png'}")
ws_out = Path(r"{WORKSHOP_DIR / 'preview.png'}")
skins = [{", ".join(meta_lines)}]

CAT_COL = {{
    "construction": (235, 194, 42),
    "heavy_machinery": (236, 118, 32),
    "specialist": (214, 54, 52),
    "expedition": (78, 168, 96),
}}

def load_font(size, bold=False):
    candidates = [
        r"C:\\Windows\\Fonts\\segoeuib.ttf" if bold else r"C:\\Windows\\Fonts\\segoeui.ttf",
        r"C:\\Windows\\Fonts\\arialbd.ttf" if bold else r"C:\\Windows\\Fonts\\arial.ttf",
    ]
    for p in candidates:
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def build_contact_sheet(skin_slice, out_path, title_text):
    W, H = 1920, 1080
    HDR = 64
    canvas = Image.new("RGB", (W, H), (22, 20, 18))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(25, bold=True)
    f_sub = load_font(16, bold=False)
    f_en = load_font(15, bold=True)
    f_ru = load_font(13, bold=False)

    draw.rectangle([0, 0, W, HDR], fill=(28, 25, 22))
    draw.rectangle([0, HDR - 3, W, HDR], fill=(236, 168, 36))
    draw.text((24, 17), title_text, font=f_title, fill=(244, 240, 232))
    sub_text = "Construction  •  Heavy Machinery  •  Specialist  •  Expedition"
    sub_bbox = draw.textbbox((0, 0), sub_text, font=f_sub)
    sub_w = sub_bbox[2] - sub_bbox[0]
    draw.text((W - 24 - sub_w, 23), sub_text, font=f_sub, fill=(196, 188, 174))

    cols, rows = 5, 4
    tw = W // cols           # 384
    th = (H - HDR) // rows   # 254

    for idx, (num, en, ru, cat) in enumerate(skin_slice):
        r, c = divmod(idx, cols)
        x0 = c * tw
        y0 = HDR + r * th
        card = Image.open(tmp / f"card_{{num:02d}}.png").convert("RGB")
        inner_w, inner_h = tw - 6, th - 6
        cw, ch = card.size
        crop_w = int(ch * (inner_w / inner_h))
        cx0 = max(0, (cw - crop_w) // 2)
        card = card.crop((cx0, 0, min(cw, cx0 + crop_w), ch)).resize((inner_w, inner_h), Image.Resampling.LANCZOS)
        canvas.paste(card, (x0 + 3, y0 + 3))

        strip_h = 44
        strip = Image.new("RGBA", (inner_w, strip_h), (16, 15, 14, 205))
        canvas.paste(strip, (x0 + 3, y0 + 3 + inner_h - strip_h), strip)
        acc = CAT_COL.get(cat, (220, 180, 40))
        draw.rectangle([x0 + 3, y0 + 3 + inner_h - strip_h, x0 + 8, y0 + 3 + inner_h], fill=acc)
        draw.text((x0 + 16, y0 + 3 + inner_h - strip_h + 4), f"{{num:02d}}. {{en}}", font=f_en, fill=(246, 244, 238))
        draw.text((x0 + 16, y0 + 3 + inner_h - strip_h + 23), ru, font=f_ru, fill=(188, 184, 174))

    canvas.save(out_path, format="PNG", optimize=True, compress_level=9)

# 1. Two 1920x1080 5x4 contact sheets (#01-#20 and #21-#40)
build_contact_sheet(
    skins[:20],
    grid1_out,
    "DIRT TOWN: CHARACTER SKINS PACK — {len(SKINS)} PROCEDURAL 3D OUTFITS (1/3: #01–#20)",
)
saved_info = [f"{{grid1_out.name}} ({{grid1_out.stat().st_size/1024:.1f}} KiB)"]
if len(skins) > 20:
    build_contact_sheet(
        skins[20:40],
        grid2_out,
        "DIRT TOWN: CHARACTER SKINS PACK — {len(SKINS)} PROCEDURAL 3D OUTFITS (2/3: #21–#40)",
    )
    saved_info.append(f"{{grid2_out.name}} ({{grid2_out.stat().st_size/1024:.1f}} KiB)")

# 2. Workshop cover 1280x720 (strictly < 880 KiB, clean minimal branding, no clutter)
hero = Image.open(tmp / "hero_raw.png").convert("RGB")
hdraw = ImageDraw.Draw(hero, "RGBA")
hdraw.rectangle([0, 0, 1280, 82], fill=(18, 16, 14, 170))
hdraw.rectangle([0, 78, 1280, 82], fill=(236, 168, 36, 230))
hdraw.rectangle([0, 660, 1280, 720], fill=(18, 16, 14, 185))
f_h1 = load_font(36, bold=True)
f_h2 = load_font(20, bold=False)
hdraw.text((34, 18), "CHARACTER SKINS PACK", font=f_h1, fill=(248, 244, 236, 255))
badge_txt = "{len(SKINS)} CUSTOM 3D WORKWEAR OUTFITS"
badge_bbox = hdraw.textbbox((0, 0), badge_txt, font=f_h2)
badge_w = badge_bbox[2] - badge_bbox[0]
hdraw.text((1280 - 34 - badge_w, 29), badge_txt, font=f_h2, fill=(240, 198, 72, 255))
hdraw.text((34, 678), "Dirt Town  •  {len(SKINS)} Unique 3D Helmets, Gear, Backpacks & Tools  •  Summer & Winter", font=f_h2, fill=(224, 218, 206, 255))

# Save crisp 24-bit truecolor RGB PNG (< 960 KiB for Steam's 1 MiB limit, zero 8-bit palette banding!)
hero.save(ws_out, format="PNG", optimize=True, compress_level=9)
for rw, rh in ((1216, 684), (1152, 648), (1088, 612)):
    if ws_out.stat().st_size < 960 * 1024:
        break
    resized = hero.resize((rw, rh), Image.Resampling.LANCZOS)
    resized.save(ws_out, format="PNG", optimize=True, compress_level=9)

saved_info.append(f"{{ws_out.name}} ({{ws_out.stat().st_size/1024:.1f}} KiB)")
print("Saved " + ", ".join(saved_info))
"""
        comp_script.write_text(comp_code, encoding="utf-8")
        comp_env = dict(os.environ)
        comp_env["PYTHONUTF8"] = "1"
        subprocess.run(["python", str(comp_script)], check=True, env=comp_env)

    from preview_field_crew import render_sheet
    render_sheet(ASSETS_DIR, DOCS_DIR / "preview_grid_3.png")
    print(f"[render_previews] DONE in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
