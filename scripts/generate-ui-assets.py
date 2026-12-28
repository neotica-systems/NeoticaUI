#!/usr/bin/env python3
"""
Regenerates NeoticaUI's shared binary assets (lockscreen emblem & wordmark,
notification shade quick-toggle icons, and mdpi/hdpi Browser & Settings icons).

Requires Pillow (`pip install pillow`).
"""

import math
import os
from PIL import Image, ImageDraw

INDIGO_DEEP = (27, 24, 56)       # #1b1838
INDIGO_DARK = (36, 33, 74)       # #24214a
INDIGO_BASE = (41, 38, 83)       # #292653
INDIGO_LIFT = (58, 54, 115)      # #3a3673
PERIWINKLE = (120, 138, 204)     # #788acc
PERIWINKLE_HI = (164, 182, 255)  # #a4b6ff
WHITE_TINT = (248, 249, 255)     # #f8f9ff


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def rounded_plate(size, ss=8):
    """Neotica indigo rounded-square plate with a periwinkle hairline (scales cleanly from 48px)."""
    n = size * ss
    u = n / 48.0
    plate = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(plate)
    m = int(round(2 * u))
    r = int(round(11 * u))
    grad = Image.new("RGBA", (n, n))
    gp = grad.load()
    for yy in range(n):
        c = lerp(INDIGO_LIFT, INDIGO_DARK, yy / (n - 1))
        for xx in range(n):
            gp[xx, yy] = (c[0], c[1], c[2], 255)
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).rounded_rectangle([m, m, n - m - 1, n - m - 1], radius=r, fill=255)
    plate.paste(grad, (0, 0), mask)
    d.rounded_rectangle([m, m, n - m - 1, n - m - 1], radius=r,
                        outline=PERIWINKLE + (255,), width=max(1, int(round(1.6 * u))))
    hl = Image.new("L", (n, n), 0)
    ImageDraw.Draw(hl).rounded_rectangle([m + int(u), m + int(u), n - m - int(u) - 1, n // 2],
                                         radius=max(1, r - int(u)), fill=26)
    plate.paste(Image.new("RGBA", (n, n), WHITE_TINT + (255,)), (0, 0), hl)
    return plate


def make_browser_icon(path, size=48):
    ss = 8
    n = size * ss
    u = n / 48.0
    img = rounded_plate(size, ss)
    d = ImageDraw.Draw(img)
    cx = cy = n / 2.0
    rad = 14.5 * u
    col = WHITE_TINT + (255,)
    acc = PERIWINKLE_HI + (255,)
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=max(1, int(round(2.2 * u))))
    d.ellipse([cx - rad * 0.48, cy - rad, cx + rad * 0.48, cy + rad], outline=acc, width=max(1, int(round(1.7 * u))))
    d.line([cx, cy - rad, cx, cy + rad], fill=acc, width=max(1, int(round(1.7 * u))))
    d.line([cx - rad, cy, cx + rad, cy], fill=acc, width=max(1, int(round(1.7 * u))))
    for lat in (-0.5, 0.5):
        yy = cy + rad * lat
        half = math.sqrt(max(0.0, 1 - lat * lat)) * rad
        d.line([cx - half, yy, cx + half, yy], fill=acc, width=max(1, int(round(1.4 * u))))
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)


def make_settings_icon(path, size=48):
    ss = 8
    n = size * ss
    u = n / 48.0
    img = rounded_plate(size, ss)
    cx = cy = n / 2.0
    teeth = 8
    r_out = 15.5 * u
    r_root = 11.5 * u
    pts = []
    for i in range(teeth):
        a0 = 2 * math.pi * i / teeth
        step = 2 * math.pi / teeth
        for (frac, rad) in ((-0.30, r_root), (-0.17, r_out), (0.17, r_out), (0.30, r_root)):
            a = a0 + frac * step
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    gear = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gear)
    gd.polygon(pts, fill=WHITE_TINT + (255,))
    gd.ellipse([cx - 6.2 * u, cy - 6.2 * u, cx + 6.2 * u, cy + 6.2 * u], fill=(0, 0, 0, 0))
    img.alpha_composite(gear)
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 3.2 * u, cy - 3.2 * u, cx + 3.2 * u, cy + 3.2 * u], fill=PERIWINKLE_HI + (255,))
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)


