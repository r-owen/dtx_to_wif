import copy
import itertools
import unittest

from dtx_to_wif.diff_patterns import compare_shaft_dicts

from dtx_to_wif import (  # isort:skip
    PatternData,
    TreadlingType,
    WarpWeftData,
    diff_patterns,
    make_liftplan,
)

# Use deep copies of this pattern in the tests.
# Deep copies allow the test to modify one pattern
# without affecting the other pattern to which it is being compared.
_Pattern = PatternData(
    name="many color multiple treadles and zeros.dtx",
    threading={1: {2}, 2: {3}, 3: {4}, 5: {1}},
    tieup={1: {1, 3}, 2: {2, 4}, 3: {1}, 4: {2}, 5: {3}, 6: {4}},
    treadling={1: {1, 6}, 2: {5}, 3: {2, 3, 4}, 4: {0, 1, 4}, 5: {5, 6}, 6: {3}},
    liftplan={},
    color_table={
        1: (255, 255, 255),
        2: (255, 0, 0),
        3: (0, 255, 0),
        4: (0, 0, 255),
        6: (0, 0, 0),
        5: (170, 170, 170),
        7: (255, 255, 15),
        8: (255, 20, 255),
        9: (30, 255, 255),
        10: (150, 50, 255),
    },
    warp=WarpWeftData(
        threads=5,
        color=3,
        spacing=0.212,
        thickness=0.103,
        units="Centimeters",
    ),
    weft=WarpWeftData(
        threads=6,
        color=8,
        spacing=0.036,
        thickness=0.051,
        units="Inches",
    ),
    warp_colors={2: 4, 3: 5, 4: 1, 5: 2},
    warp_spacing={2: 0.159, 3: 0.106, 4: 0.053},
    warp_thickness={2: 0.111, 3: 0.055, 4: 0.13},
    weft_colors={2: 9, 3: 10, 4: 6, 5: 7},
    weft_spacing={1: 0.053, 2: 0.106, 3: 0.159, 5: 0.265, 6: 0.318},
    weft_thickness={1: 0.032, 2: 0.054, 3: 0.089, 5: 0.111, 6: 0.099},
    color_range=(0, 255),
)


def get_pattern(
    *, is_liftplan: bool = False, is_rising_shed: bool = True
) -> PatternData:
    pattern = copy.deepcopy(_Pattern)
    pattern.is_rising_shed = is_rising_shed
    if is_liftplan:
        pattern.liftplan = make_liftplan(pattern)
        pattern.tieup = {}
        pattern.treadling = {}
        pattern.treadling_type = TreadlingType.Liftplan
    return pattern


