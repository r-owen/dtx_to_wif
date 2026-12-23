import contextlib
import io
import pathlib
import struct
import tempfile
import unittest
from unittest import mock

from dtx_to_wif.decode_text import decode_text
from dtx_to_wif.wrk_reader import read_notes

from dtx_to_wif import (  # isort:skip
    BinaryFileReader,
    read_dtx,
    read_pattern_file,
    run_dtx_to_wif,
    write_wif,
)

NOTE_LINES = ["café – 10°", "second line"]
NOTES = {i + 1: line for i, line in enumerate(NOTE_LINES)}

DTX_TEXT = """@@StartDTX

@@Threading
1 2

@@Tieup
10
01

@@Treadling
1 2

@@Notes
""" + "\n".join(
    NOTE_LINES
)


class TestEncoding(unittest.TestCase):
    def test_decode_text(self):
        text = NOTE_LINES[0]
        for encoding in ("utf-8", "utf-8-sig", "cp1252"):
            with self.subTest(encoding=encoding):
                assert decode_text(text.encode(encoding)) == text
        assert decode_text(b"") == ""

        # 0xe9 is not valid utf-8 here, and 0x81 is undefined in cp1252
        assert decode_text(b"\xe9 \x81") == "é \ufffd"

    def test_read_pattern_file(self):
        wif_file = io.StringIO()
        write_wif(wif_file, read_dtx(io.StringIO(DTX_TEXT)))
        with tempfile.TemporaryDirectory() as tempdirname:
            for suffix, text in ((".dtx", DTX_TEXT), (".wif", wif_file.getvalue())):
                path = pathlib.Path(tempdirname) / f"pattern{suffix}"
                for encoding in ("utf-8", "utf-8-sig", "cp1252"):
                    for newline in ("\n", "\r\n"):
                        with self.subTest(
                            suffix=suffix, encoding=encoding, newline=newline
                        ):
                            data = text.replace("\n", newline).encode(encoding)
                            path.write_bytes(data)
                            assert read_pattern_file(path).notes == NOTES

    def test_command_writes_utf8(self):
        with tempfile.TemporaryDirectory() as tempdirname:
            dtx_path = pathlib.Path(tempdirname) / "pattern.dtx"
            dtx_path.write_bytes(DTX_TEXT.encode("cp1252"))
            with (
                mock.patch("sys.argv", ["dtx_to_wif", str(dtx_path)]),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                run_dtx_to_wif()
            wif_data = dtx_path.with_suffix(".wif").read_bytes()
            assert NOTE_LINES[0] in wif_data.decode("utf-8")

    def test_wrk_notes(self):
        def read(data: bytes) -> dict[int, str]:
            """Read notes, after prepending the length."""
            f = io.BytesIO(struct.pack("<I", len(data)) + data)
            return read_notes(BinaryFileReader(f, big_endian=False))

        for encoding in ("utf-8", "cp1252"):
            for newline in ("\n", "\r\n"):
                with self.subTest(encoding=encoding, newline=newline):
                    text = newline.join(NOTE_LINES) + "\0"
                    assert read(text.encode(encoding)) == NOTES

        # Empty block of notes
        assert read(b"") == {}


if __name__ == "__main__":
    unittest.main()
