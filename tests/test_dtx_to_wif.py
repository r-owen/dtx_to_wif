import importlib.resources
import pathlib
import shutil
import subprocess
import tempfile
import unittest

DATA_DIR = importlib.resources.files("dtx_to_wif") / "../test_data"
ACTUAL_SUBDIR = "basic_dtx"
EXPECTED_SUBDIR = "desired_basic_wif"
DESIRED_DIR = DATA_DIR / "desired_basic_wif"


class TestDtxToWif(unittest.TestCase):
    def test_dtx_to_wif(self):
        cmdname = "dtx_to_wif"
        # Copy test_data to a temp dir and run dtx_to_wif on the copied files,
        # to avoid writing files to test_data
        with tempfile.TemporaryDirectory() as tempdirname:
            tempdir = pathlib.Path(tempdirname)
            orig_dir = DATA_DIR / ACTUAL_SUBDIR
            dtx_dir = tempdir / ACTUAL_SUBDIR

            # Copy dtx files from ACTUAL_SUBDIR
            # ignore .wif files (which should not be present,
            # but just in case...)
            ignore_wif = shutil.ignore_patterns("*.wif")
            shutil.copytree(orig_dir, dtx_dir, ignore=ignore_wif)  # type: ignore

            dtx_dir_posix = dtx_dir.as_posix()
            result = subprocess.run(
                [cmdname, dtx_dir_posix], check=True, capture_output=True
            )
            self.check_run_result(result)
            dtx_paths = [path for path in dtx_dir.rglob("*.dtx")]
            assert len(dtx_paths) == 7
            for dtx_path in dtx_paths:
                wif_path = dtx_path.with_suffix(".wif")
                self.check_wif(wif_path)

            # Erase the contents of the wif files in the basic_wrk dir tree
            # (leaving empty WIF files) and run again.
            # All wif files should be empty because they are not overwritten.
            for dtx_path in dtx_paths:
                wif_path = dtx_path.with_suffix(".wif")
                with wif_path.open("w") as f:
                    f.truncate()
            result = subprocess.run(
                [cmdname, dtx_dir_posix], check=True, capture_output=True
            )
            self.check_run_result(result)
            for dtx_path in dtx_paths:
                wif_path = dtx_path.with_suffix(".wif")
                assert wif_path.is_file()
                with wif_path.open("r") as f:
                    data = f.read()
                    assert data == ""

            # Check that --overwrite replaces the (currently empty) wif files
            # and check that individual files can be specified
            # (instead of, or in addition to, directories)
            filepathargs = [cmdname] + dtx_paths + ["--overwrite"]
            result = subprocess.run(filepathargs, check=True, capture_output=True)
            self.check_run_result(result)
            for dtx_path in dtx_paths:
                wif_path = dtx_path.with_suffix(".wif")
                self.check_wif(wif_path)

    def check_run_result(self, result):
        """Check the result from running the function.

        Args:
            result: Return value from subprocess.run_result,
                which must be configured to capture stderr and stdout.
        """
        assert result.returncode == 0
        assert result.stderr == b""

    def check_wif(self, wif_path):
        """Compare a written WIF to the expected WIF.

        This is a picky character-by-character comparison.
        """
        assert wif_path.is_file()
        desired_wif_path = DATA_DIR / EXPECTED_SUBDIR / wif_path.name
        with wif_path.open("r") as file1:
            data1 = file1.read()
        with desired_wif_path.open("r") as file2:
            data2 = file2.read()
        assert data1 == data2


if __name__ == "__main__":
    unittest.main()
