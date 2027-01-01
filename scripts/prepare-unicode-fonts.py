#!/usr/bin/env python3
"""Prepare static, FreeType 2.3-compatible modern Unicode & Emoji fallback TTFs
for NeoticaOS (Android 1.6 Donut / Android 2.2 Froyo / Android 2.3 Gingerbread).

Why preprocessing is required for legacy Android (Skia + FreeType 2.3):
  1. Variable fonts (fvar/gvar/avar/STAT) and color tables (COLR/CPAL/CBDT/SVG)
     are unsupported by Android 1.6-2.3 FreeType 2.3.
  2. Skia's SkScalerContext::charToGlyphID() sums glyph counts across the base
     font and every fallback font in a 16-bit glyph ID space (<= 65,535 total).
     Stock Froyo already uses 52,012 glyphs (leaving 13,523 glyphs of headroom).
     Because legacy Android has no HarfBuzz GSUB shaper, unmapped ligature/ZWJ
     glyphs and multi-component glyf composites waste thousands of glyph IDs.
  3. Instantiating static wght=400 outlines, decomposing OpenMoji composite
     glyphs into simple contours, deduplicating against Android 1.6 stock
     DroidSans + DroidSansFallback, and mapping invisible emoji controls
     (U+FE0E, U+FE0F, U+200D, U+E0020..U+E007F) to a zero-width empty glyph
     keeps all 4 fonts under ~6,900 total glyphs (~1.7 MB) with zero trailing
     tofu boxes on variation selectors.

Requires: python3-fonttools (fontTools >= 4.30)
"""

import argparse
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

UPSTREAM_SOURCES = {
    "noto_sans": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/notosans/"
        "NotoSans%5Bwdth%2Cwght%5D.ttf"
    ),
    "noto_symbols": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssymbols/"
        "NotoSansSymbols%5Bwght%5D.ttf"
    ),
    "noto_symbols2": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssymbols2/"
        "NotoSansSymbols2-Regular.ttf"
    ),
    "openmoji_zip": (
        "https://github.com/hfg-gmuend/openmoji/releases/download/17.0.0/"
        "openmoji-font.zip"
    ),
    "ofl_license": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/notosans/OFL.txt"
    ),
    "openmoji_license": (
        "https://raw.githubusercontent.com/hfg-gmuend/openmoji/master/LICENSE.txt"
    ),
}

DROP_TABLES = [
    "GSUB", "GPOS", "GDEF", "STAT", "DSIG",
    "vhea", "vmtx", "VVAR", "HVAR", "MVAR",
    "fvar", "gvar", "avar",
]

# Invisible format controls mapped to a zero-width empty glyph in OpenMoji-Black.ttf
# so variation selectors (❤️, ⚠️, ✈️), ZWJ sequences (👨‍👩‍👧), and flag tags never draw tofu.
ZERO_WIDTH_CONTROLS = (
    [0x200B, 0x200C, 0x200D, 0x2060, 0xFE0E, 0xFE0F]
    + list(range(0xE0020, 0xE0080))
)

# Max combined glyph budget across ALL fallback fonts (must stay comfortably below
# Froyo's 13,523-glyph remaining headroom under Skia's 65,535 16-bit glyph ID limit).
FROYO_STOCK_GLYPHS = 52012
SKIA_MAX_GLYPHS = 65535
MAX_NEW_GLYPHS = 9000


def download_if_missing(url: str, dest: str) -> str:
    if os.path.isfile(dest) and os.path.getsize(dest) > 0:
        return dest
    print(f"Downloading {url} -> {dest}")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "NeoticaUI-FontPrep/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as out:
        shutil.copyfileobj(resp, out)
    return dest


def load_cmap(ttf_path: str) -> set:
    f = TTFont(ttf_path)
    try:
        return set((f.getBestCmap() or {}).keys())
    finally:
        f.close()


