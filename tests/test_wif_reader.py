import importlib.resources
import io
import pathlib
import shutil
import tempfile
import unittest
from typing import Any

from dtx_to_wif import TreadlingType, read_pattern_file, read_wif, write_wif
from dtx_to_wif.wif_reader import str_to_int_set

datadir = importlib.resources.files("dtx_to_wif") / "../test_data"
basic_dtx_dir = datadir / "basic_dtx"
basic_wif_dir = datadir / "basic_wif"
bad_wif_dir = datadir / "bad_wif"


class TestWifReader(unittest.TestCase):
    def test_read_bad_files(self):
        for wif_path in bad_wif_dir.rglob("*.wif"):  # type: ignore
            with self.subTest(file=wif_path.name):
                with wif_path.open("r") as f:
                    with self.assertRaises(RuntimeError):
                        read_wif(f)

    def assert_dicts_of_float_almost_equal(
        self, dict1: dict[Any, float], dict2: dict[Any, float]
    ) -> None:
        assert set(dict1) == set(dict2)
        for key in dict1:
            self.assertAlmostEqual(dict1[key], dict2[key])

    def test_default_values(self):
        wif_path = (
            datadir / "basic_wif" / "treadles with defaults and private sections.wif"
        )
        with wif_path.open("r") as f:
            pattern = read_wif(f)  # type: ignore
        assert pattern.is_rising_shed
        assert pattern.liftplan == {}
        # "key=" is read as an empty set and "key=0" as {0}
        assert pattern.threading == {1: set(), 2: {0}, 3: {4}, 5: {1}}
        assert pattern.tieup == {1: {1}, 2: {2, 4}, 3: set(), 4: {0}}
        assert pattern.treadling == {
            1: {1, 6},
            2: {5},
            3: {0, 2, 5},
            4: {0},
            5: set(),
        }
        assert pattern.treadling_type == TreadlingType.MultiTreadle
        assert pattern.warp_colors == {2: 4, 5: 2}
        assert pattern.weft_colors == {3: 10, 5: 7}
        assert pattern.warp.color == 3
        assert pattern.weft.color == 8
        self.assert_dicts_of_float_almost_equal(
            pattern.warp_spacing, {2: 0.159, 4: 0.053}
        )
        self.assert_dicts_of_float_almost_equal(
            pattern.weft_spacing, {1: 0.053, 2: 0.106}
        )
        assert pattern.notes == {
            1: "line 1 of notes",
            2: "notes line 2",
            3: "yet another line of notes",
        }
        assert pattern.private_sections == {
            "private something": {
                "empty_something": "",
                "something": "value of something",
                "5": "value of key 5",
            },
            "private something else": {
                "something_else": "value of something else",
                "25": "value of key 25",
                "empty_something_else": "",
            },
            "private something else1": {
                "190": "value of key 190",
                "something_else1": "value of something else1",
                "empty_something_else1": "",
            },
        }

    def test_default_liftplan_values(self):
        wif_path = datadir / "basic_wif" / "liftplan with defaults.wif"
        with wif_path.open("r") as f:
            pattern = read_wif(f)  # type: ignore
        assert pattern.is_rising_shed
        assert pattern.threading == {1: {3}, 2: {2}, 3: set(), 5: {0}}
        assert pattern.liftplan == {1: {1, 2, 4}, 2: set(), 3: {0}, 4: {0, 3, 4}}
        assert pattern.notes == {}
        assert pattern.private_sections == {}

    def test_str_to_int_set(self):
        for datastr, expected in (
            (None, set()),
            ("", set()),
            (" ", set()),
            (",", set()),
            ("0", {0}),
            ("0,2", {0, 2}),
            (" 1 , 3 ", {1, 3}),
            ("1,", {1}),
        ):
            with self.subTest(datastr=datastr):
                assert str_to_int_set(datastr) == expected

        with self.assertRaises(ValueError):
            str_to_int_set("1,a")

    def test_empty_sets_round_trip(self):
        """Empty sets and {0} survive being written and read."""
        for wif_path in basic_wif_dir.rglob("*.wif"):  # type: ignore
            with self.subTest(file=wif_path.name):
                pattern = read_pattern_file(wif_path)
                outf = io.StringIO()
                write_wif(outf, pattern)
                outf.seek(0)
                assert read_wif(outf) == pattern

    def test_inline_comments(self):
        """Test inline comments.

        ";" after a number or boolean starts a comment,
        but ";" after a string is literal text.
        "#" is treated the same as ";".
        Private sections are preserved.
        """
        wif_text = """[WIF]
; a comment line
# another comment line
Version=1.1
Source Program=Weave ; Wave
Source Version=1;2

[TEXT]
Title=towel ; draft 2

[WEAVING]
Rising Shed=false ; sinking
Shafts=4 ; four shafts
Treadles # blank

[WARP]
Threads=2\t; two
Color=1;white
Units=inches ; literal

[WEFT]
Threads=2#two
Color= # blank

[THREADING]
1=1 ; first
2=2 # second

[LIFTPLAN]
1=1,2 ; first
2=2

[COLOR TABLE]
1=255,255,255 ; white
2=0,0,0;black

[WEFT COLORS]
1=2 ; black
2=2

[NOTES]
1=wool ; 8/2 cotton
2=no space; here
3=color #5

[PRIVATE STUFF]
key=a ; b
number=5 ; five
hash=5 # five
no_equals
empty=
"""
        with self.assertWarns(UserWarning):  # weft color is blank
            pattern = read_wif(io.StringIO(wif_text))
        assert pattern.name == "towel ; draft 2"
        assert pattern.source_program == "Weave ; Wave"
        assert pattern.source_version == "1;2"
        assert not pattern.is_rising_shed
        assert pattern.num_shafts == 4
        assert pattern.warp.threads == 2
        assert pattern.warp.color == 1
        assert pattern.warp.units == "inches ; literal"
        assert pattern.weft.threads == 2
        assert pattern.weft.color == 2
        assert pattern.threading == {1: {1}, 2: {2}}
        assert pattern.liftplan == {1: {1, 2}, 2: {2}}
        assert pattern.color_table == {1: (255, 255, 255), 2: (0, 0, 0)}
        assert pattern.notes == {
            1: "wool ; 8/2 cotton",
            2: "no space; here",
            3: "color #5",
        }
        assert pattern.private_sections == {
            "private stuff": {
                "key": "a ; b",
                "number": "5 ; five",
                "hash": "5 # five",
                "no_equals": "",
                "empty": "",
            }
        }

        # Check that private sections survive being written and read
        outf = io.StringIO()
        write_wif(outf, pattern)
        outf.seek(0)
        assert read_wif(outf).private_sections == pattern.private_sections

    def test_read_wifw(self):
        """Check that wifw is handled just like wif."""
        with tempfile.TemporaryDirectory() as tempdirname:
            wifw_dir = pathlib.Path(tempdirname)
            for wif_path in basic_wif_dir.rglob("*.wif"):  # type: ignore
                wifw_path = wifw_dir / wif_path.with_suffix(".wifw").name
                shutil.copy(wif_path, wifw_path)
                wif1 = read_pattern_file(wif_path)
                with wif_path.open("r") as f:
                    wif2 = read_wif(f, filename=wif_path.name)
                wifw = read_pattern_file(wifw_path)
                assert wif2 == wif1
                assert wif1 == wifw

    def test_warnings(self):
        warn_dir = datadir / "warn_wif"
        for wif_path in warn_dir.rglob("*.wif"):  # type: ignore
            with self.subTest(file=wif_path.name):
                with wif_path.open("r") as f:
                    with self.assertWarns(UserWarning):
                        pattern = read_wif(f)
                    if "weft color" in wif_path.stem:
                        if "present" in wif_path.stem:
                            expected_value = None
                        else:
                            expected_value = int(pattern.notes[1])
                        assert pattern.weft.color == expected_value
                    elif "warp color" in wif_path.stem:
                        if "present" in wif_path.stem:
                            expected_value = None
                        else:
                            expected_value = int(pattern.notes[1])
                        assert pattern.warp.color == expected_value
                    elif "warp spacing" in wif_path.stem:
                        assert not pattern.warp_spacing
                    elif "weft spacing" in wif_path.stem:
                        assert not pattern.weft_spacing
                    elif "warp thickness" in wif_path.stem:
                        assert not pattern.warp_thickness
                    elif "weft thickness" in wif_path.stem:
                        assert not pattern.weft_thickness

    def test_indented_lines(self):
        """Indentation is ignored."""
        num_files = 0
        for wif_path in basic_wif_dir.rglob("*.wif"):  # type: ignore
            num_files += 1
            with self.subTest(file=wif_path.name):
                wif_text = wif_path.read_text()
                expected = read_wif(io.StringIO(wif_text))
                for indent in ("  ", "\t"):
                    # Vary the indentation, because ConfigParser only has
                    # trouble with lines indented more than the previous line.
                    indented_text = "".join(
                        indent * (i % 3) + line
                        for i, line in enumerate(wif_text.splitlines(keepends=True))
                    )
                    assert read_wif(io.StringIO(indented_text)) == expected
        assert num_files > 0

    def test_write_multiline_notes(self):
        wif_path = datadir / "basic_wif" / "liftplan with defaults.wif"
        with wif_path.open("r") as f:
            pattern = read_wif(f)
        for notes, expected_notes in (
            ({1: "a", 2: "", 4: "b"}, {1: "a", 2: "", 4: "b"}),
            ({1: "a\nb\r\nc", 2: "d"}, {1: "a", 2: "b", 3: "c", 4: "d"}),
            ({3: "z", 1: "a\n\nb\n"}, {1: "a", 2: "", 3: "b", 4: "", 6: "z"}),
        ):
            with self.subTest(notes=notes):
                pattern.notes = notes
                outf = io.StringIO()
                write_wif(outf, pattern)
                outf.seek(0)
                assert read_wif(outf).notes == expected_notes


if __name__ == "__main__":
    unittest.main()
