"""Banner and animations for the README and the Pages site, from frames already rendered under build/:

    /opt/venv/bin/python tools/make_readme_media.py [banner] [turntable] [assembly] [exploded] [flow] [heat]

    docs/readme/banner.jpg        hero render with the wordmark set into it
    docs/readme/turntable.gif     the rendered camera arc, there and back
    docs/readme/assembly.gif      the exploded view closing up (also docs/media/assembly.mp4 for the site)
    docs/readme/flow.gif          coolant paths through the 4090 block's gyroid core
    docs/readme/heat.gif          simulated metal temperature spreading from the die

GIF because a README shows nothing else that moves; each is kept small with a per-clip palette.
"""
import pathlib
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
B = ROOT / "build"
OUT = ROOT / "docs" / "readme"
FONTS = ROOT / "media" / "fonts"
TMP = B / "readme_tmp"


def font(kind, size):
    if kind == "display":
        f = ImageFont.truetype(str(FONTS / "BodoniModa.ttf"), size)
        try:
            f.set_variation_by_axes([28, 600])
        except Exception:  # noqa: BLE001
            pass
        return f
    if kind == "italic":
        f = ImageFont.truetype(str(FONTS / "BodoniModa-Italic.ttf"), size)
        try:
            f.set_variation_by_axes([28, 500])
        except Exception:  # noqa: BLE001
            pass
        return f
    return ImageFont.truetype(str(FONTS / "IBMPlexMono-Regular.ttf"), size)


def spaced(d, xy, text, fnt, fill, gap):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill, anchor="ls")
        x += d.textlength(ch, font=fnt) + gap
    return x


def banner():
    # V2 is the default build; V1's hero_wide has the same framing and stands in if V2 has not been rendered
    p = B / "stills" / "v2_hero_wide.png"
    src = Image.open(p if p.exists() else B / "stills" / "hero_wide.png").convert("RGB")   # 1920 x 1080; the machine spans x ~1011-1687, y ~132-979
    k = 0.66
    small = src.resize((round(1920 * k), round(1080 * k)), Image.LANCZOS)     # 1267 x 713
    y0 = round(132 * k) - 42
    small = small.crop((0, y0, small.width, y0 + 640))
    im = Image.new("RGB", (1600, 640))
    left = 1600 - small.width
    im.paste(small.crop((0, 0, 1, 640)).resize((left, 640)), (0, 0))          # run the plain ground on to the left edge
    im.paste(small, (left, 0))
    # darken the left half a little so the type sits on plain ground
    veil = Image.new("L", im.size, 0)
    dv = ImageDraw.Draw(veil)
    for x in range(960):
        dv.line([(x, 0), (x, 640)], fill=int(165 * (1 - x / 960) ** 1.2))
    im = Image.composite(Image.new("RGB", im.size, (5, 8, 11)), im, veil)
    d = ImageDraw.Draw(im)
    spaced(d, (84, 226), "METAL-PRINTED SFF  ·  DESIGN STUDY", font("mono", 19), (143, 163, 181), 3.4)
    spaced(d, (78, 380), "MARROW", font("display", 168), (241, 245, 248), 8)
    f_it = font("italic", 46)
    x = 84
    d.text((x, 452), "Printed bone. ", font=f_it, fill=(241, 245, 248), anchor="ls")
    x += d.textlength("Printed bone. ", font=f_it)
    d.text((x, 452), "Liquid marrow.", font=f_it, fill=(255, 95, 122), anchor="ls")
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / "banner.jpg", quality=88, optimize=True, progressive=True)
    print("banner", im.size, round((OUT / "banner.jpg").stat().st_size / 1e3), "kB")


def gif(frames, name, fps, colors=128, scale=5):
    """frames: list of PIL images (already cropped and sized), written through ffmpeg with one palette for the clip."""
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    for i, f in enumerate(frames):
        f.save(TMP / f"{i:04d}.png")
    out = OUT / f"{name}.gif"
    vf = f"split[a][b];[a]palettegen=max_colors={colors}:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale={scale}:diff_mode=rectangle"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(TMP / "%04d.png"), "-vf", vf, "-loop", "0", str(out)], check=True)
    shutil.rmtree(TMP)
    print(name + ".gif", frames[0].size, len(frames), "frames", round(out.stat().st_size / 1e6, 2), "MB")
    return out


