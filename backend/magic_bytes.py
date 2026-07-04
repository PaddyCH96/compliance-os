MIME_MAGIC: dict[str, list[bytes]] = {
    "application/pdf": [b"%PDF"],
    "image/png": [b"\x89PNG\r\n\x1a\n"],
    "image/jpeg": [b"\xff\xd8\xff"],
    "text/csv": [b"", b"Date", b"Amount", b"Reference"],
    "text/plain": [b""],
}


def check_mime(content: bytes, expected_mime: str) -> bool:
    magic_signatures = MIME_MAGIC.get(expected_mime, [b""])
    for sig in magic_signatures:
        if not sig:
            return True
        if content.startswith(sig):
            return True
    return False
