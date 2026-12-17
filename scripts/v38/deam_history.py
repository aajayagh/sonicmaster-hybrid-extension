"""Match published DEAM catalog fields against prior SC203 identities. No audio or scores."""
import argparse
import csv
import io
from collections import Counter
import zipfile

from . import catalog_recheck as history
from . import musdb_history as ext
from .album_catalog import normalized
from .audit import require
from .common import D, check, digest, read, save

REPORT = D/'deam_history.json'
HOME = 'https://cvml.unige.ch/databases/DEAM/'
CAPTURES = {
    'r3-deam-17.html': ('', '4ba1f99b023e3d548d73898e007783408f27fe20072f1ab182ad6348225d395b'),
    'r3-deam-17.pdf': ('manual.pdf', 'e27163350e0c65061862fae5fbbe06ca444f5dab083b74be1476a3dfc31f7b9b'),
    'r3-deam-17.zip': ('metadata.zip', '3d1d5ab42e852803a770f2cfbd685c6b464e1ebe76f26b0e10954597902b90f8'),
}
# Later tables have variable tag columns. Only use the fields before these columns.
COLUMNS = {
    2013: (['song_id', 'file_name', 'Artist', 'Song title'], 2, 3, 744),
    2014: (['Id', 'Artist', 'Album', 'Track'], 1, 3, 1000),
    2015: (['id', 'Filename', 'title', 'artist'], 3, 2, 58),
}


def parse(year, stream):
    header, a, t, count = COLUMNS[year]
    table = csv.reader(stream, strict=True)
    require(next(table, [])[:4] == header, 'wrong identity fields')
    out = {}
    for row in table:
        require(len(row) >= 4 and row[0].isascii() and row[0].isdigit(), 'invalid identity')
        uid = int(row[0])
        require(uid not in out and str(uid) == row[0], 'duplicate or ambiguous ID')
        if year == 2013:
            require(1 <= uid <= 1000 and row[1].strip() == str(uid)+'.mp3', 'excerpt key')
        elif year == 2014:
            require(1001 <= uid <= 2000, '2014 key')
        else:
            require(2001 <= uid <= 2058 and row[1].strip(), '2015 key')
        pair = normalized(row[a]), normalized(row[t])
        require(all(pair), 'missing credit or title')
        # Numeric filenames are not globally unique recording identifiers.
        slug = row[1].strip() if year == 2015 else ''
        if slug and not slug.isdecimal():
            require(slug.count('_') == 1, 'ambiguous filename')
            label = tuple(map(normalized, slug.split('_')))
            require(all(label), 'empty filename component')
        else:
            label = None
        out[uid] = pair, label
    require(len(out) == count, 'incomplete year')
    return out


def catalog(path):
    with zipfile.ZipFile(path) as z:
        names = {year: f'metadata/metadata_{year}.csv' for year in COLUMNS}
        require(sorted(z.namelist()) == sorted(['metadata/', *names.values()]), 'unexpected ZIP content')
        result = {}
        for year, name in names.items():
            require(0 < z.getinfo(name).file_size < 1000000, 'unexpected CSV size')
            with z.open(name) as raw, io.TextIOWrapper(raw, encoding='utf8', newline='') as stream:
                result[year] = parse(year, stream)
    require(len(set().union(*result.values())) == 1802, 'cross-year ID collision')
    return result


def against_sources(entries, ids, titles, credits):
    require(ids <= titles.keys() and ids <= credits.keys(), 'missing historical keys')
    known = {k: {normalized(item['name']) for item in credits[k]} - {''} for k in ids}
    by_title = Counter(normalized(titles[k]) for k in ids)
    by_name = Counter(a for k in ids for a in known[k])
    paired = Counter((a, normalized(titles[k])) for k in ids for a in known[k])
    keys = [item[0] for item in entries.values()]
    return dict(sources=len(ids), credited=sum(bool(known[k]) for k in ids),
                title_pairs=sum(by_title[t] for a,t in keys),
                artist_pairs=sum(by_name[a] for a,t in keys),
                both_pairs=sum(paired[p] for p in keys), both_rows=sum(p in paired for p in keys))


def compare(entries, measured):
    keys = [p for p, _ in entries.values()]
    named = [(p, label) for p, label in entries.values() if label is not None]
    return dict(rows=len(keys), distinct_artist_keys=len({a for a,t in keys}),
                distinct_artist_title_keys=len(set(keys)), paired_rows=sum(p in measured for p in keys),
                paired_ext_keys=len(set(keys) & measured), named_files=len(named),
                disagreeing_names=sum(p != label for p, label in named),
                filename_matches=sum(label in measured for p, label in named),
                corroborated_rows=sum(p == label and p in measured for p, label in named))


def inspect():
    check()
    history.validate_sources()
    with (D/'source_checks.csv').open(newline='') as stream:
        records = {r['id']:r for r in csv.DictReader(stream)}
    for name, (suffix, sha) in CAPTURES.items():
        require((records[name]['url'], records[name]['sha256']) == (HOME+suffix, sha), 'capture')
    tables = catalog(history.SOURCE/'r3-deam-17.zip')
    require(ext.inspect() == read(D/'musdb_history.json'), 'different EXT evidence')
    names = [v[0] for v in ext.fields(ext.INPUTS, ('track',))]
    require(all(name.count(' - ') == 1 for name in names), 'ambiguous EXT boundary')
    measured = {tuple(map(normalized, name.split(' - '))) for name in names}
    require(len(measured) == len(names) == 40 and all(all(k) for k in measured), 'EXT key collision')
    credits = history.recheck(return_credits=True)
    titles, train, val = history.base.roster()
    require(set(credits) == set(titles) == train | val and not train & val, 'split')
    full = {k:v for table in tables.values() for k,v in table.items()}
    groups = {str(y):compare(rows, measured) for y,rows in tables.items()}
    groups['all'] = compare(full, measured)
    return dict(source_sha256={k:v[1] for k,v in CAPTURES.items()},
                prior_sha256={'ext':digest(D/'musdb_history.json'), 'credits':digest(history.TARGET)},
                comparison_to_measured_medley_ext=groups,
                comparison_to_development={k:against_sources(full, ids, titles, credits)
                                           for k, ids in [('train',train),('validation',val)]},
                scope='Artist and title text only. Counts are flags, not recording identities.',
                rights_cleared=False, audio_opened=False, cohort_selected=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    report = inspect()
    if not args.check:
        check()
        require(not REPORT.exists(), 'existing DEAM report')
        save(REPORT, report)
    require(read(REPORT) == report, 'DEAM report changed')
    print(digest(REPORT), report['comparison_to_measured_medley_ext'], report['comparison_to_development'])
