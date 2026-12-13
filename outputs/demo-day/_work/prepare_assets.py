from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parents[3]
SHOTS = ROOT / "outputs/demo-day/screenshots"
OUT = ROOT / "outputs/demo-day/assets"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 2560, 1440

def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))

# ---------- background ----------
base = Image.new("RGB", (W, H), (5, 8, 13))
# very subtle vertical gradient
px = base.load()
for y in range(H):
    t = y / (H - 1)
    c = lerp((6, 10, 16), (3, 6, 10), t)
    for x in range(W):
        px[x, y] = c

# radial green glows
glow = Image.new("RGB", (W, H), (0, 0, 0))
gd = ImageDraw.Draw(glow)
for cx, cy, r, strength in [
    (W - 150, 80, 1100, 46),
    (120, H - 120, 900, 30),
    (W * 0.52, H * 0.45, 700, 12),
]:
    for rr in range(r, 0, -8):
        a = int(strength * (1 - rr / r) ** 2)
        gd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(a // 4, a, max(0, a // 3)))
glow = glow.filter(ImageFilter.GaussianBlur(140))
base = Image.blend(base, Image.blend(base, glow, 0.55), 0.5)

# grid
grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gdr = ImageDraw.Draw(grid)
step = 80
for x in range(0, W, step):
    gdr.line((x, 0, x, H), fill=(120, 190, 160, 10), width=1)
for y in range(0, H, step):
    gdr.line((0, y, W, y), fill=(120, 190, 160, 10), width=1)
base = Image.alpha_composite(base.convert("RGBA"), grid)

# vignette
vig = Image.new("L", (W, H), 0)
vd = ImageDraw.Draw(vig)
for i in range(300):
    a = int(150 * (i / 300) ** 2)
    vd.rectangle((i, i, W - i, H - i), outline=a, width=2)
vig = vig.filter(ImageFilter.GaussianBlur(160))
black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
alpha = vig.point(lambda v: int(v * 0.75))
base = Image.composite(black, base.convert("RGBA"), alpha)

base.convert("RGB").save(OUT / "bg.jpg", quality=93, optimize=True, progressive=True)

# ---------- helpers ----------
def rounded_frame(src, out, size=(1920, 1200), radius=20, border=(52, 78, 62, 255), pad=16):
    im = Image.open(src).convert("RGB")
    # cover crop to target ratio
    tw, th = size
    scale = max(tw / im.width, th / im.height)
    nw, nh = int(im.width * scale + 0.5), int(im.height * scale + 0.5)
    im = im.resize((nw, nh), Image.LANCZOS)
    left = (nw - tw) // 2
    top = (nh - th) // 2
    im = im.crop((left, top, left + tw, top + th)).convert("RGBA")

    mask = Image.new("L", (tw, th), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, tw - 1, th - 1), radius=radius, fill=255)

    canvas = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    # soft shadow
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((pad + 6, pad + 12, pad + tw - 6, pad + th + 12), radius=radius + 4, fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas = Image.alpha_composite(canvas, shadow)
    canvas.paste(im, (pad, pad), mask)

    border_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(border_layer)
    bd.rounded_rectangle((pad, pad, pad + tw - 1, pad + th - 1), radius=radius, outline=border, width=3)
    canvas = Image.alpha_composite(canvas, border_layer)
    canvas.save(out, optimize=True)

# hero: right side of workbench, transparent fade on left
im = Image.open(SHOTS / "workbench-home.png").convert("RGB")
# crop right ~65%, full height
crop_w = int(im.height * 0.84)
hero = im.crop((im.width - crop_w, 0, im.width, im.height)).resize((1260, 1500), Image.LANCZOS).convert("RGBA")
alpha = Image.new("L", hero.size, 0)
ad = ImageDraw.Draw(alpha)
fade_start = 0
fade_end = int(hero.width * 0.48)
for x in range(hero.width):
    if x < fade_start:
        a = 0
    elif x < fade_end:
        a = int(255 * ((x - fade_start) / max(1, fade_end - fade_start)) ** 0.85)
    else:
        a = 255
    ad.line((x, 0, x, hero.height), fill=a)
# add rounded corner mask? keep edge right full
hero.putalpha(alpha)
hero.save(OUT / "hero-workbench.png", optimize=True)

rounded_frame(SHOTS / "workbench-cover.png", OUT / "shot-cover.png")
rounded_frame(SHOTS / "workbench-home.png", OUT / "shot-workbench.png")
rounded_frame(SHOTS / "draw.png", OUT / "shot-draw.png")
rounded_frame(SHOTS / "runner.png", OUT / "shot-runner.png")

# maybe a square crop of cover for demo calibrate tile
im = Image.open(SHOTS / "workbench-cover.png").convert("RGB")
side = min(im.width, im.height)
left = (im.width - side) // 2
top = int((im.height - side) * 0.15)
sq = im.crop((left, top, left + side, top + side)).resize((900, 900), Image.LANCZOS)
rounded_frame_from_im = sq.convert("RGBA")
mask = Image.new("L", (900, 900), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, 899, 899), radius=20, fill=255)
sqc = Image.new("RGBA", (900, 900), (0, 0, 0, 0))
sqc.paste(rounded_frame_from_im, (0, 0), mask)
sqc.save(OUT / "tile-calibrate.png", optimize=True)

print("assets written:", *[p.name for p in sorted(OUT.glob("*"))], sep="\n  ")
