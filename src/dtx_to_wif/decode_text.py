__all__ = ["decode_text"]


def decode_text(data: bytes) -> str:
    """Decode text of unknown encoding.

    Try UTF-8 first (ignoring a byte order mark, if present), because other
    encodings are rarely valid UTF-8. If that fails, assume Windows cp1252,
    replacing the few undefined bytes, so this never raises.
    """
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")
