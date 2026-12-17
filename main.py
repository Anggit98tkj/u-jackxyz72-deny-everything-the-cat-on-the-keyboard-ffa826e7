"""Deny Everything: The Cat on the Keyboard.

Copies the bundled entry.png (1024x1024) to /output/entry.png.

The source image is verified before copying: it must exist, be
non empty, and start with the PNG signature. The copy is atomic,
written to a temporary file in the output directory first and then
renamed into place, so a partial file is never left behind.
Standard library only.
"""

import os
import shutil
import struct
import sys
import tempfile

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_SIZE = (1024, 1024)
OUTPUT_DIR = "/output"
OUTPUT_NAME = "entry.png"


def source_path() -> str:
    """Return the path of the bundled entry image."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, OUTPUT_NAME)


def verify_png(path: str) -> tuple[int, int]:
    """Check that path is a PNG and return its (width, height).

    Raises ValueError with a helpful message when the file is
    missing, empty, not a PNG, or has unexpected dimensions.
    """
    if not os.path.isfile(path):
        raise ValueError(f"entry image not found: {path}")
    if os.path.getsize(path) == 0:
        raise ValueError(f"entry image is empty: {path}")
    with open(path, "rb") as handle:
        header = handle.read(24)
    if len(header) < 24 or not header.startswith(PNG_SIGNATURE):
        raise ValueError(f"entry image is not a valid PNG: {path}")
    # IHDR is the first chunk: width and height are big endian
    # unsigned integers at bytes 16 to 24.
    width, height = struct.unpack(">II", header[16:24])
    if (width, height) != EXPECTED_SIZE:
        raise ValueError(
            f"entry image is {width}x{height}, "
            f"expected {EXPECTED_SIZE[0]}x{EXPECTED_SIZE[1]}: {path}"
        )
    return width, height


def copy_atomically(src: str, dest_dir: str, dest_name: str) -> str:
    """Copy src into dest_dir under dest_name atomically."""
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, dest_name)
    fd, tmp_path = tempfile.mkstemp(dir=dest_dir, suffix=".tmp")
    os.close(fd)
    try:
        shutil.copyfile(src, tmp_path)
        # mkstemp creates the file mode 0600; make the result
        # normally readable before it becomes the output.
        os.chmod(tmp_path, 0o644)
        if os.path.getsize(tmp_path) != os.path.getsize(src):
            raise OSError("copied image size does not match the source")
        os.replace(tmp_path, dest)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    return dest


def main() -> int:
    src = source_path()
    try:
        width, height = verify_png(src)
        dest = copy_atomically(src, OUTPUT_DIR, OUTPUT_NAME)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"wrote {dest} ({width}x{height}, {os.path.getsize(dest)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
