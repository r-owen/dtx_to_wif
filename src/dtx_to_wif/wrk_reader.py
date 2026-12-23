__all__ = ["read_wrk"]

import enum
from collections.abc import Iterable
from typing import BinaryIO, TypeAlias

from dtx_to_wif import BinaryFileReader, PatternData, WarpWeftData

from .decode_text import decode_text

IntMatrix: TypeAlias = list[list[int]]


class FlagsEnum(enum.IntFlag):
    """Flags used by read_one_pattern"""

    HAS_NOTES = 0x0004
    LIFTPLAN = 0x0040


def read_wrk(f: BinaryIO, filename: str) -> list[PatternData]:
    """Read a ProWeave .wrk weaving file as a list of PatternData.

    Args:
        f: A readable binary file.
        filename: The file name. Used as the pattern name
            (or part of the pattern name if the WRK file
            contains more than one pattern).
            The extension is optional, but if present,
            should be ".WRK" (case-blind).

    Returns:
        patterns: Zero or more weaving patterns.

        The pattern name will be as follows, where basename is
        filename without the .WRK extension (case blind), if present:

        * basename if the WRK file only contains one pattern.
        * "{basename} {i+1}" if the WRK file contains multiple patterns,
           where i is the index of the pattern.

    Notes:
    The following information does not appear to be available
    in WRK files:

    * Per-thread thickness or separation.
    * Sinking shed flag.
    """
    bfr = BinaryFileReader(f, big_endian=False)
    basename = filename[:-4] if filename.lower().endswith(".wrk") else filename

    # Read and check header
    header = bfr.read_bytes(7)
    if header != b"PROWIN\0":
        raise RuntimeError(f"Not a ProWeave WRK file: {header=}")
    version = bfr.read_uint8()
    if version != 2:
        raise RuntimeError("Not version 4.5")
    file_type = bfr.read_uint8()
    if file_type != 1:
        raise RuntimeError(f"Not a ProWeave WRK file: {file_type=}")

    # Read and ignore canvas state
    bfr.read_int16()  # scale_x
    bfr.read_int16()  # scale_y
    bfr.read_uint8()  # current_color
    bfr.read_uint16()  # grid_code

    # Read color table
    color_table_len = bfr.read_uint16()
    color_table = {i + 1: read_rgb(bfr) for i in range(color_table_len)}

    # Read and ignore background canvas
    read_compressed_matrix(bfr)

    # Read design items. These include (not necessarily in this order,
    # and there may be multiple instances
    # if the file contains more than one pattern):
    # * warp colors: an array of shape [1, num_warp_threads]
    #   of 0-based color table indices
    # * weft colors: an array of shape [num_weft_threads, 1]
    #   of 0-based color table indices
    # * threading: a boolean array of shape [num_shafts, num_warp_threads]
    # * tieup: a boolean array of shape [num_shafts, num_treadles]
    # * treadling: a boolean array of shape [num_weft_threads, num_treadles]
    #   with the first index (weft) in reverse order from WIF.
    num_matrices = bfr.read_uint16()
    matrices = [read_design_item(bfr) for i in range(num_matrices)]

    # Read the weaving patterns
    num_patterns = bfr.read_uint16()
    patterns = []
    for i in range(num_patterns):
        name = f"{basename} {i + 1}" if num_patterns > 1 else basename
        pattern = read_one_pattern(
            bfr, matrices=matrices, color_table=color_table, name=name
        )
        patterns.append(pattern)

    return patterns


def parse_bool_matrix(matrix: Iterable[list[int]]) -> dict[int, set[int]]:
    """Parse a 2-d matrix of int as a dict of key: value set.

    Usable for threading, tieup, and treadling.

    Returns:
        data_dict: A dict of key: value_set, where keys are 1-based row indices
            and value_set is a set of 1-based indices of non-zero row elements.
    """
    return {
        i + 1: set(int(i + 1) for i, value in enumerate(row) if value != 0)
        for i, row in enumerate(matrix)
    }


def parse_warp_or_weft_colors(array: list[int]) -> dict[int, int]:
    """Parse a 1-d array of int as a dict of key: color index.

    Args:
        array: A 1-d array of ints as a color table.

    Returns:
        colors: A dict of 1-based thread-number: 1-based color table index.
    """
    return {i + 1: int(value) + 1 for i, value in enumerate(array)}


def read_compressed_matrix(bfr: BinaryFileReader) -> IntMatrix:
    """Read RLE-encoded 2-d matrix data from a binary file reader."""
    bfr.read_int16()  # width
    height = bfr.read_int16()
    color_depth = bfr.read_int32()  # "long", which appears to be int32
    if color_depth not in {16, 256}:
        raise RuntimeError(f"{color_depth=} must be 16 or 256")
    bytes_per_row = bfr.read_uint16()

    # Read the RLE-encoded rows.
    data: IntMatrix = []
    for _ in range(height):
        row_data: list[int] = []
        while len(row_data) < bytes_per_row:
            count_or_value = bfr.read_uint8()
            if count_or_value & 0xC0 == 0xC0:
                count = count_or_value & 0x3F
                value = bfr.read_uint8()
                if count == 0:
                    # Special background run, whatever that means
                    count = value
                    value = 0
            else:
                value = count_or_value
                count = 1
            row_data += [value] * count
        data.append(row_data)
    return data


