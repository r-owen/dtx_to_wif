import importlib.resources
import io
import unittest

from dtx_to_wif import read_dtx, read_wif

datadir = importlib.resources.files("dtx_to_wif") / "../test_data"
bad_dtx_dir = datadir / "bad_dtx"
basic_dtx_dir = datadir / "basic_dtx"

# A minimal valid treadled pattern
MINIMAL_DTX = """@@StartDTX

@@Threading
1 2

@@Tieup
10
01

@@Treadling
1 2
"""


class TestDtxReader(unittest.TestCase):
    def test_read_bad_files(self):
        # Note: a few errors are not possible in dtx files,
        # since the data is in lists, not dicts. Test what we can.
        for dtx_file_path in bad_dtx_dir.rglob("*.dtx"):  # type: ignore
            with self.subTest(file=dtx_file_path.name):
                with dtx_file_path.open("r") as f:
                    with self.assertRaises(RuntimeError):
                        read_dtx(f)

    def test_read_dtx_compared_to_read_wif(self):
        files_found = 0
        for dtx_path in basic_dtx_dir.rglob("*.dtx"):  # type: ignore
            files_found += 1
            with self.subTest(file=dtx_path.stem):
                wif_path = datadir / "desired_basic_wif" / (dtx_path.stem + ".wif")
                with dtx_path.open("r") as f:
                    parsed_dtx = read_dtx(f)
                with wif_path.open("r") as f:
                    parsed_wif = read_wif(f)
                assert parsed_dtx == parsed_wif
        assert files_found == 7

    def test_text_before_first_section(self):
        expected = read_dtx(io.StringIO(MINIMAL_DTX))
        pattern = read_dtx(io.StringIO("some text\n%%key value\n" + MINIMAL_DTX))
        assert pattern == expected

        # A file with no sections is not a dtx file
        with self.assertRaises(RuntimeError):
            read_dtx(io.StringIO("some text\nmore text\n"))

    def test_imprint(self):
        assert read_dtx(io.StringIO(MINIMAL_DTX)).source_version == "?"
        for imprint, expected_version in (
            ("", "?"),
            ("PCW", "?"),
            ("PCW 4", "4"),
            ("PCW 4.2.0 Silver", "4.2"),
        ):
            with self.subTest(imprint=imprint):
                dtx_text = f"{MINIMAL_DTX}\n@@Imprint\n{imprint}\n"
                pattern = read_dtx(io.StringIO(dtx_text))
                assert pattern.source_version == expected_version

    def test_metadata_with_no_key(self):
        dtx_text = f"{MINIMAL_DTX}\n@@Info\n%%\n%%shafts 8\n"
        pattern = read_dtx(io.StringIO(dtx_text))
        assert pattern.num_shafts == 8

    def test_empty_tieup(self):
        header = "@@StartDTX\n@@Threading\n1 2\n@@Tieup\n"
        # Shed direction must come from the liftplan, not the empty tieup.
        # Note: sinking shed is indicated by 4 percent signs.
        for sinking_line, is_rising_shed in (("", True), ("%%%%sinking\n", False)):
            with self.subTest(is_rising_shed=is_rising_shed):
                dtx_text = f"{header}@@Liftplan\n{sinking_line}10\n01\n"
                pattern = read_dtx(io.StringIO(dtx_text))
                assert pattern.tieup == {}
                assert pattern.liftplan == {1: {1}, 2: {2}}
                assert pattern.is_rising_shed == is_rising_shed

        # An empty tieup with no liftplan is an error
        with self.assertRaises(RuntimeError):
            read_dtx(io.StringIO(f"{header}@@Treadling\n1 2\n"))

    def test_uneven_tieup(self):
        for tieup in ("10\n0", "1\n01"):
            with self.subTest(tieup=tieup):
                dtx_text = MINIMAL_DTX.replace("10\n01", tieup)
                assert dtx_text != MINIMAL_DTX
                with self.assertRaisesRegex(RuntimeError, "same length"):
                    read_dtx(io.StringIO(dtx_text))


if __name__ == "__main__":
    unittest.main()
