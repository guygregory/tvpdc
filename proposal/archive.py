"""Check the private Phase 1 archive or recover missing originals from their publishers."""

import argparse
import csv
import hashlib
import shutil
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
ARCHIVE = BASE / 'archive'


def records():
    for filename in ('catalogue.csv', 'comments.csv'):
        with (BASE / filename).open(encoding='utf-8', newline='') as source:
            yield from csv.DictReader(source)


def matches(path, row):
    if path.stat().st_size != int(row['bytes']):
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == row['sha256']


def recover(path, row):
    # A live page or a revised filing can change at the same URL.
    # Install only exact matches, and never replace an existing file.
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / 'download'
        with urlopen(row['url'], timeout=180) as response, candidate.open('wb') as out:
            shutil.copyfileobj(response, out)
        if not matches(candidate, row):
            raise ValueError('publisher returned different content')
        path.hardlink_to(candidate)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='try to restore missing files')
    parser.add_argument('--include-comments', action='store_true',
                        help='also recover public submissions and the council index containing names')
    args = parser.parse_args()
    checked = errors = skipped = 0
    paths = set()
    for row in records():
        path = (BASE / row['file']).resolve()
        if not path.is_relative_to(ARCHIVE) or path in paths:
            raise ValueError(f'Invalid or repeated archive path: {path}')
        paths.add(path)
        try:
            if args.fetch and not path.exists():
                if row['category'] in ('Planning Comments', 'Council index') and not args.include_comments:
                    skipped += 1
                    continue
                time.sleep(0.4)
                recover(path, row)
            if not matches(path, row):
                raise ValueError('local size or SHA-256 differs')
            checked += 1
        except (OSError, URLError, ValueError) as error:
            print(row['file'], error)
            errors += 1
    print(f'{checked} verified, {errors} missing or changed, {skipped} skipped')
    return int(errors > 0)


if __name__ == '__main__':
    raise SystemExit(main())
