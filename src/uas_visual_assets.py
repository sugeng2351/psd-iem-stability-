"""Visual Engine & Pre-Rendered Assets for PSD UAS Video (Referensi Collage Style).

Implements the visual grammar measured from referensi.mp4:
- Procedural crumpled-paper grounds (yellow #D6D338, crimson #6F1111, white #ECEAE3, dark #121318)
- Kinetic uppercase impact headlines with thick black stroke + overshoot spring
- Navy full-width statement banners (#102F78)
- Bottom contrasting subtitle highlight pills (title-safe)
- Framed cards with hard drop shadow, translucent yellow highlighter sweeps, vector badges
- Real figure panel crops from outputs/figures/fig1..fig4
- Native PIL animated Z-plane unit circle, impulse response stems, and live 24fps WAV oscilloscope+FFT
"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = PROJECT_ROOT / "outputs" / "figures"
STAGE_DIR = PROJECT_ROOT / "outputs" / "video" / "_uas_stage"
PAPER_CACHE_DIR = STAGE_DIR / "papers"

W, H = 1920, 1080

# Colors (measured from referensi.mp4 + clean accent system)
COL_YELLOW_BASE = (214, 211, 56)    # #D6D338
COL_CRIMSON_BASE = (111, 17, 17)    # #6F1111
COL_WHITE_BASE = (236, 234, 227)    # #ECEAE3
COL_DARK_BASE = (18, 19, 24)        # #121318

COL_NAVY = (16, 47, 120)            # #102F78
COL_HIGHLIGHT = (247, 234, 72)      # #F7EA48
COL_INK = (20, 22, 28)
COL_WHITE = (255, 255, 255)
COL_SLATE = (71, 85, 105)
COL_BLUE = (22, 104, 227)           # #1668E3
COL_GREEN = (22, 163, 74)           # #16A34A
COL_RED = (220, 38, 38)             # #DC2626
COL_ORANGE = (234, 88, 12)          # #EA580C

# Fonts
FONT_DIR = Path(r"C:\Windows\Fonts")
_FONT_PATHS = {
    "impact": FONT_DIR / "impact.ttf",
    "black": FONT_DIR / "seguibl.ttf",
    "arialb": FONT_DIR / "arialbd.ttf",
    "bold": FONT_DIR / "segoeuib.ttf",
    "reg": FONT_DIR / "segoeui.ttf",
    "monob": FONT_DIR / "consolab.ttf",
    "mono": FONT_DIR / "consola.ttf",
}


@lru_cache(maxsize=128)
def get_font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    p = _FONT_PATHS.get(kind, _FONT_PATHS["bold"])
    if not p.exists():
        p = _FONT_PATHS["bold"]
    return ImageFont.truetype(str(p), size=size)


# Easing curves
def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def ease_out_back(t: float, s: float = 1.70158) -> float:
    t = clamp01(t)
    t1 = t - 1.0
    return 1.0 + (s + 1.0) * (t1 ** 3) + s * (t1 ** 2)


# ---------------------------------------------------------------------------
# Procedural Crumpled-Paper Textures (cached PNGs on disk & RAM)
# ---------------------------------------------------------------------------
def _generate_crumpled_paper(base_rgb: tuple[int, int, int], seed: int, is_dark: bool = False) -> Image.Image:
    """Fast vectorized Voronoi-ridge crumpled paper texture at 1920x1080."""
    rng = np.random.default_rng(seed)
    # Generate at 1/2 resolution (960x540) then bilinear upscale for smooth paper creases + sharp grain
    sw, sh = 960, 540
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)

    if is_dark:
        arr = np.zeros((sh, sw, 3), dtype=np.float32)
        arr[:] = np.array(base_rgb, dtype=np.float32)
        # Subtle radial studio lift at center
        dist = np.sqrt(((xx - sw * 0.5) / sw) ** 2 + ((yy - sh * 0.45) / sh) ** 2)
        lift = np.clip(1.0 - dist * 1.4, 0.0, 1.0) * 14.0
        arr += lift[..., None]
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BILINEAR)
        full = np.array(img, dtype=np.float32)
        grain = rng.normal(0.0, 3.2, (H, W, 1)).astype(np.float32)
        return Image.fromarray(np.clip(full + grain, 0, 255).astype(np.uint8))

    # Multi-scale organic crumpled-paper folds (soft irregular facets + creases)
    n_pts = 42
    px = rng.uniform(0, sw, n_pts).astype(np.float32)
    py = rng.uniform(0, sh, n_pts).astype(np.float32)
    # Distort coordinates with smooth low-frequency warps so facets look organically folded, not geometric
    wx = xx + np.sin(yy * 0.015 + rng.uniform(0, 6.28)) * 34.0 + np.cos(xx * 0.011) * 24.0
    wy = yy + np.cos(xx * 0.014 + rng.uniform(0, 6.28)) * 34.0 + np.sin(yy * 0.012) * 24.0

    d1 = np.full((sh, sw), 1e9, dtype=np.float32)
    d2 = np.full((sh, sw), 1e9, dtype=np.float32)
    idx1 = np.zeros((sh, sw), dtype=np.int32)

    for i in range(n_pts):
        dist = np.sqrt((wx - px[i]) ** 2 + (wy - py[i]) ** 2)
        mask1 = dist < d1
        d2 = np.where(mask1, d1, np.minimum(d2, dist))
        idx1 = np.where(mask1, i, idx1)
        d1 = np.where(mask1, dist, d1)

    ridge = np.exp(-np.abs(d2 - d1) / 14.0)
    facet_shade = rng.uniform(-5.5, 5.5, n_pts).astype(np.float32)[idx1]

    # Broad diagonal paper waves
    ang1 = rng.uniform(0.3, 1.2)
    ang2 = ang1 + 1.15
    wave = (
        np.sin((xx * math.cos(ang1) + yy * math.sin(ang1)) * 0.014 + rng.uniform(0, 6.28)) * 6.0
        + np.sin((xx * math.cos(ang2) + yy * math.sin(ang2)) * 0.028 + rng.uniform(0, 6.28)) * 3.5
    )

    # Combine lighting delta subtly (authentic paper creases without harsh polygon grid)
    dx = np.roll(ridge, -4, axis=1) - np.roll(ridge, 4, axis=1)
    dy = np.roll(ridge, -4, axis=0) - np.roll(ridge, 4, axis=0)
    delta = facet_shade + wave - ridge * 10.5 + (dx + dy) * 18.0

    arr = np.zeros((sh, sw, 3), dtype=np.float32)
    arr[:] = np.array(base_rgb, dtype=np.float32)
    arr += delta[..., None]

    # Subtle vignette toward edges
    vdist = np.sqrt(((xx - sw * 0.5) / (sw * 0.72)) ** 2 + ((yy - sh * 0.5) / (sh * 0.72)) ** 2)
    arr -= np.clip(vdist - 0.58, 0.0, 1.0)[..., None] * 14.0

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BILINEAR)
    full = np.array(img, dtype=np.float32)
    grain = rng.normal(0.0, 3.6, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(full + grain, 0, 255).astype(np.uint8))


_PAPER_MEM: dict[tuple[str, int], Image.Image] = {}


def get_ground(kind: str = "yellow", variant: int = 0) -> Image.Image:
    """Return a fresh copy of the requested 1920x1080 procedural paper ground."""
    variant = variant % 2
    key = (kind, variant)
    if key in _PAPER_MEM:
        return _PAPER_MEM[key].copy()

    PAPER_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = PAPER_CACHE_DIR / f"paper_{kind}_{variant}.png"
    if cache_file.exists():
        im = Image.open(cache_file).convert("RGB")
        _PAPER_MEM[key] = im
        return im.copy()

    cfg = {
        "yellow": (COL_YELLOW_BASE, 101 + variant * 7, False),
        "crimson": (COL_CRIMSON_BASE, 202 + variant * 7, False),
        "white": (COL_WHITE_BASE, 303 + variant * 7, False),
        "dark": (COL_DARK_BASE, 404 + variant * 7, True),
    }
    base, seed, is_dark = cfg.get(kind, cfg["yellow"])
    im = _generate_crumpled_paper(base, seed=seed, is_dark=is_dark)
    im.save(cache_file, optimize=False)
    _PAPER_MEM[key] = im
    return im.copy()


# ---------------------------------------------------------------------------
# Real Figure Cropping (fig1..fig4)
# ---------------------------------------------------------------------------
def _longest_white_gap(counts_1d: np.ndarray, offset: int, fallback: int) -> int:
    """Return the midpoint of the widest zero-pixel (pure-white) band inside counts_1d."""
    best_w, best_mid = 0, fallback
    in_g, gs = False, 0
    for i, val in enumerate(counts_1d):
        if val == 0 and not in_g:
            in_g, gs = True, i
        elif val > 0 and in_g:
            in_g = False
            if (i - gs) > best_w:
                best_w = i - gs
                best_mid = offset + (gs + i - 1) // 2
    if in_g and (len(counts_1d) - gs) > best_w:
        best_mid = offset + (gs + len(counts_1d) - 1) // 2
    return best_mid


@lru_cache(maxsize=32)
def get_figure_panel(fig_name: str, panel: str, target_w: int, target_h: int | None = None) -> Image.Image:
    """Crop panel a/b/c/d from fig0..fig4 using widest-whitespace split (strip-aware for titles), auto-trim, and resize."""
    path = FIG_DIR / fig_name
    with Image.open(path) as im:
        im = im.convert("RGB")
        if panel == "full":
            crop = im
        else:
            arr_full = np.asarray(im)
            nw = np.any(arr_full < 245, axis=2)
            row_sum = nw.sum(axis=1)
            gap_y = _longest_white_gap(row_sum[1380:1540], 1380, 1482)
            y_top = 140
            if panel in ("a", "b"):
                y_split = 320
                gx_title = _longest_white_gap(nw[y_top:y_split, 1850:2450].sum(axis=0), 1850, 2240)
                gx_axes = _longest_white_gap(nw[y_split:gap_y, 1850:2450].sum(axis=0), 1850, 2200)
                if gx_title == gx_axes:
                    box = (10, y_top, gx_axes, gap_y) if panel == "a" else (gx_axes, y_top, im.width - 10, gap_y)
                    crop = im.crop(box)
                elif panel == "a":
                    right_x = max(gx_title, gx_axes)
                    crop = Image.new("RGB", (right_x - 10, gap_y - y_top), COL_WHITE)
                    crop.paste(im.crop((10, y_top, gx_title, y_split)), (0, 0))
                    crop.paste(im.crop((10, y_split, gx_axes, gap_y)), (0, y_split - y_top))
                else:
                    left_x = min(gx_title, gx_axes)
                    crop = Image.new("RGB", ((im.width - 10) - left_x, gap_y - y_top), COL_WHITE)
                    crop.paste(im.crop((gx_title, y_top, im.width - 10, y_split)), (gx_title - left_x, 0))
                    crop.paste(im.crop((gx_axes, y_split, im.width - 10, gap_y)), (gx_axes - left_x, y_split - y_top))
            else:
                gx_bot = _longest_white_gap(nw[gap_y:im.height - 10, 1850:2450].sum(axis=0), 1850, 2200)
                box = (10, gap_y, gx_bot, im.height - 10) if panel == "c" else (gx_bot, gap_y, im.width - 10, im.height - 10)
                crop = im.crop(box)
        # Trim excess pure-white padding around subplot while keeping a clean margin
        arr = np.asarray(crop)
        mask = np.any(arr < 246, axis=2)
        ys, xs = np.where(mask)
        if len(xs) > 0 and len(ys) > 0:
            x0 = max(0, int(xs.min()) - 24)
            y0 = max(0, int(ys.min()) - 22)
            x1 = min(crop.width, int(xs.max()) + 24)
            y1 = min(crop.height, int(ys.max()) + 22)
            crop = crop.crop((x0, y0, x1, y1))
        cw, ch = crop.size
        if target_h is None:
            target_h = int(round(ch * (target_w / cw)))
        else:
            scale = min(target_w / cw, target_h / ch)
            target_w = int(round(cw * scale))
            target_h = int(round(ch * scale))
        return crop.resize((target_w, target_h), Image.Resampling.LANCZOS)


def paste_centered(
    img: Image.Image,
    panel_img: Image.Image,
    box: tuple[int, int, int, int],
    bottom_reserve: int = 0,
) -> tuple[int, int]:
    """Center panel_img inside a card's inner box (x0, y0, x1, y1), reserving optional bottom caption space."""
    x0, y0, x1, y1 = box
    avail_w = max(1, x1 - x0)
    avail_h = max(1, (y1 - bottom_reserve) - y0)
    px = x0 + (avail_w - panel_img.width) // 2
    py = y0 + (avail_h - panel_img.height) // 2
    img.paste(panel_img, (px, py))
    return px, py


