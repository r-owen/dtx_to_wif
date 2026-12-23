__all__ = ["read_wif"]

import itertools
import re
from configparser import ConfigParser, SectionProxy
from typing import Any, TextIO

from .pattern_data import PatternData, WarpWeftData

BYTE_ORDER_MARK = "\ufeff"

# Sections whose blank values are treated as missing
SECTIONS_WITH_DEFAULTS = {"wif", "weaving", "warp", "weft", "color_palette"}

# Sections whose values are all strings.
STRING_SECTIONS = {"wif", "text", "notes"}

# Options in other (non-private) sections whose values are strings.
STRING_OPTIONS = {"units"}

# Characters that start a comment. The WIF specification only lists ";".
# Accept "#" as well, in order to be forgiving.
COMMENT_REGEX = re.compile("[;#]")


def strip_inline_comments(items: dict[str, str | None]) -> dict[str, str | None]:
    """Strip inline comments from the items of one section.

    According to the WIF specification, ";" after a number or boolean
    starts a comment, but ";" after a string is literal text.
    So do not call this for sections in STRING_SECTIONS.
    We know nothing about private sections, so do not call this
    for those, either.

    Names are also stripped, to handle "name ; comment" (with no "=").

    "#" is treated the same as ";", in order to be forgiving:
    it is common in config files and is never part of numeric
    or boolean data.
    """
    result: dict[str, str | None] = {}
    for name, value in items.items():
        name = COMMENT_REGEX.split(name)[0].strip()
        if value is not None and name not in STRING_OPTIONS:
            value = COMMENT_REGEX.split(value)[0].strip()
        result[name] = value
    return result


def read_wif(f: TextIO, filename: str = "?") -> PatternData:
    """Parse a wif weaving file into PatternData

    Leading and trailing whitespace are stripped and blank lines are ignored.

    Comments that start with ; or # are allowed, even though technically WIF
    only supports the former. This is safe since # isn't used in WIF.

    The rising shed flag defaults to true, for compatibility with old
    weaving software. Technically it should probably default to false,
    but newer software should always write it.

    Args:
        f: The wif file.
        filename: The file name. Usually ignored, but used as the pattern name
            if the wif file does not have a Title line in the [TEXT] section.
    """
    parser_args = dict(
        allow_no_value=True,
        interpolation=None,
        strict=False,
        default_section="",
    )
    raw_data = ConfigParser(**parser_args)  # type: ignore

    # Skip initial data through [wif] (case blind), ignoring a byte order mark
    for line in f:
        if line.strip().lstrip(BYTE_ORDER_MARK).lower() == "[wif]":
            break
    else:
        raise RuntimeError(f"{filename=} is not a WIF file: no [wif] section found")

    # The [wif] line has been consumed, so put it back.
    # Strip whitespace because ConfigParser treats an indented line
    # as a continuation of the previous line.
    stripped_lines = (line.strip() + "\n" for line in f)
    raw_data.read_file(itertools.chain(["[wif]\n"], stripped_lines))

    # Copy sections to config_data as follows:
    # Always lowercase the section name. Also:
    # * If a private section: copy the data to private_sections.
    # * If not: change spaces to underscores in the section name,
    #   and strip inline comments from values that are not strings.
    config_data = ConfigParser(**parser_args)  # type: ignore
    private_sections: dict[str, dict[str, str]] = {}
    for section_name in raw_data.sections():
        items = dict(raw_data.items(section_name))
        new_section_name = section_name.lower()
        if new_section_name.startswith("private"):
            # record this for later
            # and do not change spaces to underscores in the section name.
            # Change None (a name with no "=") to "", to match the type
            # and so that write_wif does not write the value as "None".
            private_sections[new_section_name] = {
                name: value or "" for name, value in items.items()
            }
        else:
            new_section_name = new_section_name.replace(" ", "_")
            if new_section_name not in STRING_SECTIONS:
                items = strip_inline_comments(items)  # type: ignore
        if new_section_name in SECTIONS_WITH_DEFAULTS:
            # Omit blank values, so the defaults are used
            items = {k: v for k, v in items.items() if v and v.strip()}
        config_data.read_dict({new_section_name: items})

    parsed_data: dict[str, Any] = dict(private_sections=private_sections)
    for section_name, processor in section_dispatcher.items():
        if config_data.has_section(section_name):
            section = config_data[section_name]
            parsed_data[section_name] = processor(section)
        else:
            parsed_data[section_name] = {}

    for wwname in ("warp", "weft"):
        colorstr = config_data.get(wwname, "color", fallback=None)
        if colorstr:
            # Format is either 1 int (color index)
            # or the obsolete format 4 ints (color index, r, g, b).
            # Silently ignore all but the first entry.
            color = int(colorstr.split(",")[0])
        else:
            color = None
        parsed_data[wwname] = WarpWeftData(
            threads=config_data.getint(wwname, "threads", fallback=0),
            color=color,
            spacing=config_data.getfloat(wwname, "spacing", fallback=None),
            thickness=config_data.getfloat(wwname, "thickness", fallback=None),
            units=config_data.get(wwname, "units", fallback=None),
        )

    color_range_str = config_data.get("color_palette", "range", fallback=None)
    color_range: tuple[int, int] | None = None
    if color_range_str is None:
        # color palette: range not specified.
        # If color table exists, compute color_range from it,
        # as [0, max(max rgb value, 255)], since 255 is so common.
        color_table = parsed_data["color_table"]
        if color_table:
            max_rgb_value = max(max(rgb) for rgb in color_table.values())
            color_range = (0, max(max_rgb_value, 255))
    else:
        # Using the extra variable int_values avoids type checking complaints.
        int_values = tuple(int(value) for value in color_range_str.split(","))
        if len(int_values) != 2:
            raise RuntimeError(f"COLOR PALETTE: RANGE {int_values} must be two ints")
        color_range = (int_values[0], int_values[1])

    return PatternData(
        name=config_data.get("text", "title", fallback=filename) or "",
        color_range=color_range,  # type: ignore
        is_rising_shed=config_data.getboolean("weaving", "rising shed", fallback=True),
        source_program=config_data.get("wif", "source program", fallback="?"),
        source_version=config_data.get("wif", "source version", fallback="?"),
        num_shafts=config_data.getint("weaving", "shafts", fallback=0),
        num_treadles=config_data.getint("weaving", "treadles", fallback=0),
        **parsed_data,  # type: ignore
    )


