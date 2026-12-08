import importlib.resources
import io
import pathlib
import shutil
import subprocess
import tempfile
import unittest

from dtx_to_wif import read_wrk, write_wif

orig_dir = importlib.resources.files("dtx_to_wif") / "../test_data/basic_wrk"
SUBDIR = "basic_wrk"
EXPECTED_SUBDIR = "desired_basic_wif"


class TestWRKToWif(unittest.TestCase):
    def test_wrk_to_wif(self):
        cmdname = "wrk_to_wif"
        # Copy test_data to a temp dir and run wrk_to_wif on the copied files,
        # to avoid writing files to test_data
        with tempfile.TemporaryDirectory() as tempdirname:
            tempdir = pathlib.Path(tempdirname)
            for srcfile in orig_dir.rglob("*.WRK"):
                shutil.copy(srcfile, tempdir)

            result = subprocess.run([cmdname, tempdir], check=True, capture_output=True)
            self.check_run_result(result)
            wrk_files = [path for path in tempdir.rglob("*.WRK")]
            assert len(wrk_files) == 3
            for wrk_file in wrk_files:
                wif_file = wrk_file.with_suffix(".wif")
                assert wif_file.is_file()
                self.check_file(wrk_file)

            # Erase the contents of the wif files in the basic_wrk dir tree
            # (leaving empty WIF files) and run again.
            # All wif files should be empty because they are not overwritten.
            for wrk_path in wrk_files:
                wif_path = wrk_path.with_suffix(".wif")
                with wif_path.open("w") as f:
                    f.truncate()
            result = subprocess.run([cmdname, tempdir], check=True, capture_output=True)
            self.check_run_result(result)
            for wrk_path in wrk_files:
                wif_path = wrk_path.with_suffix(".wif")
                assert wif_path.is_file()
                with wif_path.open("r") as f:
                    data = f.read()
                    assert data == ""

            # Check that --overwrite replaces the (currently empty) wif files
            # and check that individual files can be specified
            # (instead of, or in addition to, directories)
            filepathargs = [cmdname] + wrk_files + ["--overwrite"]
            result = subprocess.run(filepathargs, check=True, capture_output=True)
            self.check_run_result(result)
            for wrk_path in wrk_files:
                self.check_file(wrk_file)

    def check_run_result(self, result):
        """Check the result from running the function.

        Args:
            result: Return value from subprocess.run_result,
                which must be configured to capture stderr and stdout.
        """
        with self.subTest(result=result):
            assert result.returncode == 0
            assert result.stderr == b""

    def check_file(self, wrk_file: pathlib.Path) -> None:
        with wrk_file.open("rb") as wrk_f:
            patterns = read_wrk(f=wrk_f, filename=wrk_file.stem)
            assert len(patterns) == 1
            pattern = patterns[0]
            expected_wif_f = io.StringIO()
            write_wif(expected_wif_f, pattern)

        wif_file = wrk_file.with_suffix(".wif")
        assert wif_file.is_file()
        with wif_file.open("r") as wif_f:
            actual_wif = wif_f.read()
        assert actual_wif == expected_wif_f.getvalue()


if __name__ == "__main__":
    unittest.main()