# ---------------------------------------------------------------------------
# Typography & Collage Primitives
# ---------------------------------------------------------------------------
def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, stroke_width: int = 0) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        test = f"{cur} {w}".strip()
        tw, _ = _text_size(draw, test, font)
        if tw <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_kinetic_headline(
    img: Image.Image,
    text: str,
    cx: int,
    cy: int,
    size: int = 96,
    fill: tuple[int, int, int] = COL_WHITE,
    stroke: tuple[int, int, int] = (12, 12, 16),
    stroke_w: int = 7,
    progress: float = 1.0,
    font_kind: str = "impact",
    max_w: int = 1600,
) -> None:
    """Referensi-style giant uppercase impact headline with stroke + shadow + overshoot scale."""
    if progress <= 0.01:
        return
    scale = 0.72 + 0.28 * ease_out_back(progress, s=1.4) if progress < 1.0 else 1.0
    eff_size = max(20, int(round(size * scale)))
    font = get_font(font_kind, eff_size)
    draw = ImageDraw.Draw(img)
    lines = text.split("\n") if "\n" in text else wrap_text(draw, text, font, max_w)
    while eff_size > 20 and any(_text_size(draw, ln, font, stroke_width=stroke_w)[0] > max_w for ln in lines):
        eff_size -= 2
        font = get_font(font_kind, eff_size)
        if "\n" not in text:
            lines = wrap_text(draw, text, font, max_w)

    line_h = int(eff_size * 1.12)
    total_h = line_h * len(lines)
    y0 = cy - total_h // 2

    for i, ln in enumerate(lines):
        tw, th = _text_size(draw, ln, font, stroke_width=stroke_w)
        tx = cx - tw // 2
        ty = y0 + i * line_h
        # Drop shadow
        draw.text((tx + 6, ty + 8), ln, font=font, fill=(10, 10, 12), stroke_width=stroke_w, stroke_fill=(10, 10, 12))
        # Main stroked glyph
        draw.text((tx, ty), ln, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=stroke)


