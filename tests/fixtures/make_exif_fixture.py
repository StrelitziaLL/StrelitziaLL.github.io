"""One-time generator for tests/fixtures/photo-exif.jpg (already committed).

Takes a plain JPEG and inserts an EXIF (APP1) segment right after SOI with:
  - ImageDescription = "SECRET-EXIF-MARKER-1234"  (must never reach the built site)
  - Orientation = 6 (rotate 90° clockwise)          (a landscape file must come out portrait)

Usage: py -3 tests/fixtures/make_exif_fixture.py plain.jpg tests/fixtures/photo-exif.jpg
"""
import struct
import sys

MARKER = b"SECRET-EXIF-MARKER-1234"


def exif_segment():
    desc = MARKER + b"\x00"
    entries = 2
    ifd_start = 8
    data_offset = ifd_start + 2 + entries * 12 + 4
    tiff = b"MM\x00\x2a" + struct.pack(">I", ifd_start)
    tiff += struct.pack(">H", entries)
    tiff += struct.pack(">HHII", 0x010E, 2, len(desc), data_offset)  # ImageDescription, ASCII
    tiff += struct.pack(">HHIHH", 0x0112, 3, 1, 6, 0)                # Orientation, SHORT = 6
    tiff += struct.pack(">I", 0)                                      # no next IFD
    tiff += desc
    payload = b"Exif\x00\x00" + tiff
    return b"\xFF\xE1" + struct.pack(">H", len(payload) + 2) + payload


def main(src, dst):
    data = open(src, "rb").read()
    if data[:2] != b"\xFF\xD8":
        raise SystemExit("not a JPEG")
    open(dst, "wb").write(data[:2] + exif_segment() + data[2:])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
