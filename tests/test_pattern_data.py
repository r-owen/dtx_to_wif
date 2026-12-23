import unittest
from typing import Any

from dtx_to_wif import PatternData, TreadlingType, WarpWeftData, make_liftplan


def make_pattern(**kwargs: Any) -> PatternData:
    """Make a pattern with 2 threaded shafts,
    but no tieup, treadling, liftplan, or colors
    unless you provide them in kwargs.

    Keyword arguments override hard-coded pattern data.
    """
    argdict: dict[str, Any] = dict(
        name="test",
        threading={1: {1}, 2: {2}},
        tieup={},
        treadling={},
        liftplan={},
        color_table={},
        warp=WarpWeftData(),
        weft=WarpWeftData(),
    )
    argdict.update(kwargs)
    return PatternData(**argdict)


class TestPatternData(unittest.TestCase):
    def test_liftplan_num_shafts_and_treadles(self):
        """num_treadles = num_shafts."""
        for liftplan, expected_num_shafts in (
            ({1: {1, 5}, 6: {1}}, 5),
            ({1: {1, 4}, 2: {1, 6}}, 6),
        ):
            with self.subTest(
                liftplan=liftplan, expected_num_shafts=expected_num_shafts
            ):
                pattern = make_pattern(
                    liftplan=liftplan,
                )
                assert pattern.treadling_type == TreadlingType.Liftplan
                assert pattern.num_shafts == expected_num_shafts
                assert pattern.num_treadles == expected_num_shafts

    def test_liftplan_with_unused_tieup(self):
        """A tieup with no treadling must not hide shafts in the liftplan."""
        pattern = make_pattern(tieup={1: {1}}, liftplan={1: {1}, 2: {7}})
        assert pattern.treadling_type == TreadlingType.Liftplan
        assert pattern.num_shafts == 7
        assert pattern.get_max_shaft() == 7

    def test_treadled_num_shafts_and_treadles(self):
        pattern = make_pattern(tieup={1: {1}, 2: {5}}, treadling={1: {1}, 2: {2}})
        assert pattern.num_shafts == 5
        assert pattern.num_treadles == 2

    def test_make_liftplan(self):
        for is_rising_shed in (False, True):
            with self.subTest(is_rising_shed=is_rising_shed):
                # Liftplan; shaft 0 and empty picks are omitted
                pattern = make_pattern(
                    liftplan={1: {1}, 2: {0}, 3: {0, 2}, 4: {1, 2}},
                    is_rising_shed=is_rising_shed,
                )
                assert make_liftplan(pattern) == {1: {1}, 3: {2}, 4: {1, 2}}

                # Tieup and treadling; treadle 3 is not tied to any shaft
                tieup = {1: {1}, 2: {0, 2}}
                treadling = {1: {1}, 2: {3}, 3: {0, 2}, 4: {1, 2}}
                pattern = make_pattern(
                    tieup=tieup, treadling=treadling, is_rising_shed=is_rising_shed
                )
                assert make_liftplan(pattern) == {1: {1}, 3: {2}, 4: {1, 2}}

                # Tieup and treadling take priority over liftplan
                pattern = make_pattern(
                    tieup=tieup,
                    treadling=treadling,
                    liftplan={1: {2}, 9: {1}},
                    is_rising_shed=is_rising_shed,
                )
                assert make_liftplan(pattern) == {1: {1}, 3: {2}, 4: {1, 2}}

                # Treadling is ignored if there is no tieup
                pattern = make_pattern(
                    treadling={1: {1}},
                    liftplan={1: {1}, 2: {2}},
                    is_rising_shed=is_rising_shed,
                )
                assert make_liftplan(pattern) == {1: {1}, 2: {2}}


if __name__ == "__main__":
    unittest.main()