def draw_navy_banner(
    img: Image.Image,
    text: str,
    cy: int = 835,
    h: int = 104,
    max_w: int = 1680,
    progress: float = 1.0,
    bg: tuple[int, int, int] = COL_NAVY,
    fg: tuple[int, int, int] = COL_WHITE,
    font_size: int = 56,
) -> None:
    """Signature referensi.mp4 bold navy bar with uppercase white headline."""
    if progress <= 0.02:
        return
    p = ease_out_cubic(progress)
    draw = ImageDraw.Draw(img)
    cur_size = font_size
    font = get_font("black", cur_size)
    tw, th = _text_size(draw, text, font)
    while cur_size > 20 and tw > max_w - 96:
        cur_size -= 2
        font = get_font("black", cur_size)
        tw, th = _text_size(draw, text, font)
    box_w = min(max_w, max(620, tw + 96))
    cur_w = int(box_w * p)
    x0 = (W - cur_w) // 2
    y0 = cy - h // 2
    draw.rectangle((x0 + 8, y0 + 10, x0 + cur_w + 8, y0 + h + 10), fill=(12, 14, 22))
    draw.rectangle((x0, y0, x0 + cur_w, y0 + h), fill=bg)
    if p > 0.45 and cur_w >= tw + 40:
        bbox = draw.textbbox((0, 0), text, font=font)
        tx = (W - (bbox[2] - bbox[0])) // 2 - bbox[0]
        ty = cy - (bbox[1] + bbox[3]) // 2
        draw.text((tx, ty), text, font=font, fill=fg)


