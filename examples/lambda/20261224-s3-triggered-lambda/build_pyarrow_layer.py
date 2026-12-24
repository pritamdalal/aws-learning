"""Package the staged PyArrow wheel for this lab's Lambda runtime.

From this directory, stage the wheel first in a fresh build directory:
uv pip install --target build/pyarrow-layer/python --python-version 3.14 \
    --python-platform x86_64-manylinux_2_28 --only-binary :all: --no-deps pyarrow==26.0.1
Then run: uv run python build_pyarrow_layer.py
"""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

BUILD = Path(__file__).resolve().parent / "build"
LAYER = BUILD / "pyarrow-layer"


def main():
    metadata = LAYER / "python/pyarrow-26.0.1.dist-info/WHEEL"
    if "cp314-cp314-manylinux_2_28_x86_64" not in metadata.read_text():
        raise ValueError("Expected the Python 3.14 Linux x86_64 wheel")

    output = BUILD / "pyarrow-parquet.zip"
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for folder in (metadata.parent, LAYER / "python/pyarrow"):
            for path in sorted(folder.rglob("*")):
                if not path.is_file():
                    continue
                name = path.relative_to(LAYER)
                # Skip development files and the optional Arrow Flight transport.
                if {"tests", "include", "__pycache__"}.intersection(name.parts):
                    continue
                if "flight" in path.name or path.suffix in {".pyx", ".pxd", ".pxi"}:
                    continue
                archive.write(path, name)

    with ZipFile(output) as archive:
        size = sum(entry.file_size for entry in archive.infolist())
    print(f"{output.name}: {output.stat().st_size:,} bytes zipped, {size:,} unpacked")


if __name__ == "__main__":
    main()
