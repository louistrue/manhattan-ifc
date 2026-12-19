"""Deterministic facade defaults for original and V2 Manhattan blocks packets."""

import math
import re
from typing import NamedTuple


class Profile(NamedTuple):
    style: str
    pitch: float
    bay: float
    glazing: str
    trim: str
    frame: str
    storefront: bool
    crown: bool
    window_ratio: float


GLASS = {
    "sash": ("#38454b", "#465357", "#536065"),
    "industrial": ("#35454b", "#46565b", "#52636a"),
    "steel": ("#364950", "#445961", "#4c6068"),
    "green": ("#416360", "#507574", "#638381"),
    "bronze": ("#3b3932", "#4b463b", "#5c5546"),
    "blue": ("#496774", "#5d7d8d", "#7291a0"),
    "clear": ("#526971", "#607981", "#748b91"),
}

PROFILES = {
    "service": Profile("Low service or accessory structure", 3.2, 3.4, "steel", "#99958b", "#454a49", False, False, .18),
    "federal": Profile("Federal or Greek Revival brick rowhouse", 3.25, 1.9, "sash", "#c0ad91", "#433c33", False, True, .43),
    "row": Profile("Nineteenth-century masonry rowhouse", 3.35, 2.05, "sash", "#ab8069", "#44372e", False, True, .47),
    "wood": Profile("Clapboard or timber-fronted house", 3.0, 2.05, "sash", "#d6cec0", "#49483e", False, True, .45),
    "tenement": Profile("Brick tenement or prewar walk-up", 3.15, 2.1, "sash", "#c2a789", "#463b32", False, True, .48),
    "apartment": Profile("Prewar masonry apartment block", 3.25, 2.5, "sash", "#c6b69f", "#494039", False, True, .52),
    "loft": Profile("Brick or masonry commercial loft", 3.9, 3.25, "industrial", "#baa68d", "#43413a", True, True, .65),
    "industrial": Profile("Industrial or warehouse facade", 4.3, 3.8, "industrial", "#a59986", "#444b48", False, False, .46),
    "ferry": Profile("Beaux-Arts metal ferry terminal", 4.8, 3.5, "green", "#79816a", "#444f42", False, True, .62),
    "iron": Profile("Painted cast-iron commercial front", 4.0, 2.8, "industrial", "#d9d1bf", "#555751", True, True, .73),
    "beaux": Profile("Classical early skyscraper with masonry piers", 3.8, 2.9, "sash", "#d0c3a9", "#4d4538", False, True, .56),
    "gothic": Profile("Gothic Revival stone or terra-cotta facade", 3.75, 2.7, "steel", "#cabda0", "#4d5148", False, True, .46),
    "setback": Profile("Interwar setback-era masonry tower", 3.65, 2.65, "steel", "#c8baa2", "#534a3e", False, True, .53),
    "deco": Profile("Art Deco masonry and metal tower", 3.7, 2.55, "steel", "#c8c0ad", "#555956", False, True, .52),
    "civic": Profile("Civic or institutional masonry facade", 4.45, 3.7, "sash", "#c8baa2", "#494940", False, True, .38),
    "sacred": Profile("Ecclesiastical masonry with spaced openings", 5.5, 3.9, "steel", "#a99a83", "#48453d", False, False, .29),
    "postwar": Profile("Postwar punched-window apartment or slab", 2.95, 2.65, "sash", "#b9b2a5", "#656660", False, False, .49),
    "ribbon": Profile("Mid-century ribbon-window office", 3.7, 2.5, "steel", "#b7b7ad", "#616763", False, False, .75),
    "concrete": Profile("Exposed-concrete or Brutalist grid", 3.4, 3.0, "steel", "#b4afa1", "#4a5351", False, False, .50),
    "international": Profile("International Style steel-and-glass curtain wall", 3.75, 1.55, "green", "#a1aaa7", "#656f70", False, False, .91),
    "seagram": Profile("International Style bronze-and-glass curtain wall", 3.8, 1.5, "bronze", "#594d3a", "#473c2c", False, False, .89),
    "postmodern": Profile("Postmodern articulated masonry tower", 3.85, 2.85, "steel", "#bda79b", "#545151", False, True, .57),
    "modern": Profile("Contemporary punched-window masonry or panel facade", 3.15, 2.8, "clear", "#bbb7ac", "#525c5d", False, False, .59),
    "curtain": Profile("Contemporary aluminum and glass curtain wall", 3.75, 1.6, "blue", "#a2b1b6", "#596b73", False, False, .92),
    "hybrid": Profile("Contemporary high-rise with expressed piers and glazing", 3.55, 2.8, "clear", "#bdbbb1", "#586165", False, False, .74),
}

