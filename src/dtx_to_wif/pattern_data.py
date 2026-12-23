from __future__ import annotations

__all__ = ["PatternData", "TreadlingType", "WarpWeftData", "make_liftplan"]

import dataclasses
import enum
import warnings
from typing import Any, TypeVar

ValueType = TypeVar("ValueType")


# In Python 3.11 and later one could replace these with enum.StrEnum
class FloatAttributeNames(enum.StrEnum):
    spacing = "spacing"
    thickness = "thickness"


class WarpWeftNames(enum.StrEnum):
    warp = "warp"
    weft = "weft"


class TreadlingType(enum.Enum):
    SingleTreadle = enum.auto()
    MultiTreadle = enum.auto()
    Liftplan = enum.auto()


@dataclasses.dataclass
class WarpWeftData:
    """Information for the WARP or WEFT sections of a WIF file.

    Args:
        threads: The number of threads. PatternData increases the value,
            if needed, so the default value of 0 results in
            the minimum required to satisfy the weaving pattern.
        color: Default color index (index into color table).
        spacing: Default thread spacing.
        thickness: Default thread thickness.
        units: Units for spacing and thickness.
    """

    threads: int = 0
    color: int | None = None
    spacing: float | None = None
    thickness: float | None = None
    units: str | None = None


@dataclasses.dataclass
class PatternData:
    """Data for a weaving pattern.

    The contents and format are intended to match the WIF specification.
    Thus indices are 1-based.

    Note that 0 is the standard value for "does not exist" or "does nothing".
    For example shaft 0 holds no warp threads and treadle 0 lifts no shafts.

    If the pattern has non-empty tieup and treadling then liftplan
    is set empty, to reduce the risk of inconsistencies.

    Args:
        name: Original file name.
        threading: Dict of thread index: shafts,
            where shaft is a set of shafts.
            Omitted entries are not threaded on any shaft.
            The values are sets of integers, instead of single integers,
            because WIF supports threading on more than one shaft.
        tieup: Dict of treadle: shaft set.
            Omitted entries raise no shafts.
        treadling: Dict of pick index: treadle set.
            Omitted entries raise no shafts.
        liftplan: Dict of pick index: shafts where shafts is a set
            of 1-based shafts. Omitted picks lift nothing.
            Omitted entries raise no shafts.
        color_table: Dict of color index: color tuple,
            where each color is a tuple of (r, g, b) values.
            The keys must include all integers from 1 through len(color_table).
        warp: Warp data; see WarpWeftData.
        weft: Weft data; see WarpWeftData.
        warp_colors: Color for each warp thread,
            as a dict of thread index: index into color_table.
        warp_spacing: Space each thread takes up,
            as a dict of thread index: spacing.
        warp_thickness: Thickness of each thread,
            as a dict of thread index: thickness.
        weft_colors: Color for each weft thread,
            as a dict of thread index: index into color_table.
        weft_spacing: Space each thread takes up,
            as a dict of thread index: spacing.
        weft_thickness: Thickness of each thread,
            as a dict of thread index: thickness.
        color_range: Minimum, maximum allowed color value (inclusive).
        is_rising_shed: If true, shafts go up, if false, shafts go down.
        source_program: Name of program that wrote the original file.
        source_version: Version of program that wrote the original file.
        num_shafts: Number of shafts.
        num_treadles: Number of treadles.
        notes: Notes as a dict of line number: note
        private_sections: App-specific data as a dict of
            section name: dict of key: value, where both are strings.

    Note:
        Many fields are cleaned up in postprocessing:

        *  `num_shafts` and `num_treadles` are increased, if needed,
          based on computation from `threading`, `tieup`, `treadling`,
          and `liftplan`. Thus you can set each of these to 0 (the default)
          to have them set to the smallest value required. The only reason to
          specify a value larger than the actual number of shafts or treadles
          is as a placeholder for an incomplete weaving pattern--one you are
          working on and have not yet provided all threadings or treadlings.

        * Warp/weft colors, `spacing`, and `thickness` have keys
          sorted, and default values are deleted.

        * `color_table` has keys sorted.

        * `threading`, `tieup`, `treadling`, and `liftplan` have their
          keys sorted in ascending order.
          Also entries with value `{}` or `{0}` are removed,
          since those values mean the same thing as no entry.
          However, 0 is not removed from sets containing other values.

        * `liftplan` is ignored and set empty if `tieup` and `treadling`
          are provided, in order to prevent inconsistent patterns.

        * Issue a UserWarning and set warp/weft_thickness/separation
          to an empty dict if data is provided but the corresponding
          default value warp/weft.thickness/separation is None.

        * Issue a UserWarning if the default warp/weft.color is invalid,
          and set it to a valid value. If the corresponding warp/weft_colors
          is specified then the new value will be one of those.
          Beyond that, the chosen color is an implementation detail;
          do not rely on a specific value being chosen.

    Raises:
        RuntimeError: If there is missing treadling information. The data must
            either include both of tieup and treadling, or else liftplan.
        RuntimeError: If the color keys are not a complete set 1, 2, ... N
            (though they don't have to be sorted on input).
        RuntimeError: If `warp_colors` or `weft_colors` is specified,
            but not `color_table`.
        RuntimeError: If `color_table` is specified, but not `color_range`.
        RuntimeError: If `color_range` invalid: length != 2 or
            color_range[0] (min) >= color_range[1] (max)
        RuntimeError: If any warp/weft_color value is out of range.
    """

    name: str
    threading: dict[int, set[int]]
    tieup: dict[int, set[int]]
    treadling: dict[int, set[int]]
    liftplan: dict[int, set[int]]
    color_table: dict[int, tuple[int, int, int]]
    warp: WarpWeftData
    weft: WarpWeftData
    warp_colors: dict[int, int] = dataclasses.field(default_factory=dict)
    warp_spacing: dict[int, float] = dataclasses.field(default_factory=dict)
    warp_thickness: dict[int, float] = dataclasses.field(default_factory=dict)
    weft_colors: dict[int, int] = dataclasses.field(default_factory=dict)
    weft_spacing: dict[int, float] = dataclasses.field(default_factory=dict)
    weft_thickness: dict[int, float] = dataclasses.field(default_factory=dict)
    color_range: tuple[int, int] | None = None
    is_rising_shed: bool = True
    source_program: str = "?"
    source_version: str = "?"
    num_shafts: int = 0
    num_treadles: int = 0
    notes: dict[int, str] = dataclasses.field(default_factory=dict)
    private_sections: dict[str, dict[str, str]] = dataclasses.field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        # Test for a missing color table
        # before checking anything else associated with colors.

        if not self.color_table:
            for warp_weft in WarpWeftNames:
                ww_colors = getattr(self, f"{warp_weft}_colors")
                if ww_colors:
                    raise RuntimeError(
                        f"No color table; cannot specify {warp_weft}_colors"
                    )
                ww_info = getattr(self, warp_weft)
                if ww_info.color is not None:
                    warnings.warn(f"No color table; ignoring {warp_weft}.color")
                    ww_info.color = None

        if self.color_table and self.color_range is None:
            raise RuntimeError("color table specified, but not color range")

        # Clean up the color_table, which has no default values,
        # and make sure all keys are present.
        self.color_table = self._clean_dict(self.color_table, dataclasses.MISSING)
        if list(self.color_table) != list(range(1, len(self.color_table) + 1)):
            raise RuntimeError("Color table missing keys; should be 1, 2, ...")

        # Check warp and weft colors and fail if any are invalid.
        # Check default warp and weft colors and fix invalid values
        # with a warning.
        if self.color_table:
            max_color_in_table = max(self.color_table)
            for warp_weft in WarpWeftNames:
                ww_colors = getattr(self, f"{warp_weft}_colors")
                ww_info = getattr(self, warp_weft)

                # Set backup_default_color to the value to use if
                # ww_info.color is absent or invalid.
                # Start with 1 for warp and 2 (if present, else 1) for weft.
                backup_default_color = 1
                if warp_weft == WarpWeftNames.weft:
                    backup_default_color = 2 if 2 in self.color_table else 1

                if ww_colors:
                    # Check that all warp/weft color indices are in range,
                    # and set backup_default_color to the first color.
                    if max(ww_colors.values()) > max_color_in_table:
                        raise RuntimeError(
                            f"Invalid {warp_weft}_colors={ww_colors}: "
                            f"one or more colors > {max_color_in_table}; "
                        )
                    if (min(ww_colors.values())) < 1:
                        raise RuntimeError(
                            f"Invalid {warp_weft}_colors={ww_colors}: one or more colors < 1"
                        )
                    backup_default_color = next(iter(ww_colors.values()))

                # Fix invalid default warp/weft color index with a warning.
                if (
                    ww_info.color is None
                    or ww_info.color < 1
                    or ww_info.color > max_color_in_table
                ):
                    if ww_info.color is None:
                        warn_msg = (
                            f"{warp_weft}.color {ww_info.color} not specified; "
                            f"setting to {backup_default_color}"
                        )
                    else:
                        warn_msg = (
                            f"{warp_weft}.color {ww_info.color} not in color table; "
                            f"setting to {backup_default_color}"
                        )
                    warnings.warn(warn_msg)
                    ww_info.color = backup_default_color

        # Clean up warp/weft colors, spacing, and threading dicts
        # Put the keys in thread order and elide default values (if known).
        for warp_weft in WarpWeftNames:
            for field_name in ("colors", *FloatAttributeNames):
                # The default color name has no final s; all other names match
                default_name = {"colors": "color"}.get(field_name, field_name)
                dict_name = f"{warp_weft}_{field_name}"
                default_class = getattr(self, warp_weft, None)
                if default_class is not None:
                    default_value = getattr(default_class, f"{default_name}")
                else:
                    default_value = None
                setattr(
                    self,
                    dict_name,
                    self._clean_dict(getattr(self, dict_name), default_value),
                )

        # Clean up the threading, tieup, treadling, and liftplan dicts
        # by putting keys in order and eliding default values
        self.threading = self._clean_ints_set_dict(self.threading)
        self.tieup = self._clean_ints_set_dict(self.tieup)
        self.treadling = self._clean_ints_set_dict(self.treadling)
        if self.tieup and self.treadling:
            self.liftplan = {}
        else:
            self.liftplan = self._clean_ints_set_dict(self.liftplan)
            self.tieup = {}
            self.treadling = {}

        # Increase number of threads as needed.
        self.warp.threads = max(self.warp.threads, self.get_num_ends())
        self.weft.threads = max(self.weft.threads, self.get_num_picks())

        # Compute treadling_type.
        # Favor tieup + treadling over liftplan
        # since it is easy to convert to liftplan, but not back again.
        # Also increase self.num_shafts and self.num_treadles as needed.
        if self.tieup and self.treadling:
            max_num_treadles_per_pick = max(
                len(treadles) for treadles in self.treadling.values()
            )
            if max_num_treadles_per_pick == 1:
                self.treadling_type = TreadlingType.SingleTreadle
            else:
                self.treadling_type = TreadlingType.MultiTreadle

            self.num_shafts = max(self.num_shafts, self.get_max_shaft())
            self.num_treadles = max(self.num_treadles, self.get_max_treadle())
        elif self.liftplan:
            self.treadling_type = TreadlingType.Liftplan

            # A liftplan has the same number of treadles as shafts,
            # so grow self.num_treadles and self.num_shafts
            # to accommodate both.
            max_shaft = self.get_max_shaft()
            self.num_treadles = max(self.num_treadles, max_shaft)
            self.num_shafts = max(self.num_shafts, max_shaft)

        else:
            raise RuntimeError(
                "Must specify non-empty liftplan, or both tieup and treadling"
            )

        if self.color_range is not None:
            if len(self.color_range) != 2:
                raise RuntimeError(
                    f"Invalid color range={self.color_range}; must be two values"
                )

            if self.color_range[0] >= self.color_range[1]:
                raise RuntimeError(
                    f"Invalid color range={self.color_range}; min must be < max"
                )

            if self.color_table:
                # Check that all rgb values in the color table are in range.
                for i, color_rgb in self.color_table.items():
                    if (
                        min(color_rgb) < self.color_range[0]
                        or max(color_rgb) > self.color_range[1]
                    ):
                        raise RuntimeError(
                            f"color table entry {i}={color_rgb} invalid: "
                            f"one or more values not in range "
                            f"[{self.color_range[0]}, {self.color_range[1]}]"
                        )

        for warp_weft in WarpWeftNames:
            ww_info = getattr(self, warp_weft)
            for meas in FloatAttributeNames:
                datadict = getattr(self, f"{warp_weft}_{meas}")
                default = getattr(ww_info, meas)
                if not datadict:
                    # We don't care if the default is None,
                    # since there is no corresponding data
                    continue
                if default is None and datadict:
                    warnings.warn(
                        f"Ignoring {warp_weft}_{meas}: default value not specified",
                    )
                    setattr(self, f"{warp_weft}_{meas}", dict())

    def get_num_ends(self) -> int:
        """Get the maximum threaded warp end number."""
        return max(self.threading, default=0)

    def get_num_picks(self) -> int:
        """Get the maximum treadled pick number."""
        if self.tieup and self.treadling:
            return max(self.treadling, default=0)
        elif self.liftplan:
            return max(self.liftplan, default=0)
        return 0

    def get_max_shaft(self) -> int:
        """Get the maximum shaft number that is threaded or can be raised.

        "Can be" because if there is a tieup and treadling,
        it returns the maximum shaft number in the tieup,
        even if no treadles raise it.
        """
        max_threaded_shaft = max(set().union(*self.threading.values()), default=0)

        if self.tieup and self.treadling:
            max_tied_shaft = max(set().union(*self.tieup.values()), default=0)
        else:
            max_tied_shaft = max(set().union(*self.liftplan.values()), default=0)
        return max(max_threaded_shaft, max_tied_shaft)

    def get_max_treadle(self) -> int:
        """Get the max treadle number from tieup & treadling, or liftplan."""
        if self.treadling and self.tieup:
            max_treadle_num_in_tieup = max(self.tieup, default=0)
            max_treadle_num_in_treadling = max(
                max(treadles) for treadles in self.treadling.values()
            )
            return max(max_treadle_num_in_tieup, max_treadle_num_in_treadling)
        elif self.liftplan:
            return max(max(treadles) for treadles in self.liftplan.values())
        else:
            return 0

    def get_pick(self, pick_num: int, get_shafts_to_raise: bool) -> set[int]:
        """Get the set of shafts for the specified pick, with no 0.

        If self.is_rising_shed or get_shafts_to_raise,
        this is the set of shafts to raise. Otherwise it is the
        set of shafts to lower.

        Args:
            pick_num: 1-based pick number. Out of range values return
                the empty set, regardless of rising or sinking shed.
            get_shafts_to_raise: If True, then return the shafts to raise,
                even if the pattern is sinking shed.
        """
        if pick_num < 1 or pick_num > self.get_num_picks():
            return set()

        if self.tieup and self.treadling:
            treadle_set = self.treadling.get(pick_num, set())
            shaft_set = set().union(
                *(self.tieup.get(treadle, set()) for treadle in treadle_set - {0})
            )
        else:
            shaft_set = self.liftplan.get(pick_num, set())

        if get_shafts_to_raise and not self.is_rising_shed:
            # shaft_set is the set of shafts to lower,
            # but we want the set of shafts to raise; invert the set
            all_shafts = set().union(*self.threading.values()) - {0}
            shaft_set = all_shafts - shaft_set

        return shaft_set - {0}

    def _clean_dict(
        self, data: dict[int, ValueType], default_value: Any
    ) -> dict[int, ValueType]:
        """Make a copy of a dict of int: Any that is sorted by key
        and omits default entries.

        To retain all values, specify default_value=dataclasses.MISSING,
        or any other value that can't appear in the dict.
        """
        return {key: data[key] for key in sorted(data) if data[key] != default_value}

    def _clean_ints_set_dict(self, data: dict[int, set[int]]) -> dict[int, set[int]]:
        """Make a copy of a dict of int: set-of-int that is sorted by key
        and omit items with value {} or {0}.
        """
        return {key: data[key] for key in sorted(data) if bool(data[key] - {0})}


def make_liftplan(pattern: PatternData) -> dict[int, set[int]]:
    """Generate a lift plan with no 0 in the shafts and no empty picks.

    If the pattern has both a liftplan and treadling, ignore the liftplan.
    """
    result: dict[int, set[int]] = {}
    num_picks = pattern.get_num_picks()
    for pick in range(1, num_picks + 1):
        if shaft_set := pattern.get_pick(pick, get_shafts_to_raise=False) - {0}:
            result[pick] = shaft_set
    return result
