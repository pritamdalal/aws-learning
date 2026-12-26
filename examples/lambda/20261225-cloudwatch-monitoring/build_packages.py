"""Build code-only Lambda ZIPs. Existing layers supply the dependencies."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

folder = Path(__file__).resolve().parent
packages = {
    "fred-download-layer-test": ["download_fred_lambda_function.py", "timing.py"],
    "fred-transform-layer-test": ["lambda_function.py", "transform.py", "timing.py"],
}


def main():
    build = folder / "build"
    build.mkdir(exist_ok=True)
    for function, files in packages.items():
        path = build / f"{function}.zip"
        with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
            for name in files:
                archive.write(folder / name, name)
        with ZipFile(path) as archive:
            for name in files:
                assert archive.read(name) == (folder / name).read_bytes()
        print(path.name, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