def turntable():
    fs = sorted((B / "orbit").glob("orbit_*.png"))[::3]
    box = (520, 20, 1270, 700)                                # the machine, which sits right of centre in these frames
    ims = [Image.open(f).convert("RGB").crop(box).resize((432, 392), Image.LANCZOS) for f in fs]
    seq = [ims[0]] * 3 + ims + [ims[-1]] * 3 + ims[-2:0:-1]   # there, hold, and back
    gif(seq, "turntable", 9, colors=112)


# The exploded camera frames more floor than machine. This box (in the 1280 x 720 frame of the assembly sequence)
# holds every part at full separation and stops short of the lit patch of floor at the far right.
ASM_BOX = (190, 4, 1046, 669)


def asm_frames(size):
    fs = sorted((B / "assembly").glob("asm_*.png"))
    return [Image.open(f).convert("RGB").crop(ASM_BOX).resize(size, Image.LANCZOS) for f in fs]


def exploded_stills():
    """docs/media/exploded.jpg (same framing as the assembly loop) and exploded_top.jpg (cropped to its content)."""
    src = B / "stills" / "exploded_front.png"                 # 1920 x 1080, same camera as the sequence
    if src.exists():
        k = Image.open(src).width / 1280.0
        im = Image.open(src).convert("RGB").crop(tuple(round(v * k) for v in ASM_BOX))
        im.save(ROOT / "docs" / "media" / "exploded.jpg", quality=90, optimize=True)
        print("exploded.jpg", im.size)
    src = B / "stills" / "exploded_top.png"
    if src.exists():
        import numpy as np
        im = Image.open(src).convert("RGB")
        m = np.asarray(im.convert("L")).astype(float) > 80
        cols, rws = np.where(m.sum(0) > 8)[0], np.where(m.sum(1) > 8)[0]
        box = (max(0, cols.min() - 110), max(0, rws.min() - 60), min(im.width, cols.max() + 24), min(im.height, rws.max() + 70))
        im = im.crop(box)
        im.save(ROOT / "docs" / "media" / "exploded_top.jpg", quality=90, optimize=True)
        print("exploded_top.jpg", im.size)


def assembly():
    ims = asm_frames((644, 500))
    if not ims:
        print("no assembly frames yet")
        return
    seq = [ims[0]] * 10 + ims + [ims[-1]] * 16                # hold exploded, close up, hold assembled
    gif(seq, "assembly", 12, colors=128)
    # the site gets a small looping video instead: sharper and a tenth of the size
    big = asm_frames((856, 664))
    seq = [big[0]] * 14 + big + [big[-1]] * 22
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)
    for i, f in enumerate(seq):
        f.save(TMP / f"{i:04d}.png")
    out = ROOT / "docs" / "media" / "assembly.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "16", "-i", str(TMP / "%04d.png"), "-c:v", "libx264", "-preset", "slow",
                    "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(out)], check=True)
    shutil.rmtree(TMP)
    seq[0].save(ROOT / "docs" / "media" / "assembly_poster.jpg", quality=84)
    print("assembly.mp4", round(out.stat().st_size / 1e6, 2), "MB")


def plate(folder, name, box, size, step, fps, colors):
    fs = sorted((B / "simviz" / folder).glob("f_*.png"))[::step]
    ims = [Image.open(f).convert("RGB").crop(box).resize(size, Image.LANCZOS) for f in fs]
    gif(ims + [ims[-1]] * 6, name, fps, colors=colors, scale=4)


def main():
    todo = sys.argv[1:] or ["banner", "turntable", "assembly", "exploded", "flow", "heat"]
    OUT.mkdir(parents=True, exist_ok=True)
    if "banner" in todo:
        banner()
    if "turntable" in todo:
        turntable()
    if "assembly" in todo:
        assembly()
    if "exploded" in todo:
        exploded_stills()
    if "flow" in todo:
        plate("sim_flow", "flow", (290, 10, 990, 710), (384, 384), 4, 10, 80)
    if "heat" in todo:
        plate("sim_heat", "heat", (120, 30, 1160, 690), (624, 396), 3, 12, 96)


if __name__ == "__main__":
    main()
