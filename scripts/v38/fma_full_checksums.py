"""Metadata-only joins of the publisher's full-track and short-excerpt SHA-1 lists."""
import argparse
from collections import defaultdict
import hashlib
import zipfile
from .common import D, digest, read, save
from .fma_directory import CACHE, SOURCE, URL, catalog, directory, get, members, require
from . import fma_checksums as short
from .fma_full_directory import OUT as INDEX
from scripts.v37.remote import check, now

OUT = D / 'fma_full_checksums.json'


def checksum_metadata():
    check()
    rec = read(INDEX)
    proof = rec['proof']
    require(digest(SOURCE) == rec['source'] and
            digest(INDEX) == '4f8ca3afb1230c0c1656730010cc33d2d4e374e10b320babc8defd83c009e8f6')
    source, = [x for x in read(SOURCE)['head_only'] if x['name'] == 'fma_full.zip']
    require(source['etag'] == proof['etag'] and int(source['length']) == proof['length'])
    path = CACHE / 'full.dir'
    require(not path.is_symlink() and digest(path) == proof['sha256'])
    data = path.read_bytes()
    with directory(data, proof['directory_offset']) as z:
        entries = z.infolist()
        header = z.getinfo('fma_full/checksums')
        require(len(entries) == proof['entries'] and header == entries[1] and
                entries[0].filename == 'fma_full/README.txt')
        require(header.flag_bits == 0 and header.compress_type == zipfile.ZIP_BZIP2)
        require(header.file_size == 57 * rec['full_entries'] and header.compress_size == 2576279)
        first = min(member.header_offset for member in entries[2:])
        require(header.header_offset == 298 and first == 2576625)
        require(header.header_offset + 30 + len(header.filename) + header.compress_size == first)
    return source, header, first


def group_index(values):
    groups = defaultdict(set)
    for key, value in values.items():
        groups[value].add(key)
    return groups


def summarize(long, small, licensed):
    require(long.keys() == small.keys() and licensed <= long.keys())
    full, crop = group_index(long), group_index(small)
    def repeated(groups):
        return {k for g in groups.values() if len(g) > 1 for k in g}
    a, b = repeated(full), repeated(crop)
    def report(ids):
        return dict(ids=len(ids), matching_full_and_crop=sum(long[k] == small[k] for k in ids),
                    duplicate_in_full=len(ids & a), duplicate_in_crop=len(ids & b),
                    duplicate_in_both=len(ids & a & b), full_only=len((ids & a) - b),
                    crop_only=len((ids & b) - a), duplicate_in_either=len(ids & (a | b)),
                    full_shared_outside_scope=sum(bool(full[long[k]] - ids) for k in ids),
                    cross_id_other_span=sum(bool(crop.get(long[k], set()) - {k} or
                                                 full.get(small[k], set()) - {k}) for k in ids))
    return dict(all_tracks=report(set(long)), license_fields=report(licensed),
                distinct_full=len(full), distinct_crops=len(crop))


def verify(fetch=False):
    check()
    entry, item, stop = checksum_metadata()
    path = CACHE / 'full.checksums-header-data'
    receipt = CACHE / 'full.checksums.json'
    require(not path.is_symlink() and not receipt.is_symlink())
    if fetch and not path.exists():
        # Offset stop starts the first MP3 member header, not part of this request.
        data = get(URL, entry, item.header_offset, stop - 1)
        short.decode(data, item, stop)
        check()
        with path.open('xb') as f:
            f.write(data)
    blob = path.read_bytes()
    text = short.decode(blob, item, stop)
    hashes = short.parse(text)
    proof = dict(first_byte=item.header_offset, last_byte=stop-1, status=206, etag=entry['etag'],
                 name=item.filename, crc32=item.CRC, compressed_sha256=digest(path),
                 text_sha256=hashlib.sha256(text).hexdigest())
    if fetch and not receipt.exists():
        save(receipt, dict(**proof, at=now()))
    actual = read(receipt)
    require(all(actual[k] == v for k, v in proof.items()))
    check()
    stored = read(INDEX)['proof']
    info, _ = members((CACHE/'full.dir').read_bytes(), stored['directory_offset'], 'full', stored['entries'])
    require(info.keys() == hashes.keys())
    by_metadata = {frozenset(v) for v in group_index(info).values()}
    by_checksum = {frozenset(v) for v in group_index(hashes).values()}
    large, source = short.load('large', 2, False)
    require(source == read(short.OUT)['subsets']['large']['proof'])
    scope, labels = catalog()
    require(scope.keys() == large.keys())
    summary = summarize(hashes, large, set(scope) & set(labels))
    require(summary['all_tracks']['ids'] == read(INDEX)['full_entries'])
    return dict(stage='published_digests_only', index=digest(INDEX), short_manifest=digest(short.OUT),
                proof=actual, partitions_equal=by_metadata == by_checksum,
                summary=summary, extracted_music=False, candidate_selected=False,
                scope='Duplicate indicators only. No license adjudication or acoustic matching.')


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--fetch-metadata', action='store_true')
    opt = args.parse_args()
    audit = verify(opt.fetch_metadata)
    if opt.fetch_metadata and not OUT.exists():
        save(OUT, audit)
    require(read(OUT) == audit)
    print('verified', digest(OUT), audit['partitions_equal'], audit['summary'])
