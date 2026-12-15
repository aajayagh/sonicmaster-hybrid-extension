"""Link historical EXT identities to the SigSep roster. Do not open any audio."""
from collections import Counter
import csv
import hashlib
import io
import subprocess

from .common import D, LOCAL, PANEL, check, digest, read, save
from .reference_credits import PREVIOUS, key as normalize

BASE = 'outputs/lanes/c3/ext_v34/'
CATALOG = 'https://raw.githubusercontent.com/sigsep/website/9c258a903c5bebe54d21c376cd96042003c0fcba/content/datasets/assets/tracklist.csv'
ROSTER = '5e0a9252774412be23971ebfb7d384c0b2f29842eed2fa16aab69cf825b332b1'
TERMS = 'license_retained.csv'
INPUTS = 'sc203-c3-v34-ext-medley40-inputs-r1/ext_sources.csv'
CODEC = 'sc203-c3-v34-ext-codec-original-k4-r1/distances_k4.csv'
PINS = {TERMS: '264e4e341ef615446aa2942dd254240ee546ff027329b6e0c97e34ff1f9c03c8',
        INPUTS: '008fe0174d48c22dd901b6df775c6d5d93c2407ad8dc36f8bc00bf549d47eeeb',
        CODEC: '5016269420cf8cd26a8cc56ab141a34da6449e6e3305f998714ee8076065bd42'}
MISSING = ('Falling Sparks - Improvisation 2', 'Fennel Cartwright - Dear Tessie',
           'Little Tybee - The Alchemist')


def fields(name, columns):
    raw = subprocess.check_output(['git', '-C', str(PANEL), 'show', PREVIOUS + ':' + BASE + name])
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError('Wrong EXT artifact')
    for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
        yield tuple(row[c] for c in columns)


def inspect():
    check()
    path = LOCAL.parent / 'sources/musdb-roster'
    if digest(path) != ROSTER:
        raise ValueError('SigSep roster mismatch')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    roster = {row['Track Name']: (row['Source'], row['License']) for row in rows}
    if len(rows) != len(roster) or len(rows) != 150:
        raise ValueError('Unexpected track list')
    columns = ('source_id', 'track', 'catalog_track', 'catalog_source', 'catalog_license', 'catalog_url')
    licensed = list(fields(TERMS, columns))
    historical = set()
    for sid, name, canonical, source, license_id, url in licensed:
        if url != CATALOG or roster[canonical] != (source, license_id):
            raise ValueError('Catalog attribution mismatch')
        if source == 'MedleyDB':
            historical.add((sid, name))
    if len({t[0] for t in licensed}) != len(licensed) or len({t[2] for t in licensed}) != len(licensed):
        raise ValueError('Nonunique historical crosswalk')
    staged = list(fields(INPUTS, ('source_id', 'track', 'split', 'catalog_source')))
    if any(t[2:] != ('EXT', 'MedleyDB') for t in staged):
        raise ValueError('Wrong scope')
    seen = Counter(fields(CODEC, ('source_id', 'track')))
    if len(staged) != len(historical) or {t[:2] for t in staged} != historical:
        raise ValueError('Incomplete EXT manifest')
    if seen != Counter({key: 3 for key in historical}):
        raise ValueError('Historical coverage mismatch')
    overlap = {name for _, name in historical}
    medley = {name for name, (source, _) in roster.items() if source == 'MedleyDB'}
    if not overlap <= medley or len(overlap) != len(historical):
        raise ValueError('Ambiguous MedleyDB identity')
    return dict(scope='EXT catalog identities only', panel_commit=PREVIOUS,
                paths={BASE + k: v for k, v in PINS.items()}, catalog=CATALOG, sha256=ROSTER,
                tracks=len(rows), historic_catalog_rows=len(licensed),
                aliases=sum(t[1] != t[2] for t in licensed), medley=len(medley),
                medley_in_ext=len(overlap), measured_ext_keys=len(seen), measured_ext_rows=sum(seen.values()),
                medley_outside_this_manifest=len(medley - overlap),
                v37_missing_name_matches=len(set(map(normalize, MISSING)) & set(map(normalize, roster))),
                selected=False, audio_opened=False)


if __name__ == '__main__':
    output = D / 'musdb_history.json'
    data = inspect()
    if not output.exists():
        save(output, data)
    if read(output) != data:
        raise ValueError('Existing evidence differs')
    print(digest(output), data['medley'], data['medley_in_ext'], data['v37_missing_name_matches'])
