"""Inspect only FMA's untrimmed archive index. Never read a media member or select recordings."""
import argparse
from collections import Counter
from .fma_directory import (CACHE, D, OUT as SHORT, SOURCE, URL, bounds, catalog, check, digest,
                            fetch, members, read, require, save)

OUT = D / 'fma_full_directory.json'


def inspect(online=False):
    check()
    source = read(SOURCE)
    index = read(SHORT)
    require(source['base_url'] == index['base_url'] == URL)
    require(index['catalog_and_headers'] == digest(SOURCE))
    entry, = [v for v in source['head_only'] if v['name'] == 'fma_full.zip']
    require(entry['http'] == 200 and entry['accept_ranges'] == 'bytes' and entry['bytes_read'] == 0)
    require(int(entry['length']) == 943642698636)
    if online and not (CACHE / 'full.json').exists():
        fetch('full', entry)
    proof = read(CACHE / 'full.json')
    require(proof['name'] == 'full' and proof['etag'] == entry['etag'] and proof['status'] == [206,206])
    require(proof['length'] == int(entry['length']) and proof['footer_bytes'] == 98)
    data = CACHE / 'full.dir'
    require(not data.is_symlink() and digest(data) == proof['sha256'])
    raw = data.read_bytes()
    count, size, offset = bounds(raw[-98:], proof['length'])
    require((count,size,offset) == (proof['entries'],proof['directory_bytes'],proof['directory_offset']))
    require(len(raw) == size + 98)
    long, extras = members(raw, offset, 'full', count)
    check()
    large = index['subsets']['large']['proof']
    path = CACHE / 'large.dir'
    require(not path.is_symlink() and digest(path) == large['sha256'])
    short, _ = members(path.read_bytes(), large['directory_offset'], 'large', large['entries'])
    scope, licenses = catalog()
    require(set(short) == set(scope))
    marked = set(short) & set(licenses)
    common = set(long) & set(short)
    keys = Counter(long.values())
    return dict(stage='directory_only', source=digest(SOURCE), shorter=digest(SHORT), proof=proof,
                full_entries=len(long), non_audio_entries=len(extras), short_entries=len(short),
                common_ids=len(common), missing_ids=len(set(short)-common),
                additional_ids=len(set(long)-common),
                matching_crc_size=sum(long[i]==short[i] for i in common),
                repeated_crc_size_ids=sum(n for n in keys.values() if n>1),
                license_field_ids=len(marked), common_license_field_ids=len(marked & common),
                same_crc_size_with_license_field=sum(short[i]==long[i] for i in marked & common),
                audio_opened=False, cohort_selected=False, independent_sources_verified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--fetch-metadata', action='store_true')
    args = parser.parse_args()
    result = inspect(args.fetch_metadata)
    if args.fetch_metadata and not OUT.exists():
        save(OUT, result)
    require(read(OUT) == result)
    print(digest(OUT), result)
