import importlib.resources
import pathlib
import shutil
import subprocess
import tempfile
import unittest

from dtx_to_wif import read_wif

DATA_DIR = importlib.resources.files("dtx_to_wif") / "../test_data"

ACTUAL_SUBDIR = "basic_wpo"
EXPECTED_SUBDIR = "desired_basic_wif"


class TestWpoToWif(unittest.TestCase):
    """Test wpo_to_wif command-line script."""

    def test_wpo_to_wif(self):
        cmdname = "wpo_to_wif"

        # Copy test_data to a temp dir and run wpo_to_wif on the copied files,
        # to avoid writing files to test_data
        with tempfile.TemporaryDirectory() as tempdirname:
            tempdir = pathlib.Path(tempdirname)
            orig_dir = DATA_DIR / ACTUAL_SUBDIR
            wpo_dir = tempdir / ACTUAL_SUBDIR

            # Copy dtx files from ACTUAL_SUBDIR
            # ignore .wif files (which should not be present,
            # but just in case...)
            ignore_wif = shutil.ignore_patterns("*.wif")
            shutil.copytree(orig_dir, wpo_dir, ignore=ignore_wif)  # type: ignore

            wpo_dir_posix = wpo_dir.as_posix()
            result = subprocess.run(
                [cmdname, wpo_dir_posix], check=True, capture_output=True
            )
            self.check_run_result(result)
            wpo_files = [path for path in wpo_dir.rglob("*.wpo")]
            assert len(wpo_files) == 8
            for wpo_file in wpo_files:
                wif_path = wpo_file.with_suffix(".wif")
                self.check_wif(wif_path)

            # Erase the contents of the wif files in the basic_wrk dir tree
            # (leaving empty WIF files) and run again.
            # All wif files should be empty because they are not overwritten.
            for wpo_file in wpo_files:
                wif_path = wpo_file.with_suffix(".wif")
                with wif_path.open("w") as f:
                    f.truncate()
            result = subprocess.run(
                [cmdname, wpo_dir_posix], check=True, capture_output=True
            )
            self.check_run_result(result)
            for wpo_file in wpo_files:
                wif_path = wpo_file.with_suffix(".wif")
                assert wif_path.is_file()
                with wif_path.open("r") as f:
                    data = f.read()
                    assert data == ""

            # Check that --overwrite replaces the (currently empty) wif files
            # and check that individual files can be specified
            # (instead of, or in addition to, directories)
            filepathargs = [cmdname] + wpo_files + ["--overwrite"]
            result = subprocess.run(filepathargs, check=True, capture_output=True)
            self.check_run_result(result)
            for wpo_file in wpo_files:
                wif_path = wpo_file.with_suffix(".wif")
                self.check_wif(wif_path)

    def check_run_result(self, result):
        """Check the result from running the function.

        Args:
            result: Return value from subprocess.run_result,
                which must be configured to capture stderr and stdout.
        """
        assert result.returncode == 0
        assert result.stderr == b""

    def check_wif(self, wif_path: pathlib.Path) -> None:
        """Compare the actual wif file to the desired wif file."

        Allow the actual wif file to have extra ends and picks
        and check that they have the expected associated values.
        """
        with wif_path.open("r") as file1:
            actual_data = read_wif(file1)
        expected_path = DATA_DIR / EXPECTED_SUBDIR / wif_path.name
        with expected_path.open("r") as file2:
            expected_data = read_wif(file2)  # type: ignore

        assert actual_data.name == wif_path.with_suffix(".wpo").name
        assert actual_data.source_program == "WeavePoint"
        assert actual_data.source_version == "7"

        for fieldname in (
            "threading",
            "liftplan",
            "color_range",
            "is_rising_shed",
            "num_shafts",
            "num_treadles",
        ):
            with self.subTest(fieldname=fieldname):
                assert getattr(actual_data, fieldname) == getattr(
                    expected_data, fieldname
                )

        # WeavePoint files have a tieup entry for every treadle,
        # so ignore treadles that are not tied to any shaft.
        actual_tieup = {k: v for k, v in actual_data.tieup.items() if v}
        expected_tieup = {k: v for k, v in expected_data.tieup.items() if v}
        assert actual_tieup == expected_tieup

        # WeavePoint does not preserve treadle 0
        assert expected_data.treadling.keys() == actual_data.treadling.keys()
        for key in expected_data.treadling:
            assert actual_data.treadling[key] - {0} == expected_data.treadling[key] - {
                0
            }

        # Compare color tables, ignoring keys not in the actual data
        for key, value in expected_data.color_table.items():
            assert actual_data.color_table[key] == value

        # Compare warp and weft colors.
        for direction in ("warp", "weft"):
            actual_colors = getattr(actual_data, f"{direction}_colors")
            expected_colors = getattr(expected_data, f"{direction}_colors")
            actual_default = getattr(actual_data, direction).color
            expected_default = getattr(expected_data, direction).color
            num_threads = getattr(expected_data, direction).threads
            expected_threads_set = set(range(1, num_threads + 1))
            # Check that there are no actual or expected thread colors
            # for threads that are out of the expected range
            assert actual_colors.keys() - expected_threads_set == set()
            assert expected_colors.keys() - expected_threads_set == set()

            # Compare colors for all threads that were in the original
            # wif file that was read into WeavePoint to produce
            # the .wpo file. Any additional threads that WeavePoint
            # added (and there will be many) need not match.
            for thread in expected_threads_set:
                assert expected_colors.get(
                    thread, expected_default
                ) == actual_colors.get(thread, actual_default)

        # The code cannot read thread spacing or thickness
        for fieldname in (
            "warp_spacing",
            "warp_thickness",
            "weft_spacing",
            "weft_thickness",
        ):
            with self.subTest(fieldname=fieldname):
                assert getattr(actual_data, fieldname) == {}

    def compare_dicts(self, actual, expected, actual_default, expected_default):
        for key, value in expected.items():
            assert actual.get(key, actual_default) == value
        for extra_key in actual.keys() - expected.keys():
            assert actual[extra_key] == actual_default


if __name__ == "__main__":
    unittest.main()
