"""Step 1: download the raw Olist CSVs from Olist's public GitHub repository.

Usage:  python src/01_ingest.py [--force]
Files that already exist are skipped unless --force is passed.
"""
import argparse
import sys
import urllib.request

from config import RAW_DIR, RAW_FILES, SOURCE_URL


def download(name: str, force: bool) -> None:
    dest = RAW_DIR / name
    if dest.exists() and not force:
        print(f"  skip  {name} (already downloaded)")
        return
    url = f"{SOURCE_URL}/{name}"
    print(f"  get   {url}")
    tmp = dest.with_suffix(".part")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)
    print(f"        {dest.stat().st_size / 1e6:.1f} MB")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    args = parser.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {len(RAW_FILES)} files to {RAW_DIR}")
    for name in RAW_FILES:
        download(name, args.force)
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
