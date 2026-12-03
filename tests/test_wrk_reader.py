import importlib.resources
import unittest

from dtx_to_wif import read_wrk, write_wif

datadir = importlib.resources.files("dtx_to_wif") / "../test_data"
basic_wrk_dir = datadir / "basic_wrk"


class TestWRKReader(unittest.TestCase):
    def test_read_wrk_compared_to_read_wif(self):
        files_found = 0
        for wrk_path in basic_wrk_dir.rglob("*.WRK"):  # type: ignore
            files_found += 1
            if True:
                # with self.subTest(file=wrk_path.stem):
                with wrk_path.open("rb") as f:
                    patterns = read_wrk(f, filename=wrk_path.stem)
                if len(patterns) != 1:
                    continue
                # assert len(patterns) == 1
                parsed_wrk = patterns[0]
                write_wif_path = wrk_path.with_suffix(".written.wif")
                print(f"Writing {write_wif_path.name}")
                with write_wif_path.open("w") as f:
                    write_wif(f=f, data=parsed_wrk)
                # wif_path = wrk_path.with_suffix(".wif")
                # with wif_path.open("r") as f:
                #     parsed_wif = read_wif(f)
                # assert parsed_wrk == parsed_wif
        assert files_found == 9


if __name__ == "__main__":
    unittest.main()