def process_as_dict_of_int(section: SectionProxy) -> dict[int, int]:
    """Process as a dict of int: int"""
    return {
        int(key): int(value.strip())
        for key, value in section.items()
        if value is not None and value.strip() != ""
    }


def process_as_dict_of_str(section: SectionProxy) -> dict[int, str]:
    """Process as a dict of int: str.

    Values that are None are changed to "".
    """
    return {int(key): value or "" for key, value in section.items()}


def process_color_table(section: SectionProxy) -> dict[int, tuple[int, int, int]]:
    """Process the color table"""
    result = {}
    for key, value in section.items():
        if not value:
            raise RuntimeError(
                f"Cannot parse color {key}={value}; value must be 3 ints"
            )
        rgbs = tuple(int(intstr.strip()) for intstr in value.split(","))
        if len(rgbs) != 3:
            raise RuntimeError(
                f"Cannot parse color {key}={value}; value must be 3 ints"
            )
        result[int(key)] = rgbs
    return result


def str_to_int_set(datastr: str | None) -> set[int]:
    """Parse a string or None as a comma-separated list of 0 or more ints.

    None returns an empty set. Trailing commas are ignored.
    """
    if datastr is None:
        return set()
    return {int(item) for item in datastr.split(",") if item.strip()}


def process_as_dict_of_int_sets(section: SectionProxy) -> dict[int, set[int]]:
    """Process as a dict of sets of ints"""
    return {int(key): str_to_int_set(value) for key, value in section.items()}


def process_as_dict_of_float(section: SectionProxy) -> dict[int, float]:
    """Process as a dict of int str: float str"""
    return {
        int(key): float(value.strip())
        for key, value in section.items()
        if value is not None and value.strip() != ""
    }


section_dispatcher = dict(
    threading=process_as_dict_of_int_sets,
    tieup=process_as_dict_of_int_sets,
    treadling=process_as_dict_of_int_sets,
    liftplan=process_as_dict_of_int_sets,
    color_table=process_color_table,
    warp_colors=process_as_dict_of_int,
    weft_colors=process_as_dict_of_int,
    warp_spacing=process_as_dict_of_float,
    weft_spacing=process_as_dict_of_float,
    warp_thickness=process_as_dict_of_float,
    weft_thickness=process_as_dict_of_float,
    notes=process_as_dict_of_str,
)
