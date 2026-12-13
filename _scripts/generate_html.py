"""Generate function-list HTML from existing functions TXT files."""

import argparse
import re
from html import escape
from os.path import relpath
from pathlib import Path
from urllib.parse import quote

from packs import ROOT, Pack, select_packs


ICON_URL = "https://raw.githubusercontent.com/railbox-org/sound-packs/main/_icons"
ICON_STATE = "_off"

PIKO_ICONS = {
    0: "func_unknown",
    1: "func_unknown",
    2: "func_light",
    3: "func_main_light",
    4: "func_cabin_light",
    5: "func_light",
    6: "func_engine",
    7: "sound",
    8: "func_speaker",
    9: "func_shunting",
    10: "func_common_light",
    11: "func_hook_set",
    12: "func_smoke",
    13: "func_pantograph",
    14: "func_full_light",
    15: "func_bell",
    16: "func_horn",
    17: "func_steam_whistle",
    18: "func_doors",
    19: "func_fan",
    20: "func_coal",
    21: "func_unknown",
    22: "func_plate_light",
    23: "func_brake_dis",
    24: "func_crane_up",
    25: "func_hook2",
    26: "func_side_light",
    27: "func_crane_left",
    28: "func_steam_release",
    29: "func_radio",
    30: "func_hook_set",
    31: "func_wheel",
    32: "func_unknown",
    33: "func_unknown",
    34: "func_whistle",
    35: "func_puffer",
    36: "lamp",
    37: "func_watering",
    38: "func_screech",
    39: "func_unknown",
    40: "func_valve",
    41: "func_light",
    42: "func_coaling",
    43: "func_dyn_brake",
    44: "func_air",
    45: "func_steam_release",
    46: "func_hand_brake",
    47: "func_air",
    48: "func_waterpump",
    49: "func_unknown",
    50: "func_main_inv_light",
    51: "func_full_light",
    52: "func_unknown",
    53: "func_unknown",
    54: "func_rotary_light",
    55: "func_firebox",
    56: "func_cooler",
    57: "func_sanding",
    58: "func_drain",
    59: "func_brake",
    60: "func_shunting",
    61: "func_concole_light",
    62: "func_injector",
    63: "func_engine",
    64: "func_rear_light",
    65: "func_wifi",
    66: "func_steam_whistle_s",
    67: "func_oil",
    68: "func_heater",
    69: "func_alternator",
    70: "func_unknown",
    71: "func_unknown",
    72: "func_air_aux",
    73: "func_unknown",
    74: "func_sifa",
    75: "func_unknown",
    76: "func_weight",
    77: "func_unknown",
    78: "func_rear_light",
    79: "func_main_light",
    80: "func_full_light",
    81: "func_full_light",
    82: "func_unknown",
    83: "func_unknown",
    84: "func_light",
    85: "func_unknown",
    86: "func_stairs_light",
    87: "func_cabin2_light",
    88: "func_cabin1_light",
    89: "func_pantograph2",
    90: "func_pantograph1",
    91: "func_unknown",
    92: "func_unknown",
    93: "func_hook_set",
    94: "func_hook_set",
    95: "func_crane_left",
    96: "func_crane_right",
    97: "func_crane_up",
    98: "func_crane_down",
    99: "func_crane_left",
    100: "func_unknown",
    101: "func_mute",
    102: "func_unknown",
    103: "func_unknown",
    104: "func_unknown",
    105: "func_unknown",
    106: "func_horn_2tone",
    107: "sound",
    108: "func_unknown",
    109: "func_unknown",
    110: "func_unknown",
    111: "func_unknown",
    112: "func_unknown",
    113: "func_unknown",
    114: "func_hook2",
    115: "func_unknown",
    116: "func_unknown",
    117: "func_unknown",
    118: "func_unknown",
    119: "func_unknown",
    120: "func_unknown",
    121: "func_unknown",
    122: "func_unknown",
    123: "func_unknown",
    124: "func_oil",
}


