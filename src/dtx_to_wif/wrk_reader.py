#!/usr/bin/env python
import pathlib
import sys

import numpy
from numpy.typing import NDArray

from dtx_to_wif import BinaryFileReader, PatternData, WarpWeftData, write_wif

EmptyArray = numpy.array([], dtype=numpy.uint8)
EmptyArray.reshape([0, 0])


def read_wrk(bfr: BinaryFileReader, filename: str) -> list[PatternData]:
    """Read a ProWeave .wrk weaving file as PatternData

    Does not read per-thread thickness and separation,
    because that information is apparently not present.

    Args:
        f: A readable binary file
        filename: The file name. Used as the pattern name
            (or part of the pattern name if the WRK file
            contains more than one pattern).

    Returns:
        patterns: One or more weaving patterns.
    """
    # Read and check header
    header = bfr.read_bytes(7)
    if header != b"PROWIN\0":
        raise RuntimeError(f"Not a ProWeave file: {header=}")
    version = bfr.read_uint8()
    if version != 2:
        raise RuntimeError("Not version 4.5")
    file_type = bfr.read_uint8()
    if file_type != 1:
        raise RuntimeError(f"Not a Workspace file: {file_type=}")

    # Read and ignore canvas state
    bfr.read_int16()  # scale_x
    bfr.read_int16()  # scale_y
    bfr.read_uint8()  # current_color
    bfr.read_uint16()  # grid_code

    # Read color table
    color_table_len = bfr.read_uint16()
    color_table = {i + 1: read_rgb(bfr) for i in range(color_table_len)}

    # Read and ignore background canvas
    read_compressed_array(bfr)

    # Read design items. These include (not necessarily in this order,
    # and there may be multiple instances
    # if the file contains more than one pattern):
    # * warp colors: an array of shape [1, num_warp_threads]
    #   of 0-based color table indices
    # * weft colors: an array of shape [num_weft_threads, 1]
    #   of 0-based color table indices
    # * threading: a boolean array of shape [num_shafts, num_warp_threads]
    # * tieup: a boolean array of shape
    #      ?[num_shafts, num_treadles]? OR THE REVERSE
    # * treadling: a boolean array of shape [num_weft_threads, num_treadles]
    num_arrays = bfr.read_uint16()
    arrays = [read_design_item(bfr) for i in range(num_arrays)]
    for i, array in enumerate(arrays):
        print(f"Design item {i} has shape {array.shape}")

    # Read the weaving patterns
    num_patterns = bfr.read_uint16()
    patterns = []
    for i in range(num_patterns):
        print(f"Reading pattern {i + 1} of {num_patterns}")
        name = f"{filename} {i + 1}" if num_patterns > 1 else filename
        try:
            pattern = read_one_pattern(
                bfr, arrays=arrays, color_table=color_table, name=name
            )
            patterns.append(pattern)
        except Exception as e:
            print(f"*** Failed to read pattern {i + 1}: {e!r}; continuing")

    return patterns


def read_compressed_array(bfr: BinaryFileReader) -> NDArray[numpy.uint8]:
    """Read an RLE-encoded array"""
    bfr.read_int16()  # width
    height = bfr.read_int16()
    color_depth = bfr.read_int32()  # "long", which I am guessing is int32
    if color_depth not in {16, 256}:
        raise RuntimeError(f"{color_depth=} must be 16 or 256")
    bytes_per_row = bfr.read_uint16()

    # Read and ignore the RLE-encoded rows
    data: list[list[int]] = []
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
    return numpy.array(data, dtype=numpy.uint8).astype(dtype=int)


def read_design_item(bfr: BinaryFileReader) -> NDArray[numpy.uint8]:
    """Read a design item.

    Return the data array, ignoring everything else.
    """
    width = bfr.read_int16()
    if width == 0:
        return EmptyArray
    height = bfr.read_int16()
    if height == 0:
        return EmptyArray
    scale_x_and_notes_present = bfr.read_int16()
    notes_present = scale_x_and_notes_present & 0x01 != 0
    # scale_x = scale_x_and_notes_present >> 1
    bfr.read_int16()  # scale_y
    read_rect(bfr)  # frame_rect
    if notes_present:
        read_notes(bfr)
    return read_compressed_array(bfr)