def draw_subtitle_pill(
    img: Image.Image,
    text: str,
    ground: str = "yellow",
    y: int = 974,
) -> None:
    """Referensi-style bottom contrasting highlight strip inside title-safe zone."""
    if not text:
        return
    styles = {
        "yellow": ((122, 16, 16), (247, 234, 72)),
        "crimson": ((247, 234, 72), (94, 11, 11)),
        "white": ((26, 28, 36), (255, 255, 255)),
        "dark": ((247, 234, 72), (18, 19, 24)),
    }
    bg, fg = styles.get(ground, styles["yellow"])
    draw = ImageDraw.Draw(img)
    font = get_font("bold", 34)
    lines = wrap_text(draw, text, font, 1420)[:2]
    pad_x, pad_y = 26, 12
    line_h = 42
    max_lw = max(_text_size(draw, ln, font)[0] for ln in lines)
    box_w = max_lw + pad_x * 2
    box_h = len(lines) * line_h + pad_y * 2 - 6
    x0 = (W - box_w) // 2
    y0 = y - box_h // 2

    # Crisp hard drop shadow + highlight bar
    draw.rounded_rectangle((x0 + 4, y0 + 5, x0 + box_w + 4, y0 + box_h + 5), radius=8, fill=(12, 12, 15))
    draw.rounded_rectangle((x0, y0, x0 + box_w, y0 + box_h), radius=8, fill=bg)
    for i, ln in enumerate(lines):
        lw, lh = _text_size(draw, ln, font)
        draw.text(((W - lw) // 2, y0 + pad_y + i * line_h - 3), ln, font=font, fill=fg)


def draw_framed_card(
    img: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    bg: tuple[int, int, int] = COL_WHITE,
    border: tuple[int, int, int] = (24, 24, 28),
    border_w: int = 4,
    shadow: int = 12,
    radius: int = 14,
    header_color: tuple[int, int, int] | None = None,
    header_text: str | None = None,
    header_fg: tuple[int, int, int] = COL_WHITE,
    header_h: int = 54,
) -> tuple[int, int, int, int]:
    """Draw a sharp editorial card with hard shadow and optional header strip. Returns inner content box."""
    draw = ImageDraw.Draw(img)
    if shadow > 0:
        draw.rounded_rectangle(
            (x + shadow, y + shadow, x + w + shadow, y + h + shadow),
            radius=radius,
            fill=(16, 18, 24),
        )
    draw.rounded_rectangle((x, y, x + w, y + h), radius=radius, fill=bg, outline=border, width=border_w)
    top_y = y + border_w
    if header_color is not None:
        draw.rounded_rectangle((x + border_w, y + border_w, x + w - border_w, y + header_h), radius=max(2, radius - 4), fill=header_color)
        draw.rectangle((x + border_w, y + header_h - 10, x + w - border_w, y + header_h), fill=header_color)
        if header_text:
            h_sz = 26
            f = get_font("bold", h_sz)
            while h_sz > 16 and _text_size(draw, header_text, f)[0] > w - 44:
                h_sz -= 1
                f = get_font("bold", h_sz)
            bbox = draw.textbbox((0, 0), header_text, font=f)
            ty = y + (header_h - (bbox[1] + bbox[3])) // 2
            draw.text((x + 22, ty), header_text, font=f, fill=header_fg)
        top_y = y + header_h + 6
    return (x + 18, top_y + 10, x + w - 18, y + h - 16)


def draw_highlighter_sweep(
    img: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    progress: float = 1.0,
    color: tuple[int, int, int, int] = (247, 234, 72, 118),
) -> None:
    """Translucent marker sweep across an area."""
    if progress <= 0.02:
        return
    cur_w = max(4, int(w * ease_out_cubic(progress)))
    overlay = Image.new("RGBA", (cur_w, h), color)
    img_rgba = img.convert("RGBA")
    img_rgba.alpha_composite(overlay, (x, y))
    img.paste(img_rgba.convert("RGB"))


def draw_top_chrome(img: Image.Image, part_num: int, part_title: str, t_global: float, total_dur: float, ground: str = "yellow") -> None:
    """Clean 9-segment progress bar + compact monospace part tag inside action-safe top bar."""
    draw = ImageDraw.Draw(img)
    bar_x0, bar_y, bar_h = 84, 28, 8
    seg_gap = 8
    total_bar_w = 1120
    seg_w = (total_bar_w - seg_gap * 8) // 9

    track_col = (255, 255, 255, 90) if ground in ("crimson", "dark") else (20, 22, 28, 55)
    fill_col = COL_HIGHLIGHT if ground in ("crimson", "dark") else COL_NAVY
    text_col = COL_WHITE if ground in ("crimson", "dark") else COL_INK
    pill_bg = (25, 27, 34) if ground in ("crimson", "dark") else COL_WHITE
    pill_fg = COL_HIGHLIGHT if ground in ("crimson", "dark") else COL_NAVY

    # Draw 9 segmented progress bars
    ov = Image.new("RGBA", (total_bar_w, bar_h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(9):
        sx = i * (seg_w + seg_gap)
        od.rounded_rectangle((sx, 0, sx + seg_w, bar_h), radius=4, fill=track_col)
        if i + 1 < part_num:
            od.rounded_rectangle((sx, 0, sx + seg_w, bar_h), radius=4, fill=fill_col + (255,))
        elif i + 1 == part_num:
            # Partial fill inside current part based on global time progress
            od.rounded_rectangle((sx, 0, sx + seg_w, bar_h), radius=4, fill=fill_col + (255,))
    img_rgba = img.convert("RGBA")
    img_rgba.alpha_composite(ov, (bar_x0, bar_y))
    img.paste(img_rgba.convert("RGB"))

    # Part pill badge at top-left below progress bar
    badge_txt = f"PART {part_num:02d}/09 · {part_title.upper()}"
    f = get_font("monob", 21)
    tw, th = _text_size(draw, badge_txt, f)
    px, py = 84, 46
    draw.rounded_rectangle((px + 3, py + 3, px + tw + 27, py + 37), radius=6, fill=(10, 10, 14))
    draw.rounded_rectangle((px, py, px + tw + 24, py + 34), radius=6, fill=pill_bg, outline=fill_col, width=2)
    draw.text((px + 12, py + (34 - th) // 2 - 1), badge_txt, font=f, fill=pill_fg)


# ---------------------------------------------------------------------------
# Vector Badges & Illustrations (Zero missing-glyph emoji boxes)
# ---------------------------------------------------------------------------
def draw_badge_check(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int = 24, fill: tuple[int, int, int] = COL_GREEN) -> None:
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=COL_WHITE, width=3)
    pts = [
        (cx - r * 0.44, cy + r * 0.02),
        (cx - r * 0.12, cy + r * 0.36),
        (cx + r * 0.48, cy - r * 0.32),
    ]
    draw.line(pts, fill=COL_WHITE, width=max(4, int(r * 0.24)), joint="curve")


def draw_badge_cross(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int = 24, fill: tuple[int, int, int] = COL_RED) -> None:
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill, outline=COL_WHITE, width=3)
    d = r * 0.38
    w = max(4, int(r * 0.22))
    draw.line((cx - d, cy - d, cx + d, cy + d), fill=COL_WHITE, width=w)
    draw.line((cx - d, cy + d, cx + d, cy - d), fill=COL_WHITE, width=w)


def draw_badge_warning(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int = 28, fill: tuple[int, int, int] = (245, 158, 11)) -> None:
    pts = [(cx, cy - r), (cx + r * 0.95, cy + r * 0.78), (cx - r * 0.95, cy + r * 0.78)]
    draw.polygon(pts, fill=fill, outline=COL_INK)
    f = get_font("impact", max(18, int(r * 1.05)))
    tw, th = _text_size(draw, "!", f)
    draw.text((cx - tw // 2, cy - th // 2 + int(r * 0.12)), "!", font=f, fill=COL_INK)


def draw_badge_thinking(img: Image.Image, cx: int, cy: int, r: int = 90, tilt: float = 0.0) -> None:
    """Clean vector expressive thinking face badge (referensi.mp4 motif)."""
    draw = ImageDraw.Draw(img)
    # Shadow
    draw.ellipse((cx - r + 10, cy - r + 12, cx + r + 10, cy + r + 12), fill=(15, 15, 20))
    # Face circle
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(253, 216, 53), outline=COL_INK, width=5)
    # Eyes
    ey = cy - int(r * 0.14)
    er = max(6, int(r * 0.095))
    draw.ellipse((cx - int(r * 0.34) - er, ey - er, cx - int(r * 0.34) + er, ey + er), fill=COL_INK)
    draw.ellipse((cx + int(r * 0.28) - er, ey - er, cx + int(r * 0.28) + er, ey + er), fill=COL_INK)
    # Eyebrows (raised left, flat right)
    draw.arc((cx - int(r * 0.50), ey - int(r * 0.36), cx - int(r * 0.14), ey - int(r * 0.12)), 195, 345, fill=COL_INK, width=max(4, r // 16))
    draw.line((cx + int(r * 0.12), ey - int(r * 0.18), cx + int(r * 0.46), ey - int(r * 0.22)), fill=COL_INK, width=max(4, r // 16))
    # Mouth (flat curious)
    draw.line((cx - int(r * 0.14), cy + int(r * 0.22), cx + int(r * 0.24), cy + int(r * 0.18)), fill=COL_INK, width=max(4, r // 16))
    # Thinking hand on chin
    hx, hy = cx - int(r * 0.15), cy + int(r * 0.56)
    draw.rounded_rectangle((hx - int(r * 0.22), hy - int(r * 0.16), hx + int(r * 0.36), hy + int(r * 0.22)), radius=14, fill=(249, 195, 38), outline=COL_INK, width=4)
    draw.line((hx - int(r * 0.22), hy, hx - int(r * 0.38), cy + int(r * 0.20)), fill=COL_INK, width=max(5, r // 12))


def draw_badge_explosion(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int = 115, phase: float = 0.0, label: str = "BOOM!") -> None:
    """Multi-point comic starburst for explosion/overflow moments."""
    pts = []
    n_pts = 16
    for i in range(n_pts):
        ang = 2 * math.pi * i / n_pts + phase
        rad = r * (1.05 if i % 2 == 0 else 0.58)
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon([(x + 8, y + 10) for x, y in pts], fill=(15, 10, 10))
    draw.polygon(pts, fill=(250, 204, 21), outline=COL_RED, width=6)
    f = get_font("impact", max(26, int(r * 0.40)))
    tw, th = _text_size(draw, label, f)
    draw.text((cx - tw // 2, cy - th // 2 - 3), label, font=f, fill=(130, 12, 12))


def draw_iem_illustration(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, accent: tuple[int, int, int] = COL_BLUE) -> None:
    """Crisp vector In-Ear Monitor (IEM) shell + earhook cable + nozzle."""
    s = scale
    # Cable arc
    draw.arc((cx - int(75 * s), cy - int(95 * s), cx + int(35 * s), cy + int(25 * s)), 160, 355, fill=(35, 38, 46), width=max(4, int(8 * s)))
    # Main ergonomic shell
    shell = [
        (cx - int(55 * s), cy - int(28 * s)),
        (cx - int(15 * s), cy - int(52 * s)),
        (cx + int(42 * s), cy - int(30 * s)),
        (cx + int(56 * s), cy + int(18 * s)),
        (cx + int(14 * s), cy + int(48 * s)),
        (cx - int(45 * s), cy + int(30 * s)),
    ]
    draw.polygon([(x + 5, y + 6) for x, y in shell], fill=(20, 22, 28))
    draw.polygon(shell, fill=accent, outline=COL_INK, width=max(3, int(4 * s)))
    # Faceplate inner trim
    inner = [
        (cx - int(36 * s), cy - int(16 * s)),
        (cx - int(10 * s), cy - int(34 * s)),
        (cx + int(28 * s), cy - int(18 * s)),
        (cx + int(34 * s), cy + int(10 * s)),
        (cx + int(8 * s), cy + int(28 * s)),
        (cx - int(28 * s), cy + int(16 * s)),
    ]
    draw.polygon(inner, fill=COL_WHITE, outline=accent, width=2)
    # Acoustic nozzle + eartip
    draw.polygon([
        (cx + int(40 * s), cy + int(20 * s)),
        (cx + int(76 * s), cy + int(42 * s)),
        (cx + int(62 * s), cy + int(62 * s)),
        (cx + int(26 * s), cy + int(38 * s)),
    ], fill=(55, 60, 72), outline=COL_INK, width=2)
    draw.ellipse((cx + int(54 * s), cy + int(34 * s), cx + int(88 * s), cy + int(68 * s)), fill=(30, 32, 38), outline=COL_INK, width=2)


# ---------------------------------------------------------------------------
# Presenter PiP Compositor
# ---------------------------------------------------------------------------
def draw_presenter_pip(
    img: Image.Image,
    webcam_rgb: np.ndarray | None,
    mode: str = "corner_tr",
    border_color: tuple[int, int, int] = COL_WHITE,
    label: str | None = "Gilang Hidayat",
) -> None:
    """Composite framed webcam PiP onto canvas without colliding with title/subtitles."""
    if webcam_rgb is None or mode == "hidden":
        return
    cam = Image.fromarray(webcam_rgb)
    # Center-crop slightly tighter around speaker (upper/center 88%) so speaker reads larger
    cw, ch = cam.size
    crop_box = (int(cw * 0.08), int(ch * 0.04), int(cw * 0.92), int(ch * 0.92))
    cam = cam.crop(crop_box)

    if mode == "split_left":
        pw, ph = 690, 440
        px, py = 92, 270
    elif mode == "split_right":
        pw, ph = 690, 440
        px, py = 1138, 270
    elif mode == "corner_br":
        pw, ph = 330, 200
        px, py = 1528, 718
    else:  # corner_tr (default)
        pw, ph = 330, 200
        px, py = 1528, 34

    cam_rs = cam.resize((pw, ph), Image.Resampling.BILINEAR)
    draw = ImageDraw.Draw(img)
    shadow = 10 if "split" in mode else 7
    draw.rounded_rectangle((px + shadow, py + shadow, px + pw + shadow, py + ph + shadow), radius=14, fill=(12, 12, 16))
    img.paste(cam_rs, (px, py))
    draw.rounded_rectangle((px, py, px + pw, py + ph), radius=14, outline=border_color, width=5)

    if label:
        f = get_font("bold", 20 if "corner" in mode else 24)
        tw, th = _text_size(draw, label, f)
        lx, ly = px + 12, py + ph - th - 16
        draw.rounded_rectangle((lx - 6, ly - 3, lx + tw + 10, ly + th + 5), radius=6, fill=(15, 16, 22))
        draw.text((lx + 2, ly), label, font=f, fill=COL_WHITE)


# ---------------------------------------------------------------------------
# Animated DSP Plotters (Native PIL, fast 24fps)
# ---------------------------------------------------------------------------
def draw_unit_circle_plane(
    img: Image.Image,
    cx: int,
    cy: int,
    radius: int,
    poles: list[tuple[float, float]] | None = None,
    zeros: list[tuple[float, float]] | None = None,
    roc_mode: str | None = None,  # 'outside', 'inside', 'annulus', 'none'
    roc_r1: float = 0.5,
    roc_r2: float = 3.0,
    max_coord: float = 1.45,
    show_title: str | None = None,
    highlight_zeros: list[tuple[float, float]] | None = None,
    reflect_arrows: list[tuple[tuple[float, float], tuple[float, float]]] | None = None,
) -> None:
    """Draw a razor-sharp animated Z-plane with Unit Circle, ROC shading, zeros (o) and poles (x)."""
    scale = radius / 1.0  # 1 unit = radius px
    box_r = int(radius * max_coord)
    x0, y0, x1, y1 = cx - box_r, cy - box_r, cx + box_r, cy + box_r

    # Optional ROC translucent shading clipped to plane box
    if roc_mode is not None and roc_mode != "none":
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        if roc_mode == "outside":
            od.rectangle((x0, y0, x1, y1), fill=(22, 104, 227, 48))
            rr = int(roc_r1 * scale)
            od.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(0, 0, 0, 0))
        elif roc_mode == "inside":
            rr = int(roc_r1 * scale)
            od.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(22, 163, 74, 55))
        elif roc_mode == "annulus":
            r2 = min(box_r, int(roc_r2 * scale))
            r1 = int(roc_r1 * scale)
            od.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=(22, 163, 74, 52))
            od.ellipse((cx - r1, cy - r1, cx + r1, cy + r1), fill=(0, 0, 0, 0))
        img_rgba = img.convert("RGBA")
        img_rgba.alpha_composite(ov)
        img.paste(img_rgba.convert("RGB"))

    draw = ImageDraw.Draw(img)
    # Unit circle interior soft green tint when no custom ROC
    if roc_mode is None:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(22, 163, 74, 34))
        img_rgba = img.convert("RGBA")
        img_rgba.alpha_composite(ov)
        img.paste(img_rgba.convert("RGB"))
        draw = ImageDraw.Draw(img)

    # Axes
    draw.line((x0, cy, x1, cy), fill=(130, 140, 155), width=2)
    draw.line((cx, y0, cx, y1), fill=(130, 140, 155), width=2)
    f_ax = get_font("monob", 20)
    draw.text((x1 - 58, cy + 8), "Re(z)", font=f_ax, fill=COL_SLATE)
    draw.text((cx + 8, y0 + 4), "Im(z)", font=f_ax, fill=COL_SLATE)

    # Dashed Unit Circle |z| = 1
    n_seg = 64
    for i in range(n_seg):
        if i % 2 == 1:
            continue
        a0 = 2 * math.pi * i / n_seg
        a1 = 2 * math.pi * (i + 0.85) / n_seg
        draw.line(
            (cx + radius * math.cos(a0), cy - radius * math.sin(a0),
             cx + radius * math.cos(a1), cy - radius * math.sin(a1)),
            fill=COL_INK, width=4,
        )
    draw.text((cx + int(radius * 0.72), cy - int(radius * 0.82)), "|z| = 1", font=get_font("monob", 22), fill=COL_INK)

    # ROC boundary dashed ring if r != 1
    if roc_mode == "outside" and abs(roc_r1 - 1.0) > 0.05:
        rr = int(roc_r1 * scale)
        draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=COL_BLUE, width=3)

    # Plot optional all-pass reflection arrows & original ghost zeros
    for (ox_val, oy_val), (nx_val, ny_val) in (reflect_arrows or []):
        opx, opy = int(cx + ox_val * scale), int(cy - oy_val * scale)
        npx, npy = int(cx + nx_val * scale), int(cy - ny_val * scale)
        if x0 <= opx <= x1 and y0 <= opy <= y1 and x0 <= npx <= x1 and y0 <= npy <= y1:
            draw.ellipse((opx - 9, opy - 9, opx + 9, opy + 9), fill=COL_WHITE, outline=(148, 163, 184), width=3)
            draw.line((opx, opy, npx, npy), fill=COL_ORANGE, width=4)
            ang = math.atan2(npy - opy, npx - opx)
            head_len = 13
            p1 = (npx - head_len * math.cos(ang - 0.45), npy - head_len * math.sin(ang - 0.45))
            p2 = (npx - head_len * math.cos(ang + 0.45), npy - head_len * math.sin(ang + 0.45))
            draw.polygon([(npx, npy), p1, p2], fill=COL_ORANGE)

    # Plot Zeros (o)
    for zx, zy in (zeros or []):
        px = int(cx + zx * scale)
        py = int(cy - zy * scale)
        if x0 <= px <= x1 and y0 <= py <= y1:
            draw.ellipse((px - 11, py - 11, px + 11, py + 11), fill=COL_WHITE, outline=COL_BLUE, width=4)

    # Highlight specific reflected zeros (e.g., |z| > 1)
    for hzx, hzy in (highlight_zeros or []):
        px = int(cx + hzx * scale)
        py = int(cy - hzy * scale)
        if x0 <= px <= x1 and y0 <= py <= y1:
            draw.ellipse((px - 18, py - 18, px + 18, py + 18), outline=COL_RED, width=4)
            draw.ellipse((px - 11, py - 11, px + 11, py + 11), fill=COL_WHITE, outline=COL_RED, width=4)

    # Plot Poles (x)
    for px_val, py_val in (poles or []):
        mag = math.hypot(px_val, py_val)
        px = int(cx + px_val * scale)
        py = int(cy - py_val * scale)
        if x0 <= px <= x1 and y0 <= py <= y1:
            col = COL_RED if mag >= 0.9999 else COL_INK
            if mag > 1.0001:
                draw.ellipse((px - 19, py - 19, px + 19, py + 19), outline=COL_RED, width=3)
            d = 11
            draw.line((px - d, py - d, px + d, py + d), fill=col, width=5)
            draw.line((px - d, py + d, px + d, py - d), fill=col, width=5)

    if show_title:
        f_t = get_font("bold", 24)
        tw, _ = _text_size(draw, show_title, f_t)
        draw.text((cx - tw // 2, y0 - 34), show_title, font=f_t, fill=COL_INK)


def draw_impulse_stem_plot(
    img: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    p_val: float,
    n_max: int = 24,
    reveal: float = 1.0,
    is_ramp: bool = False,
    title: str = "",
) -> None:
    """Draw animated stem plot h(n) = p^n u(n) or ramp (n+1)u(n)."""
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=10, fill=(248, 250, 252), outline=(203, 213, 225), width=2)
    f_t = get_font("monob", 21)
    draw.text((x + 14, y + 10), title, font=f_t, fill=COL_RED if (abs(p_val) >= 1.0 or is_ramp) else COL_GREEN)

    plot_x0, plot_x1 = x + 28, x + w - 24
    plot_y0, plot_y1 = y + 48, y + h - 28
    base_y = plot_y1 - 12 if (p_val >= 0 or is_ramp) else (plot_y0 + plot_y1) // 2
    draw.line((plot_x0, base_y, plot_x1, base_y), fill=COL_SLATE, width=2)

    max_show = max(1, int(round(n_max * clamp01(reveal))))
    vals = []
    for n in range(n_max):
        if is_ramp:
            vals.append((n + 1) / (n_max * 0.65))
        else:
            vals.append(p_val ** n)

    y_scale = (base_y - plot_y0 - 8) / (max(1.2, min(4.0, max(abs(v) for v in vals[:max_show]))))
    col = COL_RED if (abs(p_val) >= 1.0 or is_ramp) else COL_BLUE
    step = (plot_x1 - plot_x0) / max(1, n_max - 1)

    for n in range(max_show):
        sx = int(plot_x0 + n * step)
        v_clamped = max(-3.8, min(3.8, vals[n]))
        sy = int(base_y - v_clamped * y_scale)
        sy = max(plot_y0 + 4, min(plot_y1 - 4, sy))
        draw.line((sx, base_y, sx, sy), fill=col, width=4)
        draw.ellipse((sx - 5, sy - 5, sx + 5, sy + 5), fill=col)


# ---------------------------------------------------------------------------
# Live 24fps Dark-Stage WAV Oscilloscope + FFT Visualizer (Part 8)
# ---------------------------------------------------------------------------
def draw_wav_visualizer(
    img: Image.Image,
    samples: np.ndarray,
    sr: int,
    t_rel: float,
    demo_dur: float,
    demo_info: dict[str, Any],
) -> None:
    """Render live 24fps dark-stage oscilloscope + 36-band FFT spectrum driven by real WAV samples."""
    draw = ImageDraw.Draw(img)
    role_colors = {
        "blue": (59, 130, 246),
        "orange": (249, 115, 22),
        "green": (34, 197, 94),
        "red": (239, 68, 68),
    }
    accent = role_colors.get(demo_info.get("color_role", "blue"), (59, 130, 246))
    is_danger = demo_info.get("demo_id") == 5

    # Header badge & filename (clear of top PART pill)
    badge = demo_info["badge"]
    f_b = get_font("monob", 25)
    bw, bh = _text_size(draw, badge, f_b)
    bx, by = 110, 98
    draw.rounded_rectangle((bx, by, bx + bw + 34, by + 44), radius=8, fill=accent)
    draw.text((bx + 17, by + 9), badge, font=f_b, fill=COL_WHITE)

    if is_danger and int(t_rel * 6) % 2 == 0:
        warn_txt = "PERHATIAN: VOLUME DITURUNKAN (SOFT-LIMITED)"
        fw = get_font("monob", 24)
        ww, _ = _text_size(draw, warn_txt, fw)
        draw.rounded_rectangle((W - 110 - ww - 36, by, W - 110, by + 44), radius=8, fill=(220, 38, 38), outline=COL_HIGHLIGHT, width=3)
        draw.text((W - 110 - ww - 18, by + 9), warn_txt, font=fw, fill=COL_HIGHLIGHT)

    draw.text((110, 158), demo_info["title"], font=get_font("impact", 56), fill=COL_WHITE)
    draw.text((110, 228), demo_info["subtitle"], font=get_font("bold", 31), fill=(203, 213, 225))

    # Extract audio window around t_rel
    mono = samples[:, 0] if samples.ndim > 1 else samples
    idx = int(t_rel * sr)
    win_n = 2048
    a = max(0, idx - win_n // 2)
    b = min(len(mono), a + win_n)
    seg = mono[a:b]
    if len(seg) < win_n:
        seg = np.pad(seg, (0, win_n - len(seg)))

    # Top panel: Live Waveform Oscilloscope
    ox, oy, ow, oh = 110, 296, 1700, 266
    draw.rounded_rectangle((ox, oy, ox + ow, oy + oh), radius=14, fill=(24, 26, 34), outline=(55, 62, 78), width=3)
    cy = oy + oh // 2
    draw.line((ox + 20, cy, ox + ow - 20, cy), fill=(50, 56, 70), width=2)
    draw.text((ox + 24, oy + 14), "GELOMBANG WAKTU NYATA (REAL-TIME WAVEFORM)", font=get_font("monob", 19), fill=(148, 163, 184))

    # Subsample 240 points across window
    pts_x = np.linspace(ox + 24, ox + ow - 24, 240)
    idx_pts = np.linspace(0, win_n - 1, 240).astype(int)
    vals = np.clip(seg[idx_pts], -1.0, 1.0)
    pts_y = cy - vals * (oh * 0.40)
    poly = [(float(px), float(py)) for px, py in zip(pts_x, pts_y)]
    draw.line(poly, fill=accent, width=5)

    # Bottom panel: 36-band log-spaced FFT Spectrum Bars
    fx, fy, fw, fh = 110, 588, 1700, 260
    draw.rounded_rectangle((fx, fy, fx + fw, fy + fh), radius=14, fill=(24, 26, 34), outline=(55, 62, 78), width=3)
    draw.text((fx + 24, fy + 14), "SPEKTRUM FREKUENSI FFT (20 Hz – 20 kHz)", font=get_font("monob", 19), fill=(148, 163, 184))

    hann = np.hanning(win_n)
    spec = np.abs(np.fft.rfft(seg * hann)) + 1e-9
    freqs = np.fft.rfftfreq(win_n, 1.0 / sr)
    n_bars = 36
    edges = np.geomspace(30.0, 18000.0, n_bars + 1)
    bar_gap = 10
    bar_w = (fw - 60 - bar_gap * (n_bars - 1)) // n_bars
    base_y = fy + fh - 26
    max_bh = fh - 74

    dc_sat = is_danger and abs(float(np.mean(seg))) > 0.35
    for i in range(n_bars):
        if i == 0 and dc_sat:
            mag = float(spec[0])
        else:
            mask = (freqs >= edges[i]) & (freqs < edges[i + 1])
            mag = float(np.mean(spec[mask])) if np.any(mask) else 1e-6
        db = 20.0 * math.log10(mag / 40.0 + 1e-6)
        norm = clamp01((db + 52.0) / 52.0)
        bh_px = max(6, int(norm * max_bh))
        bx0 = fx + 30 + i * (bar_w + bar_gap)
        col = accent if norm < 0.82 else (247, 234, 72)
        draw.rounded_rectangle((bx0, base_y - bh_px, bx0 + bar_w, base_y), radius=4, fill=col)

    if dc_sat:
        sat_txt = "SATURASI SOFT-LIMITER: AMPLITUDO +INF TERTAHAN DI REL +0,95 (DC OVERFLOW)"
        s_sz = 28
        f_sat = get_font("monob", s_sz)
        stw, _ = _text_size(draw, sat_txt, f_sat)
        while s_sz > 16 and stw > fw - 48:
            s_sz -= 2
            f_sat = get_font("monob", s_sz)
            stw, _ = _text_size(draw, sat_txt, f_sat)
        stx = fx + (fw - stw) // 2
        draw.text((stx, fy + 108), sat_txt, font=f_sat, fill=COL_HIGHLIGHT)

    # Progress bar along bottom
    prog = clamp01(t_rel / max(0.01, demo_dur))
    px, py, pw, ph = 110, 874, 1700, 18
    draw.rounded_rectangle((px, py, px + pw, py + ph), radius=9, fill=(38, 42, 54))
    draw.rounded_rectangle((px, py, px + max(18, int(pw * prog)), py + ph), radius=9, fill=accent)
    draw.text((px, py + 24), f"MEMUTAR AUDIO DEMO · {t_rel:0.1f}s / {demo_dur:0.1f}s", font=get_font("monob", 22), fill=(203, 213, 225))