# city.py and V2/shells.py palettes. Membership is a hint about the earlier
# renderer's choice, including its seeded material guesses.
PALETTES = {
    "glass": """74919f 78949c 648290 7898a8 506874 8a9fa8 93a8ab 657984
        5e7a87 7794a3 6b858d 455864 9aa9a8 71848b 516b76 5d7984
        4d646f 798d98 465961 879caa 617583 8b9a9e 819997 607782""",
    "brownstone": "795240 825849 774637 855043 91573b 774f3f 734b3e 865645 684b41",
    "brick": """a76049 954837 945c46 b56448 904c3b ac674a 743d35 9c5546 9d6554
        a35843 b37254 7c4537 8f5543 894537 834336 864e43 9a6655 8d5346 8a4e3b 784b40""",
    "stone": """d1c5af c6b99f b7aaa0 c4b8a8 d6c9b3 b29d88 a49689
        d7cbb4 c4b8aa cbbfac e3daca b6aea2 b5a99a cdbca2 d6c8ae
        dfd6be b9aa96 a89783 b7a799 c1b9aa d2c7b6 b5a394""",
    "buff": "ccac80 c39965 ccaa7a d8bf94 c59266 d2b78a b89567 ae8656 b99975 d5af79 c09c72",
    "iron": "e0d9c6 d9d5ca b8b1a3 c4c1b4 c6cec7 928e84 e4ddca 968e81 d3c8b3 acb3ab 616262 63786e",
    "modern": "d2cfc7 a7a29b 8c8e8b bdb9af d4d6d3 77797c c2bdb1 998e84 bbb6ab e6e0d3 745a4d b1afa7 534d4b a49d93",
    "warm": "aa785d b18a72 a06e57 c6ab89 b78e75 935f50 bba58e d2b999 946453 a37866 b09582 c6b49b",
}
PACKET_COLORS = {
    "#" + value: family for family, values in PALETTES.items() for value in values.split()
}

# Aliases are matched against whole name fields. The BINs are corroborated
# by the project source notes or original packet records.
LANDMARKS = (
    ("iron", "LPC LP-0017", ("e v haughwout building", "haughwout building", "e v haughwout"), "1007227"),
    ("sacred", "LPC LP-0048 and V2 packet metadata", ("trinity church",), "1001028"),
    ("ferry", "Battery Maritime Building conservation record", ("battery maritime building",), "1000003"),
    ("gothic", "LPC LP-1273", ("woolworth building",), None),
    ("deco", "LPC LP-0992", ("chrysler building",), None),
    ("deco", "LPC LP-2000", ("empire state building",), None),
    ("international", "LPC LP-1277", ("lever house",), None),
    ("seagram", "LPC LP-1664", ("seagram building",), None),
    ("postmodern", "LPC LP-2600", ("550 madison avenue", "sony building", "sony tower"), None),
    ("curtain", "One57 facade contractor", ("one57", "one 57"), None),
)

MATERIAL = re.compile(
    r"\b(?:brick|brownstone|sandstone|limestone|granite|marble|stone|masonry|"
    r"terra[ -]?cotta|iron|glass|concrete|stucco|clapboard|wood|aluminum|"
    r"steel|metal|tile)\b", re.I,
)
STYLE_RULES = (
    (r"\bfederal\b|greek revival", "federal"),
    (r"gothic", "gothic"),
    (r"art deco|art moderne|streamline moderne", "deco"),
    (r"brutalis", "concrete"),
    (r"post[ -]?modern", "postmodern"),
)


def _label(value):
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _packet(name):
    fields = [field.strip() for field in (name or "").split("|")]
    bin_field = re.fullmatch(r"BIN\s+(\d{7})", fields[1], re.I) if len(fields) > 1 else None
    is_block = len(fields) >= 4 and fields[3].lower() in ("survey", "footprint")
    suffix = fields[4:] if is_block else []
    year = None
    if suffix and re.fullmatch(r"1[6-9]\d\d|20\d\d", suffix[-1]):
        year = int(suffix.pop())
    # shells.py omits empty columns, so find descriptive material/style fields
    # by vocabulary instead of assuming fixed offsets after the address.
    material = next(
        (field.lower() for field in suffix if MATERIAL.search(field)
         and not re.match(r"\d|building no\.", field, re.I)
         and not re.search(r"\b(?:street|avenue|road|lane|building|house|revival)\b", field, re.I)),
        "",
    )
    return fields[0], bin_field.group(1) if bin_field else None, suffix, year, material