def read_design_item(bfr: BinaryFileReader) -> IntMatrix:
    """Read one design item from a binary file reader.

    Return the data array, ignoring everything else.
    """
    width = bfr.read_int16()
    if width == 0:
        return []

    height = bfr.read_int16()
    if height == 0:
        return []

    # The next 16 bits is a binary word containing
    # two unrelated pieces of information:
    # * Bit 0 is notes_present; if true, we must skip past the notes.
    # * Bits 1-15 is scale_x, which is ignored.
    scale_x_and_notes_present = bfr.read_int16()
    notes_present = scale_x_and_notes_present & 0x01 != 0
    bfr.read_int16()  # scale_y
    read_rect(bfr)  # frame_rect
    if notes_present:
        # Skip past the notes.
        read_notes(bfr)

    return read_compressed_matrix(bfr)


def read_one_pattern(
    bfr: BinaryFileReader, matrices: list[IntMatrix], color_table, name
) -> PatternData:
    """Read one pattern from a binary file reader.

    This is called a "Draft (Cloth) Block" in the file format documentation.

    Notes:

    The liftplan flag is not set in the sample liftplan file I have,
    so instead of relying on that, I treat all patterns whose tieup
    is that of a liftplan as a liftplan.
    """
    bfr.read_int16()  # scale_x
    bfr.read_int16()  # scale_y
    bfr.read_int16()  # frame_rect
    flags = bfr.read_int16()
    has_notes = flags & FlagsEnum.HAS_NOTES != 0
    notes = read_notes(bfr) if has_notes else dict()
    threading_index = bfr.read_int16()
    tieup_index = bfr.read_int16()
    treadling_index = bfr.read_int16()
    warp_colors_index = bfr.read_int16()
    weft_colors_index = bfr.read_int16()
    color_range = (0, 255)
    bfr.read_int16()  # cloth_simulation_scale_x
    bfr.read_int16()  # cloth_simulation_scale_y
    read_rect(bfr)  # cloth_simulation_rect

    warp_colors_matrix = matrices[warp_colors_index]
    if warp_colors_matrix:
        warp_colors_array = warp_colors_matrix[0]
        warp_colors = parse_warp_or_weft_colors(warp_colors_array)
        default_warp_color = warp_colors_array[0] + 1
    else:
        warp_colors = dict()
        default_warp_color = 1
    weft_colors_matrix = transpose_matrix(matrices[weft_colors_index])
    if weft_colors_matrix:
        weft_colors_array = weft_colors_matrix[0]
        weft_colors = parse_warp_or_weft_colors(weft_colors_array)
        default_weft_color = weft_colors_array[0] + 1
    else:
        weft_colors = dict()
        default_weft_color = 2 if 2 in color_table else 1
    threading = parse_bool_matrix(transpose_matrix(matrices[threading_index]))
    tieup_matrix = transpose_matrix(matrices[tieup_index])
    num_treadles = len(tieup_matrix)
    tieup = parse_bool_matrix(tieup_matrix)
    treadling = parse_bool_matrix(reversed(matrices[treadling_index]))
    liftplan_tieup = {key + 1: {key + 1} for key in range(num_treadles)}
    if tieup == liftplan_tieup:
        # Tieup is compatible with a liftplan, so use that.
        # This is necessary because we cannot rely on
        # the liftplan flag being set.
        liftplan = treadling
        tieup = dict()
        treadling = dict()
    else:
        liftplan = dict()
    return PatternData(
        name=name,
        num_shafts=len(matrices[threading_index]),
        num_treadles=len(tieup_matrix),
        threading=threading,
        tieup=tieup,
        treadling=treadling,
        liftplan=liftplan,
        color_table=color_table,
        color_range=color_range,
        warp=WarpWeftData(color=default_warp_color),
        weft=WarpWeftData(color=default_weft_color),
        warp_colors=warp_colors,
        weft_colors=weft_colors,
        source_program="ProWeave",
        source_version="?",
        notes=notes,
    )


def read_notes(bfr: BinaryFileReader) -> dict[int, str]:
    """Read one set of notes from a binary file reader.

    Warning: the notes must be present (the flag indicating
    the presence of a set of notes is not uniformly located,
    so this routine cannot read it).
    """
    notes_len = bfr.read_uint32()
    if notes_len == 0:
        return {}
    notes_bytes = bfr.read_bytes(num_bytes=notes_len)
    # Omit the trailing null, and convert Windows line endings to "\n"
    notes_str = decode_text(notes_bytes[:-1]).replace("\r\n", "\n")
    return {i + 1: line for i, line in enumerate(notes_str.split("\n"))}


def read_rect(bfr: BinaryFileReader) -> list[int]:
    """Read a rectangle from a binary file reader."""
    return [bfr.read_int16() for _ in range(4)]


def read_rgb(bfr: BinaryFileReader) -> tuple[int, int, int]:
    """Read one set of RGB values from a binary file reader.

    The RGB data is encoded as the following 4 bytes:
    red, green, blue, flag (which must be 0)

    Raises:
        RuntimeError if the flag is non-zero.
    """

    rgbt_data = [bfr.read_uint8() for _ in range(4)]
    if rgbt_data[3] != 0:
        raise RuntimeError(f"Invalid color data {rgbt_data=}; the 4th value must be 0")
    return tuple(rgbt_data[0:3])  # type: ignore


def transpose_matrix(matrix: IntMatrix) -> IntMatrix:
    """Return the transpose of a 2-d matrix."""
    return [list(row) for row in zip(*matrix)]