def make_lock_emblem(branding_dir, path, size=64):
    emb = Image.open(os.path.join(branding_dir, "neoticaos-emblem.png")).convert("RGBA")
    emb = emb.resize((size, size), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    emb.save(path, optimize=True)


def make_lock_wordmark(branding_dir, path, height=30):
    wm = Image.open(os.path.join(branding_dir, "neoticaos-wordmark.png")).convert("RGBA")
    w, h = wm.size
    wm = wm.resize((max(1, int(round(w * height / h))), height), Image.Resampling.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wm.save(path, optimize=True)


def make_qs_icons(dst_dir, size=24):
    """Generate crisp 8x-supersampled white monochrome icons for notification shade quick toggles."""
    ss = 8
    S = size * ss
    FG = (248, 249, 255, 255)
    CLR = (0, 0, 0, 0)
    cx = cy = S / 2.0

    def new_canvas():
        im = Image.new("RGBA", (S, S), CLR)
        return im, ImageDraw.Draw(im)

    def save_icon(im, name):
        out = im.resize((size, size), Image.Resampling.LANCZOS)
        p = os.path.join(dst_dir, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        out.save(p, optimize=True)

    # 1. Wi-Fi
    im, dr = new_canvas()
    by = S * 0.78
    dot_r = S * 0.085
    dr.ellipse([cx - dot_r, by - dot_r, cx + dot_r, by + dot_r], fill=FG)
    sw = max(2, int(round(S * 0.085)))
    for rad in (S * 0.25, S * 0.42, S * 0.59):
        dr.arc([cx - rad, by - rad, cx + rad, by + rad], start=225, end=315, fill=FG, width=sw)
    save_icon(im, "neotica_ic_qs_wifi.png")

    # 2. Sound
    im, dr = new_canvas()
    dr.polygon([
        (S * 0.14, S * 0.39), (S * 0.31, S * 0.39),
        (S * 0.50, S * 0.22), (S * 0.50, S * 0.78),
        (S * 0.31, S * 0.61), (S * 0.14, S * 0.61),
    ], fill=FG)
    wsw = max(2, int(round(S * 0.075)))
    for rad in (S * 0.17, S * 0.31):
        dr.arc([S * 0.52 - rad, cy - rad, S * 0.52 + rad, cy + rad], start=310, end=50, fill=FG, width=wsw)
    save_icon(im, "neotica_ic_qs_sound.png")

    # 3. Vibrate
    im, dr = new_canvas()
    px0, py0, px1, py1 = S * 0.34, S * 0.20, S * 0.66, S * 0.80
    dr.rounded_rectangle([px0, py0, px1, py1], radius=S * 0.06, outline=FG, width=max(2, int(round(S * 0.075))))
    vsw = max(2, int(round(S * 0.065)))
    dr.line([(S * 0.23, S * 0.30), (S * 0.23, S * 0.70)], fill=FG, width=vsw)
    dr.line([(S * 0.13, S * 0.38), (S * 0.13, S * 0.62)], fill=FG, width=vsw)
    dr.line([(S * 0.77, S * 0.30), (S * 0.77, S * 0.70)], fill=FG, width=vsw)
    dr.line([(S * 0.87, S * 0.38), (S * 0.87, S * 0.62)], fill=FG, width=vsw)
    save_icon(im, "neotica_ic_qs_vibrate.png")

    # 4. Silent
    im, dr = new_canvas()
    dr.polygon([
        (S * 0.14, S * 0.39), (S * 0.31, S * 0.39),
        (S * 0.50, S * 0.22), (S * 0.50, S * 0.78),
        (S * 0.31, S * 0.61), (S * 0.14, S * 0.61),
    ], fill=FG)
    xsw = max(2, int(round(S * 0.08)))
    dr.line([(S * 0.61, S * 0.38), (S * 0.85, S * 0.62)], fill=FG, width=xsw)
    dr.line([(S * 0.85, S * 0.38), (S * 0.61, S * 0.62)], fill=FG, width=xsw)
    save_icon(im, "neotica_ic_qs_silent.png")

    # 5. Brightness
    im, dr = new_canvas()
    sr = S * 0.19
    dr.ellipse([cx - sr, cy - sr, cx + sr, cy + sr], fill=FG)
    rsw = max(2, int(round(S * 0.08)))
    for i in range(8):
        ang = i * math.pi / 4.0
        x0 = cx + S * 0.28 * math.cos(ang)
        y0 = cy + S * 0.28 * math.sin(ang)
        x1 = cx + S * 0.41 * math.cos(ang)
        y1 = cy + S * 0.41 * math.sin(ang)
        dr.line([(x0, y0), (x1, y1)], fill=FG, width=rsw)
    save_icon(im, "neotica_ic_qs_brightness.png")

    # 6. Auto-Rotation
    im, dr = new_canvas()
    rr = S * 0.33
    rsw = max(2, int(round(S * 0.085)))
    dr.arc([cx - rr, cy - rr, cx + rr, cy + rr], start=210, end=350, fill=FG, width=rsw)
    dr.arc([cx - rr, cy - rr, cx + rr, cy + rr], start=30, end=170, fill=FG, width=rsw)
    dr.polygon([(S * 0.84, S * 0.46), (S * 0.68, S * 0.34), (S * 0.88, S * 0.26)], fill=FG)
    dr.polygon([(S * 0.16, S * 0.54), (S * 0.32, S * 0.66), (S * 0.12, S * 0.74)], fill=FG)
    save_icon(im, "neotica_ic_qs_rotation.png")

    # 7. Settings gear
    im, dr = new_canvas()
    pts = []
    teeth = 8
    r_out, r_in = S * 0.42, S * 0.30
    for i in range(teeth * 2):
        a0 = (i * math.pi / teeth) - 0.14
        a1 = (i * math.pi / teeth) + 0.14
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(a0), cy + r * math.sin(a0)))
        pts.append((cx + r * math.cos(a1), cy + r * math.sin(a1)))
    dr.polygon(pts, fill=FG)
    hr = S * 0.15
    dr.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=CLR)
    save_icon(im, "neotica_ic_qs_settings.png")


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    branding = os.path.join(root, "branding")

    make_lock_emblem(branding, os.path.join(root, "lockscreen/res/drawable/neotica_lock_emblem.png"))
    make_lock_wordmark(branding, os.path.join(root, "lockscreen/res/drawable/neotica_lock_wordmark.png"))
    make_qs_icons(os.path.join(root, "quicktoggles/res/drawable"))

    for density, size in (("mdpi", 48), ("hdpi", 72)):
        make_browser_icon(os.path.join(root, "icons", density, "ic_launcher_browser.png"), size=size)
        make_settings_icon(os.path.join(root, "icons", density, "ic_launcher_settings.png"), size=size)

    print("NeoticaUI shared assets generated in %s" % root)


if __name__ == "__main__":
    main()