def _profile(title, bid, suffix, year, material, palette, height):
    names = {_label(title), *map(_label, suffix)}
    for key, source, aliases, landmark_bin in LANDMARKS:
        if (landmark_bin and bid == landmark_bin) or names.intersection(aliases):
            return key, source

    if any(
        re.search(r"\b(?:church|cathedral|synagogue|chapel|mosque)\b", name)
        and not re.search(r"\b(?:rectory|school|parish house|convent)\b", name)
        for name in names
    ):
        return "sacred", "building name or use"
    if any(re.search(r"\b(?:parking garage|power plant|warehouse|storehouse|substation)\b", name) for name in names):
        return "industrial", "building name or use"
    if any(re.search(r"\b(?:library|museum|courthouse|armory|city hall|public school)\b", name) for name in names):
        return "civic", "building name or use"

    if "iron" in material and "brick" not in material:
        return "iron", "packet iron material"
    if re.search(r"clapboard|wood frame|wood siding", material):
        return "wood", "packet timber material"
    style = " | ".join(suffix).lower()
    for pattern, key in STYLE_RULES:
        if re.search(pattern, style):
            return key, "packet architectural style"
    if "international style" in style and (not material or "glass" in material):
        return "international", "packet International Style"
    if re.search(r"beaux[ -]arts|neo[ -]classical", style):
        key = "beaux" if height >= 40 else ("apartment" if height >= 21 else "tenement")
        return key, "packet classical style and height"
    if "glass" in material or (not material and palette == "glass" and (year is None or year >= 1950)):
        return ("international" if year and year < 1980 else "curtain",
                "packet glass material" if material else "glass palette hint")
    if not material and palette == "iron" and (year is None or 1850 <= year < 1930):
        return "iron", "cast-iron palette hint"
    if material == "concrete" or "reinforced concrete" in material:
        return ("hybrid" if year and year >= 1990 else "concrete"), "packet concrete material"
    if height and height < 6:
        return "service", "low shell height"
    if year and year < 1850 and 0 < height < 16:
        return "federal", "early date and low shell height"
    if year and year < 1945:
        if height >= 40:
            return ("setback" if year >= 1916 else "beaux"), "prewar date and tower height"
        if height >= 24:
            return "apartment", "prewar date and midrise height"
        if 0 < height < 13 or ("brownstone" in material and height < 19):
            return "row", "prewar date and low masonry scale"
        if any(re.search(r"\b(?:loft|commercial|exchange)\b", name) for name in names):
            return "loft", "prewar date and commercial name"
        return "tenement", "prewar date and walk-up height"
    if year:
        if year < 1980:
            if height >= 45 and palette == "modern" and not material:
                return "ribbon", "postwar date, office-scale height and neutral palette"
            return "postwar", "postwar date and punched-window default"
        if year < 2000 and height >= 55 and (material or palette in ("stone", "buff")):
            return "postmodern", "late-century date and masonry-scale tower"
        return ("hybrid" if height >= 48 else "modern"), "recent date and shell height"
    if height >= 40:
        return "beaux", "tower height with no date or glass cue"
    if "brownstone" in material or palette == "brownstone":
        return "row", "brownstone material or palette hint"
    if height and height < 13:
        return "row", "low shell height with no date"
    return "tenement", "undated masonry default"


def classify(name, color, height):
    """Return facade parameters. Height is ground-relative shell height in metres."""
    title, bid, suffix, year, material = _packet(name)
    try:
        height = float(height)
    except (ValueError, TypeError):
        height = 0
    if not math.isfinite(height) or height <= 0:
        height = 0
    color = (color or "").strip().lower()
    palette = PACKET_COLORS.get(color)
    key, reason = _profile(title, bid, suffix, year, material, palette, height)
    profile = PROFILES[key]

    trim = profile.trim
    if key in ("row", "tenement", "apartment", "loft", "industrial", "postwar", "modern"):
        if "brownstone" in material or (not material and palette == "brownstone"):
            trim = "#a57b65"
        elif re.search(r"\b(?:limestone|marble|granite|terra[ -]?cotta|white brick)\b", material):
            trim = "#cec3af"
        elif not material and palette == "buff":
            trim = "#cdb08a"

    evidence = [reason]
    if bid:
        evidence.append("BIN " + bid)
    if year:
        evidence.append(f"packet year {year}")
    if material:
        evidence.append("packet material " + material)
    if palette:
        evidence.append("base palette " + palette)
    evidence.append("facade parameters inferred")
    return {
        "style": profile.style,
        "pitch": profile.pitch,
        "bay": profile.bay,
        "glass": list(GLASS[profile.glazing]),
        "trim": trim,
        "frame": profile.frame,
        "storefront": profile.storefront,
        "crown": profile.crown,
        "window_ratio": profile.window_ratio,
        "evidence": "; ".join(evidence),
    }