class TestDiffPatterns(unittest.TestCase):
    def test_identity(self):
        for is_liftplan, is_rising_shed in itertools.product(
            (False, True), (False, True)
        ):
            pattern1 = get_pattern(
                is_liftplan=is_liftplan, is_rising_shed=is_rising_shed
            )
            pattern1.is_rising_shed = is_rising_shed
            pattern2 = copy.deepcopy(pattern1)
            assert diff_patterns(pattern1, pattern2) == []

    def test_compare_shaft_dicts(self):
        for dict1, dict2, num_diffs in (
            ({}, {}, 0),
            ({1: {1}}, {}, 1),
            ({1: {1}}, {2: {1}}, 2),
            # 0 is ignored
            ({1: {0}}, {}, 0),
            ({1: {0, 1}}, {1: {1}}, 0),
            ({1: {1}, 2: set()}, {1: {1}}, 0),
            # empty shafts (including {0} are ignored
            ({1: set(), 2: {1}}, {2: {1}}, 0),
            ({1: {1}, 2: {0}}, {1: {1}}, 0),
        ):
            with self.subTest(dict1=dict1, dict2=dict2):
                assert len(compare_shaft_dicts("end", dict1, dict2)) == num_diffs
                assert len(compare_shaft_dicts("end", dict2, dict1)) == num_diffs

    def test_color(self):
        # Delete non-default colors
        for warp_weft in ("warp", "weft"):
            pattern1 = get_pattern()
            pattern2 = get_pattern()
            color_dict1 = getattr(pattern1, f"{warp_weft}_colors")
            num_non_default_colors1 = len(color_dict1)
            non_default_color_threads = set(color_dict1)
            while non_default_color_threads:
                thread = non_default_color_threads.pop()
                del color_dict1[thread]
                expected_len = num_non_default_colors1 - len(non_default_color_threads)
                assert len(diff_patterns(pattern1, pattern2)) == expected_len
                assert len(diff_patterns(pattern2, pattern1)) == expected_len
            assert color_dict1 == {}

        # Change thread colors to a value not used in the pattern
        for warp_weft in ("warp", "weft"):
            pattern1 = get_pattern()
            pattern2 = get_pattern()
            color_dict1 = getattr(pattern1, f"{warp_weft}_colors")
            unused_color = (1, 2, 3)
            for color in color_dict1.values():
                assert color != unused_color
            for i, thread in enumerate(color_dict1):
                color_dict1[thread] = unused_color
                expected_len = i + 1
                assert len(diff_patterns(pattern1, pattern2)) == expected_len
                assert len(diff_patterns(pattern2, pattern1)) == expected_len

    def test_liftplan(self):
        for is_rising_shed in (False, True):
            pattern1 = get_pattern(is_liftplan=True, is_rising_shed=is_rising_shed)
            pattern2 = get_pattern(is_liftplan=True, is_rising_shed=is_rising_shed)

            assert diff_patterns(pattern1, pattern2) == []

            # Test deletion of picks
            num_picks2 = len(pattern2.liftplan)
            picks1 = set(pattern1.liftplan)
            while picks1:
                pick = picks1.pop()
                del pattern1.liftplan[pick]
                expected_len = num_picks2 - len(picks1)
                assert len(diff_patterns(pattern1, pattern2)) == expected_len
                assert len(diff_patterns(pattern2, pattern1)) == expected_len
            assert pattern1.liftplan == {}

            # Test modification of picks
            pattern1 = get_pattern(is_liftplan=True, is_rising_shed=is_rising_shed)
            pattern2 = get_pattern(is_liftplan=True, is_rising_shed=is_rising_shed)

            for i, shaft_set in enumerate(pattern1.liftplan.values()):
                if 1 not in shaft_set:
                    shaft_set |= {1}
                else:
                    shaft_set.pop()
                expected_len = i + 1
                assert len(diff_patterns(pattern1, pattern2)) == expected_len
                assert len(diff_patterns(pattern2, pattern1)) == expected_len

    def test_liftplan_vs_treadling(self):
        pattern1 = get_pattern()
        pattern2 = get_pattern()
        pattern2.liftplan = make_liftplan(pattern1)

        # Test that liftplan matches treadling
        assert diff_patterns(pattern1, pattern2) == []

        # Test that liftplan is lower priority than tieup & treadling
        # by deleting picks from the treadling.
        num_picks2 = len(pattern2.liftplan)
        picks2 = set(pattern2.liftplan)
        while picks2:
            pick = picks2.pop()
            del pattern1.treadling[pick]
            expected_len = num_picks2 - len(picks2)
            assert len(diff_patterns(pattern1, pattern2)) == expected_len
            assert len(diff_patterns(pattern2, pattern1)) == expected_len
        assert pattern1.liftplan == {}

    def test_threading(self):
        pattern1 = get_pattern()
        pattern2 = get_pattern()
        num_picks2 = len(pattern2.threading)

        # Test deleting ends
        picks1 = set(pattern1.threading)
        while picks1:
            pick = picks1.pop()
            del pattern1.threading[pick]
            expected_len = num_picks2 - len(picks1)
            assert len(diff_patterns(pattern1, pattern2)) == expected_len
            assert len(diff_patterns(pattern2, pattern1)) == expected_len
        assert pattern1.threading == {}

        # Test changing ends
        pattern1 = get_pattern()
        pattern2 = get_pattern()

        for i, shaft_set in enumerate(pattern1.threading.values()):
            if 1 not in shaft_set:
                shaft_set |= {1}
            else:
                shaft_set.pop()
            expected_len = i + 1
            assert len(diff_patterns(pattern1, pattern2)) == expected_len
            assert len(diff_patterns(pattern2, pattern1)) == expected_len

    def test_treadling(self):
        pattern1 = get_pattern()
        pattern2 = get_pattern()

        # Test deleting picks.
        num_threads2 = len(pattern2.treadling)
        threads1 = set(pattern1.treadling)
        while threads1:
            thread = threads1.pop()
            del pattern1.treadling[thread]
            expected_len = num_threads2 - len(threads1)
            assert len(diff_patterns(pattern1, pattern2)) == expected_len
            assert len(diff_patterns(pattern2, pattern1)) == expected_len
        assert pattern1.treadling == {}

        # Test changing picks. The difficulty is that changing the treadles
        # for a pick doesn't automatically change the resulting shaft set.
        # To fix this, change the patterns to use a liftplan-like tieup.
        # This requires redoing the treadling to limit the treadles to
        # the shaft numbers. Warning: the new treadling must not have shaft 0,
        # since popping that has no effect on the shafts raised.
        assert pattern1.num_shafts == 4
        tieup = {i: {i} for i in range(1, pattern1.num_shafts + 1)}
        treadling = {1: {1, 4}, 2: {3}, 3: {2, 3, 4}, 4: {1, 4}, 5: {2, 4}, 6: {3}}
        pattern1.tieup = tieup
        pattern2.tieup = tieup
        pattern1.treadling = copy.deepcopy(treadling)
        pattern2.treadling = copy.deepcopy(treadling)

        for i, shaft_set in enumerate(pattern1.treadling.values()):
            if 1 not in shaft_set:
                shaft_set |= {1}
            else:
                shaft_set.pop()
            expected_len = i + 1
            assert len(diff_patterns(pattern1, pattern2)) == expected_len
            assert len(diff_patterns(pattern2, pattern1)) == expected_len

    def test_sinking_shed_tieup(self):
        # It is a nuisance to convert a multi-treadled pattern
        # to sinking shed. To save trouble, make the pattern single-treadled.
        pattern1 = get_pattern(is_liftplan=False, is_rising_shed=False)
        for treadle, shaft_set in pattern1.treadling.items():
            pruned_shaft_set = shaft_set - {0}
            if len(pruned_shaft_set) == 1:
                continue
            elif len(pruned_shaft_set) > 1:
                # Pick an arbitrary element
                new_shaft_set = {list(pruned_shaft_set)[0]}
            else:
                new_shaft_set = {treadle}
            assert len(new_shaft_set) == 1
            pattern1.treadling[treadle] = new_shaft_set
        pattern2 = copy.deepcopy(pattern1)
        pattern2.is_rising_shed = True
        assert not pattern1.is_rising_shed
        assert pattern2.is_rising_shed

        # Change tieup of pattern1 to make sinking shed match.
        # This only works for single treadling!
        max_shaft_num = pattern1.get_max_shaft()
        all_shafts = {i for i in range(1, max_shaft_num + 1)}
        for treadle, shaft_set in pattern1.tieup.items():
            new_shaft_set = all_shafts - shaft_set
            pattern1.tieup[treadle] = new_shaft_set
        assert pattern1.treadling == pattern2.treadling

        assert diff_patterns(pattern1, pattern2) == []

    def test_sinking_shed_liftplan(self):
        pattern1 = get_pattern(is_liftplan=True, is_rising_shed=False)
        pattern2 = get_pattern(is_liftplan=True, is_rising_shed=True)
        for treadle, shaft_set in pattern1.treadling.items():
            pruned_shaft_set = shaft_set - {0}
            if len(pruned_shaft_set) == 1:
                continue
            elif len(pruned_shaft_set) > 1:
                # Pick an arbitrary element
                new_shaft_set = {list(pruned_shaft_set)[0]}
            else:
                new_shaft_set = {treadle}
            assert len(new_shaft_set) == 1
            pattern1.treadling[treadle] = new_shaft_set
        assert not pattern1.is_rising_shed
        assert pattern2.is_rising_shed

        # Change liftplan of pattern1 to make sinking shed match.
        max_shaft_num = pattern1.get_max_shaft()
        all_shafts = {i for i in range(1, max_shaft_num + 1)}
        for treadle, shaft_set in pattern1.liftplan.items():
            new_shaft_set = all_shafts - shaft_set
            pattern1.liftplan[treadle] = new_shaft_set

        assert diff_patterns(pattern1, pattern2) == []

    def test_sinking_shed_empty_pick(self):
        """A sinking shed pick that lowers nothing raises all shafts."""
        sinking = get_pattern(is_liftplan=True, is_rising_shed=False)
        rising = get_pattern(is_liftplan=True, is_rising_shed=True)
        sinking.liftplan = {1: {1, 2}, 3: {3}}
        rising.liftplan = {1: {3, 4}, 2: {1, 2, 3, 4}, 3: {1, 2, 4}}
        assert diff_patterns(sinking, rising) == []
        assert diff_patterns(rising, sinking) == []

        # A rising shed pick that raises nothing is not the same
        del rising.liftplan[2]
        assert len(diff_patterns(sinking, rising)) == 1
        assert len(diff_patterns(rising, sinking)) == 1


if __name__ == "__main__":
    unittest.main()
