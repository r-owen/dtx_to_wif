import copy
import unittest
from typing import Any

from dtx_to_wif import (  # isort:skip
    PatternData,
    TreadlingType,
    WarpWeftData,
    make_liftplan,
    make_rising_liftplan,
)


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
        """For a liftplan num shafts == num treadles."""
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
                assert pattern.get_max_shaft() == expected_num_shafts
                assert pattern.get_max_treadle() == expected_num_shafts

    def test_liftplan_with_unused_tieup(self):
        pattern = make_pattern(tieup={1: {1}}, liftplan={1: {1}, 2: {7}})
        assert pattern.treadling_type == TreadlingType.Liftplan
        assert pattern.num_shafts == 7
        assert pattern.get_max_shaft() == 7

    def test_liftplan_with_unused_treadling(self):
        pattern = make_pattern(treadling={1: {1}}, liftplan={1: {1}, 2: {7}})
        assert pattern.treadling_type == TreadlingType.Liftplan
        assert pattern.num_shafts == 7
        assert pattern.get_max_shaft() == 7

    def test_treadled_num_shafts_and_treadles(self):
        pattern = make_pattern(tieup={1: {1}, 2: {5}}, treadling={1: {1}, 2: {2}})
        assert pattern.num_shafts == 5
        assert pattern.num_treadles == 2

    def test_mismatched_liftplan(self):
        """If tieup, treadling, and liftplan are all provided,
        liftplan is only retained if it matches.
        """
        tieup = {1: {1}, 2: {0, 2}}
        treadling = {1: {1}, 2: {2}, 3: {0, 2}, 4: {1, 2}, 5: set(), 6: {3}}
        liftplan = {1: {1}, 2: {0, 2}, 3: {0, 2}, 4: {0, 1, 2}, 5: set(), 6: set()}

        pattern = make_pattern(tieup=tieup, treadling=treadling, liftplan=liftplan)
        assert pattern.tieup == tieup
        assert pattern.treadling == treadling
        assert pattern.liftplan == liftplan

        # Remove entries that raise nothing:
        liftplan2 = {1: {1}, 2: {0, 2}, 3: {0, 2}, 4: {0, 1, 2}}
        pattern = make_pattern(tieup=tieup, treadling=treadling, liftplan=liftplan2)
        assert pattern.tieup == tieup
        assert pattern.treadling == treadling
        assert pattern.liftplan == liftplan2

        # Shaft 0 is relevant:
        liftplan3 = {1: {1}, 2: {2}, 3: {0, 2}, 4: {0, 1, 2}}
        with self.assertWarns(UserWarning):
            pattern = make_pattern(tieup=tieup, treadling=treadling, liftplan=liftplan3)
        assert pattern.tieup == tieup
        assert pattern.treadling == treadling
        assert pattern.liftplan == {}

        # Remove entries that make a difference
        for pick in liftplan2.keys():
            liftplan4 = copy.deepcopy(liftplan2)
            del liftplan4[pick]
            with self.assertWarns(UserWarning):
                pattern = make_pattern(
                    tieup=tieup, treadling=treadling, liftplan=liftplan4
                )
            assert pattern.tieup == tieup
            assert pattern.treadling == treadling
            assert pattern.liftplan == {}

    def test_make_liftplan(self):
        for is_rising_shed in (False, True):
            with self.subTest(is_rising_shed=is_rising_shed):
                # Liftplan; shaft 0 is omitted
                pattern = make_pattern(
                    liftplan={1: {1}, 2: {0}, 3: {0, 2}, 4: {1, 2}},
                    is_rising_shed=is_rising_shed,
                )
                assert make_liftplan(pattern) == {1: {1}, 2: set(), 3: {2}, 4: {1, 2}}
                rising_liftplan = make_rising_liftplan(pattern)
                if is_rising_shed:
                    assert rising_liftplan == make_liftplan(pattern)
                else:
                    assert rising_liftplan == {1: {2}, 2: {1, 2}, 3: {1}, 4: set()}

                # Tieup and treadling; treadle 3 is not tied to any shaft
                tieup = {1: {1}, 2: {0, 2}}
                treadling = {1: {1}, 2: {3}, 3: {0, 2}, 4: {1, 2}}
                pattern = make_pattern(
                    tieup=tieup, treadling=treadling, is_rising_shed=is_rising_shed
                )
                assert make_liftplan(pattern) == {1: {1}, 2: set(), 3: {2}, 4: {1, 2}}
                rising_liftplan = make_rising_liftplan(pattern)
                if is_rising_shed:
                    assert rising_liftplan == make_liftplan(pattern)
                else:
                    assert rising_liftplan == {1: {2}, 2: {1, 2}, 3: {1}, 4: set()}

                # Liftplan is ignored with a warning
                # if it does not match tieup and treadling.
                with self.assertWarns(UserWarning):
                    pattern = make_pattern(
                        tieup=tieup,
                        treadling=treadling,
                        liftplan={1: {2}, 9: {1}},
                        is_rising_shed=is_rising_shed,
                    )
                assert make_liftplan(pattern) == {1: {1}, 2: set(), 3: {2}, 4: {1, 2}}
                rising_liftplan = make_rising_liftplan(pattern)
                if is_rising_shed:
                    assert rising_liftplan == make_liftplan(pattern)
                else:
                    assert rising_liftplan == {1: {2}, 2: {1, 2}, 3: {1}, 4: set()}

                # Treadling is ignored if there is no tieup.
                pattern = make_pattern(
                    treadling=treadling,
                    liftplan={1: {1}, 2: {2}},
                    is_rising_shed=is_rising_shed,
                )
                assert make_liftplan(pattern) == {1: {1}, 2: {2}}
                rising_liftplan = make_rising_liftplan(pattern)
                if is_rising_shed:
                    assert rising_liftplan == make_liftplan(pattern)
                else:
                    assert rising_liftplan == {1: {2}, 2: {1}}

                # Tieup is ignored if there is no treadling.
                pattern = make_pattern(
                    tieup=tieup,
                    liftplan={1: {1}, 2: {2}},
                    is_rising_shed=is_rising_shed,
                )
                assert make_liftplan(pattern) == {1: {1}, 2: {2}}
                rising_liftplan = make_rising_liftplan(pattern)
                if is_rising_shed:
                    assert rising_liftplan == make_liftplan(pattern)
                else:
                    assert rising_liftplan == {1: {2}, 2: {1}}

    def test_get_pick_shafts_with_empty_picks(self):
        """For a sinking shed, a pick that lowers nothing raises all shafts."""
        tieup = {1: {1}, 2: {2}, 3: {1, 2}}
        # Pick 2 is omitted, pick 3 only has 0, and pick 4 has all shafts.
        # In the last case pick 2 uses treadle 4, which is not tied up.
        for kwargs in (
            dict(liftplan={1: {1}, 3: {0}, 4: {1, 2}, 5: {2}}),
            dict(tieup=tieup, treadling={1: {1}, 3: {0}, 4: {3}, 5: {2}}),
            dict(tieup=tieup, treadling={1: {1}, 2: {4}, 3: {0}, 4: {3}, 5: {2}}),
        ):
            for is_rising_shed in (False, True):
                with self.subTest(kwargs=kwargs, is_rising_shed=is_rising_shed):
                    pattern = make_pattern(is_rising_shed=is_rising_shed, **kwargs)
                    # Picks 0 and 6 are out of range, so always empty
                    shafts = [pattern.get_pick_shafts(i) for i in range(7)]
                    assert shafts == [set(), {1}, set(), set(), {1, 2}, {2}, set()]

                    rising = [pattern.get_pick_rising_shafts(i) for i in range(7)]
                    if is_rising_shed:
                        assert rising == shafts
                    else:
                        assert rising == [
                            set(),
                            {2},
                            {1, 2},
                            {1, 2},
                            set(),
                            {1},
                            set(),
                        ]

    def test_get_max_treadle_with_empty_picks(self):
        """Empty treadle and shaft sets are allowed."""
        tieup = {1: {1}, 2: {2}}
        for kwargs, expected_max_treadle in (
            (dict(tieup=tieup, treadling={1: {1}, 2: set(), 3: {3}}), 3),
            (dict(tieup=tieup, treadling={1: {1}, 2: set()}), 2),
            (dict(tieup=tieup, treadling={1: set()}), 2),
            (dict(liftplan={1: {1}, 2: set(), 3: {4}}), 4),
            (dict(liftplan={1: {1}, 2: set()}), 1),
            (dict(liftplan={1: set()}), 0),
        ):
            with self.subTest(kwargs=kwargs):
                pattern = make_pattern(**kwargs)
                assert pattern.get_max_treadle() == expected_max_treadle


if __name__ == "__main__":
    unittest.main()
