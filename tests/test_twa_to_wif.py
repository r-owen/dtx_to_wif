import importlib.resources
import pathlib
import shutil
import subprocess
import tempfile
import unittest

from dtx_to_wif import read_wif

DATA_DIR = importlib.resources.files("dtx_to_wif") / "../test_data"
SUBDIR = "basic_twa"
ORIG_DIR = DATA_DIR / SUBDIR


class TestTwaToWif(unittest.TestCase):
    def test_twa_to_wif(self) -> None:
        cmdname = "twa_to_wif"
        # Copy test_data to a temp dir and run twa_to_wif on the copied files,
        # to avoid writing files to test_data
        with tempfile.TemporaryDirectory() as tempdirname:
            temp_dir = pathlib.Path(tempdirname)
            temp_twa_dir = temp_dir / SUBDIR

            # Copy twa files from SUBDIR
            ignore_wif = shutil.ignore_patterns("*.wif")
            shutil.copytree(ORIG_DIR, temp_twa_dir, ignore=ignore_wif)  # type: ignore

            twa_dir_posix = temp_twa_dir.as_posix()
            result = subprocess.run(
                [cmdname, twa_dir_posix], check=True, capture_output=True
            )
            self.check_run_result(result)
            twa_paths = [path for path in temp_twa_dir.rglob("*.twa")]
            assert len(twa_paths) == 7
            for twa_path in twa_paths:
                wif_path = twa_path.with_suffix(".wif")
                self.check_wif(wif_path, temp_twa_dir)

            # Erase the contents of the wif files in the basic_wrk dir tree
            # (leaving empty WIF files) and run again.
            # All wif files should be empty because they are not overwritten.
            for twa_path in twa_paths:
                wif_path = twa_path.with_suffix(".wif")
                with wif_path.open("w") as f:
                    f.truncate()
            result = subprocess.run(
                [cmdname, twa_dir_posix], check=True, capture_output=True
            )
            self.check_run_result(result)
            for twa_path in twa_paths:
                wif_path = twa_path.with_suffix(".wif")
                assert wif_path.is_file()
                with wif_path.open("r") as f:
                    data = f.read()
                    assert data == ""

            # Check that --overwrite replaces the (currently empty) wif files
            # and check that individual files can be specified
            # (instead of, or in addition to, directories)
            filepathargs = [cmdname] + twa_paths + ["--overwrite"]
            result = subprocess.run(filepathargs, check=True, capture_output=True)
            self.check_run_result(result)
            for twa_path in twa_paths:
                wif_path = twa_path.with_suffix(".wif")
                self.check_wif(wif_path, temp_twa_dir)

    def check_run_result(self, result: subprocess.CompletedProcess) -> None:
        """Check the result from running the function.

        Args:
            result: Return value from subprocess.run_result,
                which must be configured to capture stderr and stdout.
        """
        assert result.returncode == 0
        assert result.stderr == b""

    def check_wif(self, wif_path: pathlib.Path, temp_twa_dir: pathlib.Path) -> None:
        """Compare a written WIF to the expected WIF."""
        assert wif_path.is_file()
        desired_wif_path = ORIG_DIR / wif_path.relative_to(temp_twa_dir)  # type: ignore
        assert wif_path != desired_wif_path
        with wif_path.open("r") as file1:
            pattern1 = read_wif(file1)
        with desired_wif_path.open("r") as file2:
            pattern2 = read_wif(file2)
        assert pattern1 == pattern2


if __name__ == "__main__":
    unittest.main()
