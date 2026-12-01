import importlib.resources
import unittest

from dtx_to_wif import diff_patterns, read_wif, read_wrk

datadir = importlib.resources.files("dtx_to_wif") / "../test_data"
basic_wrk_dir = datadir / "basic_wrk"


class TestWRKReader(unittest.TestCase):
    def test_read_wrk(self):
        """Test read_wrk by parsing WRK files and comparing
        the results to WIF files that ProWeave exported.
        """
        files_found = 0
        for wrk_path in basic_wrk_dir.rglob("*.WRK"):  # type: ignore
            print(f"testing {wrk_path.name!r}")
            files_found += 1
            with self.subTest(file=wrk_path.stem):
                with wrk_path.open("rb") as f:
                    patterns = read_wrk(f, filename=wrk_path.stem)
                assert len(patterns) == 1
                parsed_wrk = patterns[0]
                expected_wif_path = wrk_path.with_suffix(".wif")
                with expected_wif_path.open("r") as ef:
                    expected_pattern = read_wif(f=ef, filename=wrk_path.stem)
                differences = diff_patterns(parsed_wrk, expected_pattern)
                assert differences == []

                # At this point we know that the pattern files define
                # the same cloth. Now check for exact match, where practical.
                # warp_colors and weft_colors may not match because wrk_reader
                # excludes default colors, but ProWeave export includes them.
                for fieldname in (
                    "threading",
                    "tieup",
                    "treadling",
                    "liftplan",
                    "color_table",
                ):
                    if "liftplan" in wrk_path.name and fieldname in {
                        "tieup",
                        "treadling",
                    }:
                        # ProWeave's exported WIF liftplan files include
                        # tieup and treadling, in addition to liftplan,
                        # but read_wrk does not.
                        assert getattr(parsed_wrk, fieldname) == dict()
                    else:
                        assert getattr(parsed_wrk, fieldname) == getattr(
                            expected_pattern, fieldname
                        )
        assert files_found == 3


if __name__ == "__main__":
    unittest.main()
