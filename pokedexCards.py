"""
Pokedex page generator for Xteink devices

Usage:
    python3 pokedexCards.py <pokemon_id>

Data is read locally from a PokeAPI dump (github.com/PokeAPI/api-data) and
sprites from github.com/PokeAPI/sprites. You need to specify their location in
config.toml
"""

import json
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from config import load_config

# ---------------------------------------------------------------------------
# General configuration (parameters editable in config.toml)
# ---------------------------------------------------------------------------

_cfg = load_config()

LANGUAGE = _cfg["general"]["language"]

W, H = _cfg["screen"]["width"], _cfg["screen"]["height"]
MARGIN = _cfg["screen"]["margin"]
GAP = _cfg["screen"]["gap"]
RADIUS = _cfg["screen"]["corner_radius"]

RETRO_REG = _cfg["paths"]["font"]

BASE_DATA = _cfg["paths"]["data_dir"]
BASE_SPRITES = _cfg["paths"]["sprites_dir"]
OUTPUT_DIR = _cfg["paths"]["output_dir"]

FONT_SIZE_HEADER = _cfg["fonts"]["header"]
FONT_SIZE_CARD = _cfg["fonts"]["card"]
FONT_SIZE_SECTION = _cfg["fonts"]["section"]
FONT_SIZE_BODY = _cfg["fonts"]["body"]

SPRITE_BASE_SCALE = _cfg["sprite"]["base_scale"]
SPRITE_BRIGHTNESS_FACTOR = _cfg["sprite"]["brightness_factor"]
SPRITE_CEIL_VAL = _cfg["sprite"]["brightness_ceiling"]
SPRITE_OUTLINE_VAL = _cfg["sprite"]["outline_color"]
SPRITE_OUTLINE_PX = _cfg["sprite"]["outline_width"]

STAT_NAMES = _cfg["stats"]["names"][LANGUAGE]
STAT_MAX = _cfg["stats"]["max"]
STAT_ORDER = _cfg["stats"]["order"]
SEGMENTS = _cfg["stats"]["bar_segments"]
SEGMENT_GAP = _cfg["stats"]["segment_gap"]
STAT_LABEL_W = _cfg["stats"]["label_width"]
STAT_BAR_RIGHT_MARGIN = _cfg["stats"]["bar_right_margin"]

TYPE_NAMES = _cfg["types"]["names"][LANGUAGE]

TEXTS = _cfg["texts"][LANGUAGE]

FLAVOR_VERSION_PRIORITY = _cfg["pokedex_entry"]["version_priority"]

DEFAULT_POKEMON_ID = _cfg["behavior"]["default_pokemon_id"]


# ---------------------------------------------------------------------------
# Data reading
# ---------------------------------------------------------------------------

def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _id_from_url(url):
    """Extracts the numeric id from a url like '/api/v2/generation/1/'."""
    return int(url.rstrip("/").split("/")[-1])


def get_pokemon_data(pokemon_id):
    return _read_json(f"{BASE_DATA}/pokemon/{pokemon_id}/index.json")


def get_species_data(pokemon_id):
    return _read_json(f"{BASE_DATA}/pokemon-species/{pokemon_id}/index.json")


def get_pixel_sprite(pokemon_id):
    return f"{BASE_SPRITES}/{pokemon_id}.png"


def get_generation_data(generation_id):
    return _read_json(f"{BASE_DATA}/generation/{generation_id}/index.json")


def _localized_name(names, fallback, language=LANGUAGE):
    for n in names:
        if n["language"]["name"] == language:
            return n["name"]
    return fallback


def get_generation(species, language=LANGUAGE):
    gen_id = _id_from_url(species["generation"]["url"])
    data = get_generation_data(gen_id)
    full_name = _localized_name(data["names"], species["generation"]["name"], language)
    # "Generación I" / "Generation I" -> "GEN. I" (to fit the badge)
    roman = full_name.split()[-1]
    return f"{_cfg['texts'][language]['gen_prefix']} {roman}"


def get_genus(species, language=LANGUAGE):
    for g in species["genera"]:
        if g["language"]["name"] == language:
            return g["genus"]
    return ""