def subset_font(
    in_path: str,
    out_path: str,
    keep_unicodes: set,
    instantiate_wght: int = None,
    decompose_composites: bool = False,
    add_zero_width_controls: bool = False,
) -> tuple:
    f = TTFont(in_path)

    if instantiate_wght is not None and "fvar" in f:
        axes = {}
        for axis in f["fvar"].axes:
            if axis.axisTag == "wdth":
                axes["wdth"] = 100
            elif axis.axisTag == "wght":
                axes["wght"] = instantiate_wght
            else:
                axes[axis.axisTag] = axis.defaultValue
        instancer.instantiateVariableFont(f, axes, inplace=True)

    cmap = set((f.getBestCmap() or {}).keys())
    keep = cmap & keep_unicodes

    opts = Options()
    opts.layout_features = []
    opts.drop_tables += DROP_TABLES
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.notdef_outline = True
    opts.hinting = False

    subsetter = Subsetter(options=opts)
    subsetter.populate(unicodes=keep)
    subsetter.subset(f)

    if decompose_composites:
        glyph_set = f.getGlyphSet()
        glyf = f["glyf"]
        best = f.getBestCmap() or {}
        mapped_gnames = set(best.values())
        for gname in mapped_gnames:
            g = glyf[gname]
            if g.isComposite():
                rec = DecomposingRecordingPen(glyph_set)
                glyph_set[gname].draw(rec)
                pen = TTGlyphPen(None)
                rec.replay(pen)
                glyf[gname] = pen.glyph()

    if add_zero_width_controls:
        best = f.getBestCmap() or {}
        zw_name = best.get(0xFE0F) or best.get(0x200D)
        if not zw_name:
            raise RuntimeError(f"Expected zero-width control glyph (U+FE0F/U+200D) in {in_path}")
        # Ensure the target glyph is truly empty with zero advance width.
        f["hmtx"][zw_name] = (0, 0)
        f["glyf"][zw_name] = TTGlyphPen(None).glyph()
        for table in f["cmap"].tables:
            if table.isUnicode():
                for cp in ZERO_WIDTH_CONTROLS:
                    if cp <= 0xFFFF or table.format == 12:
                        table.cmap[cp] = zw_name

    if decompose_composites or add_zero_width_controls:
        # Save and re-subset once more so orphaned composite component glyphs
        # are pruned cleanly and maxp/loca/cmap are recomputed.
        tmp_path = out_path + ".tmp.ttf"
        f.save(tmp_path)
        f.close()

        f = TTFont(tmp_path)
        opts2 = Options()
        opts2.layout_features = []
        opts2.drop_tables += DROP_TABLES
        opts2.name_IDs = ["*"]
        opts2.name_legacy = True
        opts2.notdef_outline = True
        opts2.hinting = False
        sub2 = Subsetter(options=opts2)
        sub2.populate(unicodes=set((f.getBestCmap() or {}).keys()))
        sub2.subset(f)
        os.remove(tmp_path)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    f.save(out_path)
    num_glyphs = f["maxp"].numGlyphs
    num_cps = len(f.getBestCmap() or {})
    f.close()
    return num_glyphs, num_cps, os.path.getsize(out_path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--aosp-donut-fonts",
        required=True,
        help="Directory containing stock Android 1.6 DroidSans.ttf and DroidSansFallback.ttf",
    )
    parser.add_argument(
        "--cache-dir",
        default=os.path.join(tempfile.gettempdir(), "neotica-font-sources"),
        help="Cache directory for downloaded upstream fonts",
    )
    parser.add_argument(
        "--out-dir",
        default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "fonts")),
        help="Output directory for prepared static TTFs and licenses",
    )
    args = parser.parse_args()

    # 1. Read stock Android 1.6 coverage (which is a strict subset of Froyo 2.2)
    stock_cps = set()
    for name in ("DroidSans.ttf", "DroidSansFallback.ttf"):
        p = os.path.join(args.aosp_donut_fonts, name)
        if not os.path.isfile(p):
            print(f"ERROR: Missing stock font '{p}'", file=sys.stderr)
            return 1
        stock_cps |= load_cmap(p)
    print(f"Loaded Android 1.6 stock coverage: {len(stock_cps)} codepoints")

    # 2. Fetch upstream font sources
    os.makedirs(args.cache_dir, exist_ok=True)
    noto_sans = download_if_missing(
        UPSTREAM_SOURCES["noto_sans"], os.path.join(args.cache_dir, "NotoSans-var.ttf")
    )
    noto_sym = download_if_missing(
        UPSTREAM_SOURCES["noto_symbols"], os.path.join(args.cache_dir, "NotoSansSymbols-var.ttf")
    )
    noto_sym2 = download_if_missing(
        UPSTREAM_SOURCES["noto_symbols2"], os.path.join(args.cache_dir, "NotoSansSymbols2-Regular.ttf")
    )
    openmoji_zip = download_if_missing(
        UPSTREAM_SOURCES["openmoji_zip"], os.path.join(args.cache_dir, "openmoji-font.zip")
    )
    openmoji_ttf = os.path.join(args.cache_dir, "OpenMoji-black-glyf.ttf")
    if not os.path.isfile(openmoji_ttf):
        with zipfile.ZipFile(openmoji_zip) as zf:
            with zf.open("OpenMoji-black-glyf/OpenMoji-black-glyf.ttf") as src, open(openmoji_ttf, "wb") as dst:
                shutil.copyfileobj(src, dst)

    os.makedirs(args.out_dir, exist_ok=True)
    download_if_missing(UPSTREAM_SOURCES["ofl_license"], os.path.join(args.out_dir, "OFL.txt"))
    download_if_missing(
        UPSTREAM_SOURCES["openmoji_license"], os.path.join(args.out_dir, "LICENSE-OpenMoji.txt")
    )

    # 3. Prepare deduplicated static fallback fonts in Skia lookup priority order:
    #    NotoSansFallback -> OpenMoji-Black -> NotoSansSymbols -> NotoSansSymbols2
    covered = set(stock_cps)
    total_glyphs = 0
    total_bytes = 0

    ns_cps = load_cmap(noto_sans) - covered
    g, c, sz = subset_font(
        noto_sans,
        os.path.join(args.out_dir, "NotoSansFallback-Regular.ttf"),
        keep_unicodes=ns_cps,
        instantiate_wght=400,
    )
    covered |= ns_cps
    total_glyphs += g
    total_bytes += sz
    print(f"  NotoSansFallback-Regular.ttf : {sz // 1024:4d} KB | {g:5d} glyphs | {c:5d} codepoints")

    # Exclude BMP Private Use Area (U+E000..U+F8FF) from OpenMoji so OpenMoji extras
    # never collide with Neotica's FH-LTR 2016 abugida script (U+E000..U+E041).
    bmp_pua = set(range(0xE000, 0xF900))
    om_keep = ((load_cmap(openmoji_ttf) - covered) - bmp_pua) | {0xFE0F, 0x200D}
    g, c, sz = subset_font(
        openmoji_ttf,
        os.path.join(args.out_dir, "OpenMoji-Black.ttf"),
        keep_unicodes=om_keep,
        decompose_composites=True,
        add_zero_width_controls=True,
    )
    covered |= load_cmap(os.path.join(args.out_dir, "OpenMoji-Black.ttf"))
    total_glyphs += g
    total_bytes += sz
    print(f"  OpenMoji-Black.ttf           : {sz // 1024:4d} KB | {g:5d} glyphs | {c:5d} codepoints")

    s1_cps = load_cmap(noto_sym) - covered
    g, c, sz = subset_font(
        noto_sym,
        os.path.join(args.out_dir, "NotoSansSymbols-Regular.ttf"),
        keep_unicodes=s1_cps,
        instantiate_wght=400,
    )
    covered |= s1_cps
    total_glyphs += g
    total_bytes += sz
    print(f"  NotoSansSymbols-Regular.ttf  : {sz // 1024:4d} KB | {g:5d} glyphs | {c:5d} codepoints")

    s2_cps = load_cmap(noto_sym2) - covered
    g, c, sz = subset_font(
        noto_sym2,
        os.path.join(args.out_dir, "NotoSansSymbols2-Regular.ttf"),
        keep_unicodes=s2_cps,
    )
    covered |= s2_cps
    total_glyphs += g
    total_bytes += sz
    print(f"  NotoSansSymbols2-Regular.ttf : {sz // 1024:4d} KB | {g:5d} glyphs | {c:5d} codepoints")

    froyo_total = FROYO_STOCK_GLYPHS + total_glyphs
    print(
        f"\nTOTAL: {total_bytes // 1024} KB | {total_glyphs} new glyphs | "
        f"Froyo chain = {froyo_total} / {SKIA_MAX_GLYPHS} "
        f"(headroom: {SKIA_MAX_GLYPHS - froyo_total})"
    )
    if total_glyphs > MAX_NEW_GLYPHS or froyo_total >= SKIA_MAX_GLYPHS:
        print("ERROR: Combined glyph count exceeds Skia 16-bit glyph ID budget!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