def read_one_pattern(
    bfr: BinaryFileReader, arrays: list[NDArray[numpy.uint8]], color_table, name
) -> PatternData:
    bfr.read_int16()  # scale_x
    bfr.read_int16()  # scale_y
    bfr.read_int16()  # frame_rect
    flags = bfr.read_int16()
    has_notes = flags & 0x004 != 0
    notes = read_notes(bfr) if has_notes else dict()
    threading_index = bfr.read_int16()
    tieup_index = bfr.read_int16()
    treadling_index = bfr.read_int16()
    warp_colors_index = bfr.read_int16()
    weft_colors_index = bfr.read_int16()
    print(
        f"{warp_colors_index=}, {weft_colors_index=}, "
        f"{threading_index=}, {tieup_index=}, {treadling_index=}"
    )
    color_range = (0, 256)
    bfr.read_int16()  # cloth_simulation_scale_x
    bfr.read_int16()  # cloth_simulation_scale_y
    read_rect(bfr)  # cloth_simulation_rect

    warp_colors = parse_warp_or_weft_colors(arrays[warp_colors_index])
    default_warp_color = warp_colors.get(1, 1)
    weft_colors = parse_warp_or_weft_colors(arrays[weft_colors_index])
    default_weft_color = warp_colors.get(1, 2)
    threading = parse_bool_array(arrays[threading_index].T)
    tieup = parse_bool_array(arrays[tieup_index])  # TODO: SHOULD THIS BE TRANSPOSED?
    treadling = parse_bool_array(arrays[treadling_index])
    return PatternData(
        name=name,
        threading=threading,
        tieup=tieup,
        treadling=treadling,
        liftplan=dict(),
        color_table=color_table,
        color_range=color_range,
        warp=WarpWeftData(color=default_warp_color),
        weft=WarpWeftData(color=default_weft_color),
        warp_colors=warp_colors,
        weft_colors=weft_colors,
        source_program="ProWeave",
        notes=notes,
    )


def parse_warp_or_weft_colors(array: NDArray[numpy.uint8]) -> dict[int, int]:
    """Parse an warp or weft colors.

    Args:
        array: An array of shape 1 x nthreads or the transpose.

    Returns:
        colors: A dict of thread-number: color table index
    """
    if array.shape[0] == 0:
        return dict()
    if 1 not in array.shape:
        raise RuntimeError("data is not 1-dimensional")
    return {i + 1: int(value) + 1 for i, value in enumerate(array.flat)}


def parse_bool_array(array: NDArray[numpy.uint8]) -> dict[int, set[int]]:
    """Parse a 2-d array of uint8.

    Returns:
        data_dict: A dict of key: value_set, where keys are 1-based row indices
            and value_set is a set of 1-based indices of non-zero row elements.
    """
    return {
        i + 1: set(int(value + 1) for value in numpy.nonzero(row)[0])
        for i, row in enumerate(array[:,])
    }


def read_notes(bfr: BinaryFileReader) -> dict[int, str]:
    """Read one set of notes.

    Warning: the notes must be present (the flag indicating
    the presence of a set of notes is not uniform,
    so this routine cannot read it).
    """
    notes_len = bfr.read_uint32()
    notes_bytes = bfr.read_bytes(num_bytes=notes_len)
    notes_str = notes_bytes[:-1].decode()
    return {i + 1: line for i, line in enumerate(notes_str.split("\n"))}


def read_rgb(bfr: BinaryFileReader) -> tuple[int, int, int]:
    """Read one set of RGB values encoded as 4 bytes.

    Red, green, blue, flag (which should always be 0)
    """

    rgbt_data = [bfr.read_uint8() for _ in range(4)]
    if rgbt_data[3] != 0:
        raise RuntimeError(f"Invalid color data {rgbt_data=}; the 4th value must be 0")
    return tuple(rgbt_data[0:3])  # type: ignore


def read_rect(bfr: BinaryFileReader) -> list[int]:
    return [bfr.read_int16() for _ in range(4)]


def run():
    if len(sys.argv) <= 1:
        raise RuntimeError("Must specify file to convert")
    filepath = pathlib.Path(sys.argv[1])
    with filepath.open("rb") as f:
        bfr = BinaryFileReader(f, big_endian=False)
        patterns = read_wrk(bfr=bfr, filename=filepath.stem)
    for i, pattern in enumerate(patterns):
        outpath = filepath.with_stem(pattern.name).with_suffix(".wif")
        with outpath.open("w") as f:
            print(f"Writing pattern {i + 1} of {len(patterns)}: '{outpath}'")
            write_wif(f, pattern)


run()