def get_flavor_text(species, language=LANGUAGE):
    entries = [f for f in species["flavor_text_entries"] if f["language"]["name"] == language]
    if not entries:
        return _cfg["texts"][language]["no_description"]
    by_version = {f["version"]["name"]: f for f in entries}
    text = next(
        (by_version[v]["flavor_text"] for v in FLAVOR_VERSION_PRIORITY if v in by_version),
        entries[0]["flavor_text"],
    )
    return text.replace("\n", " ").replace("\x0c", " ").replace("  ", " ").strip()


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def vcenter_text_y(draw, font, box_top, box_h):
    """Y coordinate to draw text vertically centered in a slot of height
    box_h, using the actual glyph box (more precise than the font's
    nominal size)."""
    bbox = draw.textbbox((0, 0), "ÁgN0", font=font)
    text_h = bbox[3] - bbox[1]
    return box_top + (box_h - text_h) / 2 - bbox[1]


def draw_pokeball_icon(draw, cx, cy, r, color):
    """Simple Pokéball icon (outline only) in the given color."""
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=3)
    draw.line([cx - r + 2, cy, cx - r // 3, cy], fill=color, width=3)
    draw.line([cx + r // 3, cy, cx + r - 2, cy], fill=color, width=3)
    button_r = max(3, r // 3)
    draw.ellipse([cx - button_r, cy - button_r, cx + button_r, cy + button_r],
                 fill=255 if color == 0 else 0, outline=color, width=3)


def draw_pokedex_lens(draw, x, cy, r, color, bg_color):
    """Typical circular Pokédex lens, with 3 leds to the right in a row,
    slightly shifted upward and with the first one filled in, like in the
    Pokédex from the games."""
    cx = x + r
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=3, fill=bg_color)
    inner_r = r * 0.55
    draw.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r],
                 outline=color, width=2)
    dot_r = r * 0.2
    draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=color)

    led_r = r * 0.24
    led_y = cy - r * 0.55
    led_start_x = x + 2 * r + 16
    led_gap = led_r * 2 + 8
    for i in range(3):
        lcx = led_start_x + i * led_gap
        fill = color if i == 0 else bg_color
        draw.ellipse([lcx - led_r, led_y - led_r, lcx + led_r, led_y + led_r],
                     outline=color, width=2, fill=fill)


def draw_name_card(draw, x, y, w, num_text, name, genus, generation, font):
    """Card with rounded corners: pokéball + number + name + generation on
    top (all at the same size), genus in a gray strip at the bottom."""
    row1_h = 38
    row2_h = 30 if genus else 0
    h = row1_h + row2_h

    draw.rounded_rectangle([x, y, x + w, y + h], radius=RADIUS, outline=0, width=3)
    if genus:
        draw.rounded_rectangle([x, y + row1_h, x + w, y + h], radius=RADIUS,
                                corners=(False, False, True, True), fill=165)
        draw.line([x, y + row1_h, x + w, y + row1_h], fill=0, width=2)
        gw = draw.textlength(genus, font=font)
        gy = vcenter_text_y(draw, font, y + row1_h, row2_h)
        draw.text((x + (w - gw) / 2, gy), genus, font=font, fill=0)

    ty = vcenter_text_y(draw, font, y, row1_h)
    cx = x + 18
    cy = y + row1_h / 2
    draw_pokeball_icon(draw, cx, cy, 10, 0)
    tx = cx + 20
    draw.text((tx, ty), num_text, font=font, fill=0)
    tx += draw.textlength(num_text, font=font) + 10
    draw.text((tx, ty), name.upper(), font=font, fill=0)

    gen_w = draw.textlength(generation, font=font)
    draw.text((x + w - 14 - gen_w, ty), generation, font=font, fill=0)

    return h


def draw_section_box(draw, x, y, w, h, label, font_label,
                      band_color=None, band_width=16):
    """Box with rounded corners and a label tag in the top-left corner. If
    band_color is given, adds vertical bands of that color along the left
    and right edges (like in the GBA games)."""
    if band_color is not None:
        draw.rounded_rectangle([x, y, x + w, y + h], radius=RADIUS, fill=band_color)
        draw.rectangle([x + band_width, y, x + w - band_width, y + h], fill=255)
    draw.rounded_rectangle([x, y, x + w, y + h], radius=RADIUS, outline=0, width=3)

    if label:
        lw = draw.textlength(label, font=font_label)
        tag_pad = 10
        tag_x0, tag_y0 = x + 16, y - 13
        tag_x1, tag_y1 = tag_x0 + lw + tag_pad * 2, tag_y0 + 26
        draw.rounded_rectangle([tag_x0, tag_y0, tag_x1, tag_y1], radius=8,
                                fill=255, outline=0, width=3)
        draw.text((tag_x0 + tag_pad, tag_y0 + 3), label, font=font_label, fill=0)


def stat_number_x(x, width):
    """X position where stat bar numbers start (to align TOTAL with them)."""
    bar_w = width - STAT_LABEL_W - STAT_BAR_RIGHT_MARGIN
    return x + STAT_LABEL_W + bar_w + 8


def draw_stat_bar(draw, x, y, width, height, label, value, font):
    draw.text((x, y - 2), label, font=font, fill=0)
    bar_x = x + STAT_LABEL_W
    bar_w = width - STAT_LABEL_W - STAT_BAR_RIGHT_MARGIN

    seg_w = (bar_w - SEGMENT_GAP * (SEGMENTS - 1)) / SEGMENTS
    filled_segments = round(SEGMENTS * min(value, STAT_MAX) / STAT_MAX)
    seg_radius = min(3, height / 2)

    for i in range(SEGMENTS):
        sx = bar_x + i * (seg_w + SEGMENT_GAP)
        if i < filled_segments:
            draw.rounded_rectangle([sx, y, sx + seg_w, y + height], radius=seg_radius, fill=0)
        else:
            draw.rounded_rectangle([sx, y, sx + seg_w, y + height], radius=seg_radius,
                                    outline=0, width=1)

    draw.text((bar_x + bar_w + 8, y - 3), str(value), font=font, fill=0)


def wrap_by_pixel_width(draw, text, font, max_width):
    """Wraps text word by word based on the actual rendered width, to make
    the most of the available space (instead of a fixed character count)."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _alpha_threshold(p: int) -> int:
    """Binarizes the alpha channel: 255 (opaque) above a threshold, else 0."""
    return 255 if p > 40 else 0


def prepare_sprite(sprite_path, scale, brightness_factor=SPRITE_BRIGHTNESS_FACTOR,
                    ceil_val=SPRITE_CEIL_VAL, outline_val=SPRITE_OUTLINE_VAL,
                    outline_px=SPRITE_OUTLINE_PX):
    """Prepares the sprite: crops to its actual content, darkens it overall
    by `brightness_factor`, applies a brightness ceiling (so it matches the
    rest of the grayscale drawing), adds a light 1px outline, and scales it
    by `scale` (with Image.NEAREST, to keep the "pixel art" look)."""
    im = Image.open(sprite_path).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)

    arr = np.array(im)
    alpha = arr[:, :, 3].astype(float)
    rgb = arr[:, :, :3].astype(float)
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    gray = gray * brightness_factor
    gray = np.minimum(gray, ceil_val)

    gray_img = Image.fromarray(gray.astype("uint8"), "L")
    alpha_img = Image.fromarray(alpha.astype("uint8"), "L")

    new_size = (max(1, int(im.width * scale)), max(1, int(im.height * scale)))
    gray_img = gray_img.resize(new_size, Image.Resampling.NEAREST)
    alpha_img = alpha_img.resize(new_size, Image.Resampling.NEAREST)

    mask_bin = alpha_img.point(_alpha_threshold)
    dilated = mask_bin.filter(ImageFilter.MaxFilter(2 * outline_px + 1))
    ring_mask = ImageChops.subtract(dilated, mask_bin)

    canvas = Image.new("L", new_size, 255)
    canvas.paste(Image.new("L", new_size, outline_val), (0, 0), ring_mask)
    canvas.paste(gray_img, (0, 0), mask_bin)
    return canvas


# ---------------------------------------------------------------------------
# Page composition
# ---------------------------------------------------------------------------

def draw_sprite_and_info(img, draw, top_y, sprite_x, info_x, content_right,
                          sprite_path, types, height_m, weight_kg, capture_rate, font,
                          texts=TEXTS, brightness_factor=SPRITE_BRIGHTNESS_FACTOR):
    """Draws the Pokémon sprite (left) side by side with a column of its
    types and basic data (right). Returns the total height used."""
    sprite_box_w = info_x - sprite_x - 18
    sprite_box_h = 210
    info_w = content_right - info_x

    # Sprite is shown at SPRITE_BASE_SCALE unless it doesn't fit its slot,
    # in which case it's shrunk just enough to fit.
    im_temp = Image.open(sprite_path).convert("RGBA")
    bbox = im_temp.getbbox()
    orig_w, orig_h = (im_temp.crop(bbox).size if bbox else im_temp.size)
    fit_scale = min(sprite_box_w / orig_w, sprite_box_h / orig_h)
    scale = min(SPRITE_BASE_SCALE, fit_scale)

    sprite = prepare_sprite(sprite_path, scale, brightness_factor=brightness_factor)
    sx = int(sprite_x + (sprite_box_w - sprite.width) // 2)
    sy = int(top_y + (sprite_box_h - sprite.height) // 2)
    img.paste(sprite, (sx, sy))

    # Compute how many rows the types will take beforehand (they can share
    # a row or wrap to a new one) to vertically center the whole column
    # relative to the sprite.
    data_list = ((texts["height"], f"{height_m:.1f} m"),
                 (texts["weight"], f"{weight_kg:.1f} kg"),
                 (texts["ratio"], str(capture_rate)))

    type_rows = 1
    row_w = 0
    for t in types:
        tw = draw.textlength(t, font=font) + 14
        if row_w != 0 and row_w + tw > info_w:
            type_rows += 1
            row_w = 0
        row_w += tw + 8

    content_h = type_rows * (26 + 8) + 10 + len(data_list) * 26
    iy = top_y + max(0, (sprite_box_h - content_h) // 2)

    badge_x = info_x
    for t in types:
        tw = draw.textlength(t, font=font) + 14
        if badge_x != info_x and badge_x + tw > content_right:
            badge_x = info_x
            iy += 26 + 8
        draw.rounded_rectangle([badge_x, iy, badge_x + tw, iy + 26], radius=9,
                                outline=0, width=2)
        draw.text((badge_x + 7, iy + 3), t, font=font, fill=0)
        badge_x += tw + 8
    iy += 26 + 8 + 10

    for label, value in data_list:
        draw.text((info_x, iy), label, font=font, fill=0)
        lw = draw.textlength(label, font=font)
        draw.text((info_x + lw + 8, iy), value, font=font, fill=0)
        iy += 26

    return max(sprite_box_h, iy - top_y)


def draw_stats_box(draw, x, y, w, stats, stats_total, font_section, font_body,
                    stat_names=STAT_NAMES, texts=TEXTS):
    row_gap = 27
    band = 18
    box_h = 24 + row_gap * len(STAT_ORDER) + 34 + 12
    draw_section_box(draw, x, y, w, box_h, texts["stats_title"], font_section,
                      band_color=165, band_width=band)

    stats_x = x + band + 6
    stats_w = w - 2 * band - 12
    iy = y + 26
    for key in STAT_ORDER:
        draw_stat_bar(draw, stats_x, iy, stats_w, 11,
                      stat_names[key], stats[key], font_body)
        iy += row_gap

    # Line + total: the number aligned with the numbers column above, and
    # the TOTAL label placed right before the number.
    iy += 4
    draw.line([stats_x, iy, stats_x + stats_w, iy], fill=0, width=2)
    iy += 8
    num_x = stat_number_x(stats_x, stats_w)
    total_label = texts["total"]
    label_w = draw.textlength(total_label, font=font_body)
    draw.text((num_x - label_w - 10, iy), total_label, font=font_body, fill=0)
    draw.text((num_x, iy), str(stats_total), font=font_body, fill=0)

    return box_h


def draw_flavor_box(draw, x, y, w, flavor, font_section, font_body, texts=TEXTS):
    band = 18
    inner_pad = band + 10
    text_max_w = w - 2 * inner_pad

    line_spacing = 22
    fixed_lines = 5
    top_pad, bottom_pad = 16, 6
    box_h = top_pad + fixed_lines * line_spacing + bottom_pad

    wrapped = wrap_by_pixel_width(draw, flavor, font_body, text_max_w)
    if len(wrapped) > fixed_lines:
        wrapped = wrapped[:fixed_lines]
        last = wrapped[-1]
        wrapped[-1] = (last[:-3].rstrip() if len(last) > 3 else last) + "..."

    draw_section_box(draw, x, y, w, box_h, texts["entry_title"], font_section,
                      band_color=165, band_width=band)

    ty = y + top_pad
    for line in wrapped:
        draw.text((x + inner_pad, ty), line, font=font_body, fill=0)
        ty += line_spacing

    return box_h


def build_entry(pokemon_id, language=None, brightness_factor=None):
    language = language or LANGUAGE
    brightness_factor = SPRITE_BRIGHTNESS_FACTOR if brightness_factor is None else brightness_factor
    texts = _cfg["texts"][language]
    stat_names = _cfg["stats"]["names"][language]
    type_names = _cfg["types"]["names"][language]

    data = get_pokemon_data(pokemon_id)
    species = get_species_data(pokemon_id)
    sprite_path = get_pixel_sprite(pokemon_id)

    name = data["name"].capitalize()
    genus = get_genus(species, language)
    height_m = data["height"] / 10  # decimeters -> meters
    weight_kg = data["weight"] / 10  # hectograms -> kg
    capture_rate = species["capture_rate"]
    types: list[str] = [str(type_names.get(t["type"]["name"], t["type"]["name"].capitalize()))
                         for t in data["types"]]
    stats = {s["stat"]["name"]: s["base_stat"] for s in data["stats"]}
    stats_total = sum(stats.values())
    flavor = get_flavor_text(species, language)
    generation = get_generation(species, language)

    img = Image.new("L", (W, H), color=255)
    draw = ImageDraw.Draw(img)

    f_header = ImageFont.truetype(RETRO_REG, FONT_SIZE_HEADER)
    f_card = ImageFont.truetype(RETRO_REG, FONT_SIZE_CARD)
    f_section = ImageFont.truetype(RETRO_REG, FONT_SIZE_SECTION)
    f_body = ImageFont.truetype(RETRO_REG, FONT_SIZE_BODY)

    content_w = W - 2 * MARGIN
    content_right = MARGIN + content_w

    # ---- Header: Pokédex lens on the left, "POKÉDEX" on the right --------
    header_h = 48
    draw.rectangle([0, 0, W, header_h], fill=0)
    draw_pokedex_lens(draw, MARGIN, header_h // 2, 12, 255, 0)
    htxt = "POKÉDEX"
    htxt_w = draw.textlength(htxt, font=f_header)
    draw.text((W - MARGIN - htxt_w, header_h // 2 - 12), htxt, font=f_header, fill=255)
    top_y = header_h + 16

    # ---- Name card: pokéball + number + name + generation ----------------
    num_text = f"{texts['number_prefix']}{pokemon_id:03d}"
    card_h = draw_name_card(draw, MARGIN, top_y, content_w, num_text,
                             name, genus, generation, f_card)
    top_y += card_h + GAP

    # ---- Sprite (left, large) + types/data (right) -----------------------
    # Actual width needed by the right column (types and data), so it's not
    # given more room than it needs and the sprite can be centered in the
    # remaining space.
    badge_total_w = sum(draw.textlength(t, font=f_body) + 14 + 8 for t in types) - 8
    data_w = max(draw.textlength(l, font=f_body) + 8 + draw.textlength(v, font=f_body)
                 for l, v in ((texts["height"], f"{height_m:.1f} m"),
                              (texts["weight"], f"{weight_kg:.1f} kg"),
                              (texts["ratio"], str(capture_rate))))
    info_w_needed = min(max(badge_total_w, data_w, 140), 230)
    info_x = content_right - info_w_needed

    row_h = draw_sprite_and_info(img, draw, top_y, MARGIN, info_x, content_right,
                                  sprite_path, types, height_m, weight_kg, capture_rate, f_body,
                                  texts=texts, brightness_factor=brightness_factor)
    top_y += row_h + GAP

    # ---- Box: stats (with gray side bands) --------------------------------
    stats_box_h = draw_stats_box(draw, MARGIN, top_y, content_w, stats, stats_total,
                                  f_section, f_body, stat_names=stat_names, texts=texts)
    top_y += stats_box_h + GAP * 1.5

    # ---- Box: pokédex entry (lore), full width -----------------------------
    draw_flavor_box(draw, MARGIN, top_y, content_w, flavor, f_section, f_body, texts=texts)

    return img


if __name__ == "__main__":
    import sys
    pid = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_POKEMON_ID
    img = build_entry(pid)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    # Uncomment for also saving the original png
    # img.save(f"{OUTPUT_DIR}/{pid:03d}.png")

    # Final e-ink version
    final = img.convert("RGB")
    final.save(f"{OUTPUT_DIR}/{pid:03d}.bmp")

    print(f"PID {pid}: OK")
