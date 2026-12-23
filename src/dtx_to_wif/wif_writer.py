__all__ = ["write_wif"]

import re
from typing import Any, TextIO

from .pattern_data import PatternData


def as_wif_bool(value: Any) -> str:
    """Return "true" if bool(value), else "false"

    Used to create logical values that match the format FiberWorks uses
    when it writes WIF files.
    """
    return "true" if value else "false"


def write_wif(f: TextIO, data: PatternData) -> None:
    """Write a WIF file from parsed dtx data to the specified file.

    Args:
        f: File-like object to write to.
        data: Parsed data.
    """
    f.write(
        f"""[WIF]
Version=1.1
Date=April 20, 1997
Developers=wif@mhsoft.com
Source Program={data.source_program}
Source Version={data.source_version}

[CONTENTS]
COLOR PALETTE={as_wif_bool(data.color_table)}
TEXT=true
WEAVING=true
WARP={as_wif_bool(data.warp)}
WEFT={as_wif_bool(data.weft)}
COLOR TABLE={as_wif_bool(data.color_table)}
THREADING=true
TIEUP={as_wif_bool(data.tieup)}
TREADLING={as_wif_bool(data.treadling)}
LIFTPLAN={as_wif_bool(data.liftplan)}
WARP COLORS={as_wif_bool(data.warp_colors)}
WEFT COLORS={as_wif_bool(data.weft_colors)}
WARP SPACING={as_wif_bool(data.warp_spacing)}
WEFT SPACING={as_wif_bool(data.weft_spacing)}
WARP THICKNESS={as_wif_bool(data.warp_thickness)}
WEFT THICKNESS={as_wif_bool(data.weft_thickness)}
NOTES={as_wif_bool(data.notes)}
"""
    )
    for section_name in data.private_sections:
        f.write(f"{section_name}=TRUE\n")

    f.write(f"\n[TEXT]\nTitle={data.name}\n")

    # Write WARP COLORS, WEFT COLORS
    for name in ("warp", "weft"):
        colors = getattr(data, f"{name}_colors")
        if colors:
            f.write(f"\n[{name.upper()} COLORS]\n")
            for thread, color in colors.items():
                f.write(f"{thread}={color}\n")

    # Write WARP SPACING, WARP THICKNESS, WEFT SPACING, WEFT THICKNESS
    for name in ("warp", "weft"):
        for what in ("spacing", "thickness"):
            value_dict = getattr(data, f"{name}_{what}")
            if value_dict:
                f.write(f"\n[{name.upper()} {what.upper()}]\n")
                for thread, value in value_dict.items():
                    f.write(f"{thread}={value:0.3f}\n")

    f.write("\n[THREADING]\n")
    for thread, shafts in data.threading.items():
        shafts_str = ",".join(str(shaft) for shaft in sorted(shafts))
        f.write(f"{thread}={shafts_str}\n")

    if data.tieup:
        f.write("\n[TIEUP]\n")
        for treadle, shafts in data.tieup.items():
            shafts_str = ",".join(str(shaft) for shaft in sorted(shafts))
            f.write(f"{treadle}={shafts_str}\n")

    if data.treadling:
        f.write("\n[TREADLING]\n")
        for thread, treadles in data.treadling.items():
            treadle_str = ",".join(str(treadle) for treadle in sorted(treadles))
            f.write(f"{thread}={treadle_str}\n")

    if data.liftplan:
        f.write("\n[LIFTPLAN]\n")
        for thread, shafts in data.liftplan.items():
            shafts_str = ",".join(str(shaft) for shaft in sorted(shafts))
            f.write(f"{thread}={shafts_str}\n")

    f.write(
        f"""
[WEAVING]
Rising Shed={as_wif_bool(data.is_rising_shed)}
Treadles={data.num_treadles}
Shafts={data.num_shafts}
"""
    )

    # Write WARP and WEFT
    for name in ("warp", "weft"):
        ww_data = getattr(data, name)
        f.write(f"\n[{name.upper()}]\n")
        f.write(f"Threads={ww_data.threads}\n")
        if ww_data.color is not None:
            f.write(f"Color={ww_data.color}\n")
        if ww_data.spacing is not None:
            f.write(f"Spacing={ww_data.spacing:0.3f}\n")
        if ww_data.thickness is not None:
            f.write(f"Thickness={ww_data.thickness:0.3f}\n")
        if ww_data.units is not None:
            f.write(f"Units={ww_data.units}\n")

    if data.color_table:
        if data.color_range is None:
            raise RuntimeError(
                "Invalid data; color_table specified but not color_range"
            )
        if len(data.color_range) != 2:
            raise RuntimeError(f"Invalid {data.color_range=}; must have 2 values")
        min_rgb_value, max_rgb_value = data.color_range

        f.write("\n[COLOR TABLE]\n")
        for color_index, rgbcolors in data.color_table.items():
            if len(rgbcolors) != 3:
                raise RuntimeError(
                    f"Cannot parse COLOR TABLE item {color_index}={rgbcolors}; "
                    "the color is not 3 comma-separated integers"
                )
            if min(rgbcolors) < min_rgb_value or max(rgbcolors) > max_rgb_value:
                raise RuntimeError(
                    f"One or more color table rgb values out of range {min_rgb_value}-{max_rgb_value}"
                )
            color_str = ",".join(str(color) for color in rgbcolors)
            f.write(f"{color_index}={color_str}\n")

        if data.color_range is not None:
            f.write(
                f"""
[COLOR PALETTE]
Range={data.color_range[0]},{data.color_range[1]}
Entries={len(data.color_table)}
"""
            )

    if data.notes:
        f.write("\n[NOTES]\n")
        # A WIF value cannot contain a line break, so write each line
        # of a multi-line note separately, and shift the notes that follow.
        offset = 0
        for line_num, note in sorted(data.notes.items()):
            note_lines = re.split(r"\r\n|\r|\n", note)
            for i, note_line in enumerate(note_lines):
                f.write(f"{line_num + offset + i}={note_line}\n")
            offset += len(note_lines) - 1

    for section_name, section_data in data.private_sections.items():
        f.write(f"\n[{section_name}]\n")
        for key, value in section_data.items():
            f.write(f"{key}={value}\n")