def render_functions(functions: Path, root: Path, *, local_icons: bool = False) -> str:
    lines = functions.read_text(encoding="utf-8-sig").splitlines()
    header = re.fullmatch(r"[123]:(.+)", lines[0]) if lines else None
    if header is None:
        raise ValueError(f"{functions}:1: Expected locomotive type and name")
    title = escape(header[1])
    rows = []
    seen: set[int] = set()
    has_momentary = False
    for line_number, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        match = re.fullmatch(r"F(\d+):(\d+)(M?):(.+)", line)
        if match is None:
            raise ValueError(f"{functions}:{line_number}: Invalid function entry: {line!r}")
        number, icon_id = int(match[1]), int(match[2])
        if number in seen:
            raise ValueError(f"{functions}:{line_number}: Duplicate function F{number}")
        seen.add(number)
        if icon_id not in PIKO_ICONS:
            raise ValueError(f"{functions}:{line_number}: Unknown PIKO function type {icon_id}")
        icon_name = PIKO_ICONS[icon_id]
        if icon_name == "func_hook_set" and ICON_STATE == "_off":
            icon_name = "func_hook"
        icon = root / "_icons" / f"{icon_name}{ICON_STATE}.svg"
        if not icon.is_file():
            raise FileNotFoundError(f"{functions}:{line_number}: Missing function icon: {icon}")
        src = (quote(Path(relpath(icon, functions.parent)).as_posix(), safe="/")
               if local_icons else f"{ICON_URL}/{icon.name}")
        marker = ' <span title="Funkcja chwilowa">(M)</span>' if match[3] else ""
        has_momentary |= bool(match[3])
        rows.append(
            f'        <tr><th scope="row">F{number}{marker}</th>'
            f'<td><img src="{escape(src)}" alt="" width="28" height="28"></td>'
            f"<td>{escape(match[4])}</td></tr>"
        )
    if not rows:
        raise ValueError(f"{functions}: No function entries")
    body = "\n".join(rows)
    legend = "    <p>M - funkcja chwilowa.</p>\n" if has_momentary else ""
    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} - funkcje</title>
  <style>
    body {{ margin: 0; padding: 8px; font: 13px/1.3 system-ui, sans-serif; color: #1b3045; background: #fff; }}
    .railbox-functions {{
      width: 100%; max-width: 600px; margin: auto; padding: 8px;
      box-sizing: border-box;
      border: 1px solid #dce1e6;
      border-radius: 6px;
    }}
    .railbox-functions h1 {{ margin: 0 0 6px; font-size: 16px; }}
    .railbox-functions table {{ width: 100%; border-collapse: collapse; }}
    .railbox-functions th, .railbox-functions td {{ padding: 2px 6px; text-align: left; border-bottom: 1px solid #dce1e6; }}
    .railbox-functions th[scope="row"] {{ white-space: nowrap; }}
    .railbox-functions img {{ display: block; }}
    .railbox-functions span, .railbox-functions p {{ font-size: 11px; }}
    .railbox-functions p {{ margin: 6px 0 0; }}
  </style>
</head>
<body>
  <main class="railbox-functions">
    <h1>{title}</h1>
    <table>
      <thead><tr><th scope="col">Funkcja</th><th scope="col">Ikona</th><th scope="col">Opis</th></tr></thead>
      <tbody>
{body}
      </tbody>
    </table>
{legend}  </main>
</body>
</html>
"""


def generate_pages(root: Path, packs: list[Pack], *, local_icons: bool = False) -> None:
    sources = sorted({pack.raw(root) / pack.functions for pack in packs})
    pages = {
        source.with_suffix(".html"): render_functions(source, root, local_icons=local_icons)
        for source in sources
    }
    for path, content in pages.items():
        path.write_text(content, encoding="utf-8")
        print(f"Generated {path.relative_to(root)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--pack", action="append", help="Pack, source folder or pack_option; repeatable")
    parser.add_argument("--local-icons", action="store_true", help="Use relative icon links for local review")
    args = parser.parse_args()
    generate_pages(args.path.resolve(), select_packs(args.pack), local_icons=args.local_icons)


if __name__ == "__main__":
    main()
