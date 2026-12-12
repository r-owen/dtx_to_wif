import importlib.resources
import re
import unittest

from dtx_to_wif import diff_patterns, read_wif, read_wrk

DATA_DIR = importlib.resources.files("dtx_to_wif") / "../test_data"
BASIC_WRK_DIR = DATA_DIR / "basic_wrk"

MULTI_PATTERN_RE = re.compile(r".* (\d)x$")


class TestWRKReader(unittest.TestCase):
    def test_read_wrk(self):
        """Test read_wrk by parsing WRK files and comparing
        the results to WIF files that ProWeave exported.
        """
        num_wrk_files_found = 0
        for wrk_path in BASIC_WRK_DIR.rglob("*.WRK"):  # type: ignore
            print(f"testing {wrk_path.name!r}")
            num_wrk_files_found += 1
            with self.subTest(file=wrk_path.stem):
                with wrk_path.open("rb") as f:
                    patterns = read_wrk(f, filename=wrk_path.stem)

                match = MULTI_PATTERN_RE.match(wrk_path.stem)
                expected_num_patterns = 1 if match is None else int(match.group(1))
                assert len(patterns) == expected_num_patterns
                for i, pattern in enumerate(patterns):
                    wif_suffix = f" {i + 1}" if expected_num_patterns > 1 else ""
                    wif_stem = wrk_path.stem + wif_suffix
                    expected_wif_path = wrk_path.with_stem(wif_stem).with_suffix(".wif")
                    with expected_wif_path.open("r") as ef:
                        expected_pattern = read_wif(f=ef, filename=wrk_path.stem)
                    differences = diff_patterns(pattern, expected_pattern)
                    assert differences == []

                    # At this point we know the pattern files define
                    # the same cloth.
                    # Now check for exact match, where practical.
                    # warp_colors and weft_colors likely won't match,
                    # because wrk_reader excludes default colors,
                    # but ProWeave export includes them.
                    for fieldname in (
                        "threading",
                        "tieup",
                        "treadling",
                        "liftplan",
                        "color_table",
                    ):
                        assert getattr(pattern, fieldname) == getattr(
                            expected_pattern, fieldname
                        )
        assert num_wrk_files_found == 4


if __name__ == "__main__":
    unittest.main()
