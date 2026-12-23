__all__ = ["run_dtx_to_wif", "run_twa_to_wif", "run_wpo_to_wif", "run_wrk_to_wif"]

import argparse
import pathlib
import traceback

from .pattern_reader import SupportedFileSuffixes, read_pattern_file
from .wif_writer import write_wif
from .wrk_reader import read_wrk


def get_files(pathlist: list[pathlib.Path], suffix: str) -> list[pathlib.Path]:
    """Recursively search a list of files and directories
    and return a flattened list of unique files with the specified
    suffix (case-blind).
    """
    if not suffix.startswith("."):
        raise ValueError(f"{suffix=} must start with a period")
    suffix_lower = suffix.lower()
    # Use a dict to purge duplicates. We only need a set,
    # but dict preserves order.
    files_dict: dict[pathlib.Path, None] = dict()
    for file_or_dir in pathlist:
        if file_or_dir.is_dir():
            # Compare suffixes here, instead of using
            # rglob(..., case_sensitive=False), which requires Python 3.12
            files_dict.update(
                (file, None)
                for file in file_or_dir.rglob("*")
                if file.suffix.lower() == suffix_lower and file.is_file()
            )
        elif file_or_dir.is_file() and file_or_dir.suffix.lower() == suffix_lower:
            files_dict[file_or_dir] = None
        else:
            print(f"Skipping {file_or_dir}: not a dir and not a {suffix} file")
    return list(files_dict)


def run_x_to_wif(suffix: str) -> None:
    """Command-line script to convert weaving pattern files to WIF format.

    Note: the readers all accept opened files, instead of file paths,
    in order to support data from a bytes or stream.

    Args:
        suffix: File suffix (case-blind), including a leading period.
            Must be one of the entries in `SupportedFileSuffixes`.
    """
    if suffix.lower() not in SupportedFileSuffixes:
        supported_prefixes_str = ", ".join(sorted(SupportedFileSuffixes))
        raise NotImplementedError(
            f"Cannot read {suffix} files: must be one of {supported_prefixes_str}"
        )
    parser = argparse.ArgumentParser(description=f"Convert {suffix} files to WIF files")
    parser.add_argument(
        "inpath",
        nargs="+",
        type=pathlib.Path,
        help=f"{suffix} files or directories of files to parse",
    )
    parser.add_argument(
        "--overwrite", action="store_true", help="overwrite existing files?"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="print parsed data"
    )
    args = parser.parse_args()

    # We want to accept individual files as well as directory paths,
    # but path.rglob("*{suffix}") returns nothing if path is a file.
    # Work around this by accumulating all file paths in advance.
    # Also purge duplicates while preserving order by using a dict
    # (we only need a set of paths, but set does not preserve order).
    infiles = get_files(args.inpath, suffix=suffix)

    for infile in infiles:
        outfile = infile.with_suffix(".wif")
        if outfile.exists():
            if args.overwrite:
                print(f"Overwriting existing {outfile}")
            else:
                print(f"Skipping existing {outfile}")
                continue
        else:
            print(f"Writing {outfile}")

        try:
            pattern = read_pattern_file(infile)
        except Exception:
            traceback.print_exc()
            print(f"Failed to read {infile}")
            continue
        try:
            with outfile.open("w", encoding="utf-8") as outf:
                write_wif(outf, pattern)
        except Exception:
            traceback.print_exc()
            print(f"Failed to write {outfile}")
            continue

        if args.verbose:
            print(pattern)


def run_dtx_to_wif() -> None:
    """Command-line script to convert FiberWorks .dtx files to WIF."""
    run_x_to_wif(".dtx")


def run_twa_to_wif() -> None:
    """Command-line script convert TempoWeave .twa files to WIF."""
    run_x_to_wif(".twa")


def run_wpo_to_wif() -> None:
    """Command-line script convert WeavePoint .wpo files to WIF."""
    run_x_to_wif(".wpo")


def run_wrk_to_wif() -> None:
    """Command-line script to convert ProWeave .WRK weaving pattern files
    to WIF format.

    This is not the same as run_x_to_wif because .WRK file may contain
    more than one pattern file.
    """
    suffix = ".WRK"
    parser = argparse.ArgumentParser(description=f"Convert {suffix} files to WIF files")
    parser.add_argument(
        "inpath",
        nargs="+",
        type=pathlib.Path,
        help=f"{suffix} files or directories of files to parse",
    )
    parser.add_argument(
        "--overwrite", action="store_true", help="overwrite existing files?"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="print parsed data"
    )
    args = parser.parse_args()

    infiles = get_files(args.inpath, suffix=".WRK")

    for infile in infiles:
        try:
            with infile.open("rb") as in_f:
                patterns = read_wrk(f=in_f, filename=infile.stem)
        except Exception:
            traceback.print_exc()
            print(f"Failed to read {infile}")
            continue
        patstr = "pattern" if len(patterns) == 1 else "patterns"
        print(f"Read {infile} and found {len(patterns)} {patstr}")
        for pattern in patterns:
            outfile = infile.with_stem(pattern.name).with_suffix(".wif")
            if outfile.exists():
                if args.overwrite:
                    print(f"Overwriting existing {outfile}")
                else:
                    print(f"Skipping existing {outfile}")
                    continue
            else:
                print(f"Writing {outfile}")

            try:
                with outfile.open("w", encoding="utf-8") as outf:
                    write_wif(outf, pattern)
            except Exception:
                traceback.print_exc()
                print(f"Failed to write {outfile}")
                continue

            if args.verbose:
                print(pattern)
