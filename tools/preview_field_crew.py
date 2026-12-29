"""Rebuild only docs/preview_grid_3.png from exported meshes and companion PNGs.

blender --background -noaudio --factory-startup --python-exit-code 1 --python tools/preview_field_crew.py
Optional arguments after --: --assets-dir DIR --cards DIR --out PNG. For typography
only, run with system Python, Pillow and --compose --cards DIR (no Blender needed).
"""
import argparse
import math
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from skin_catalog import SKINS

CREW = [s for s in SKINS if s.get("collection") == "field_crew"]


def render(assets, cards):
    import bpy
    from render_previews import (_setup_studio_scene, _aim_camera, _create_blender_obj_from_skin,
                                 DataPackReader, DEFAULT_DATA_PACK, parse_skin)

    pack = DataPackReader(DEFAULT_DATA_PACK)
    garments = {k: parse_skin(pack.read_bytes(f"avatar/{k}.skin"))
                for k in ("bare_body", "tanktop", "thermal", "flannel", "puffer", "shorts", "pants", "boots")}
    cards.mkdir(parents=True, exist_ok=True)
    for skin in CREW:
        n = skin["num"]
        cam = _setup_studio_scene(960, 820)
        scene = bpy.context.scene
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.exposure = 0.6
        scene.objects["Cylinder"].hide_render = True
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 1.53
        _aim_camera(cam, (0, -4, 1.68), (0, 0, 1.147))
        for winter in (False, True):
            loc = (0.374 if winter else -0.374, 0, 0)
            angle = math.pi - 0.26 if winter else 0.27
            layers = ("thermal", "puffer", "pants") if winter else ("tanktop", "flannel", "shorts")
            for slot in ("bare_body", *layers, "boots", "head", "gear"):
                stem = f"{slot}_{n}" + ("_w" if winter and slot == "gear" else "")
                model = garments.get(slot)
                if model is None:
                    model = parse_skin((assets / f"{stem}.skin").read_bytes())
                texture = None if slot in ("bare_body", "tanktop", "thermal") else assets / f"{stem}.png"
                if texture is not None and not texture.is_file():
                    raise FileNotFoundError(texture)
                obj = _create_blender_obj_from_skin(stem, model, texture, loc=loc, rot_z=angle)
                if slot in ("tanktop", "thermal"):
                    shader = obj.data.materials[0].node_tree.nodes.get("Principled BSDF")
                    shader.inputs["Base Color"].default_value = (0.05, 0.07, 0.10, 1)
        scene.render.filepath = str(cards / f"{n}.png")
        bpy.ops.render.render(write_still=True)


def compose(cards, out):
    from PIL import Image, ImageDraw, ImageFont

    def font(size, bold=False):
        return ImageFont.truetype("segoeuib.ttf" if bold else "segoeui.ttf", size)

    page = Image.new("RGB", (1920, 1080), "#14171c")
    draw = ImageDraw.Draw(page)
    draw.text((24, 16), "DIRT TOWN   /   FIELD CREW", font=font(32, True), fill="#ffcd5d")
    draw.text((491, 22), "CHARACTER SKINS PACK     41–48", font=font(22, True), fill="#f7f5ef")
    draw.text((1894, 36), "SUMMER  /  WINTER      •      ЛЕТО  /  ЗИМА", font=font(20, True), anchor="rm", fill="#bdc8cf")
    colors = {"construction": "#fcc44d", "heavy_machinery": "#fa8444",
              "specialist": "#51d0db", "expedition": "#89cd89"}
    for i, skin in enumerate(CREW):
        x = i % 4 * 480
        y = 76 + i // 4 * 502
        label = skin["category"]
        accent = colors[label]
        with Image.open(cards / f"{skin['num']}.png") as im:
            pair = im.convert("RGBA").resize((472, 403), Image.Resampling.LANCZOS)
        gradient = Image.linear_gradient("L").resize(pair.size)
        bg = Image.composite(Image.new("RGB", pair.size, "#3a4249"), Image.new("RGB", pair.size, "#768089"), gradient)
        bg.paste(pair, mask=pair.getchannel("A"))
        page.paste(bg, (x + 4, y))
        draw.rectangle((x + 4, y + 403, x + 475, y + 493), fill="#22272e")
        draw.rectangle((x + 4, y + 403, x + 9, y + 493), fill=accent)
        draw.text((x + 25, y + 413), str(skin["num"]), fill=accent, font=font(26, True))
        draw.text((x + 76, y + 413), skin["name_en"], fill="#f9fafb", font=font(26, True))
        draw.text((x + 76, y + 451), skin["name_ru"], fill="#cdd3da", font=font(22))
    page.save(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets-dir", type=Path, default=HERE.parent / "assets" / "character_skins")
    parser.add_argument("--out", type=Path, default=HERE.parent / "docs" / "preview_grid_3.png")
    parser.add_argument("--cards", type=Path)
    parser.add_argument("--compose", action="store_true")
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else
                                [] if "bpy" in sys.modules else sys.argv[1:])
    if options.compose:
        if not options.cards:
            parser.error("--compose needs --cards")
        compose(options.cards, options.out)
        return
    render_sheet(options.assets_dir, options.out, options.cards)


def render_sheet(assets, out, cards=None):
    with tempfile.TemporaryDirectory() as tmp:
        cards = (cards or Path(tmp)).resolve()
        render(assets.resolve(), cards)
        subprocess.run(["python", str(Path(__file__).resolve()), "--compose", "--cards", str(cards),
                        "--out", str(out.resolve())], check=True)


if __name__ == "__main__":
    main()
