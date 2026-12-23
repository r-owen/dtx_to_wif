import contextlib
import importlib.resources
import io
import pathlib
import shutil
import tempfile
import unittest
from collections.abc import Callable
from unittest import mock

from dtx_to_wif import run_dtx_to_wif, run_wrk_to_wif
from dtx_to_wif.run_x_to_wif import get_files

DATA_DIR = importlib.resources.files("dtx_to_wif") / "../test_data"
DTX_PATH = DATA_DIR / "basic_dtx/level2/two color liftplan sinking shed.dtx"
WRK_PATH = DATA_DIR / "basic_wrk/liftplan.WRK"


class TestRunXToWif(unittest.TestCase):
    def setUp(self) -> None:
        tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(tempdir.cleanup)
        self.root = pathlib.Path(tempdir.name)

    def test_get_files(self):
        # File names differ by more than case, because
        # some file systems are not case-sensitive.
        subdir = self.root / "dir"
        nested_dir = subdir / "nested.wrk"  # a directory, despite the suffix
        nested_dir.mkdir(parents=True)
        expected_in_dir = {
            subdir / "lower.wrk",
            subdir / "upper.WRK",
            subdir / "mixed.Wrk",
            nested_dir / "dotted v1.5.wrk",
        }
        single = self.root / "single.wrk"
        other = subdir / "other.txt"
        missing = self.root / "missing.wrk"
        for path in (*expected_in_dir, single, other):
            path.touch()

        for suffix in (".wrk", ".WRK"):
            with self.subTest(suffix=suffix):
                with contextlib.redirect_stdout(io.StringIO()) as stdout:
                    files = get_files(
                        [single, subdir, subdir / "lower.wrk", other, missing],
                        suffix=suffix,
                    )
                assert files[0] == single
                assert set(files) == expected_in_dir | {single}
                assert len(files) == len(set(files))
                skipped = stdout.getvalue().splitlines()
                assert len(skipped) == 2
                assert str(other) in skipped[0]
                assert str(missing) in skipped[1]

        with self.assertRaises(ValueError):
            get_files([subdir], suffix="wrk")

    def test_suffix_case(self):
        """Files are converted regardless of the case of the suffix."""
        run_func: Callable[[], None]
        for run_func, data_path, suffixes in (
            (run_dtx_to_wif, DTX_PATH, (".dtx", ".DTX")),
            (run_wrk_to_wif, WRK_PATH, (".wrk", ".WRK")),
        ):
            for suffix in suffixes:
                for specify_dir in (False, True):
                    with self.subTest(suffix=suffix, specify_dir=specify_dir):
                        subdir = pathlib.Path(tempfile.mkdtemp(dir=self.root))
                        path = subdir / f"pattern{suffix}"
                        shutil.copy(data_path, path)  # type: ignore
                        arg = subdir if specify_dir else path
                        with (
                            mock.patch("sys.argv", ["x_to_wif", str(arg)]),
                            contextlib.redirect_stdout(io.StringIO()),
                        ):
                            run_func()
                        assert (subdir / "pattern.wif").is_file()


if __name__ == "__main__":
    unittest.main()
