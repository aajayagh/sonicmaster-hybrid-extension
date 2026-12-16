"""Offline metadata replay for SMD 2.1. No file member reads, performance selection or scoring."""
import argparse
from collections import Counter
from datetime import datetime
from html.parser import HTMLParser
import io
from pathlib import PurePosixPath
import re
import stat
import struct
from urllib.parse import urlsplit
import zipfile

from .audit import require
from .catalog_recheck import SOURCE, validate_sources
from .common import D, check, digest, read, save

CACHE = SOURCE.parent / 'screening/smd-v21'
REPORT = D / 'smd_directory.json'
CATALOG = 'r3-orchestra-smd.json'
INDEX = 'c5aea2452ffd6e03ad18d27d7939d31d63684b67f50a5c3ff26c835c391e9a7e'
FORMATS = {'csv': '.csv', 'midi': '.mid', 'midi_wav_22050_mono': '.wav',
           'wav_22050_mono': '.wav', 'wav_44100_stereo': '.wav'}
REFERENCES = (CATALOG, 'smd-piano-site.html', 'smd-piano-publication.pdf',
              'smd-license-v3.html', 'smd-legal-v3.html')


class Catalog(HTMLParser):
    """Read text between markup inside filename cells and cross-check all four sibling URLs."""
    def __init__(self):
        super().__init__()
        self.rows = []
        self.current = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            require(self.current is None, 'nested catalog row')
            self.current = []
        if self.current is None:
            return
        if tag == 'samp':
            require(self.cell is None, 'nested filename')
            self.cell = []
        if tag in ('a', 'audio'):
            addr = dict(attrs)['href' if tag == 'a' else 'src']
            self.current.append(PurePosixPath(urlsplit(addr).path).name)

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == 'samp':
            self.current.append(''.join(self.cell).strip())
            self.cell = None
        if tag == 'tr':
            if self.current:
                key, *files = self.current
                require(files == [key + e for e in ('.mp3', '.mid', '.csv', '.mp3')],
                        'row reference mismatch')
                self.rows.append(key)
            self.current = None


def catalog_keys(markup):
    p = Catalog()
    p.feed(markup)
    p.close()
    require(p.cell is None and p.current is None and p.rows and len(set(p.rows)) == len(p.rows),
            'missing or repeated catalog entries')
    return set(p.rows)


def entries(raw, length):
    """Parse only the directory and 22-byte footer of this single-disk, comment-free ZIP."""
    require(len(raw) >= 22, 'short footer')
    sig, disk, start, n, total, size, offset, comment = struct.unpack('<4s4H2LH', raw[-22:])
    require(sig == b'PK\x05\x06' and disk == start == comment == 0 and 0 < n == total < 65535,
            'unsupported footer')
    require(size == len(raw) - 22 and offset + len(raw) == length, 'directory range')
    cur = 0
    rows = []
    for _ in range(total):
        require(cur + 46 <= size, 'short directory entry')
        h = struct.unpack_from('<4s6H3L5H2L', raw, cur)
        require(h[0] == b'PK\x01\x02' and h[3] == h[13] == 0 and h[-1] < offset, 'entry header')
        end = cur + 46 + sum(h[10:13])
        require(end <= size, 'bad directory bounds')
        name = raw[cur+46:cur+46+h[10]].decode('ascii')
        require(not name.startswith('/') and '\\' not in name and '\x00' not in name
                and not set(name.rstrip('/').split('/')) & {'.', '..', ''}, 'invalid member name')
        mode = h[-2] >> 16
        require((stat.S_ISDIR(mode) and name.endswith('/') and h[4] == h[8] == h[9] == 0)
                or (stat.S_ISREG(mode) and not name.endswith('/') and h[4] == 8
                    and h[8] > 0 and h[9] > 0), 'entry type')
        rows.append((name, h[7], h[8], h[9], h[-1]))
        cur = end
    require(cur == size and len({r[0] for r in rows}) == len({r[-1] for r in rows}) == total,
            'repeated or trailing directory entry')
    # Header offsets from zipfile are relative to the supplied suffix, not the full archive.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(rows == [(v.filename, v.CRC, v.compress_size, v.file_size, v.header_offset + offset)
                         for v in z.infolist()], 'independent directory parse')
    return rows


def group_counts(names):
    """Keep the instrument performer, date and work fields distinct. Report no names or IDs."""
    performers, dates, pairs, works = Counter(), Counter(), Counter(), Counter()
    for name in names:
        m = re.fullmatch(r'([^_]+)_([^_]+)_([0-9]{3})_([0-9]{8})-SMD', name)
        require(m is not None, 'unrecognized filename')
        composer, work, performer, day = m.groups()
        datetime.strptime(day, '%Y%m%d')
        performers[performer] += 1
        dates[day] += 1
        pairs[performer, day] += 1
        works[composer, work] += 1
    return {k: sorted(v.values(), reverse=True) for k, v in
            [('performer', performers), ('recording_date', dates),
             ('performer_and_date', pairs), ('composer_and_work_field', works)]}


def match(rows, names):
    groups = {k: {} for k in FORMATS}
    folders = set()
    for name, crc, _, _, _ in rows:
        path = PurePosixPath(name)
        if name.endswith('/'):
            folders.add(name[:-1])
            continue
        require(len(path.parts) == 2 and path.parts[0] in FORMATS and
                path.suffix == FORMATS[path.parts[0]], 'format mismatch')
        group = groups[path.parts[0]]
        require(path.stem not in group, 'duplicate key')
        group[path.stem] = crc
    require(folders == set(FORMATS) and all(set(v) == names for v in groups.values()), 'catalog mismatch')
    return dict(versions={k: len(v) for k,v in groups.items()}, distinct_names=len(names),
                distinct_stereo_crc_fields=len(set(groups['wav_44100_stereo'].values())),
                group_sizes=group_counts(names))


def inspect():
    check()
    validate_sources()
    record = read(SOURCE / CATALOG)
    meta = read(CACHE / 'meta.json')
    page = (SOURCE / 'smd-piano-site.html').read_text()
    require(record['id'] == 24585449 and record['metadata']['version'] == '2.1'
            and record['conceptdoi'] == '10.5281/zenodo.10847280' and record['conceptdoi'] in page
            and record['metadata']['license']['id'] == 'cc-by-nc-sa-3.0'
            and 'creativecommons.org/licenses/by-nc-sa/3.0/' in page, 'source identity')
    archive, = record['files']
    index = CACHE / 'central-directory.bin'
    require(meta['catalog'] == digest(SOURCE / CATALOG) and meta['url'] == archive['links']['self']
            and meta['archive_bytes'] == archive['size'] and meta['sha256'] == INDEX == digest(index)
            and not index.is_symlink(), 'unbound directory')
    require(meta['start'] + meta['directory_bytes'] + 22 == archive['size']
            and meta['directory_bytes'] + 22 == index.stat().st_size, 'catalog range')
    rows = entries(index.read_bytes(), archive['size'])
    require(len(rows) == meta['entry_count'], 'entry count')
    return dict(inputs={name: digest(SOURCE / name) for name in REFERENCES}, release=record['doi'],
                license_label=record['metadata']['license']['id'], directory=meta,
                catalog=match(rows, catalog_keys(page)), archive_checksum_verified=False,
                members_opened=False, rights_cleared=False, cohort_selected=False, audio_checked=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = inspect()
    if not args.check and not REPORT.exists():
        save(REPORT, result)
    require(read(REPORT) == result, 'catalog report drift')
    print(digest(REPORT), result['catalog'])
